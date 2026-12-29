"""Le badge du véhicule, et les photos de défauts rangées sous ce véhicule."""
import json, sqlite3, time, unittest
from unittest import mock
from tests.outils import TEMP, nettoyer
import cv2, numpy as np
import badge, base as B, camera as C, photos as PH
from direct import Direct, gros_plan
from travail import Travail

def qr(texte, h=720, l=1280, img=None):
    """Une image avec un badge QR posé dessus."""
    f = np.full((h, l), 120, np.uint8) if img is None else img.copy(); q = cv2.QRCodeEncoder.create().encode(texte)
    q = cv2.resize(cv2.copyMakeBorder(q, 4, 4, 4, 4, cv2.BORDER_CONSTANT, value=255), None, fx=6, fy=6, interpolation=cv2.INTER_NEAREST); f[60:60 + q.shape[0], 80:80 + q.shape[1]] = q; return f

def feuille(codes, angle=0, h=900, l=1200):
    """Une feuille « dossier véhicule » : des codes-barres l'un sous l'autre, posée de travers."""
    f = np.full((h, l), 240, np.uint8); F = badge.Z.BarcodeFormat
    for k, t in enumerate(codes): c = np.array(badge.Z.create_barcode(t, F.Code128 if len(t) > 12 else F.Code39).to_image(scale=2)); y = 90 + k * 230; f[y:y + c.shape[0], 200:200 + c.shape[1]] = c
    return cv2.warpAffine(f, cv2.getRotationMatrix2D((l / 2, h / 2), angle, .75), (l, h), borderValue=90)

def piece(x=900, y=450):
    """Une tôle avec un rond noir : le « défaut » que l'IA de remplacement sait voir."""
    g = cv2.GaussianBlur(np.random.default_rng(5).normal(130, 40, (720, 1280)).astype(np.float32), (0, 0), 5).clip(60, 220).astype(np.uint8); return cv2.circle(g, (x, y), 30, 0, -1)

def rond_noir(g, *a):
    _, _, s, _ = cv2.connectedComponentsWithStats((cv2.blur(g, (9, 9)) < 3).astype(np.uint8)); return [dict(type="rayure", ia=.9, boite=[int(v) for v in x[:4]], cote=20) for x in s[1:] if 30 < x[2] < 90 and 30 < x[3] < 90]

class Lecture(unittest.TestCase):
    def setUp(self): B.CONFIG["badge"] = "tous"

    @unittest.skipIf(badge.Z is None, "ancienne installation")
    def test_dossier_vehicule(self):
        """La feuille porte le VIS, le BDG et le VIN : seul le BDG est le badge, à n'importe quel angle et en miroir."""
        B.CONFIG["badge"] = "bdg"; vis, bdg, vin = "T1234567", "00012345", "VF3ABCDEFGH12345678"
        for a in (0, 17, -38, 63, 101, 180, 250): i = feuille([vis, bdg, vin], a); self.assertEqual(badge.lire(i), bdg, a); self.assertEqual(badge.lire(cv2.cvtColor(i[:, ::-1], cv2.COLOR_GRAY2BGR)), bdg, a)
        self.assertEqual(badge.lire(feuille([vis, vin], 20)), ""); self.assertEqual(badge.lire(qr("VF3ABCDEFGH123456")), "")  # ni le VIS, ni le VIN, ni l'étiquette d'une pièce n'ouvrent un véhicule
        self.assertEqual(badge.lire(qr(bdg)), bdg); self.assertEqual(badge.lire(feuille([vis], 20), tous=True), vis); self.assertEqual(badge.lire(feuille([vis, bdg, vin], 20), tous=True), bdg)

    def test_qr_normal_et_miroir(self):
        i = qr("VF3ABCDEFGH123456"); self.assertEqual(badge.lire(i), "VF3ABCDEFGH123456"); self.assertEqual(badge.lire(i[:, ::-1].copy()), "VF3ABCDEFGH123456")
        self.assertEqual(badge.lire(cv2.cvtColor(i, cv2.COLOR_GRAY2BGR)), "VF3ABCDEFGH123456"); self.assertEqual(badge.lire(piece()), "")
        with mock.patch.object(badge, "Z", None): self.assertEqual(badge.lire(i), "VF3ABCDEFGH123456")  # ancienne installation

    def test_seulement_un_numero(self):
        self.assertEqual(badge.numero(" ab 123 cd "), "AB-123-CD")
        for x in ("https://exemple.com/VF3", "", "A", "x" * 40, "<b>1</b>"): self.assertEqual(badge.numero(x), "", x)
        self.assertEqual(badge.lire(qr("https://exemple.com")), "")

class Base(unittest.TestCase):
    def test_ancienne_base(self):
        """Une base d'avant : les colonnes arrivent toutes seules, rien n'est perdu."""
        d = TEMP / "ancienne"; d.mkdir(); c = sqlite3.connect(d / "station.db")
        c.execute("CREATE TABLE alertes (id INTEGER PRIMARY KEY, video INTEGER, camera TEXT, nom TEXT, heure TEXT, instant REAL, defauts TEXT, image TEXT, simulation INTEGER)"); c.execute("INSERT INTO alertes (nom, defauts, image) VALUES ('avant', '[]', 'x.jpg')"); c.commit(); c.close()
        with mock.patch.object(B, "DONNEES", d):
            for _ in range(2): b = B.Base(); a = b.un("SELECT * FROM alertes"); b.db.close(); self.assertEqual((a["nom"], a["vehicule"], a["gros"]), ("avant", "", 0))

class Photos(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        class Appareil:
            pose_s = None; numero = 0; montre = piece()
            def __init__(s, *a): pass
            def ouvrir(s): pass
            def fermer(s): pass
            def controles(s): return {}
            def appliquer(s, r): pass
            def image(s): time.sleep(.03); return Appareil.montre
        class Materiel: cameras = []
        cls.cam = Appareil; cls.avant = C.PILOTES["simulation"]; C.PILOTES["simulation"] = Appareil
        cls.m = [mock.patch.object(PH, "chercher", rond_noir), mock.patch.object(PH, "active", lambda: "essai"), mock.patch.object(PH, "seuil", lambda: .5)]; [m.start() for m in cls.m]
        cls.base = B.Base(); cls.t = Travail(cls.base); B.CONFIG.update(camera="simulation", camera_id="", tour_s=0, eclairage="lampes", badge="tous"); cls.d = Direct(cls.t, Materiel())

    @classmethod
    def tearDownClass(cls):
        cls.d.arreter("essai"); time.sleep(.5); [m.stop() for m in cls.m]; C.PILOTES["simulation"] = cls.avant; cls.base.db.close(); nettoyer()

    def quand(self, f, quoi, delai=15):
        fin = time.time() + delai
        while time.time() < fin:
            if r := f(): return r
            time.sleep(.03)
        self.fail(f"{quoi} ; journal : {list(self.t.journal)[-4:]}")

    def photos(self, v): return self.base.lire("SELECT * FROM alertes WHERE vehicule=? ORDER BY id", v)

    def test_parcours(self):
        d = self.d; self.quand(lambda: d.flux, "la caméra s'ouvre"); d.demarrer("essai")
        a = self.quand(lambda: self.photos(""), "un défaut vu avant le badge est photographié quand même")[0]; self.assertEqual(a["gros"], 1)
        f = B.photos_defaut(a); self.assertEqual(len(f), 2); g = cv2.imread(str(f[1]), 0); self.assertLess(g[g.shape[0] // 2 - 20:g.shape[0] // 2 + 20, g.shape[1] // 2 - 20:g.shape[1] // 2 + 20].mean(), 30)  # le défaut est au centre du gros plan
        rouge = cv2.imread(str(f[0])).astype(int); self.assertTrue(((rouge[:, :, 2] > 180) & (rouge[:, :, 1] < 110)).sum() > 200)
        # le badge passe devant la caméra : le même défaut, encore visible, est photographié sous ce véhicule
        self.cam.montre = qr("VF3-0001", img=piece()); self.quand(lambda: d.vehicule == "VF3-0001", "le badge est lu"); self.quand(lambda: self.photos("VF3-0001"), "photo rangée sous le badge")
        self.cam.montre = piece(); n = d.etat()["alarmes"]; self.assertGreaterEqual(n, 2); time.sleep(1.2); self.assertEqual(d.etat()["alarmes"], n)  # le même défaut ne sonne pas deux fois
        self.assertEqual(len(self.photos("VF3-0001")), 1); self.assertEqual(d.vehicule, "VF3-0001")  # une seule photo du même défaut, et le badge peut partir
        self.assertEqual([x["id"] for x in d.etat()["photos"]], [self.photos("VF3-0001")[0]["id"]])
        # un deuxième défaut : son gros plan seulement, le premier est déjà connu
        self.cam.montre = cv2.circle(piece(), (300, 500), 30, 0, -1); self.quand(lambda: len(self.photos("VF3-0001")) == 2, "deuxième défaut"); a = self.photos("VF3-0001")[1]; self.assertEqual((a["gros"], len(json.loads(a["defauts"]))), (1, 2)); self.assertLess(json.loads(a["defauts"])[0]["x"], .3)
        # une adresse internet n'est pas un véhicule
        self.cam.montre = qr("https://exemple.com", img=piece()); time.sleep(.8); self.assertEqual(d.vehicule, "VF3-0001")
        # numéro écrit à la main, photo demandée, puis STOP
        self.cam.montre = piece(); d.changer_vehicule("AB-123-CD", "essai"); self.assertEqual(d.etat()["photos"], []); self.quand(lambda: self.photos("AB-123-CD"), "photo sous le numéro écrit"); n, s = len(self.photos("AB-123-CD")), d.etat()["alarmes"]; d.photographier("essai"); self.assertEqual(d.etat()["alarmes"], s); self.assertEqual(len(self.photos("AB-123-CD")), n + 1)
        d.arreter("essai"); self.assertEqual(d.vehicule, "")
        # nettoyage : par durée, sans perdre la ligne
        self.base.ecrire(("UPDATE alertes SET heure='2020-01-01 00:00:00' WHERE id=?", (a["id"],))); f = B.photos_defaut(a); self.assertTrue(all(x.is_file() for x in f)); self.base.purger(); self.assertFalse(any(x.is_file() for x in f)); self.assertEqual(self.base.un("SELECT image FROM alertes WHERE id=?", a["id"])["image"], ""); self.assertTrue(B.photos_defaut(self.photos("AB-123-CD")[0])[1].is_file())

    def test_gros_plan_au_bord(self):
        i = np.zeros((300, 500, 3), np.uint8)
        for x, y, l, h in ((0, 0, .01, .01), (.99, .99, .01, .01), (-.02, .5, .1, .1), (0, 0, 1, 1)): g = gros_plan(i, dict(x=x, y=y, l=l, h=h)); self.assertEqual(g.shape[0], g.shape[1]); self.assertGreaterEqual(g.shape[0], 160)

if __name__ == "__main__":
    unittest.main()
