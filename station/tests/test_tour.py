"""La pièce qui tourne : carrés qui suivent, décision d'un tour, temps de pose."""
import time, unittest
from unittest import mock
from tests.outils import CHOIX, attendre, nettoyer
import cv2, numpy as np
import base as B, camera as C, detection as D, photos as PH, tour as T
import direct as X
from direct import Direct
from simulation import panneau
from suivi import Suivi
from travail import Travail

VU = lambda x, y, **k: dict(type="rayure", ia=.8, taille_mm=5.0, x=x - .02, y=y - .02, l=.04, h=.04) | k

class Suivre(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        r = np.random.default_rng(1); cls.bande = np.hstack([panneau(r, [("rayure", 300, 250, 15, .6)])[0], panneau(r, [])[0]])

    def test_le_carre_suit_la_piece(self):
        s = Suivi(); vue = lambda n: self.bande[:, 60 * n:60 * n + 1400]
        self.assertFalse(s.image(vue(0), 0, 0.))
        for n in range(1, 10): self.assertTrue(s.image(vue(n), n, n * .25))
        ou = lambda n: (300 / .34 - 60 * n) / 1400
        self.assertEqual(s.ajouter(4, [VU(ou(4), .525)], 2.3), [])  # résultat arrivé 5 images plus tard, vu une seule fois
        v = s.visibles()[0]; self.assertAlmostEqual(v["x"] + .02, ou(9), delta=.004); self.assertAlmostEqual(s.vitesse, 240, delta=15)
        self.assertEqual(len(s.ajouter(9, [VU(ou(9), .525)], 2.5)), 1); self.assertEqual(s.ajouter(9, [VU(ou(9), .525)], 2.6), [])  # confirmé une seule fois
        s.ajouter(9, [], 2.7); self.assertEqual(len(s.visibles()), 1); s.ajouter(9, [], 2.8); self.assertEqual(s.visibles(), [])  # plus revu : le carré disparaît
        for n in range(10, 23): s.image(vue(n), n, n * .25)
        self.assertEqual(s.pistes, [])  # sorti de l'image

    def test_un_morceau_ne_compte_pas(self):
        """La même rayure vue entière et en morceau : un seul défaut. Une bosse et sa rayure : deux."""
        s = Suivi(); [s.image(self.bande[:, :1400], n, n * .1) for n in range(3)]; c = lambda k, t, x, l: dict(n=k, type=t, ia=.9, taille_mm=None, x=x, y=.4, l=l, h=.05)
        for k in (1, 2): o = s.ajouter(k, [c(0, "rayure", .3, .1), c(1, "rayure", .2, .4), c(2, "bosse", .3, .1)], .3 + k / 10)
        self.assertEqual(sorted((p["type"], p["l"]) for p in o), [("bosse", .1), ("rayure", .4)]); self.assertEqual(len(s.visibles()), 2)

    def test_image_nette(self):
        """La plus nette des dernières images est choisie, et une mauvaise image donne un conseil."""
        g = self.bande[:, :1400]; r = np.random.default_rng(2); g = cv2.resize(r.integers(60, 200, (70, 70)).astype(np.uint8), (1400, 1400), interpolation=cv2.INTER_NEAREST); flou = cv2.GaussianBlur(g, (0, 0), 6)
        f = X.Flux.__new__(X.Flux); f.recentes = [(flou, 1, []), (g, 2, []), (flou, 3, [])]; f.vue = f.recentes[-1]; self.assertEqual(f.plus_nette(0)[1], 2); self.assertEqual(f.plus_nette(2)[1], 3)
        self.assertEqual(X.conseil(g, 0), ""); self.assertIn("floue", X.conseil(flou, 0)); self.assertIn("sombre", X.conseil(g // 5, 0)); self.assertIn("rapide", X.conseil(g, .9)); self.assertIn("lumière", X.conseil(np.full_like(g, 255), 0)); self.assertEqual(X.conseil(np.full_like(g, 120), 0), "")

    def test_autre_piece(self):
        s = Suivi(); a = self.bande[:, :1400]; b = np.random.default_rng(3).integers(0, 255, (1400, 1400)).astype(np.uint8)
        s.image(a, 0, 0.); self.assertTrue(s.image(a, 1, .1)); self.assertFalse(s.image(cv2.GaussianBlur(b, (0, 0), 30) // 2 + 120, 2, .2))

class Decider(unittest.TestCase):
    def test_regles(self):
        g, p = dict(taille_mm=2.5), dict(taille_mm=2.4)
        self.assertEqual(T.decider([g, p], ["x"])[0], D.NON_OK); self.assertEqual(T.decider([p], [])[0], D.A_VERIFIER); self.assertEqual(T.decider([], ["photo floue"])[0], D.A_VERIFIER); self.assertEqual(T.decider([], []), (D.OK, []))

    def test_une_ia_pas_prouvee_ne_dit_pas_ok(self):
        for f, sure in (({}, 0), (dict(version="a", total=19, trouves=19), 0), (dict(version="a", total=100, trouves=94), 0), (dict(version="a", total=100, trouves=95), 1)):
            with mock.patch.object(PH, "fiche", lambda: f): self.assertEqual(T.ia_sure() == "", bool(sure), f)

    def test_photo(self):
        g = np.full((400, 400), 120, np.uint8); self.assertIsNone(T.photo_correcte(g, 1.0)); self.assertEqual(T.photo_correcte(g, 3.0), "floue"); self.assertEqual(T.photo_correcte(g // 20, None), "trop sombre"); self.assertEqual(T.photo_correcte(g | 255, None), "trop claire")

    def test_temps_de_pose(self):
        with mock.patch.dict(B.CONFIG, tour_s=60, rayon_m=2.4, mm_par_pixel=.34): self.assertAlmostEqual(C.pose_maxi(), 1353, delta=2)  # bord à 251 mm/s
        with mock.patch.dict(B.CONFIG, tour_s=0): self.assertEqual(C.pose_maxi(), float("inf"))

class Tour(unittest.TestCase):
    """Un tour complet avec la caméra simulée, et une IA de remplacement qui connaît la réponse."""
    @classmethod
    def setUpClass(cls):
        class Materiel: cameras = []
        cls.base = B.Base(); cls.t = Travail(cls.base); B.CONFIG.update(camera="simulation", camera_id="", tour_s=10, eclairage="lampes"); cls.d = Direct(cls.t, Materiel())
        time.sleep(1.5); cls.f = next(iter(cls.d.flux.values()))

    @classmethod
    def tearDownClass(cls):
        B.CONFIG.update(tour_s=0); time.sleep(.3); cls.base.db.close(); nettoyer()

    def un_tour(self, numero, etat, chercher, fiche=dict(version="essai", total=50, trouves=50)):
        with mock.patch.object(PH, "chercher", chercher), mock.patch.object(PH, "fiche", lambda: fiche), mock.patch.object(PH, "active", lambda: "essai"):
            self.t.controler(numero, *CHOIX, "essai", etat); attendre(self.t, 60)
        return self.base.controle(self.t.ecran["id"])

    @staticmethod
    def rond_noir(g, *a):
        """Voit un rond noir collé sur la pièce."""
        _, _, s, _ = cv2.connectedComponentsWithStats((cv2.blur(g, (9, 9)) < 3).astype(np.uint8)); return [dict(type="eclat", ia=.9, boite=[int(v) for v in x[:4]], cote=20) for x in s[1:] if 20 < x[2] < 90 and 20 < x[3] < 90 and x[0] > 5 and x[0] + x[2] < g.shape[1] - 5]

    def test_defaut_compte_une_fois(self):
        vrai = C.Simulation.tourner
        def marquer(p, etat):
            vrai(p, "bonne"); b, l = p.rond
            for x in (500, 500 + b.shape[1] - l): cv2.circle(b, (x, 500), 30, 0, -1)  # au début et à la fin de la bande : le même point
        with mock.patch.object(C.Simulation, "tourner", marquer): c = self.un_tour("TOUR-1", "bonne", self.rond_noir)
        self.assertEqual(c["decision"], "NON OK", c["raisons"]); self.assertEqual(len(c["defauts"]), 1, c["defauts"]); self.assertGreater(c["mesures"]["photos_tour"], 10)
        d = B.dossier_controle(c); self.assertTrue((d / "preuve_blanc.jpg").is_file() and (d / "defaut_1.jpg").is_file())

    def test_ok_seulement_si_tout_est_vu(self):
        self.assertEqual(self.un_tour("TOUR-2", "bonne", lambda *a: [])["decision"], "OK")
        c = self.un_tour("TOUR-3", "bonne", lambda *a: [], {}); self.assertEqual(c["decision"], "A VERIFIER"); self.assertIn("IA de départ", c["raisons"][0])
        c = self.un_tour("TOUR-4", "bonne", lambda *a: time.sleep(1.6) or []); self.assertEqual(c["decision"], "A VERIFIER"); self.assertIn("trop rapide", c["raisons"][0])
        def panne(*a): raise RuntimeError("torch")
        self.assertEqual(self.un_tour("TOUR-5", "bonne", panne)["decision"], "A VERIFIER")

if __name__ == "__main__":
    unittest.main()
