"""La ligne de production : passages, équipes, alerte, envois à l'usine. Le faux logiciel de l'usine tourne dans ce programme."""
import json, threading, time, unittest
from datetime import datetime
from http.server import BaseHTTPRequestHandler, HTTPServer
from pathlib import Path
from unittest import mock
from tests.outils import TEMP, nettoyer
import base as B, usine as U

class Faux(BaseHTTPRequestHandler):
    recus, code = [], 200
    def do_POST(self):
        o = json.loads(self.rfile.read(int(self.headers["Content-Length"])))
        if Faux.code == 200: Faux.recus.append((o, self.headers.get("Authorization")))
        self.send_response(Faux.code)
        if Faux.code == 302: self.send_header("Location", "http://127.0.0.1:9/ailleurs")
        self.end_headers()
    def log_message(self, *a): pass

R = lambda *t: [dict(type=x, ia=.8) for x in t]
def attendre(f, s=8):
    fin = time.time() + s
    while time.time() < fin:
        if f(): return True
        time.sleep(.02)
    return False

class Usine(unittest.TestCase):
    @classmethod
    def tearDownClass(cls): nettoyer()

    def setUp(self):
        B.CONFIG.update(usine_url="", usine_jeton="", usine_dossier="", usine_alerte=3, usine_cadence_s=60, usine_cle="", usine_equipes=["Matin 05:00", "Après-midi 13:00", "Nuit 21:00"])
        self.base = B.Base(); self.base.ecrire(("DELETE FROM passages", ())); self.journal = []; self.l = U.Ligne(self.base, self.journal.append)

    def passer(self, v, *types, analyses=5, photo=1):
        self.l.ouvrir(v, B.CONFIG["camera"] == "simulation")
        for _ in range(analyses): self.l.analyse(v)
        if types: self.l.ajouter(v, R(*types), photo)
        return self.l.fermer()

    def test_resultats(self):
        """Jamais « rien vu » sans avoir assez regardé, et jamais « OK »."""
        self.assertEqual(self.passer("AAA-1")["resultat"], U.RIEN); self.assertEqual(self.passer("AAA-2", analyses=2)["resultat"], U.INCOMPLET); self.assertEqual(self.passer("AAA-3", "rayure", analyses=1)["resultat"], U.DEFAUT)
        self.l.ouvrir("AAA-4"); self.l.ajouter("AAA-3", R("bosse"), 9); self.l.analyse("AAA-3"); p = self.l.fermer(); self.assertEqual((p["resultat"], p["defauts"], p["analyses"]), (U.INCOMPLET, "[]", 0))  # un défaut du véhicule d'avant ne va jamais au suivant
        self.assertIsNone(self.l.fermer()); f = U.fiche(self.passer("AAA-5")); self.assertFalse(f["decision_finale"]); self.assertNotIn("OK", json.dumps(f).replace("KO", ""))

    def test_equipes(self):
        """La nuit reste avec la journée de production de la veille."""
        for h, attendu in (("2026-12-29 05:00", ("2026-12-29", "Matin")), ("2026-12-29 12:59", ("2026-12-29", "Matin")), ("2026-12-29 13:00", ("2026-12-29", "Après-midi")), ("2026-12-29 23:10", ("2026-12-29", "Nuit")), ("2026-12-30 04:59", ("2026-12-29", "Nuit"))): self.assertEqual(U.equipe(datetime.fromisoformat(h)), attendu)
        B.CONFIG["usine_equipes"] = []; self.assertEqual(U.equipe(datetime(2026, 12, 30, 2)), ("2026-12-30", ""))

    def test_alerte(self):
        """Trois véhicules de suite avec le même défaut : une seule alerte. Un véhicule sans ce défaut l'arrête."""
        self.passer("BBB-1", "rayure"); self.passer("BBB-2", "rayure", "bosse"); self.assertIsNone(self.l.repete); self.passer("BBB-3", "rayure"); self.assertEqual(self.l.repete, dict(type="rayure", nombre=3))
        self.passer("BBB-4", analyses=0); self.assertEqual(self.l.repete["nombre"], 3); self.passer("BBB-5", "rayure"); self.assertEqual(self.l.repete["nombre"], 4); self.assertEqual(sum("ALERTE" in x for x in self.journal), 1)
        self.passer("BBB-6", "tache"); self.assertIsNone(self.l.repete); B.CONFIG["usine_alerte"] = 0; [self.passer(f"BBB-{k}", "tache") for k in (7, 8, 9)]; self.assertIsNone(self.l.repete)

    def test_alerte_de_la_video_d_essai(self):
        """L'alerte de la vidéo d'essai disparaît quand la vraie caméra revient."""
        with mock.patch.dict(B.CONFIG, camera="simulation"): [self.passer(f"DDD-{k}", "bosse") for k in (1, 2, 3)]; self.assertEqual(self.l.etat()["repete"]["nombre"], 3)
        with mock.patch.dict(B.CONFIG, camera="usb"): self.assertIsNone(self.l.etat()["repete"]); [self.passer(f"EEE-{k}", "tache") for k in (1, 2, 3)]; self.assertEqual(self.l.etat()["repete"], dict(type="tache", nombre=3))

    def test_fausse_alarme(self):
        self.passer("CCC-1", "rayure", photo=12); self.passer("CCC-2", "rayure", photo=1); self.l.corriger(12); p = self.base.lire("SELECT * FROM passages ORDER BY id"); self.assertEqual([x["resultat"] for x in p], [U.RIEN, U.DEFAUT]); self.assertEqual(p[0]["correction"], 1)
        self.l.ouvrir("CCC-3"); [self.l.analyse("CCC-3") for _ in range(4)]; self.l.ajouter("CCC-3", R("bosse"), 7); self.l.corriger(7); self.assertEqual(self.l.fermer()["resultat"], U.RIEN)

    def test_coupure(self):
        """Station éteinte pendant un passage : les défauts déjà vus restent, et le reste n'est jamais « rien vu »."""
        self.l.ouvrir("DDD-1"); self.l.ajouter("DDD-1", R("rayure"), 3); self.l.p = None; self.l.ouvrir("DDD-2"); [self.l.analyse("DDD-2") for _ in range(9)]; U.Ligne(self.base, self.journal.append)
        self.assertEqual([x["resultat"] for x in self.base.lire("SELECT resultat FROM passages ORDER BY id")], [U.DEFAUT, U.INCOMPLET])

    def test_bilan(self):
        self.passer("EEE-1", "rayure", "rayure"); self.passer("EEE-2"); self.passer("EEE-1"); self.passer("EEE-3", analyses=0); b = U.bilan(self.base)
        self.assertEqual((b["vehicules"], b["avec"], b["sans"], b["incomplets"], b["repasses"]), (3, 1, 1, 1, 1)); self.assertEqual(b["types"], [("rayure", 1)]); self.assertEqual(len(b["derniers"]), 4); self.assertEqual(sum(h["vehicules"] for h in b["heures"]), 3); self.assertEqual(b["jours"][-1]["vehicules"], 3)
        self.assertEqual(U.bilan(self.base, "2020-01-01")["vehicules"], 0)

    def test_envoi(self):
        """Usine en panne : tout attend, puis repart dans l'ordre. Une redirection n'est jamais suivie."""
        s = HTTPServer(("127.0.0.1", 0), Faux); threading.Thread(target=s.serve_forever, daemon=True).start(); Faux.recus.clear(); Faux.code = 503; d = TEMP / "partage"; d.mkdir(exist_ok=True)
        B.CONFIG.update(usine_url=f"http://127.0.0.1:{s.server_port}/r", usine_jeton="secret-9", usine_dossier=str(d))
        self.passer("FFF-1", "rayure"); self.passer("FFF-2"); self.assertTrue(attendre(lambda: "503" in self.l.panne)); self.assertEqual(self.base.un("SELECT count(*) n FROM passages WHERE envoi=1")["n"], 2)
        Faux.code = 302; self.l.signal.set(); self.assertTrue(attendre(lambda: "302" in self.l.panne)); Faux.code = 200; self.l.signal.set()
        self.assertTrue(attendre(lambda: self.base.un("SELECT count(*) n FROM passages WHERE envoi=2")["n"] == 2)); self.assertEqual([o["vehicule"] for o, _ in Faux.recus], ["FFF-1", "FFF-2"]); self.assertEqual(Faux.recus[0][1], "Bearer secret-9"); self.assertEqual(Faux.recus[0][0]["defauts"][0]["type"], "rayure")
        self.assertEqual(len(list(d.glob("*.json"))), 2); self.assertFalse(list(d.glob("*.tmp"))); self.assertTrue(attendre(lambda: self.l.panne == "")); s.shutdown(); s.server_close()
        with self.assertRaises(B.Refus): U.envoyer(dict(essai=True))

    def test_reglages(self):
        for c in (dict(usine_url="ftp://x/y"), dict(usine_url="http://moi:mdp@x/y"), dict(usine_dossier="relatif"), dict(usine_dossier=str(TEMP / "absent")), dict(usine_equipes=["Matin"]), dict(usine_equipes=["A 05:00", "B 05:00"]), dict(usine_equipes=["A 25:00"]), dict(usine_cadence_s=-1), dict(usine_jeton="a\nb"), dict(usine_cle="x")):
            with self.subTest(c), self.assertRaises(B.Refus): B.regler(c)
        c = U.nouvelle_cle(); self.assertTrue(U.cle_juste(c)); self.assertFalse(U.cle_juste(c + "x")); self.assertFalse(U.cle_juste(None)); self.assertNotIn(c, B.FICHIER_CONFIG.read_text(encoding="utf-8")); B.CONFIG["usine_cle"] = ""; self.assertFalse(U.cle_juste(""))
