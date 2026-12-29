"""Pannes, erreurs et règles de décision, avec la caméra simulée."""
import json, shutil, sqlite3, threading, time, unittest
from datetime import datetime, timedelta
from pathlib import Path
from unittest import mock
from tests.outils import CHOIX, TEMP, apprendre, attendre, nettoyer
import cv2, numpy as np
import base as B, camera as C, detection as D
from lumiere import ErreurLumiere, Lumiere
from travail import Travail

class Station(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.base = B.Base(); cls.t = Travail(cls.base); apprendre(cls.t)
        cls.k = "/".join(x.replace(" ", "_") for x in CHOIX) + "/simulation"
        assert cls.base.reference(cls.k), list(cls.t.journal)[-3:]

    @classmethod
    def tearDownClass(cls):
        cls.base.db.close(); nettoyer()

    def setUp(self):
        attendre(self.t); B.CONFIG.update(camera="simulation", exposition_us=10000); self.t.camera.fermer()

    def controler(self, numero, etat="bonne"):
        self.t.controler(numero, *CHOIX, "essai", etat); attendre(self.t)
        self.assertEqual(self.t.ecran["phase"], "resultat"); return self.base.controle(self.t.ecran["id"])

    # ---------- décisions ----------
    def test_voiture_abimee(self):
        c = self.controler("ABIMEE-1", "abimee"); self.assertEqual(c["decision"], "NON OK"); self.assertTrue(c["defauts"])
        self.assertTrue(all(x in c["defauts"][0] for x in ("type", "taille_mm", "x", "y", "force")))
        d = B.dossier_controle(c); self.assertTrue((d / "blanc.jpg").is_file() and (d / "preuve_raye.jpg").is_file() and (d / "defaut_1.jpg").is_file())

    def test_photo_floue(self):
        c = self.controler("FLOUE-1", "floue"); self.assertEqual(c["decision"], "A VERIFIER"); self.assertIn("floue", c["raisons"][0])

    def test_voiture_mal_placee(self):
        c = self.controler("DEPLACEE-1", "mal placee"); self.assertEqual(c["decision"], "A VERIFIER"); self.assertIn("mal placée", c["raisons"][0])

    def _paire(self):
        d = B.BONNES / self.k / "BONNE-01"; return D.lire(d / "blanc.png"), D.lire(d / "raye.png"), D.charger(B.fichier_reference(self.k, self.base.reference(self.k)["version"]))

    def test_photos_mauvaises_jamais_ok(self):
        b, r, m = self._paire()
        for nom, x, y, mot in (("absente", b, None, "absente"), ("absente", None, r, "absente"), ("trop claire", np.clip(b.astype(int) * 3, 0, 255).astype(np.uint8), r, "trop claire"),
                               ("noire", b // 8, r, "trop sombre"), ("sans bandes", b, b, "Bandes"), ("bandes sur la blanche", r, r, "Bandes"), ("taille", b[:-10], r[:-10], "taille")):
            with self.subTest(nom):
                c = D.controler(m, x, y); self.assertEqual(c["decision"], "A VERIFIER"); self.assertIn(mot, " ".join(c["raisons"]))

    def test_petit_point_a_verifier(self):
        b, r, m = self._paire(); b = b.copy(); cv2.circle(b, (700, 700), 1, 235, -1)
        c = D.controler(m, b, r); self.assertEqual(c["decision"], "A VERIFIER"); self.assertLess(max(x["taille_mm"] for x in c["defauts"]), 2.5)

    # ---------- caméra ----------
    def test_camera_debranchee_puis_rebranchee(self):
        with mock.patch.object(C.Simulation, "photo", side_effect=C.ErreurCamera("Caméra Basler absente : vérifier le câble réseau")), mock.patch.object(C.time, "sleep", lambda s: None):
            c = self.controler("CABLE-1")
        self.assertEqual(c["decision"], "A VERIFIER"); self.assertIn("vérifier le câble", c["raisons"][0]); self.assertEqual(self.t.camera.etat, "absente")
        self.controler("CABLE-2"); self.assertEqual(self.t.camera.etat, "prete")  # sans redémarrer

    def test_coupure_courte(self):
        vrai, n = C.Simulation.photo, []
        def photo(s):
            n.append(1)
            if len(n) == 1: raise RuntimeError("cable")
            return vrai(s)
        with mock.patch.object(C.Simulation, "photo", photo):
            self.assertEqual(self.controler("COUPURE-1")["photos"], 1)

    def test_telephone(self):
        """Le vrai pilote du téléphone, avec un faux téléphone."""
        from http.server import BaseHTTPRequestHandler, HTTPServer
        jpg = cv2.imencode(".jpg", np.full((90, 120, 3), 120, np.uint8))[1].tobytes()
        class H(BaseHTTPRequestHandler):
            def log_message(s, *a): pass
            def do_GET(s):
                o = jpg if s.path == "/photo.jpg" else b"page"; s.send_response(200); s.end_headers(); s.wfile.write(o)
        h = HTTPServer(("127.0.0.1", 0), H); threading.Thread(target=h.serve_forever, daemon=True).start()
        with mock.patch.dict(B.CONFIG, camera="telephone", telephone_url=f"http://127.0.0.1:{h.server_port}/photo.jpg"):
            self.assertEqual(self.t.camera.photo().shape, (90, 120)); self.t.camera.fermer()
        with mock.patch.dict(B.CONFIG, camera="telephone", telephone_url=f"http://127.0.0.1:{h.server_port}/x"):
            self.assertRaises(C.ErreurCamera, self.t.camera.photo, 1)
        h.shutdown(); h.server_close(); self.t.camera.fermer()

    # ---------- disque ----------
    def test_disque_plein(self):
        plein = shutil._ntuple_diskusage(10**12, 10**12, 5 * 10**8)
        self.controler("AVANT-1", "abimee")
        with mock.patch.object(B.shutil, "disk_usage", return_value=plein):
            self.assertRaisesRegex(B.Refus, "Disque plein", self.t.controler, "PLEIN-1", *CHOIX, "essai")
        self.assertEqual(self.t.ecran["phase"], "attente")  # l'ancien résultat n'est plus affiché

    def test_disque_plein_pendant_le_controle(self):
        with mock.patch("travail.image", side_effect=OSError(28, "No space left")):
            c = self.controler("PLEIN-2")
        self.assertNotEqual(c["decision"], "OK"); self.assertIn("place sur le disque", c["raisons"][-1]); self.assertEqual(c["photos"], 0)
        self.assertFalse(list(B.CONTROLES.glob("*/*.tmp")))

    def test_base_bloquee(self):
        vrai = self.base.ecrire
        def casse(*o):
            if o[0][0].startswith("UPDATE controles"): raise sqlite3.OperationalError("database or disk is full")
            return vrai(*o)
        with mock.patch.object(self.base, "ecrire", casse):
            self.t.controler("BASE-1", *CHOIX, "essai", "bonne"); attendre(self.t)
        self.assertEqual(self.t.ecran["phase"], "erreur")
        self.base.reparer(); self.assertEqual(self.base.un("SELECT decision d FROM controles WHERE numero='BASE-1'")["d"], "A VERIFIER")

    # ---------- un seul travail, arrêt ----------
    def test_double_clic(self):
        r = []
        def clic():
            try: self.t.controler("DOUBLE-1", *CHOIX, "essai", "bonne"); r.append("oui")
            except B.Refus: r.append("non")
        f = [threading.Thread(target=clic) for _ in range(6)]
        [x.start() for x in f]; [x.join() for x in f]; attendre(self.t)
        self.assertEqual(r.count("oui"), 1); self.assertEqual(self.base.un("SELECT count(*) n FROM controles WHERE numero='DOUBLE-1'")["n"], 1)

    def test_arreter(self):
        self.t.controler("STOP-1", *CHOIX, "essai", "bonne"); self.t._stop = True; attendre(self.t)
        c = self.base.controle(self.t.ecran["id"]); self.assertEqual((c["numero"], c["decision"]), ("STOP-1", "A VERIFIER")); self.assertIn("Arrêté", c["raisons"][-1])

    def test_ecran_change_tout_de_suite(self):
        self.controler("PREMIERE", "abimee"); self.t.controler("DEUXIEME", *CHOIX, "essai", "bonne")
        self.assertEqual((self.t.ecran["phase"], self.t.ecran["numero"]), ("en cours", "DEUXIEME")); attendre(self.t)

    # ---------- apprentissage ----------
    def test_moins_de_10_voitures(self):
        self.assertRaisesRegex(B.Refus, "au moins 10", D.apprendre, [("A", "a", "b")] * 9, .34)

    def test_photo_absente_et_taille(self):
        d = B.BONNES / self.k; v = [(f"BONNE-{k:02d}", d / f"BONNE-{k:02d}/blanc.png", d / f"BONNE-{k:02d}/raye.png") for k in range(1, 13)]
        self.assertRaisesRegex(B.Refus, r"BONNE-03 \(à bandes\)", D.apprendre, [(n, b, TEMP / "rien.png" if n == "BONNE-03" else r) for n, b, r in v], .34)
        cv2.imwrite(str(TEMP / "petite.png"), np.full((700, 700), 90, np.uint8))
        self.assertRaisesRegex(B.Refus, "BONNE-02 d'une autre taille", D.apprendre, [(n, TEMP / "petite.png" if n == "BONNE-02" else b, r) for n, b, r in v], .34, lambda x: None)

    def test_reglage_change(self):
        with mock.patch.dict(B.CONFIG, objectif="50 mm"):
            self.assertRaisesRegex(B.Refus, "Nouvel apprentissage nécessaire : l'objectif", self.t.controler, "REGLAGE-1", *CHOIX, "essai")
            self.t.lancer("a", self.t.apprendre, *CHOIX, "essai"); attendre(self.t); self.assertIn("l'objectif", self.t.journal[-1])

    def test_versions(self):
        v = self.base.reference(self.k)["version"]; self.t.lancer("a", self.t.apprendre, *CHOIX, "essai"); attendre(self.t)
        self.assertEqual(self.base.reference(self.k)["version"], v + 1); self.assertEqual(self.t.revenir(*CHOIX), v)
        self.assertEqual(self.controler("VERSION-1")["version"], v)

    def test_autre_zone_sans_reference(self):
        self.assertRaisesRegex(B.Refus, "Pas encore d'apprentissage", self.t.controler, "ZONE-1", "Modele 1", "Blanc", "Aile", "essai")

    def test_reference_abimee(self):
        f = B.fichier_reference(self.k, self.base.reference(self.k)["version"]); o = f.read_bytes(); self.t._ref = (None, None)
        try:
            f.write_bytes(o[:5000]); self.assertEqual(self.controler("REF-1")["decision"], "A VERIFIER")
        finally:
            f.write_bytes(o); self.t._ref = (None, None)

    # ---------- lumière ----------
    def test_lumiere(self):
        l = Lumiere(); self.assertRaises(ErreurLumiere, l.allumer, "bandes", .1, lambda: None, .3)
        def page():
            for _ in range(15): m = l.signaler(page.m); time.sleep(.03); page.m = m
        page.m = "noir"; f = threading.Thread(target=page); f.start(); t = time.time(); l.allumer("bandes", .3); self.assertGreater(time.time() - t, .3); f.join()

    # ---------- données ----------
    def test_conservation(self):
        c = self.controler("VIEUX-1"); vieux = (datetime.now() - timedelta(days=91)).isoformat(" ", "seconds"); d = B.dossier_controle(c)
        self.base.ecrire(("UPDATE controles SET debut=? WHERE id=?", (vieux, c["id"]))); n = B.dossier_controle(self.base.controle(c["id"])); n.parent.mkdir(parents=True, exist_ok=True); d.rename(n)
        recent = self.controler("NEUF-1"); self.assertEqual(self.base.purger(), 1); self.assertFalse(n.exists()); self.assertTrue(B.dossier_controle(recent).exists())
        self.assertEqual(self.base.controle(c["id"])["numero"], "VIEUX-1")

    def test_numeros_et_chemins(self):
        for x in ("../../etc", "AB", "A/B/C", "A B C", "é12345", "A" * 21, "-ABC", "ABC\n"[:-1] + "\x00"): self.assertRaises(B.Refus, B.numero, x)
        self.assertEqual(B.numero(" vf1-204 "), "VF1-204"); self.assertRaises(B.Refus, B.cle, "../x", "Blanc", "Aile", "c")
        for r in (dict(mm_par_pixel=0), dict(zones=[]), dict(zones=["../x"]), dict(port=1), dict(telephone_url="file:///etc/passwd"), dict(mm_par_pixel="x"), dict(distance_m=float("nan"))): self.assertRaises(B.Refus, B.regler, r)

class Sauvegarde(unittest.TestCase):
    def test_sauver_et_restaurer(self):
        import os, subprocess, sys, tempfile
        with tempfile.TemporaryDirectory() as t:
            t = Path(t); s, cle = t / "station", t / "cle"; s.mkdir(); cle.mkdir(); racine = Path(B.__file__).parent
            c = json.loads((racine / "config.json").read_text(encoding="utf-8")); (s / "config.json").write_text(json.dumps(c | dict(port=8977, objectif="AVANT")), encoding="utf-8")
            lancer = lambda *a: subprocess.run([sys.executable, *a], cwd=racine, env=os.environ | dict(STATION_DOSSIER=str(s), PYTHONUTF8="1"), capture_output=True, text=True, encoding="utf-8")
            ecrire = "import base as B; b=B.Base(); b.ecrire((\"INSERT INTO bonnes (cle, numero) VALUES ('k', '%s')\", ())); (B.BONNES/'p.png').write_bytes(b'%s')"
            r = lancer("-c", ecrire % ("AVANT", "photo-avant")); self.assertEqual(r.returncode, 0, r.stderr)
            r = lancer("base.py", "sauver", str(cle)); self.assertEqual(r.returncode, 0, r.stderr); f = next(cle.glob("*.tar.gz"))
            lancer("-c", ecrire % ("APRES", "photo-apres")); (s / "config.json").write_text(json.dumps(c | dict(port=8977, objectif="APRES")), encoding="utf-8")
            abimee = t / "abimee.tar.gz"; o = bytearray(f.read_bytes()); o[len(o) // 2] ^= 255; abimee.write_bytes(o)
            r = lancer("base.py", "restaurer", str(abimee)); self.assertNotEqual(r.returncode, 0); self.assertEqual((s / "donnees/bonnes/p.png").read_bytes(), b"photo-apres")
            r = lancer("base.py", "restaurer", str(f)); self.assertEqual(r.returncode, 0, r.stderr)
            self.assertEqual((s / "donnees/bonnes/p.png").read_bytes(), b"photo-avant"); self.assertEqual(json.loads((s / "config.json").read_text(encoding="utf-8"))["objectif"], "AVANT")
            d = sqlite3.connect(s / "donnees/station.db"); self.assertEqual(d.execute("SELECT numero FROM bonnes").fetchall(), [("AVANT",)]); d.close()
            self.assertEqual(len(list(s.glob("donnees-avant-*"))), 1)

if __name__ == "__main__":
    unittest.main()
