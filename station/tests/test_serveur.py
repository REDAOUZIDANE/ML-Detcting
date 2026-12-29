"""Le vrai programme, lancé par main.py : comptes, rôles, double clic et coupure pendant un contrôle."""
import http.client, io, json, os, socket, subprocess, sys, time, unittest
from concurrent.futures import ThreadPoolExecutor
import cv2
from openpyxl import load_workbook
from tests.outils import CHOIX, RACINE, TEMP, apprendre, attendre, nettoyer
import base as B
from travail import Travail

MDP = "essai-" + os.urandom(6).hex()

class Serveur(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        b = B.Base(); t = Travail(b); apprendre(t, 10); b.db.close()
        with socket.socket() as s: s.bind(("127.0.0.1", 0)); cls.port = s.getsockname()[1]
        c = json.loads((TEMP / "config.json").read_text(encoding="utf-8")); (TEMP / "config.json").write_text(json.dumps(c | dict(port=cls.port)), encoding="utf-8")
        cls.jetons = {}; cls.demarrer()

    @classmethod
    def tearDownClass(cls):
        cls.p.kill(); cls.p.wait(); nettoyer()

    @classmethod
    def demarrer(cls):
        for _ in range(50):  # l'ancien serveur doit être vraiment arrêté
            try: socket.create_connection(("127.0.0.1", cls.port), .3).close(); time.sleep(.2)
            except OSError: break
        cls.p = subprocess.Popen([sys.executable, "main.py", "--sans-navigateur"], cwd=RACINE, env=os.environ | dict(PYTHONUTF8="1"), stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        for _ in range(150):
            try: socket.create_connection(("127.0.0.1", cls.port), .3).close(); return
            except OSError: time.sleep(.2)
        raise TimeoutError("serveur")

    def http(self, methode, u, b=None, qui=None, entete=True, hote=None, loin=False):
        c = http.client.HTTPConnection("127.0.0.1", self.port, timeout=30)
        h = {"Content-Type": "application/json", "Host": hote or f"localhost:{self.port}"}
        if entete: h["X-Station"] = "1"
        if loin: h["X-Forwarded-For"] = "10.0.0.5"  # comme derrière un serveur relais
        if qui: h["Cookie"] = "station=" + self.jetons[qui]
        c.request(methode, u, json.dumps(b) if b is not None else None, h); r = c.getresponse(); o = r.read(); s = r.getheader("Set-Cookie") or ""; c.close()
        try: o = json.loads(o)
        except ValueError: pass
        return r.status, o, s

    def test_parcours(self):
        # comptes
        s, _, k = self.http("POST", "/api/premier", dict(nom="chef", motdepasse="court")); self.assertEqual(s, 409)
        s, _, k = self.http("POST", "/api/premier", dict(nom="chef", motdepasse=MDP)); self.assertEqual(s, 200); self.assertIn("HttpOnly", k); self.assertIn("SameSite=strict", k)
        self.jetons["admin"] = k.split(";")[0].split("=", 1)[1]
        self.assertEqual(self.http("POST", "/api/premier", dict(nom="pirate", motdepasse=MDP))[0], 409)
        for r in ("utilisateur", "admin"):
            self.assertEqual(self.http("POST", "/api/comptes", dict(nom="u-" + r, role=r, motdepasse=MDP), "admin")[0], 200)
            self.jetons["admin" if r == "admin" else r] = self.http("POST", "/api/connexion", dict(nom="u-" + r, motdepasse=MDP))[2].split(";")[0].split("=", 1)[1]
        self.assertEqual(self.http("POST", "/api/comptes/modifier", dict(nom="chef", role="utilisateur"), "admin")[0], 200)
        self.assertNotIn(MDP.encode(), (TEMP / "donnees/station.db").read_bytes() + (TEMP / "donnees/station.db-wal").read_bytes())
        for _ in range(5): self.http("POST", "/api/connexion", dict(nom="u-admin", motdepasse="faux-faux"))
        self.assertIn("attendre", self.http("POST", "/api/connexion", dict(nom="u-admin", motdepasse=MDP))[1]["detail"])
        # droits
        o = dict(zip(("modele", "couleur", "zone"), CHOIX))
        self.assertEqual(self.http("GET", "/api/etat")[0], 401); self.assertIn(b"racine", self.http("GET", "/")[1]); self.assertEqual(self.http("GET", "/panneau")[0], 404)
        self.assertEqual(self.http("POST", "/api/comptes", dict(nom="Prenom.Nom1@exemple.com", role="utilisateur", motdepasse=MDP), "admin")[0], 200)
        self.assertEqual(self.http("POST", "/api/connexion", dict(nom="prenom.nom1@exemple.com", motdepasse=MDP))[0], 200)
        for u in ("apprendre", "controler", "bonne", "arreter", "revenir", "avis", "avis/defaut", "lumiere/noir", "reglages", "comptes", "sauvegarde", "photos", "photos/prendre", "photos/entrainer", "photos/1/cadres", "photos/1/effacer", "materiel/chercher", "materiel/utiliser", "bonnes/1/retirer", "direct/start", "direct/stop", "direct/vehicule", "direct/photo", "defauts/1/vehicule", "defauts/1/effacer", "choix", "cameras/simulation", "cameras/simulation/effacer", "cameras/simulation/regler"):
            self.assertEqual(self.http("POST", "/api/" + u, {}, "utilisateur")[0], 403, u)  # l'utilisateur regarde seulement
        self.assertEqual(self.http("GET", "/api/reglages", None, "utilisateur")[1]["telephone_url"], "")  # une adresse peut contenir un mot de passe
        for u in ("/api/comptes", "/api/photos", "/photos-ia/1"): self.assertEqual(self.http("GET", u, None, "utilisateur")[0], 403, u)
        self.assertEqual(self.http("POST", "/api/controler", o | dict(numero="X-111"), "admin", entete=False)[0], 403)
        self.assertEqual(self.http("GET", "/api/ecran", hote="site-pirate.com")[0], 403)
        for u in ("/photos/1/..%2F..%2Fstation.db", "/photos/1/station.db", "/static/..%2Fconfig.json", "/static/../base.py"): self.assertIn(self.http("GET", u, None, "admin")[0], (404, 405), u)
        # double clic : un seul contrôle
        with ThreadPoolExecutor(5) as p: r = [x[0] for x in p.map(lambda _: self.http("POST", "/api/controler", o | dict(numero="CLIC-1", simulation="abimee"), "admin"), range(5))]
        self.assertEqual(sorted(r), [200, 409, 409, 409, 409]); e = self.finir(); self.assertEqual((e["numero"], e["decision"]), ("CLIC-1", "NON OK"))
        # avis de l'inspecteur gardé à côté de la décision
        self.assertEqual(self.http("POST", "/api/avis", dict(id=e["id"], avis="OK"), "admin")[0], 409)
        self.assertEqual(self.http("POST", "/api/avis", dict(id=e["id"], avis="OK", remarque="<b>poussière</b>"), "admin")[0], 200)
        c = self.http("GET", "/api/historique?numero=clic", None, "admin")[1][0]; self.assertEqual((c["decision"], c["avis"], c["inspecteur"]), ("NON OK", "OK", "u-admin"))
        s, h, _ = self.http("GET", "/rapport/CLIC-1", None, "admin"); h = h.decode(); self.assertEqual(s, 200); self.assertIn("SIMULATION", h); self.assertIn("&lt;b&gt;", h); self.assertNotIn("<b>poussière", h)
        self.assertIn("CLIC-1", self.http("GET", "/historique.csv", None, "admin")[1].decode("utf-8-sig")); self.assertEqual(self.http("GET", f"/photos/{e['id']}/preuve_blanc.jpg", None, "admin")[0], 200)
        for u in ("/", "/lumiere", "/ecran"): self.assertEqual(self.http("GET", u)[0], 200)
        for u in ("/direct", "/defauts", "/api/defauts", "/production", "/api/production", "/enregistrements", "/reglages", "/rapports", "/utilisateurs", "/api/rapport", "/api/enregistrements", "/api/cameras/simulation"): self.assertEqual(self.http("GET", u, None, "admin")[0], 200, u)
        s, x, _ = self.http("GET", "/rapport.xlsx", None, "utilisateur"); f = load_workbook(io.BytesIO(x)); self.assertEqual(f.sheetnames, ["Résumé", "Contrôles", "Défauts", "Alertes du direct", "Production"]); self.assertEqual(f["Contrôles"]["A2"].value, "CLIC-1")
        # avis sur un défaut : gardé, sans changer la décision ; un essai simulé n'entraîne jamais l'IA
        self.assertEqual(self.http("POST", "/api/avis/defaut", dict(id=e["id"], n=99, type="rayure"), "admin")[0], 409); self.assertEqual(self.http("POST", "/api/avis/defaut", dict(id=e["id"], n=1, type="x"), "admin")[0], 409)
        s, c, _ = self.http("POST", "/api/avis/defaut", dict(id=e["id"], n=1, type="fausse"), "admin"); self.assertEqual(s, 200, c); self.assertEqual((s, c["defauts"][0]["avis"], c["decision"]), (200, "fausse", "NON OK")); self.assertFalse((TEMP / "donnees/exemples").exists())
        self.assertIn("fausse alarme", self.http("GET", "/rapport/CLIC-1", None, "admin")[1].decode())
        self.direct(o)
        self.assertEqual(self.http("POST", "/api/materiel/utiliser", dict(type="usb", id="x"), "admin")[0], 409)  # caméra inconnue
        # coupure de courant pendant un contrôle
        self.assertEqual(self.http("POST", "/api/controler", o | dict(numero="COUPURE-9", simulation="bonne"), "admin")[0], 200)
        fin = time.time() + 5
        import sqlite3
        while time.time() < fin:
            d = sqlite3.connect(TEMP / "donnees/station.db"); l = d.execute("SELECT etat FROM controles WHERE numero='COUPURE-9'").fetchone(); d.close()
            if l: break
            time.sleep(.01)
        self.assertEqual(l[0], "en cours"); self.p.kill(); self.p.wait(); self.demarrer()
        self.assertEqual(self.http("GET", "/api/ecran")[1]["phase"], "attente")
        c = self.http("GET", "/api/historique?numero=COUPURE-9", None, "admin")[1][0]; self.assertEqual(c["decision"], "A VERIFIER"); self.assertIn("interrompu", c["raisons"][0])
        self.assertEqual(self.http("POST", "/api/controler", o | dict(numero="APRES-1", simulation="abimee"), "admin")[0], 200); self.assertEqual(self.finir()["numero"], "APRES-1")

    def direct(self, o):
        """START filme et cherche ; un contrôle passe pendant le direct ; STOP ferme la vidéo."""
        cam = lambda: self.http("GET", "/api/etat", None, "utilisateur")[1]["direct"]["cameras"][0]
        def quand(f, delai=60):
            fin = time.time() + delai
            while time.time() < fin:
                if f(): return True
                time.sleep(.1)
            self.fail("Le direct ne répond pas")
        self.assertEqual(self.http("GET", "/videos/1")[0], 401); self.assertEqual(self.http("POST", "/api/direct/start", {}, "admin")[0], 200)
        quand(lambda: cam()["filme"] and cam()["resultat"]); r = cam()["resultat"]; self.assertNotEqual((r or {}).get("etat"), "OK")  # le direct ne dit jamais OK
        s, i, _ = self.http("GET", "/api/direct/simulation.jpg?l=640", None, "utilisateur"); self.assertEqual((s, i[:2]), (200, b"\xff\xd8"))
        self.assertEqual(self.http("POST", "/api/direct/vehicule", dict(numero="badge-7"), "admin")[0], 200); self.assertEqual(self.http("POST", "/api/direct/photo", {}, "admin")[0], 200)
        # grand écran sans compte : la caméra et le véhicule en cours sur cet ordinateur ; des chiffres seulement pour un autre
        e = self.http("GET", "/api/ecran")[1]; n = e["direct"]["photos"][0]["id"]; self.assertEqual(e["direct"]["vehicule"], "BADGE-7"); self.assertIn("derniers", e["ligne"]["jour"]); l = [self.http("GET", u)[0] for u in ("/api/direct/simulation.jpg", f"/alertes/{n}/0.jpg", "/alertes/9999/0.jpg", "/api/etat", "/api/defauts")]; self.assertEqual(l, [200, 200, 401, 401, 401])
        e = self.http("GET", "/api/ecran", loin=True)[1]; self.assertIsNone(e["direct"]); self.assertNotIn("derniers", e["ligne"]["jour"]); self.assertEqual([self.http("GET", u, loin=True)[0] for u in ("/api/direct/simulation.jpg", f"/alertes/{n}/0.jpg")], [401, 401]); self.assertEqual(self.http("GET", "/api/direct/simulation.jpg", None, "utilisateur", loin=True)[0], 200)
        # réglage automatique et ultraviolet, demandés dans la page
        self.assertEqual(self.http("POST", "/api/cameras/absente/regler", {}, "admin")[0], 409); self.assertEqual(self.http("POST", "/api/cameras/simulation", dict(lumiere="uv"), "admin")[0], 200); quand(lambda: cam()["uv"]); self.assertEqual(self.http("POST", "/api/cameras/simulation/regler", {}, "admin")[0], 200)
        c = lambda: self.http("GET", "/api/cameras/simulation", None, "utilisateur")[1]; quand(lambda: c()["bilan"]); self.assertIn("Image", c()["bilan"]["texte"]); self.assertEqual(c()["choisi"]["lumiere"], "uv"); self.assertEqual(self.http("POST", "/api/cameras/simulation/effacer", {}, "admin")[0], 200); quand(lambda: not cam()["uv"] and cam()["etat"] == "direct")
        p = self.http("GET", "/api/defauts?vehicule=BADGE-7", None, "utilisateur")[1]["photos"]; self.assertTrue(p); self.assertEqual(self.http("GET", f"/alertes/{p[-1]['id']}.jpg", None, "utilisateur")[1][:2], b"\xff\xd8")
        self.assertEqual(self.http("POST", f"/api/defauts/{p[-1]['id']}/vehicule", dict(numero="AUTRE-1"), "admin")[0], 200); self.assertEqual(self.http("GET", "/api/defauts?vehicule=AUTRE-1", None, "utilisateur")[1]["total"], 1); self.assertEqual(self.http("POST", f"/api/defauts/{p[-1]['id']}/effacer", {}, "admin")[0], 200); self.assertEqual(self.http("GET", "/api/defauts?vehicule=AUTRE-1", None, "utilisateur")[1]["total"], 0)
        t = cam()["taille"]; self.assertEqual(self.http("POST", "/api/cameras/simulation", dict(zoom=2), "admin")[0], 200); quand(lambda: cam()["taille"] and cam()["taille"][0] == t[0] // 2)
        self.assertEqual(self.http("POST", "/api/cameras/simulation", dict(zoom=99), "admin")[0], 409); self.assertEqual(self.http("POST", "/api/cameras/simulation/effacer", {}, "admin")[0], 200)
        self.assertEqual(self.http("POST", "/api/controler", o | dict(numero="DIRECT-1", simulation="abimee"), "admin")[0], 200)
        quand(lambda: self.http("GET", "/api/ecran")[1]["numero"] == "DIRECT-1" and self.http("GET", "/api/ecran")[1]["phase"] == "resultat"); self.assertEqual(self.http("GET", "/api/ecran")[1]["decision"], "NON OK")
        quand(lambda: cam()["etat"] == "direct" and cam()["filme"]); time.sleep(1); self.assertEqual(self.http("POST", "/api/direct/stop", {}, "admin")[0], 200)
        # logiciel et machines de l'usine
        def machine(m, u, b=None, cle=None):
            c = http.client.HTTPConnection("127.0.0.1", self.port, timeout=30); c.request(m, u, json.dumps(b) if b is not None else None, {"Content-Type": "application/json", "Host": f"localhost:{self.port}"} | ({"X-Cle-Usine": cle} if cle else {})); r = c.getresponse(); o = r.read(); c.close(); return r.status, json.loads(o)
        for u in ("/api/usine", "/api/usine/cle", "/api/usine/cle/effacer", "/api/usine/essai"): self.assertEqual(self.http("POST", u, {}, "utilisateur")[0], 403, u)
        self.assertEqual(machine("GET", "/usine/etat")[0], 401); self.assertEqual(machine("POST", "/usine/stop", {}, "fausse")[0], 401); self.assertEqual(self.http("POST", "/usine/stop", {}, "admin")[0], 401)  # un compte ne remplace pas la clé
        cle = self.http("POST", "/api/usine/cle", {}, "admin")[1]["cle"]; c = self.http("GET", "/api/reglages", None, "admin")[1]; self.assertIs(c["usine_cle"], True); self.assertIs(c["usine_jeton"], False)
        self.assertEqual(machine("POST", "/usine/start", {}, cle)[0], 200); self.assertEqual(machine("POST", "/usine/vehicule", dict(numero="ligne-1"), cle)[0], 200); e = machine("GET", "/usine/etat", None, cle)[1]; self.assertEqual((e["marche"], e["vehicule"], e["passage"]["vehicule"]), (True, "LIGNE-1", "LIGNE-1"))
        s, f = machine("POST", "/usine/fin", {}, cle); self.assertEqual((s, f["vehicule"], f["decision_finale"]), (200, "LIGNE-1", False)); self.assertEqual(machine("POST", "/usine/fin", {}, cle)[0], 409); self.assertEqual(machine("GET", "/usine/resultat/ligne-1", None, cle)[1]["passage"], f["passage"]); self.assertEqual(machine("GET", "/usine/resultat/INCONNU-1", None, cle)[0], 404)
        self.assertEqual(machine("POST", "/usine/stop", {}, cle)[0], 200); self.assertFalse(machine("GET", "/usine/etat", None, cle)[1]["marche"])
        self.assertIn("LIGNE-1", [p["vehicule"] for p in self.http("GET", "/api/production", None, "utilisateur")[1]["derniers"]]); self.assertEqual(self.http("GET", "/api/production?jour=x", None, "admin")[0], 409); self.assertEqual(set(self.http("GET", "/api/ecran")[1]["ligne"]), {"passage", "cadence_s", "repete", "panne", "marche", "jour"})
        self.assertEqual(self.http("POST", "/api/usine", dict(usine_cadence_s=90, usine_url="ftp://x"), "admin")[0], 409); self.assertEqual(self.http("POST", "/api/usine/essai", {}, "admin")[0], 409); self.assertEqual(self.http("POST", "/api/usine/cle/effacer", {}, "admin")[0], 200); self.assertEqual(machine("GET", "/usine/etat", None, cle)[0], 401); self.assertEqual(machine("POST", "/usine/start", {}, cle)[0], 401)
        self.assertEqual(self.http("POST", "/api/direct/vehicule", dict(numero="abc 1"), "admin")[0], 409); self.assertEqual(self.http("GET", "/alertes/1/0.jpg")[0], 401); self.assertEqual(self.http("GET", "/alertes/9999/1.jpg", None, "admin")[0], 404)
        l = self.http("GET", "/api/defauts", None, "utilisateur")[1]; self.assertTrue(all(x["vehicule"] in ("", "BADGE-7") for x in l["photos"]), l)
        # vidéo d'essai : elle prend la place de la caméra, puis la caméra revient. Une page ouverte demande des images : sans elle, la caméra s'endort après 6 secondes
        page = lambda: self.http("GET", "/api/direct/essai.jpg?l=640", None, "utilisateur")
        v = cv2.VideoCapture(str(RACINE / "essai" / "video-essai.mp4")); film = [int(v.get(3)), int(v.get(4))]; v.release(); self.assertGreater(film[0], 0)
        self.assertEqual(self.http("POST", "/api/essai", dict(oui=True), "utilisateur")[0], 403); self.assertEqual(self.http("POST", "/api/essai", dict(oui=True), "admin")[0], 200); e = self.http("GET", "/api/etat", None, "utilisateur")[1]; self.assertTrue(e["essai"] and e["simulation"]); quand(lambda: page() and cam()["nom"] == "Vidéo d'essai" and cam()["taille"] == film)
        self.assertEqual(self.http("POST", "/api/essai", dict(oui=False), "admin")[0], 200); e = self.http("GET", "/api/etat", None, "utilisateur")[1]; self.assertFalse(e["essai"]); quand(lambda: page() and cam()["taille"] and cam()["taille"] != film)
        videos = lambda: self.http("GET", "/api/enregistrements", None, "utilisateur")[1]["videos"]
        quand(lambda: not cam()["filme"] and all(x["fin"] for x in videos())); v = videos(); self.assertTrue(v and all(x["octets"] and x["simulation"] for x in v), v)
        s, d, _ = self.http("GET", f"/videos/{v[0]['id']}", None, "utilisateur"); self.assertEqual((s, d[:4]), (200, b"\x1a\x45\xdf\xa3"))
        # effacer l'historique : l'admin seulement, et jamais les comptes
        self.assertEqual([self.http("GET", "/api/historique/garde", None, q)[0] for q in (None, "utilisateur", "admin")], [401, 403, 200]); self.assertEqual(self.http("POST", "/api/historique/effacer", dict(quoi=["videos"]), "utilisateur")[0], 403); self.assertEqual(self.http("POST", f"/api/enregistrements/{v[0]['id']}/effacer", {}, "utilisateur")[0], 403)
        for faux in (dict(quoi=[]), dict(quoi=["comptes"]), dict(quoi=["videos"], avant="hier")): self.assertEqual(self.http("POST", "/api/historique/effacer", faux, "admin")[0], 409, faux)
        self.assertEqual(self.http("POST", f"/api/enregistrements/{v[0]['id']}/effacer", {}, "admin")[0], 200); self.assertEqual(self.http("GET", f"/videos/{v[0]['id']}", None, "admin")[0], 404); self.assertEqual(len(videos()), len(v) - 1)
        t = self.http("GET", "/api/historique/garde", None, "admin")[1]["types"]; self.assertEqual(t["videos"]["n"], len(v) - 1, t); self.assertTrue(t["controles"]["n"] and t["production"]["n"], t); r = self.http("POST", "/api/historique/effacer", dict(quoi=["defauts", "videos", "controles", "production"]), "admin")[1]; self.assertEqual(r["restes"], 0, r)
        self.assertEqual([x["n"] for x in self.http("GET", "/api/historique/garde", None, "admin")[1]["types"].values()], [0, 0, 0, 0]); self.assertEqual(self.http("GET", "/api/defauts", None, "utilisateur")[1]["photos"], []); self.assertEqual(self.http("GET", "/api/ecran")[1]["phase"], "attente"); self.assertEqual(self.http("GET", "/api/etat", None, "admin")[1]["direct"]["photos"], [])

    def finir(self):
        for _ in range(300):
            e = self.http("GET", "/api/ecran")[1]
            if e["phase"] == "resultat": return e
            time.sleep(.1)
        raise TimeoutError

if __name__ == "__main__":
    unittest.main()
