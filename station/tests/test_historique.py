"""Effacer l'historique : seulement ce qui est demandé, avec ses fichiers. Le reste ne bouge pas."""
import json, sys, unittest
from tests.outils import nettoyer
import base as B, usine as U

def tearDownModule(): nettoyer()

def compte(b, table): return b.un(f"SELECT count(*) n FROM {table}")["n"]

class Historique(unittest.TestCase):
    def setUp(self):
        b = self.b = B.Base()
        for t in ("alertes", "videos", "controles", "passages", "comptes"): b.ecrire((f"DELETE FROM {t}", ()))
        b.ecrire(("INSERT INTO comptes VALUES ('chef','admin','x',1,'')", ())); self.f = {}
        for k, (jour, vehicule) in enumerate((("2026-01-05", "AAA-1"), ("2026-01-05", "BBB-2"), ("2026-03-01", "AAA-1"), ("2026-03-01", ""))):
            d = B.VIDEOS / jour; d.mkdir(parents=True, exist_ok=True); n = f"{jour}/{k}.jpg"; self.f[k] = [d / f"{k}.jpg", d / f"{k}-1.jpg", d / f"{k}.webm"]
            for f, o in zip(self.f[k], (100, 10, 1000)): f.write_bytes(b"x" * o)
            b.ecrire(("INSERT INTO alertes (heure, image, gros, vehicule, defauts) VALUES (?,?,1,?,'[]')", (jour + " 10:00:00", n, vehicule)), ("INSERT INTO videos (debut, fin, fichier, octets) VALUES (?,?,?,1000)", (jour + " 10:00:00", None if k == 3 else jour + " 10:01:00", f"{jour}/{k}.webm")))
            id = b.ecrire(("INSERT INTO controles (numero, etat, debut, photos) VALUES (?,?,?,1)", (vehicule or "CCC-3", "en cours" if k == 3 else "fini", jour + " 10:00:00"))); d = B.dossier_controle(dict(id=id, debut=jour)); d.mkdir(parents=True, exist_ok=True); (d / "preuve_blanc.jpg").write_bytes(b"x" * 50); self.f[k].append(d)
            b.ecrire(("INSERT INTO passages (vehicule, jour, debut, fin, envoi) VALUES (?,?,?,?,?)", (vehicule, jour, jour + " 10:00:00", None if k == 3 else jour + " 10:01:00", 1 if k == 1 else 0)))

    def tearDown(self): self.b.db.close()

    def test_compter(self):
        """La page annonce ce qui partira : nombre, place et date du plus ancien. Ce qui est en cours n'est pas compté."""
        t = self.b.historique(); self.assertEqual({k: (x["n"], x["choisis"], x["octets"]) for k, x in t.items()}, dict(defauts=(4, 4, 440), videos=(3, 3, 3000), controles=(3, 3, 150), production=(2, 2, 0))); self.assertEqual(t["defauts"]["depuis"][:10], "2026-01-05")
        t = self.b.historique("2026-02-01"); self.assertEqual({k: (x["n"], x["choisis"], x["octets_choisis"]) for k, x in t.items()}, dict(defauts=(4, 2, 220), videos=(3, 2, 2000), controles=(3, 2, 100), production=(2, 1, 0)))

    def test_tout(self):
        """Tout effacer : les lignes et les fichiers. Restent la vidéo et le contrôle en cours, le résultat qui attend de partir à l'usine, et les comptes."""
        n, restes = self.b.effacer_historique(list(self.b.GARDE)); self.assertEqual((n, restes), (dict(defauts=4, videos=3, controles=3, production=2), 0)); self.assertEqual([compte(self.b, t) for t in ("alertes", "videos", "controles", "passages", "comptes")], [0, 1, 1, 2, 1])
        for k in range(3): self.assertFalse(any(f.exists() for f in self.f[k]), self.f[k])
        self.assertEqual([f.exists() for f in self.f[3]], [False, False, True, True]); self.assertFalse((B.VIDEOS / "2026-01-05").exists()); self.assertEqual(self.b.effacer_historique(["defauts"]), (dict(defauts=0), 0))

    def test_ancien_ou_un_vehicule(self):
        n, _ = self.b.effacer_historique(["defauts"], avant="2026-02-01"); self.assertEqual(n, dict(defauts=2)); self.assertEqual([self.f[k][0].exists() for k in range(4)], [False, False, True, True]); self.assertTrue(self.f[0][2].exists()); self.assertEqual(compte(self.b, "videos"), 4)
        n, _ = self.b.effacer_historique(["defauts"], vehicule=""); self.assertEqual(n, dict(defauts=1)); self.assertEqual([x["vehicule"] for x in self.b.lire("SELECT vehicule FROM alertes")], ["AAA-1"])
        n, _ = self.b.effacer_historique(["defauts", "videos"], vehicule="AAA-1"); self.assertEqual(n, dict(defauts=1, videos=0)); self.assertEqual(compte(self.b, "videos"), 4)  # une vidéo n'appartient pas à un seul véhicule

    @unittest.skipUnless(sys.platform == "win32", "sous Linux, un fichier ouvert s'efface")
    def test_fichier_ouvert(self):
        """Une vidéo en lecture ne part pas : elle garde sa ligne, et la page le dit."""
        with open(self.f[0][2], "rb"): self.assertEqual(self.b.effacer_historique(["videos"]), (dict(videos=2), 1))
        self.assertEqual(compte(self.b, "videos"), 2); self.assertEqual(self.b.effacer_historique(["videos"]), (dict(videos=1), 0))

    def test_alerte_de_la_ligne(self):
        """L'alerte « même défaut » disparaît avec les passages effacés."""
        j, e = U.equipe(__import__("datetime").datetime.now()); d = json.dumps([dict(type="rayure", photo=1)])
        for k in range(3): self.b.ecrire(("INSERT INTO passages (vehicule, jour, debut, fin, resultat, defauts, simulation) VALUES (?,?,?,?,?,?,1)", (f"V-{k}", j, B.maintenant(), B.maintenant(), U.DEFAUT, d)))
        l = U.Ligne(self.b, lambda x: None); self.assertEqual(l.etat()["repete"], dict(type="rayure", nombre=3)); self.b.effacer_historique(["production"]); l.relire(); self.assertIsNone(l.etat()["repete"])

if __name__ == "__main__": unittest.main()
