"""Lumière ultraviolette, réglage automatique, et une caméra industrielle VIRTUELLE : pas de vraie caméra ici."""
import time, unittest
from types import SimpleNamespace
from unittest import mock
import cv2, numpy as np
from tests.outils import nettoyer
import base as B, camera as C, direct as DI, materiel as M, photos as PH, points as PT, reglage as R, uv as UV
from suivi import Suivi
from travail import Travail
try: from viva_genicam.testing import FakeGigeCamera
except ImportError: FakeGigeCamera = None

def tearDownModule(): nettoyer()

def piece(fond=20., rayure=5., l=1280, h=720):
    """Une tôle sombre sous une lampe, avec une rayure à peine plus claire."""
    y, x = np.mgrid[:h, :l].astype(np.float32); i = fond * np.exp(-((x - .4 * l)**2 + (y - .5 * h)**2) / (2 * (.5 * l)**2)); i[300:303, 400:800] += rayure; return i
def voir(i, r, bruit=1.5): return np.clip(i + r.normal(0, bruit, i.shape), 0, 255).astype(np.uint8)
def ecart(g): return float(g[300:303, 400:800].mean()) - float(g[320:340, 400:800].mean())

class Ultraviolet(unittest.TestCase):
    def test_reveler(self):
        r = np.random.default_rng(1); g = voir(piece(), r, .8); v = UV.voir(g); self.assertGreater(ecart(v), 2.5 * ecart(g)); fond = cv2.GaussianBlur(v[320:], (0, 0), 15)
        self.assertLess(float(np.ptp(fond)), 12); self.assertLess(abs(float(fond.mean()) - UV.NIVEAU), 4)  # la tache de la lampe a disparu
        self.assertAlmostEqual(UV.bruit(voir(piece(80), r, 3.)), 3, delta=.4)
        for i in (np.zeros((720, 1280), np.uint8), np.full((90, 100), 200, np.uint8), np.full((1100, 40), 9, np.uint8)): self.assertLess(float(UV.voir(i).std()), 2)  # une image vide reste vide

    def test_fluorescence(self):
        """La rayure ne se voit que dans le bleu : le gris habituel la perd presque."""
        g = piece(60, 30).astype(np.uint8); i = np.dstack([g, np.full_like(g, 4), np.full_like(g, 4)]); self.assertGreater(ecart(UV.gris(i)), 4 * ecart(cv2.cvtColor(i, cv2.COLOR_BGR2GRAY)))

    def test_moyenne(self):
        r = np.random.default_rng(2); m = UV.Moyenne(8); p = piece(60)
        for _ in range(8): v = m.ajouter(voir(p, r, 3.))
        self.assertLess(UV.bruit(v), 1.5); j = voir(np.roll(p, 200, 0) + 40, r, 3.); self.assertIs(m.ajouter(j), j)  # la pièce a bougé : rien ne bave

    def test_autre_piece(self):
        """Sous une lampe UV tout est presque gris : une autre pièce se reconnaît quand même."""
        r = np.random.default_rng(3); a, b = (UV.voir(voir(piece(40) + cv2.resize(r.normal(0, 14, (18, 32)).astype(np.float32), (1280, 720), interpolation=cv2.INTER_CUBIC), r)) for _ in range(2)); s = Suivi(); s.image(a, 0, 0., True); self.assertTrue(s.image(a, 1, .1, True)); self.assertFalse(s.image(b, 2, .2, True))

class Minuscules(unittest.TestCase):
    """Les défauts de quelques pixels, à la pleine finesse de la caméra."""
    def test_reperer(self):
        """Trois petits trous sur une tôle éclairée de côté, avec une arête et du bruit : ils sont repérés d'abord, l'arête jamais."""
        r = np.random.default_rng(4); y, x = np.mgrid[:1000, :1600].astype(np.float32); i = 90 + .05 * x + r.normal(0, 1.5, x.shape); i[:, 1200:] -= 60; trous = [(300, 200), (700, 640), (1000, 500)]
        for a, b in trous: cv2.circle(i, (a, b), 3, 40, -1, cv2.LINE_AA)
        v = PT.trouver(np.clip(i, 0, 255).astype(np.uint8)); self.assertGreaterEqual(len(v), 3)
        for a, b in trous: self.assertTrue(any(x <= a <= x + l and y <= b <= y + h for x, y, l, h in v[:3]), v[:5])
        self.assertFalse(any(x < 1206 and x + l > 1194 for x, _, l, _ in v), v)
        for i in (np.full((600, 800), 90, np.uint8), np.zeros((50, 50), np.uint8), r.integers(0, 255, (400, 400), np.uint8)): self.assertLess(len(PT.trouver(i)), 4)  # image vide, trop petite, ou agitée partout

    def test_vignette_au_bord(self):
        g = np.arange(200 * 300, dtype=np.uint32).reshape(200, 300).astype(np.uint8)
        for b in ([0, 0, 5, 5], [295, 195, 5, 5], [150, 100, 6, 6]): self.assertEqual(PT.vignette(g, b).shape, (2, PT.COTE, PT.COTE))
        np.testing.assert_array_equal(PT.vignette(g, [150, 100, 6, 6])[0], g[71:135, 121:185])

    def test_reflet(self):
        """Le reflet d'une lampe est blanc, ou large et flou. Un éclat clair a un bord net, un trou est sombre."""
        def rond(x, y, d, v, flou=0): z = np.zeros((300, 500), np.float32); cv2.circle(z, (x, y), d // 2, 1, -1, cv2.LINE_AA); return v * (cv2.GaussianBlur(z, (0, 0), flou) if flou else z)
        i = np.clip(110 + rond(60, 60, 14, 60) + rond(160, 60, 14, 80, 5) + rond(260, 60, 10, 145, .8) + rond(60, 160, 14, -60, 5) + rond(5, 220, 10, 60), 0, 255).astype(np.uint8)
        for nom, b, oui in (("éclat", (53, 53, 14, 14), False), ("lampe floue", (150, 50, 20, 20), True), ("lampe blanche", (254, 54, 12, 12), True), ("trou", (50, 150, 20, 20), False), ("éclat au bord", (0, 215, 10, 10), False)): self.assertEqual(PT.reflet(i, b), oui, nom)

    @unittest.skipUnless(PH.pret(), "torch absent")
    def test_reflet_plus_sure(self):
        """Ce qui ressemble à un reflet n'est pas effacé : l'IA doit seulement en être plus sûre. En UV, une vraie rayure brille : même règle pour tous."""
        g = np.full((400, 400), 90, np.uint8); voir = lambda petit, pres, reflet, uv=False: self._un_point(g, petit, pres, reflet, uv)
        self.assertEqual(voir(.8, .4, False), 1); self.assertEqual(voir(.8, .4, True), 0); self.assertEqual(voir(.8, .4, True, uv=True), 1); self.assertEqual(voir(.9, .9, True), 1); self.assertEqual(voir(.5, .2, False), 0)

    def _un_point(self, g, petit, pres, reflet, uv):
        with mock.patch.multiple(PT, trouver=lambda *a: [[100, 100, 12, 12]], juger=lambda *a: [(petit, "eclat")], reflet=lambda *a: reflet), mock.patch.object(PH, "_a_quatre", lambda *a: [pres]): return len(PH._points(None, None, "cpu", g, [], .5, uv))

    def test_loupe(self):
        """La loupe montre le défaut au milieu, agrandi avec les vrais pixels. Au bord, elle reste dans l'image."""
        i = np.full((1440, 2560, 3), 150, np.uint8); i[700:706, 1500:1508] = 0; i[2:8, 2:8] = 0; cadre = lambda x, y, l, h: dict(x=x / 2560, y=y / 1440, l=l / 2560, h=h / 1440)
        g, k = DI.loupe(i, cadre(1500, 700, 8, 6)); self.assertEqual(g.shape, (380, 672, 3)); self.assertGreater(k, 9); y, x = np.argwhere(g[..., 0] < 75).mean(0); self.assertLess(abs(x - 336) + abs(y - 190), 8)
        g, _ = DI.loupe(i, cadre(2, 2, 6, 6)); y, x = np.argwhere(g[..., 0] < 75).mean(0); self.assertLess(x + y, 120)
        g, k = DI.loupe(i, cadre(100, 100, 2300, 1200)); self.assertEqual(g.shape, (380, 672, 3)); self.assertLess(k, 1)

    @unittest.skipUnless(PH.pret(), "torch absent")
    def test_quatre_par_regard(self):
        """Quatre points dans une seule image : chacun reçoit sa propre note, dans l'ordre. Un point au bord reste jugé."""
        import torch
        g = np.full((900, 1200), 120, np.uint8); c = [(100 + 180 * k, 300, 8, 8) for k in range(5)] + [(1192, 0, 8, 8)]; vues = []
        def ia(l): vues.append(len(l)); return [dict(boxes=torch.tensor([[190., 190, 210, 210], [590., 190, 610, 210], [590., 590, 610, 610]]), scores=torch.tensor([.9, .5, .7])) for _ in l]  # elle voit quelque chose au milieu des morceaux 1, 2 et 4
        self.assertEqual([round(n, 1) for n in PH._a_quatre(torch, ia, "cpu", g, c, 200)], [.9, .5, 0, .7, .9, 0]); self.assertEqual(vues, [2]); self.assertEqual(PH._a_quatre(torch, ia, "cpu", g, [], 200), [])

class Lumiere(unittest.TestCase):
    """Le détecteur ne doit pas prendre une lampe pour un défaut."""
    def image(self):
        z = np.full((400, 700), 95, np.float32); y, x = np.mgrid[:400, :700]; r = lambda a, b: np.hypot(x - a, y - b)
        z += 230 * np.exp(-(r(120, 120) / 13)**2) + 60 * np.exp(-(r(120, 120) / 30)**2); cv2.circle(z, (320, 120), 8, 255, -1, cv2.LINE_AA); cv2.line(z, (460, 100), (560, 140), 255, 3, cv2.LINE_AA); cv2.circle(z, (120, 300), 8, 30, -1, cv2.LINE_AA); return np.clip(z, 0, 255).astype(np.uint8)
    lampe, eclat, rayure, trou = (92, 92, 56, 56), (308, 108, 24, 24), (456, 94, 110, 52), (108, 288, 24, 24)

    def test_lampe(self):
        """Une lampe a un cœur blanc et une lumière qui s'éteint en douceur. Un éclat blanc, une rayure blanche et un trou ont un bord net."""
        g = self.image(); self.assertEqual([PT.lampe(g, b) for b in (self.lampe, self.eclat, self.rayure, self.trou)], [True, False, False, False]); self.assertFalse(PT.lampe((g * .8).astype(np.uint8), self.lampe))  # pas saturé : ce n'est pas une lampe

    def test_jamais_une_lampe(self):
        """Une lampe n'est jamais un défaut, même si l'IA en est très sûre. Ailleurs, rien ne change."""
        d = lambda b, n: dict(boite=list(b), note=n, type="eclat"); o = [d(self.lampe, .8), d(self.lampe, .97), d(self.eclat, .5), d(self.rayure, .6)]; self.assertEqual([x["note"] for x in PH._sans_lampes(self.image(), o)], [.5, .6])

    def _bouger(self, lampe_fixe, n=30):
        """Une plaque avec une découpe et un logo avance devant la caméra, avec une rayure. Un point blanc : posé sur la plaque, ou lumière qui reste à sa place. Renvoie ce qui est confirmé."""
        r = np.random.default_rng(2); fond = cv2.GaussianBlur(cv2.resize(r.uniform(20, 90, (40, 70)).astype(np.float32), (1000, 560), interpolation=cv2.INTER_CUBIC), (0, 0), 1).astype(np.uint8); s, dits = Suivi(), []
        for k in range(n):
            a = 150 + 7 * k; i = fond.copy(); cv2.rectangle(i, (a, 90), (a + 560, 470), 165, -1); cv2.rectangle(i, (a + 60, 130), (a + 150, 190), 60, 5); cv2.circle(i, (a + 460, 380), 30, 50, -1); cv2.putText(i, "BC 12", (a + 330, 200), 0, 1.2, 70, 3, cv2.LINE_AA); cv2.line(i, (a + 100, 340), (a + 160, 370), 90, 3, cv2.LINE_AA)
            c = (500 if lampe_fixe else a + 245, 300); y, x = np.mgrid[:560, :1000]; i = i + 200 * np.exp(-((x - c[0])**2 + (y - c[1])**2) / 60); g = np.clip(cv2.GaussianBlur(i, (0, 0), .8) + r.normal(0, 1.5, i.shape), 0, 255).astype(np.uint8); s.image(g, k + 1, k / 20)
            if k % 3 == 2: q = [dict(n=0, type="rayure", ia=.8, taille_mm=None, x=(a + 96) / 1000, y=334 / 560, l=68 / 1000, h=42 / 560), dict(n=1, type="eclat", ia=.8, taille_mm=None, x=(c[0] - 14) / 1000, y=(c[1] - 14) / 560, l=28 / 1000, h=28 / 560)]; dits += [p["type"] for p in s.ajouter(k + 1, q, k / 20)]
        return dits

    def test_reflet_qui_glisse(self):
        """La pièce avance : la rayure la suit, elle est confirmée. La lumière d'une lampe reste à sa place, elle n'est jamais confirmée. Le même point posé sur la pièce est un vrai défaut."""
        self.assertEqual(self._bouger(True), ["rayure"]); self.assertEqual(sorted(self._bouger(False)), ["eclat", "rayure"])

class Finesse(unittest.TestCase):
    def test_finesse_et_conseil(self):
        """« Seulement les défauts visibles » : les regards fins sont sautés pour cette caméra. Un flou d'un instant ne dit rien ; un flou qui dure donne un conseil."""
        damier = (np.indices((720, 1280)).sum(0) // 90 % 2 * 170 + 40).astype(np.uint8); f = SimpleNamespace(cle="usb-7", scene=1, vue=(cv2.GaussianBlur(damier, (0, 0), 6), 1, []), fine=0., avance=0., mal=None, clair=255., uv=False, jour=False, brute=None, type="usb", zone=None, total=0, resultat=None, suivi=SimpleNamespace(vitesse=0., ajouter=lambda *a, **k: [])); f.plus_nette = lambda _: f.vue
        d = SimpleNamespace(marche=True, vehicule="", alarmes=0, principale=lambda _: False, ligne=SimpleNamespace(analyse=lambda v: None)); fins = []
        with mock.patch.object(PH, "active", lambda: "depart"), mock.patch.object(PH, "chercher", lambda g, s, tourne, fin, *_: fins.append(fin) or []), mock.patch.dict(B.CONFIG, cameras={}, tour_s=0):
            DI.Direct._regarder(d, f); self.assertEqual(f.resultat["conseil"], ""); f.mal -= 2; DI.Direct._regarder(d, f); self.assertIn("floue", f.resultat["conseil"])
            f.vue = (damier, 2, []); DI.Direct._regarder(d, f); self.assertEqual((f.resultat["conseil"], f.mal), ("", None))
            B.CONFIG["cameras"] = {"usb-7": B.regler_camera("usb-7", dict(petits=False))}; DI.Direct._regarder(d, f); self.assertEqual(fins, [True, True, True, False])

    def test_cadre(self):
        """Le cadre de recherche : l'IA reçoit seulement cette partie, et les carrés restent au bon endroit dans l'image entière. La caméra du portable en a un d'office."""
        flux = lambda type, nom, cle: DI.Flux(SimpleNamespace(), dict(type=type, id="1", cle=cle, nom=nom))
        with mock.patch.dict(B.CONFIG, cameras={}, tour_s=0):
            self.assertEqual(flux("usb", "Integrated Camera", "usb-1").zone, DI.CADRE); self.assertIsNone(flux("usb", "Webcam C920", "usb-2").zone); self.assertIsNone(flux("genicam", "Integrated", "genicam-1").zone)
            for z in ([0, 0, 1], [.5, .5, .55, .9], [0, 0, 1, 2], [0, 0, 1, True], "x"): self.assertRaises(B.Refus, B.regler_camera, "usb-1", dict(zone=z))
            B.regler_camera("usb-1", dict(zone=[0, 0, 1, 1])); self.assertIsNone(flux("usb", "Integrated Camera", "usb-1").zone); B.regler_camera("usb-2", dict(zone=[.25, .5, .75, 1])); f = flux("usb", "Webcam C920", "usb-2"); self.assertEqual(f.zone, [.25, .5, .75, 1.])
            i = np.full((720, 1280), 120, np.uint8); f.suivi.image(i, 1, 0.); f.vue, f.n, recus, vus = (i, 1, []), 1, [], []; f.plus_nette = lambda _: f.vue; ajouter = f.suivi.ajouter; f.suivi.ajouter = lambda n, d, *a, **k: vus.append(d) or ajouter(n, d, *a, **k)
            d = SimpleNamespace(marche=True, vehicule="", alarmes=0, principale=lambda _: False, ligne=SimpleNamespace(analyse=lambda v: None))
            with mock.patch.object(PH, "active", lambda: "depart"), mock.patch.object(PH, "chercher", lambda g, *a: recus.append(g.shape) or [dict(type="rayure", ia=.9, boite=[64, 36, 128, 72], cote=128)]): DI.Direct._regarder(d, f)
            self.assertEqual(recus, [(360, 640)]); x = vus[0][0]; self.assertEqual([round(x[k], 3) for k in "xylh"], [.3, .55, .1, .1])
            B.CONFIG["tour_s"] = 10; self.assertIsNone(f.zone)  # pièce qui tourne : le milieu est déjà choisi

    def test_mode_uv_sans_lampe(self):
        """Le mode ultraviolet allumé en pleine lumière : la page le dit. Sous une vraie lampe UV, une seule couleur domine."""
        r = np.random.default_rng(3); blanche = r.integers(60, 200, (720, 1280, 3), np.uint8); violette = (blanche * np.array([1., .3, .4])).astype(np.uint8)
        self.assertTrue(UV.jour(blanche)); self.assertFalse(UV.jour(violette)); self.assertFalse(UV.jour(blanche // 5)); self.assertFalse(UV.jour(blanche[..., 0])); self.assertNotIn("UV", DI.conseil(blanche, 0))
        f = DI.Flux(SimpleNamespace(), dict(type="usb", id="x", cle="usb-x", nom="x")); r = dict(lumiere="uv"); vues = [(f._rendre(blanche, r), f.uv, f.jour)[1:] for _ in range(3)]; self.assertEqual(vues, [(False, True)] * 3)  # dès la première image : lumière normale, et la page le dit
        for _ in range(30): f._rendre(violette, r)
        self.assertEqual((f.uv, f.jour), (True, False)); f._rendre(blanche, r); self.assertEqual((f.uv, f.jour), (True, False))  # la lampe UV est là ; une seule image claire ne fait pas changer d'avis

    def test_nouvelle_piece(self):
        """Le flou de la pièce qui s'en va ne compte pas pour la suivante."""
        f = DI.Flux(SimpleNamespace(), dict(type="usb", id="9", cle="usb-9", nom="essai")); f.mal, f.resultat, n = 5., dict(etat="rien"), f.scene; f._oublier(); self.assertEqual((f.mal, f.resultat, f.scene), (None, None, n + 1))

class Partiel(unittest.TestCase):
    def test_recherche_pas_finie(self):
        """Le début d'une recherche montre déjà un carré, mais ne confirme rien et ne compte pas un défaut absent."""
        s = Suivi(); g = voir(piece(80), np.random.default_rng(4)); s.image(g, 1, 0.); d = dict(n=0, type="rayure", ia=.9, taille_mm=None, x=.3, y=.4, l=.3, h=.01)
        for _ in range(3): self.assertEqual(s.ajouter(1, [d], .1, partiel=True), [])
        self.assertEqual([x["pris"] for x in s.visibles()], [False]); self.assertEqual(s.ajouter(1, [d], .2), [])  # toujours la même image
        s.image(g, 2, .3)
        for _ in range(4): s.ajouter(2, [], .4, partiel=True)
        self.assertEqual(len(s.visibles()), 1); self.assertEqual(len(s.ajouter(2, [d], .5)), 1)

class Imitee:
    """Une caméra industrielle imitée : la clarté suit la pose et le gain, le bruit suit le gain, et la netteté suit la mise au point."""
    micro = True
    def __init__(self, lampe, point=None, bruit=.5): self.lampe, self.point, self.grain, self.r, self.v = lampe, point, bruit, np.random.default_rng(5), dict(exposition=1000., gain=0., focus=0.); self.texture = cv2.resize(self.r.uniform(.3, 1, (60, 80)).astype(np.float32), (960, 720), interpolation=cv2.INTER_NEAREST)
    def controles(self): return {k: dict(valeur=self.v[k], min=a, max=b, auto=k == "focus") for k, a, b in (("exposition", 20., 1e6), ("gain", 0., 36.), ("focus", 0., 255.)) if k != "focus" or self.point is not None}
    def appliquer(self, r): self.v |= {k: float(v) for k, v in r.items() if v is not None and k in self.v} | (dict(focus=40.) if self.point is not None and r.get("focus") is None else {})  # l'automatique se trompe
    def image(self):
        k = 10**(self.v["gain"] / 20); i = self.texture * self.lampe * self.v["exposition"] / 1000 * k
        if self.point is not None: i = cv2.GaussianBlur(i, (0, 0), .3 + abs(self.v["focus"] - self.point) / 12)
        return np.clip(i + self.r.normal(0, self.grain * k, i.shape), 0, 255).astype(np.uint8)

class Automatique(unittest.TestCase):
    def regler(self, p, uv=False): return R.automatique(p, uv, lambda t: None)
    def test_lumiere(self):
        o, b = self.regler(p := Imitee(40)); self.assertEqual(o["gain"], 0); self.assertAlmostEqual(np.percentile(p.image(), 99.5), 200, delta=25); self.assertTrue(b["bon"], b); self.assertEqual(o["moyenne"], 1)
        o, _ = self.regler(p := Imitee(2.2, bruit=.3)); self.assertEqual(o["exposition"], 30_000); self.assertGreater(o["gain"], 5); self.assertAlmostEqual(np.percentile(p.image(), 99.5), 200, delta=30)  # lampe faible : la pose d'abord, le gain ensuite
        o, _ = self.regler(p := Imitee(900)); self.assertLess(o["exposition"], 400); self.assertLess(np.percentile(p.image(), 99), 245)
    def test_ultraviolet(self):
        o, b = self.regler(p := Imitee(1.2, bruit=1.), True); self.assertGreater(o["exposition"], 60_000); self.assertGreaterEqual(o["moyenne"], 4); self.assertAlmostEqual(np.percentile(p.image(), 99.5), 130, delta=25)
        o, b = self.regler(Imitee(.004, bruit=.2), True); self.assertFalse(b["bon"]); self.assertIn("sombre", b["aide"]); self.assertLessEqual(o["gain"], R.GAIN)
    def test_mise_au_point(self):
        with mock.patch.object(R.time, "sleep"): o, b = self.regler(Imitee(40, point=170)); self.assertAlmostEqual(o["focus"], 170, delta=12); self.assertTrue(b["bon"], b)
    def test_reglages_refuses(self):
        for k, v in (("lumiere", "x"), ("hauteur", 9), ("moyenne", 99)): self.assertRaises(B.Refus, B.regler_camera, "usb-1", {k: v})
        self.assertEqual(B.regler_camera("usb-1", dict(lumiere="uv", largeur=3840, hauteur=2160)), dict(lumiere="uv", largeur=3840, hauteur=2160)); self.assertEqual(B.regler_camera("usb-1", dict(lumiere=None, largeur=None, hauteur=None)), {})

@unittest.skipUnless(FakeGigeCamera, "viva-genicam absent")
class Industrielle(unittest.TestCase):
    """Le vrai protocole GigE Vision, avec une caméra virtuelle sur cet ordinateur. Quelqu'un a réduit son image à 640 × 480 : la station reprend tout le capteur, 4096 × 4096."""
    def setUp(self): p = mock.patch.multiple(C.GenICam, ici=True, trouvees=[], quand=0.); p.start(); self.addCleanup(p.stop); self.addCleanup(B.CONFIG.update, camera="simulation", camera_id="", cameras={})

    def test_pilote(self):
        with FakeGigeCamera(width=640, height=480, fps=25):
            l = [c for c in M.cameras() if c["type"] == "genicam"]; self.assertEqual(len(l), 1); self.assertEqual(M.rang(l[0]), 3); p = C.GenICam(l[0]["id"]); p.ouvrir()
            try:
                i = p.image(); self.assertEqual((i.shape[:2], i.dtype), ((4096, 4096), np.uint8)); p.appliquer(dict(exposition=7000)); self.assertAlmostEqual(p.controles()["exposition"]["valeur"], 7000, delta=1); self.assertAlmostEqual(p.pose_s, .007, delta=1e-5)
                time.sleep(.4); t = time.time(); p.image(); p.image(); self.assertLess(time.time() - t, .3)  # jamais une vieille image
            finally: p.fermer()
            B.CONFIG.update(camera="genicam", camera_id=l[0]["id"]); c = C.Camera(); self.assertEqual(c.photo().shape, (4096, 4096)); self.assertEqual(c.identite(), "genicam-" + l[0]["id"]); c.fermer()
        C.GenICam.quand = 0.; self.assertRaisesRegex(C.ErreurCamera, "vérifier le câble", C.GenICam("absente").ouvrir)

    def test_direct(self):
        """Branchée, elle s'affiche seule ; le réglage automatique et l'ultraviolet se font en direct."""
        base = B.Base(); self.addCleanup(base.db.close); t = Travail(base); m = M.Materiel(t, 0); B.CONFIG["camera_auto"] = True
        def quand(f, delai=30):
            fin = time.time() + delai
            while time.time() < fin:
                d.vu = time.time()
                if x := f(): return x
                time.sleep(.05)
            self.fail(f"trop long : {[(k, z.etat, z.message) for k, z in d.flux.items()]}")
        with FakeGigeCamera(width=640, height=480, fps=25), mock.patch.object(M.USB, "lister", staticmethod(lambda: [])), mock.patch.object(M.Basler, "lister", staticmethod(lambda: [])):
            d = DI.Direct(t, m); m.regarder(); f = quand(lambda: next((x for x in d.flux.values() if x.type == "genicam" and x.etat == "direct"), None)); self.assertEqual(B.CONFIG["camera"], "genicam")
            f.demande = True; b = quand(lambda: f.bilan); self.assertIn("4096 × 4096", b["texte"]); self.assertIn("exposition", B.CONFIG["cameras"][f.cle]); quand(lambda: f.etat == "direct" and not f.demande)
            B.regler_camera(f.cle, dict(lumiere="uv")); quand(lambda: f.public()["uv"] and f.moyenne and f.image is not None and abs(float(f.image.mean()) - UV.NIVEAU) < 40); self.assertEqual(f.brute.shape[:2], (4096, 4096))
            B.ecrire_config(cameras=B.CONFIG["cameras"] | {f.cle: dict(actif=False)}); fin = time.time() + 5
            while f.is_alive() and time.time() < fin: time.sleep(.05)
            self.assertFalse(f.is_alive()); d.voulues = lambda: {}; quand(lambda: not d.flux)  # sinon cette station prendrait la caméra du test suivant

if __name__ == "__main__":
    unittest.main()
