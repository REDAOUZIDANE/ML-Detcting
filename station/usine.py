"""La station dans la ligne de production : un passage par véhicule, les chiffres du jour, et l'envoi des résultats au logiciel de l'usine (MES).
Un résultat n'est jamais OK : le direct montre ce qu'il voit, l'inspecteur décide."""
import hashlib, hmac, json, secrets, threading, time, urllib.error, urllib.request
from datetime import datetime, timedelta
from pathlib import Path
import base as B
from base import CONFIG, Refus

DEFAUT, RIEN, INCOMPLET = "DEFAUT", "RIEN_VU", "INCOMPLET"
ANALYSES = 3  # recherches au minimum pour pouvoir dire « rien vu »

def equipes(): return sorted((x[-5:], x[:-6]) for x in CONFIG["usine_equipes"])

def equipe(t):
    """(jour de production, nom de l'équipe). Le jour commence avec la première équipe : la nuit reste avec la veille."""
    l = equipes()
    if not l: return f"{t:%Y-%m-%d}", ""
    h = f"{t:%H:%M}"; return f"{t - timedelta(days=h < l[0][0]):%Y-%m-%d}", next((n for d, n in reversed(l) if d <= h), l[-1][1])

def fiche(p):
    """Ce que reçoit le logiciel de l'usine."""
    d = json.loads(p["defauts"]); return dict(version=1, station=CONFIG["nom"], passage=p["id"], vehicule=p["vehicule"], jour=p["jour"], equipe=p["equipe"], debut=p["debut"], fin=p["fin"], duree_s=p["duree"], resultat=p["resultat"], nombre_defauts=len(d), defauts=d, analyses=p["analyses"], simulation=bool(p["simulation"]), correction=bool(p["correction"]), decision_finale=False)

# ---------- clé donnée aux machines de l'usine ----------
def nouvelle_cle():
    """Montrée une seule fois : la station garde seulement son empreinte."""
    c = secrets.token_urlsafe(32); B.ecrire_config(usine_cle=hashlib.sha256(c.encode()).hexdigest()); return c

def cle_juste(c): return bool(CONFIG["usine_cle"]) and hmac.compare_digest(hashlib.sha256((c or "").encode()).hexdigest(), CONFIG["usine_cle"])

# ---------- envoi ----------
class SansDetour(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, *a): return None  # les résultats vont à l'adresse écrite, jamais ailleurs

def envoyer(o):
    """Vers le dossier partagé et vers l'adresse du logiciel. Une erreur ici : tout sera renvoyé plus tard."""
    if d := CONFIG["usine_dossier"]:
        if not Path(d).is_dir(): raise Refus("Dossier de l'usine introuvable")
        nom = f"essai-{time.time_ns()}" if o.get("essai") else f"{o['jour']}-{o['vehicule']}-{o['passage']}"
        try: B.ecrire(Path(d) / f"{nom}.json", json.dumps(o, ensure_ascii=False, indent=1).encode())
        except OSError: raise Refus("Dossier de l'usine : écriture impossible")
    if u := CONFIG["usine_url"]:
        t = {"Content-Type": "application/json", "User-Agent": "VisioCaisse"} | ({"Authorization": "Bearer " + CONFIG["usine_jeton"]} if CONFIG["usine_jeton"] else {})
        try: urllib.request.build_opener(SansDetour).open(urllib.request.Request(u, json.dumps(o, ensure_ascii=False).encode(), t, method="POST"), timeout=6).close()
        except urllib.error.HTTPError as e: raise Refus(f"Le logiciel de l'usine refuse : erreur {e.code}")
        except OSError: raise Refus("Le logiciel de l'usine ne répond pas")

def branchee(): return bool(CONFIG["usine_url"] or CONFIG["usine_dossier"])

class Ligne:
    """Un passage commence avec le badge d'un véhicule. Il finit avec le badge suivant, STOP, ou un ordre de l'usine."""
    def __init__(self, base, dire):
        self.base, self.dire, self.p, self.verrou, self.signal, self.panne = base, dire, None, threading.RLock(), threading.Event(), ""
        for p in base.lire("SELECT id, defauts FROM passages WHERE fin IS NULL"):  # coupure de courant : jamais « rien vu »
            base.ecrire(("UPDATE passages SET fin=debut, resultat=?, envoi=? WHERE id=?", (DEFAUT if p["defauts"] != "[]" else INCOMPLET, int(branchee()), p["id"])))
        self.repete = self._repete(); threading.Thread(target=self._envois, daemon=True).start()

    def ouvrir(self, vehicule, simulation=False):
        with self.verrou:
            self.fermer(); t = datetime.now(); j, e = equipe(t)
            id = self.base.ecrire(("INSERT INTO passages (vehicule, jour, equipe, debut, simulation) VALUES (?,?,?,?,?)", (vehicule, j, e, t.isoformat(" ", "seconds"), int(simulation))))
            self.p = dict(id=id, vehicule=vehicule, debut=t.isoformat(" ", "seconds"), t0=time.time(), analyses=0, defauts=[])

    def analyse(self, vehicule):
        with self.verrou:
            if self.p and self.p["vehicule"] == vehicule: self.p["analyses"] += 1

    def ajouter(self, vehicule, defauts, photo):
        """Écrit tout de suite : une coupure de courant ne perd pas un défaut."""
        with self.verrou:
            if not self.p or self.p["vehicule"] != vehicule: return
            self.p["defauts"] += [dict(type=d["type"], confiance=d["ia"], heure=B.maintenant(), photo=photo) for d in defauts]
            self.base.ecrire(("UPDATE passages SET defauts=? WHERE id=?", (json.dumps(self.p["defauts"]), self.p["id"])))

    def fermer(self):
        """Renvoie le passage fini, ou rien."""
        with self.verrou:
            p, self.p = self.p, None
            if not p: return None
            r = DEFAUT if p["defauts"] else RIEN if p["analyses"] >= ANALYSES else INCOMPLET
            self.base.ecrire(("UPDATE passages SET fin=?, duree=?, analyses=?, resultat=?, envoi=? WHERE id=?", (B.maintenant(), round(time.time() - p["t0"], 1), p["analyses"], r, int(branchee()), p["id"])))
            self.dire(f"{p['vehicule']} : " + {DEFAUT: f"{len(p['defauts'])} défaut{'s' * (len(p['defauts']) > 1)}", RIEN: "aucun défaut vu", INCOMPLET: "pas assez regardé"}[r])
            avant, self.repete = self.repete, self._repete()
            if self.repete and (not avant or avant["type"] != self.repete["type"]): self.dire(f"ALERTE : {self.repete['nombre']} véhicules de suite avec le même défaut ({self.repete['type']}). Vérifier la ligne")
            self.signal.set(); return self.base.un("SELECT * FROM passages WHERE id=?", p["id"])

    def corriger(self, photo):
        """L'admin a effacé une fausse alarme : le passage est recompté, puis renvoyé à l'usine."""
        with self.verrou:
            if self.p: self.p["defauts"] = [d for d in self.p["defauts"] if d["photo"] != photo]
            for p in self.base.lire("SELECT id, defauts, resultat, analyses, fin FROM passages WHERE defauts LIKE ?", f'%"photo": {int(photo)}}}%'):
                d = [d for d in json.loads(p["defauts"]) if d["photo"] != photo]; r = None if p["fin"] is None else DEFAUT if d else RIEN if p["analyses"] >= ANALYSES else INCOMPLET
                self.base.ecrire(("UPDATE passages SET defauts=?, resultat=?, correction=1, envoi=? WHERE id=?", (json.dumps(d), r, int(bool(r) and branchee()), p["id"])))
            self.repete = self._repete(); self.signal.set()

    def relire(self):
        """Des passages ont été effacés : l'alerte « même défaut » est recomptée."""
        with self.verrou: self.repete = self._repete()

    def _repete(self):
        """Le même défaut sur plusieurs véhicules de suite : la cause est sans doute dans la ligne."""
        n = CONFIG["usine_alerte"]; self.essai = CONFIG["camera"] == "simulation"
        if not n: return None
        l = [{d["type"] for d in json.loads(p["defauts"])} for p in self.base.lire("SELECT defauts FROM passages WHERE jour=? AND simulation=? AND resultat IN (?,?) ORDER BY id DESC LIMIT 60", equipe(datetime.now())[0], int(self.essai), DEFAUT, RIEN)]
        suites = {t: next((k for k, x in enumerate(l) if t not in x), len(l)) for t in (sorted(l[0]) if l else ())}
        t = max(suites, key=suites.get, default=None); return dict(type=t, nombre=suites[t]) if t and suites[t] >= n else None

    def _envois(self):
        """Dans l'ordre, et sans rien perdre : réseau coupé, les résultats attendent dans la base."""
        attente = 1
        while True:
            self.signal.wait(attente if self.panne else 20); self.signal.clear()
            try:
                while branchee() and (l := self.base.lire("SELECT * FROM passages WHERE envoi=1 ORDER BY id LIMIT 20")):
                    for p in l:
                        envoyer(fiche(p))
                        self.base.ecrire(("UPDATE passages SET envoi=2 WHERE id=? AND defauts=? AND resultat=?", (p["id"], p["defauts"], p["resultat"])))  # corrigé pendant l'envoi : il repart
                    if self.panne: self.dire("Usine : les envois ont repris")
                    self.panne, attente = "", 1
            except Exception as e:
                m = str(e) if isinstance(e, Refus) else f"Envoi impossible : {type(e).__name__}"
                if m != self.panne: self.dire(f"Usine : {m}. Les résultats attendent, ils partiront tout seuls")
                self.panne, attente = m, min(60, attente * 2)

    def etat(self):
        p = self.p; s = lambda t: datetime.fromisoformat(t)
        if self.essai != (CONFIG["camera"] == "simulation"): self.repete = self._repete()  # la vidéo d'essai ne compte pas pour la vraie ligne
        return dict(passage=p and dict(vehicule=p["vehicule"], depuis=p["debut"], defauts=len(p["defauts"]), quand=[[int((s(d["heure"]) - s(p["debut"])).total_seconds()), d["type"]] for d in list(p["defauts"])[-60:]]), cadence_s=CONFIG["usine_cadence_s"], repete=self.repete, panne=self.panne if branchee() else "")

# ---------- chiffres ----------
def premiers(l):
    """Chaque véhicule compte une fois par jour, à son premier passage. Un retour après retouche ne change pas les chiffres."""
    o = {}
    for p in l: o.setdefault((p["jour"], p["vehicule"]), p)
    return list(o.values())

def compter(l):
    d = [p["duree"] for p in l if p["duree"]]; return dict(vehicules=len(l), avec=sum(p["resultat"] == DEFAUT for p in l), sans=sum(p["resultat"] == RIEN for p in l), incomplets=sum(p["resultat"] == INCOMPLET for p in l), duree=round(sum(d) / len(d)) if d else None)

def bilan(base, jour=""):
    """Une journée de production."""
    auj = equipe(datetime.now())[0]; jour = jour or auj; tous = base.lire("SELECT * FROM passages WHERE jour=? AND fin IS NOT NULL ORDER BY id", jour); l = premiers(tous); types, heures = {}, {}
    for p in l:
        for t in {d["type"] for d in json.loads(p["defauts"])}: types[t] = types.get(t, 0) + 1
        heures.setdefault(p["debut"][:13], []).append(p)
    if heures:  # les heures sans véhicule se voient aussi
        a, b = (datetime.fromisoformat(x + ":00") for x in (min(heures), max(heures))); heures = {(k := f"{a + timedelta(hours=n):%Y-%m-%d %H}"): heures.get(k, []) for n in range(int((b - a).total_seconds() // 3600) + 1)}
    avant = f"{datetime.fromisoformat(jour) - timedelta(days=13):%Y-%m-%d}"; jours = {}
    for p in premiers(base.lire("SELECT jour, vehicule, resultat, duree FROM passages WHERE jour BETWEEN ? AND ? AND fin IS NOT NULL ORDER BY id", avant, jour)): jours.setdefault(p["jour"], []).append(p)
    ordre = [n for _, n in equipes()]; noms = sorted({p["equipe"] for p in l}, key=lambda n: ordre.index(n) if n in ordre else 99)
    return dict(jour=jour, aujourdhui=auj, **compter(l), repasses=len(tous) - len(l), types=sorted(types.items(), key=lambda x: -x[1]), simulation=any(p["simulation"] for p in tous), cadence_s=CONFIG["usine_cadence_s"],
                heures=[dict(nom=k[11:13] + " h", **compter(v)) for k, v in heures.items()], equipes=[dict(nom=n or "Sans équipe", **compter([p for p in l if p["equipe"] == n])) for n in noms], jours=[dict(nom=f"{k[8:]}/{k[5:7]}", jour=k, **compter(v)) for k, v in sorted(jours.items())],
                derniers=[{k: p[k] for k in ("id", "vehicule", "debut", "duree", "resultat", "envoi", "equipe")} | dict(types=sorted({d["type"] for d in json.loads(p["defauts"])}), defauts=len(json.loads(p["defauts"]))) for p in reversed(tous[-200:])],
                attente=base.un("SELECT count(*) n FROM passages WHERE envoi=1")["n"])
