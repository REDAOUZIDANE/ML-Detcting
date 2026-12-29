"""Caméras du réseau, téléphones, et station ouverte aux autres appareils. Les appareils sont faux et restent sur cet ordinateur (127.0.0.2 et 127.0.0.4)."""
import contextlib, http.client, io, json, socket, threading, time, unittest
from unittest import mock
from tests.outils import nettoyer
import base as B, camera as C, reseau as R
from tests import faux_reseau as F

def tearDownModule(): nettoyer()
def attendre(quoi, delai=12):
    fin = time.time() + delai
    while not (r := quoi()):
        if time.time() > fin: raise TimeoutError
        time.sleep(.05)
    return r

class Adresses(unittest.TestCase):
    def test_lecture(self):
        a = R.lire_adresse("192.168.1.20"); self.assertEqual((a["schema"], a["hote"], a["port"], a["nue"]), ("http", "192.168.1.20", None, True))
        a = R.lire_adresse("rtsp://chef:p%40ss@cam.local:8554/film?x=1"); self.assertEqual((a["hote"], a["port"], a["chemin"], a["nom"], a["secret"]), ("cam.local", 8554, "/film?x=1", "chef", "p@ss")); self.assertNotIn("p", a["adresse"].split("//")[1].split("cam.")[0])
        self.assertEqual(R.avec_secret("rtsp://a:1/b", "chef", "p@:/"), "rtsp://chef:p%40%3A%2F@a:1/b")

    def test_refus(self):
        for x in ("", "file:///c:/windows", "http://", "rtsp://a b/c", "http://a\r\nHost: b/", "gopher://a/", "http://[::1", "x" * 600):
            with self.assertRaises(B.Refus, msg=x): R.lire_adresse(x)

    def test_mot_de_passe_digest(self):
        """L'exemple écrit dans la norme (RFC 2617) : la réponse doit être exactement la même."""
        with mock.patch.object(R.secrets, "token_hex", return_value="0a4f113b"): r = R.autorisation(['Digest realm="testrealm@host.com", qop="auth,auth-int", nonce="dcd98b7102dd2f0e8b11d0f600bfb0c093", opaque="5ccc069c403ebaf9f0171e9517f40e41"'], "GET", "/dir/index.html", "Mufasa", "Circle Of Life")
        self.assertIn('response="6629fae49393a05397450978507c4ef1"', r)

class Essayer(unittest.TestCase):
    """Une adresse suffit : la station trouve comment parler à l'appareil."""
    def bon(self, texte, *a): f, i = R.essayer(texte, *a); self.assertEqual(i.ndim, 3); return f, i
    def faux(self, message, *a):
        with self.assertRaises(C.ErreurCamera) as e: R.essayer(*a)
        self.assertIn(message, str(e.exception)); [self.assertNotIn(x, str(e.exception)) for x in a[2:]]  # jamais le mot de passe dans un message

    def test_telephone(self):
        t = F.Telephone(); self.addCleanup(t.fermer); f, _ = self.bon(f"127.0.0.2:{t.port}"); self.assertEqual((f["sorte"], f["appli"]), ("mjpeg", "ipwebcam"))
        self.assertEqual(self.bon(f"http://127.0.0.2:{t.port}/photo.jpg")[0]["sorte"], "photo")

    def test_telephone_avec_mot_de_passe(self):
        t = F.Telephone("moi", "Secret-9"); self.addCleanup(t.fermer); a = f"127.0.0.2:{t.port}"
        self.faux("demande un nom", a); t.refus = 0; self.faux("refusé", a, "moi", "Mauvais-1"); self.assertLessEqual(t.refus, 2)  # une demande sans nom, un seul essai : une caméra se bloque après quelques erreurs
        self.assertEqual(self.bon(a, "moi", "Secret-9")[0]["nom_utilisateur"], "moi")

    def test_onvif(self):
        r = F.Rtsp(); o = F.Onvif(rtsp=r.port); self.addCleanup(r.fermer); self.addCleanup(o.fermer); a = f"127.0.0.2:{o.port}"
        self.faux("demande un nom", a); o.refus = 0; self.faux("refusé", a, "admin", "Mauvais-1"); self.assertLessEqual(o.refus, 2)
        f, i = self.bon(a, "admin", "Essai-1"); self.assertEqual((f["sorte"], f["marque"]), ("flux", "Essai PTZ-4K")); self.assertIn("127.0.0.2", f["adresse"]); self.assertEqual(i.shape[:2], (480, 640))  # le grand film, à l'adresse où la caméra répond vraiment

    def test_rtsp(self):
        r = F.Rtsp(("/petit", "/Streaming/Channels/101")); self.addCleanup(r.fermer); a = f"rtsp://127.0.0.2:{r.port}"
        self.assertTrue(self.bon(a, "admin", "Essai-1")[0]["adresse"].endswith("/Streaming/Channels/101")); self.assertEqual(r.refus, 0)
        self.faux("refusé", a + "/petit", "admin", "Mauvais-1"); self.assertEqual(r.refus, 1); self.faux("demande un nom", a + "/petit")
        f, i = self.bon(a.replace("//", "//admin:Essai-1@") + "/petit"); self.assertEqual(i.shape[:2], (240, 320)); self.assertNotIn("Essai-1", f["adresse"])

    def test_personne(self): self.faux("ne répond pas", "127.0.0.3:9")

    def test_port_ecrit_d_abord(self):
        """Deux services sur le même appareil : la porte écrite par l'admin gagne."""
        r = F.Rtsp(); o = F.Onvif(rtsp=r.port); t = F.Telephone(); [self.addCleanup(x.fermer) for x in (r, o, t)]
        with mock.patch.object(R, "ouvertes", lambda l, *a, **k: [x for x in l if x[1] in (o.port, t.port)]): self.assertEqual(self.bon(f"127.0.0.2:{o.port}", "admin", "Essai-1")[0]["marque"], "Essai PTZ-4K")

class EnService(unittest.TestCase):
    def setUp(self): B.ecrire_config(cameras_reseau=[], cameras={}); self.addCleanup(B.ecrire_config, cameras_reseau=[], cameras={})

    def test_camera_onvif(self):
        r = F.Rtsp(); o = F.Onvif(rtsp=r.port); self.addCleanup(r.fermer); self.addCleanup(o.fermer)
        f, _ = R.ajouter(f"127.0.0.2:{o.port}", "Porte avant", "admin", "Essai-1"); self.assertNotIn("Essai-1", json.dumps(R.publiques())); self.assertEqual(R.publiques()[0]["secret"], True)
        p = C.PILOTES["reseau"](f["id"]); p.ouvrir(); self.addCleanup(p.fermer); l = [F.numero(p.image()) for _ in range(30)]; self.assertTrue(all((b - a) % 256 in (1, 2, 3, 4) for a, b in zip(l, l[1:])), l)  # des images nouvelles, dans l'ordre
        noms = {x["nom"] for x in p.fonctions()}; self.assertLessEqual({"Brightness", "Exposure/Mode", "aller-plus", "position", "profil"}, noms)
        self.assertEqual(p.fonction("Brightness", 70), ("Brightness", 70)); self.assertEqual(o.image["Brightness"], "70"); p.fonction("Exposure/Mode", "MANUAL"); self.assertEqual(o.image["Mode"], "MANUAL")
        p.fonction("aller-plus", None); self.assertEqual(o.ordres, ["ContinuousMove", "Stop"]); p.fonction("position", "1"); self.assertEqual(o.ordres[-1], "GotoPreset")  # un mouvement s'arrête toujours
        p.fonction("profil", "petit"); self.assertEqual(attendre(lambda: (i := p.image()).shape[:2] == (240, 320) and i.shape), (240, 320, 3))
        r.vivant = False; t = time.time()
        with self.assertRaises(C.ErreurCamera): [p.image() for _ in range(300)]
        self.assertLess(time.time() - t, 12)

    def test_telephone(self):
        t = F.Telephone(); self.addCleanup(t.fermer); f, _ = R.ajouter(f"127.0.0.2:{t.port}"); p = C.PILOTES["reseau"](f["id"]); p.ouvrir(); self.addCleanup(p.fermer)
        l = {x["nom"]: x for x in p.fonctions()}; self.assertEqual(l["torch"]["sorte"], "oui"); self.assertNotIn("ftp_password", l); p.fonction("torch", True); self.assertEqual(t.v["torch"], "on"); p.fonction("zoom", 30); self.assertEqual(t.v["zoom"], "30")
        with self.assertRaises(B.Refus): p.fonction("../secret", 1)
        a = F.numero(p.photo()); time.sleep(.7); b = F.numero(p.photo()); self.assertGreater((b - a) % 256, 10)  # le direct n'a pas de retard : les vieilles images sont jetées

    def test_reglages_gardes(self):
        """Ce que l'admin a choisi revient à la prochaine ouverture."""
        t = F.Telephone(); self.addCleanup(t.fermer); f, _ = R.ajouter(f"127.0.0.2:{t.port}"); B.regler_camera(f"reseau-{f['id']}", dict(fonctions=dict(torch=True, quality=90))); p = C.PILOTES["reseau"](f["id"]); p.ouvrir(); self.addCleanup(p.fermer); self.assertEqual((t.v["torch"], t.v["quality"]), ("on", "90"))

    def test_liste(self):
        t = F.Telephone(); self.addCleanup(t.fermer); a = f"127.0.0.2:{t.port}"; f, _ = R.ajouter(a, "Un"); g, _ = R.ajouter(a, "Deux"); self.assertEqual(f["id"], g["id"]); self.assertEqual([c["nom"] for c in R.publiques()], ["Deux"])  # la même adresse ne compte qu'une fois
        R.retirer(f["id"]); self.assertEqual(R.publiques(), [])

class Chercher(unittest.TestCase):
    def test_partout(self):
        r = F.Rtsp(port=8554); o = F.Onvif(rtsp=8554, port=2020); a = F.Annonce(2020); t = F.Telephone(port=8080, hote="127.0.0.4"); [self.addCleanup(x.fermer) for x in (r, o, a, t)]; vrai = R.ouvertes; q = R.Recherche()
        with mock.patch.object(R, "ouvertes", lambda l, *x, **k: vrai([c for c in l if c[0] in ("127.0.0.2", "127.0.0.4")], *x, **k)): q.lancer(True, ["127.0.0.3"]); attendre(lambda: not q.encours, 25)
        l = {x["hote"]: x for x in q.trouvees}; self.assertEqual(l["127.0.0.2"]["nom"], "Camera Essai"); self.assertEqual(l["127.0.0.2"]["adresse"], "127.0.0.2:2020"); self.assertEqual(l["127.0.0.4"]["nom"], "Téléphone, IP Webcam"); self.assertGreater(a.vus, 0); self.assertEqual((r.refus, o.refus, t.refus), (0, 0, 0))  # chercher n'essaie jamais un mot de passe

class Page(unittest.TestCase):
    """Le vrai serveur : ajouter une caméra, changer une fonction, ouvrir et fermer la station aux autres appareils."""
    @classmethod
    def setUpClass(cls):
        import serveur, uvicorn
        with socket.socket() as s: s.bind(("127.0.0.1", 0)); cls.port = s.getsockname()[1]
        B.ecrire_config(port=cls.port, cameras_reseau=[], cameras={}, reseau_ouvert=False); cls.s = serveur; cls.p = mock.patch.object(R, "adresses", lambda: ["127.0.0.3"]); cls.p.start(); serveur.ici.__defaults__[0][0] = 0
        cls.u = uvicorn.Server(uvicorn.Config(serveur.app, host="127.0.0.1", port=cls.port, log_level="critical")); threading.Thread(target=cls.u.run, daemon=True).start(); attendre(lambda: cls.u.started); cls.jeton = ""
        code, _, e = cls.http("POST", "/api/premier", dict(nom="chef", motdepasse="Essai-chef-1")); assert code == 200, code; cls.jeton = e.split(";")[0]

    @classmethod
    def tearDownClass(cls): B.ecrire_config(reseau_ouvert=False); cls.s.OUVERTURE.regler(); cls.u.should_exit = True; cls.p.stop(); time.sleep(.5)

    @classmethod
    def http(cls, m, u, b=None, adresse="127.0.0.1", hote=None, jeton=None):
        c = http.client.HTTPConnection(adresse, cls.port, timeout=30); c.request(m, u, None if b is None else json.dumps(b), {"Content-Type": "application/json", "X-Station": "1", "Host": hote or f"{adresse}:{cls.port}", "Cookie": cls.jeton if jeton is None else jeton}); r = c.getresponse(); o = r.read(); c.close()
        return r.status, json.loads(o) if o[:1] in (b"{", b"[") else o, r.headers.get("Set-Cookie") or ""

    def test_camera(self):
        t = F.Telephone(); self.addCleanup(t.fermer); code, r, _ = self.http("POST", "/api/reseau/ajouter", dict(adresse=f"127.0.0.2:{t.port}", nom="Téléphone du chef")); self.assertEqual((code, r["nom"], r["taille"]), (200, "Téléphone du chef", [640, 480])); cle = f"reseau-{r['id']}"
        def etat(): self.http("GET", f"/api/direct/{cle}.jpg"); return next((c for c in self.http("GET", "/api/etat")[1]["direct"]["cameras"] if c["cle"] == cle and c["etat"] == "direct"), None)
        attendre(etat); d = self.http("GET", f"/api/cameras/{cle}")[1]; self.assertTrue(d["fonctions"]); self.assertIn(["Marque", "Téléphone, IP Webcam"], [list(x) for x in d["resume"]])
        self.assertIn("torch", {x["nom"] for x in self.http("GET", f"/api/cameras/{cle}/fonctions")[1]}); self.assertEqual(self.http("POST", f"/api/cameras/{cle}/fonction", dict(nom="torch", valeur=True))[1], dict(valeur=True)); self.assertEqual(t.v["torch"], "on"); self.assertEqual(B.CONFIG["cameras"][cle]["fonctions"], dict(torch=True))
        self.assertEqual(self.http("POST", f"/api/cameras/{cle}/fonction", dict(nom="a b", valeur=1))[0], 409); self.assertEqual(self.http("GET", f"/api/cameras/{cle}/fonctions", jeton="")[0], 401)
        self.assertEqual(self.http("POST", f"/api/reseau/{r['id']}/retirer", {})[0], 200); self.assertEqual(self.http("GET", "/api/reseau")[1]["cameras"], []); self.assertNotIn(cle, B.CONFIG["cameras"])

    def test_mot_de_passe_cache(self):
        t = F.Telephone("moi", "Secret-9"); self.addCleanup(t.fermer); a = dict(adresse=f"127.0.0.2:{t.port}", utilisateur="moi"); self.assertEqual(self.http("POST", "/api/reseau/ajouter", a | dict(motdepasse="non"))[0], 409); code, r, _ = self.http("POST", "/api/reseau/ajouter", a | dict(motdepasse="Secret-9")); self.assertEqual(code, 200)
        for u in ("/api/reglages", "/api/reseau", "/api/etat"): self.assertNotIn("Secret-9", json.dumps(self.http("GET", u)[1]))
        self.assertEqual(self.http("POST", "/api/reseau/ajouter", a | dict(id=r["id"], nom="Autre nom"))[1]["nom"], "Autre nom")  # changer le nom sans redonner le mot de passe
        self.http("POST", f"/api/reseau/{r['id']}/retirer", {})

    def test_station_ouverte(self):
        """Fermée au départ. Ouverte par l'admin, elle répond sur l'adresse du réseau ; refermée, elle disparaît. Sans compte, on n'entre pas."""
        o = self.s.OUVERTURE; o.regler()
        with self.assertRaises(OSError): socket.create_connection(("127.0.0.3", self.port), 1)
        self.assertEqual(self.http("POST", "/api/reseau/ouvrir", dict(oui=True), jeton="")[0], 401); self.assertEqual(self.http("POST", "/api/reseau/ouvrir", dict(oui=True))[0], 200); o.regler()
        attendre(lambda: o.l["127.0.0.3"][0].started); self.assertEqual(self.http("GET", "/api/session", adresse="127.0.0.3")[0], 200); self.assertEqual(self.http("GET", "/api/etat", adresse="127.0.0.3", jeton="")[0], 401); self.assertEqual(self.http("GET", "/api/etat", adresse="127.0.0.3")[0], 200)
        self.assertEqual(self.http("GET", "/api/session", adresse="127.0.0.3", hote=f"pirate.example:{self.port}")[0], 403)  # un site web piégé ne peut pas se faire passer pour la station
        code, r, _ = self.http("GET", "/api/reseau"); self.assertEqual((r["ouvert"], r["adresses"]), (True, [f"http://127.0.0.3:{self.port}"])); code, svg, _ = self.http("GET", "/api/reseau/qr.svg"); self.assertEqual(code, 200); self.assertIn(b"<svg", svg)
        self.http("POST", "/api/reseau/ouvrir", dict(oui=False)); o.regler(); attendre(lambda: socket.socket().connect_ex(("127.0.0.3", self.port)) != 0)

if __name__ == "__main__": unittest.main()
