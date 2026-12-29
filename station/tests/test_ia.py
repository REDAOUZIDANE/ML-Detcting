"""L'IA, le montage avec lampes et la détection du matériel."""
import json, unittest
from unittest import mock
from tests.outils import CHOIX, TEMP, apprendre, attendre, nettoyer
import numpy as np
import base as B, detection as D, direct as Dir, ia as IA, materiel as Mat, photos as PH
from simulation import panneau
from travail import Travail

INT, USB2 = dict(type="usb", id="int", nom="Integrated Camera"), dict(type="usb", id="web", nom="Logitech")
BAS = dict(type="basler", id="123-4", nom="Basler a2A")
PETIT_IA = lambda **k: dict(type="rayure", ia=.9, taille_mm=1.0, x=110, y=110, force=1.5, boite=[100, 100, 20, 20], masque=(np.s_[50:60, 50:60], np.ones((10, 10), bool)), sure=True) | k
SEUIL = lambda **k: dict(type="eclat", taille_mm=3.0, x=110, y=110, force=2.0, boite=[104, 104, 12, 12]) | k

class Regles(unittest.TestCase):
    """L'IA ne peut jamais rendre une décision moins sévère."""
    def test_ia_n_efface_rien(self):
        for z in ([], [PETIT_IA()], [PETIT_IA(ia=.2)], [PETIT_IA(masque=(np.s_[300:310, 300:310], np.ones((10, 10), bool)))]):
            o = IA.reunir([SEUIL()], z, D.PETIT); self.assertGreaterEqual(max(d["taille_mm"] for d in o), D.PETIT)
        o = IA.reunir([SEUIL()], [], D.PETIT); self.assertEqual((o[0]["type"], o[0]["ia"], o[0]["par"]), ("eclat", 0, "seuil"))

    def test_ia_ajoute_nomme_et_reunit(self):
        o = IA.reunir([], [PETIT_IA(taille_mm=8)], D.PETIT); self.assertEqual((len(o), o[0]["par"]), (1, "ia"))
        o = IA.reunir([SEUIL(), SEUIL(x=118, boite=[114, 104, 8, 12])], [PETIT_IA(type="fissure", taille_mm=9.0)], D.PETIT)
        self.assertEqual((len(o), o[0]["type"], o[0]["taille_mm"], o[0]["boite"]), (1, "fissure", 9.0, [104, 104, 18, 12]))
        self.assertEqual(IA.reunir([SEUIL()], [PETIT_IA(ia=.4)], D.PETIT)[0]["type"], "eclat")  # pas assez sûre : le nom reste

    def test_poussiere_et_hesitation(self):
        self.assertEqual(IA.reunir([], [PETIT_IA(taille_mm=3.0, sure=False)], D.PETIT), [])  # seule et pas sûre : elle se tait
        o = IA.reunir([SEUIL(taille_mm=1.0)], [PETIT_IA(taille_mm=3.1, sure=False)], D.PETIT); self.assertEqual(o[0]["taille_mm"], 1.0)  # une poussière n'est pas agrandie
        o = IA.reunir([SEUIL(taille_mm=1.0)], [PETIT_IA(taille_mm=9.0)], D.PETIT); self.assertEqual(o[0]["taille_mm"], 9.0)  # une vraie rayure pâle, si

    def test_seuil_selon_les_voitures_bonnes(self):
        h = np.zeros((60, 60), np.float32); h[30, 30] = .8; s = IA.seuils(h); self.assertGreater(s[32, 32], .9); self.assertEqual(s[5, 5], IA.SEUIL)

    def test_carres_rouges(self):
        g = np.full((400, 600), 90, np.uint8); i = Dir.entourer(g, [dict(type="rayure", ia=.9, taille_mm=None, x=.5, y=.5, l=.1, h=.1)])
        self.assertEqual(i.shape, (400, 600, 3)); rouge = (i[:, :, 2] > 200) & (i[:, :, 1] < 90); self.assertTrue(rouge[195:206, 295:365].any()); self.assertFalse(rouge[:150].any()); self.assertTrue((i[215:225, 310:350] == 90).all())  # le défaut reste visible
        self.assertTrue((Dir.entourer(g, []) == 90).all())

    def test_ia_de_depart(self):
        """Elle laisse la place à l'IA de l'admin, et ne sert jamais à un contrôle."""
        with mock.patch.object(PH, "version", lambda: "abc"): self.assertEqual(PH.active(), "abc")
        with mock.patch.object(PH, "version", lambda: ""), mock.patch.object(PH, "pret", lambda: False): self.assertEqual(PH.active(), "")
        o = PH.reunir([SEUIL()], [], .5, .34, np.ones((400, 400), bool)); self.assertEqual(len(o), 1)

    def test_deux_ia(self):
        """L'IA forte seulement avec une carte graphique. Carte pleine en pleine recherche : la légère prend la suite, avec son propre seuil."""
        import json, tempfile; from pathlib import Path
        with tempfile.TemporaryDirectory() as d:
            f = {k: Path(d) / n for k, n in (("DEPART", "l.pt"), ("FICHE_DEPART", "l.json"), ("FORTE", "f.pt"), ("FICHE_FORTE", "f.json"))}; [f[k].write_bytes(b"x") for k in ("DEPART", "FORTE")]
            f["FICHE_DEPART"].write_text(json.dumps(dict(nom="legere", seuil=.4))); f["FICHE_FORTE"].write_text(json.dumps(dict(nom="forte", seuil=.6))); vus = []
            def pleine(torch, g, s, *_):
                vus.append(s)
                if len(vus) == 1: raise torch.OutOfMemoryError("carte pleine")
                return []
            with mock.patch.multiple(PH, **f, version=lambda: "", pret=lambda: True, _chercher=pleine, _carte=False):
                self.assertEqual(PH.fiche_depart()["nom"], "legere"); PH._carte = True; self.assertEqual(PH.fiche_depart()["nom"], "forte")
                self.assertEqual(PH.chercher(np.zeros((90, 90), np.uint8), PH.seuil()), []); self.assertEqual(vus, [.6, .4]); self.assertFalse(PH._carte)
                PH._carte = True; f["FORTE"].unlink(); self.assertEqual(PH.fiche_depart()["nom"], "legere")

class Regards(unittest.TestCase):
    """L'IA de départ regarde plusieurs fois la même image. Ici, une fausse IA voit ce qu'on lui dit : (cadre, type, confiance de loin, confiance de près, confiance en grand)."""
    def voir(self, *defauts, seuil=.5, tourne=False, taille=(800, 1200), version="", fin=True):
        import torch; from types import SimpleNamespace; from simulation import TYPES
        ou = "cuda" if PH.carte() else "cpu"; self.grands = 0; test = self; ordre = []
        class Fausse:
            transform = SimpleNamespace(min_size=(800,), max_size=1333)
            def __call__(s, l):
                o, grand = [], s.transform.min_size[0] > 800; test.grands += grand
                for i in l:
                    z = i[0].float().cpu().numpy() * 255; q = []
                    for n, (b, t, loin, pres, en_grand) in enumerate(defauts):  # chaque défaut a son propre gris dans l'image : la fausse IA le retrouve, même agrandi
                        y, x = np.nonzero(np.abs(z - (60 + 20 * n)) < 3); note = pres if z.shape == (800, 800) else en_grand if grand else loin
                        if len(x) > 30 and note: q.append(((x.min(), y.min(), x.max() + 1, y.max() + 1), note, TYPES.index(t)))
                    o.append(dict(boxes=torch.tensor([b for b, _, _ in q], dtype=torch.float32).reshape(-1, 4), scores=torch.tensor([n for _, n, _ in q], dtype=torch.float32), labels=torch.tensor([t for _, _, t in q], dtype=torch.long)))
                return o
        g = np.full(taille, 220, np.uint8); ordre = sorted(range(len(defauts)), key=lambda n: -defauts[n][0][2] * defauts[n][0][3])
        for n in ordre: x, y, l, h = defauts[n][0]; g[y:y + h, x:x + l] = 60 + 20 * n
        with mock.patch.multiple(PH, version=lambda: version, _charger=lambda: (Fausse(), ou)), mock.patch.object(PH.PT, "pret", lambda: False): r = PH.chercher(g, seuil, tourne, fin)  # les points minuscules ont leurs propres essais
        self.assertEqual((Fausse.transform.min_size, Fausse.transform.max_size), ((800,), 1333)); return ou, {(d["type"], round(d["boite"][0], -1)) for d in r}

    def test_de_loin_puis_de_pres(self):
        _, r = self.voir(((100, 100, 200, 20), "rayure", .4, .9, 0), ((100, 400, 200, 20), "rayure", .5, .1, 0), ((700, 400, 200, 20), "rayure", .3, .5, 0)); self.assertEqual(r, {("rayure", 100)})  # un doute confirmé de près reste, les deux autres partent
        ou, r = self.voir(((100, 100, 200, 20), "rayure", .9, .9, 0)); self.assertEqual(r, {("rayure", 100)})

    def test_grand_regard(self):
        petit = lambda **k: (((300, 300, 20, 20), "eclat", 0, k.get("pres", .8), k.get("grand", .95)),)
        ou, r = self.voir(*petit()); self.assertEqual((r, self.grands), ({("eclat", 300)}, 1))  # aussi sans carte graphique
        _, r = self.voir(*petit(), fin=False); self.assertEqual((r, self.grands), (set(), 0))  # pièce qui bouge et processeur lent : seulement le regard rapide
        for k in (dict(pres=.5), dict(grand=.7)): self.assertEqual(self.voir(*petit(**k))[1], set())  # il doit être presque sûr
        self.assertEqual(self.voir(((300, 300, 200, 20), "rayure", 0, .9, .95))[1], set())  # un grand défaut se voit déjà au regard normal
        self.voir(*petit(), tourne=True); self.assertEqual(self.grands, 0)

    def test_ia_de_l_admin(self):
        """Ce qu'elle voit au premier regard reste toujours : son examen a été fait ainsi. Le grand regard peut seulement ajouter."""
        ou, r = self.voir(((100, 100, 200, 20), "rayure", .55, .1, 0), ((300, 300, 20, 20), "eclat", 0, .8, .95), version="abc"); self.assertEqual(r, {("rayure", 100), ("eclat", 300)})

    def test_petit_dans_un_grand_cadre(self):
        """Une rayure en biais a un grand cadre : un éclat dedans n'est pas un morceau de la rayure."""
        grand = ((100, 100, 400, 400), "rayure", .95, .95, 0); self.assertEqual(self.voir(grand, ((200, 200, 40, 40), "eclat", .8, .9, 0))[1], {("rayure", 100), ("eclat", 200)})
        self.assertEqual(self.voir(grand, ((200, 200, 40, 40), "rayure", .8, .9, 0))[1], {("rayure", 100)})

class Station(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.base = B.Base(); cls.t = Travail(cls.base); B.CONFIG["eclairage"] = "lampes"; apprendre(cls.t)
        cls.k = "/".join(x.replace(" ", "_") for x in CHOIX) + "/simulation"; assert cls.base.reference(cls.k), list(cls.t.journal)[-3:]

    @classmethod
    def tearDownClass(cls):
        cls.base.db.close(); nettoyer()

    def setUp(self):
        attendre(self.t); B.CONFIG.update(eclairage="lampes", camera="simulation", camera_id="", camera_auto=True)

    def controler(self, n, etat):
        self.t.controler(n, *CHOIX, "essai", etat); attendre(self.t); return self.base.controle(self.t.ecran["id"])

    def test_lampes_une_photo(self):
        m = D.charger(B.fichier_reference(self.k, self.base.reference(self.k)["version"])); self.assertNotIn("raye_moy", m)
        b, _ = panneau(np.random.default_rng(8), [("rayure", 200, 250, 15, .6), ("eclat", 300, 300, 4, 0)]); r = D.controler(m, b, None)
        self.assertEqual(r["decision"], "NON OK"); self.assertEqual({d["type"] for d in r["defauts"] if d["taille_mm"] >= 2.5}, {"rayure", "eclat"}); self.assertIn("bosses ne sont pas", r["raisons"][-1])
        self.assertEqual(D.controler(m, None, None)["decision"], "A VERIFIER")
        c = self.controler("LAMPE-1", "bonne"); d = B.dossier_controle(c); self.assertTrue((d / "blanc.jpg").is_file()); self.assertFalse((d / "raye.jpg").exists())

    def test_changer_de_montage_ou_de_modele(self):
        B.CONFIG["eclairage"] = "ecran"; self.assertRaisesRegex(B.Refus, "l'éclairage", self.t.controler, "ECRAN-1", *CHOIX, "essai"); B.CONFIG["eclairage"] = "lampes"
        with mock.patch.object(IA, "version", lambda: "autre"): self.assertRaisesRegex(B.Refus, "modèle d'IA", self.t.controler, "MODELE-1", *CHOIX, "essai")

    def test_ancienne_empreinte(self):
        from travail import changements, reglages_photo
        n = reglages_photo("x") | dict(eclairage="ecran"); a = {k: v for k, v in n.items() if k != "eclairage"}; self.assertEqual(changements(a, n), []); self.assertEqual(changements(a, n | dict(eclairage="lampes")), ["l'éclairage"])

    def test_ia_en_panne_jamais_ok(self):
        with mock.patch.object(IA, "chercher", side_effect=RuntimeError("dnn")): c = self.controler("PANNE-IA", "bonne")
        self.assertEqual(c["decision"], "A VERIFIER"); self.assertIn("Erreur du programme", c["raisons"][-1])

    def test_exemple_pour_l_entrainement(self):
        c = next(c for c in (self.controler(f"ABIMEE-{i}", "abimee") for i in range(8)) if c["defauts"]); f = B.dossier_controle(c) / "ia_1.npz"; self.assertTrue(f.is_file())
        s = TEMP / "exemples"
        IA.etiqueter(f, s / "a.npz", "fissure"); z = np.load(s / "a.npz"); self.assertEqual(z["x"].shape, (320, 320, 3)); self.assertTrue((z["y"] == 4).any()); z.close()
        IA.etiqueter(f, s / "a.npz", "fausse"); z = np.load(s / "a.npz"); self.assertFalse(((z["y"] > 0) & (z["y"] < 255)).any()); z.close()

    # ---------- matériel ----------
    def voir(self, m, *c):
        with mock.patch.multiple(Mat, cameras=lambda: list(c), ecrans=lambda: 1, cles_usb=lambda: []): m.regarder()

    def test_brancher_et_debrancher(self):
        m = Mat.Materiel(self.t, 0); self.voir(m, INT); self.assertEqual((B.CONFIG["camera"], B.CONFIG["camera_id"]), ("usb", "int"))  # trouvée au démarrage
        self.voir(m, INT, USB2); self.assertEqual(B.CONFIG["camera_id"], "web")
        self.voir(m, INT, USB2, BAS); self.assertEqual((B.CONFIG["camera"], B.CONFIG["camera_id"]), ("basler", "123-4"))
        self.voir(m, INT, USB2); self.assertEqual(B.CONFIG["camera"], "basler"); self.assertEqual(self.t.camera.etat, "absente"); self.assertEqual(m.evenements[-1]["type"], "alerte")  # jamais la simulation
        self.voir(m, INT, USB2, BAS); self.assertEqual(self.t.camera.etat, "repos"); self.assertIn("rebranchée", m.evenements[-1]["texte"])
        self.assertEqual(json.loads(B.FICHIER_CONFIG.read_text(encoding="utf-8"))["camera"], "basler")

    def test_ne_change_pas_seule(self):
        m = Mat.Materiel(self.t, 0); self.voir(m); self.t.nom = "Contrôler X"
        self.voir(m, BAS); self.assertFalse(m.choisir(BAS)); self.assertEqual(B.CONFIG["camera"], "simulation"); self.t.nom = ""
        B.CONFIG["camera_auto"] = False; self.voir(m, BAS); self.assertEqual(B.CONFIG["camera"], "simulation"); self.assertEqual(m.etat()["proposer"], BAS | dict(utilisee=False))
        B.CONFIG.update(camera="telephone", camera_auto=True); self.voir(m, BAS, USB2); self.assertEqual(B.CONFIG["camera"], "telephone")

    def test_camera_coupee(self):
        """Aucune caméra : la page dit pourquoi, et quoi faire. Une caméra revient : le message part."""
        m = Mat.Materiel(self.t, 0); d = mock.MagicMock(flux={}, m=m, photos=[])
        dire = lambda: Dir.Direct.etat(d)["absente"]
        def sans(perdues, interdite=False):
            with mock.patch.multiple(Mat, perdues=lambda: perdues, interdite=lambda: interdite): self.voir(m)
            return dire()
        self.assertIn("petit interrupteur", sans({"Integrated Camera": False, "Webcam C920": False})); self.assertIn("rebrancher", sans({"Webcam C920": False})); self.assertIn("Activer", sans({"Integrated Camera": True}))
        self.assertIn("interdit", sans({}, True)); self.assertEqual(sans({}), ""); sans({"Integrated Camera": False}); self.voir(m, INT); self.assertEqual(dire(), "")
        self.assertIsInstance(Mat.pourquoi(), str)  # sur cet ordinateur, sans rien imiter

if __name__ == "__main__":
    unittest.main()
