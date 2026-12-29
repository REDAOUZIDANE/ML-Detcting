"""Réglages, base de données, photos et sauvegarde. Tout est écrit complètement, ou pas du tout.

Sauver    : python base.py sauver /media/moi/MA-CLE
Restaurer : python base.py restaurer /media/moi/MA-CLE/station-caisse-2026-01-31-18h00.tar.gz"""
import hashlib, io, json, os, re, shutil, sqlite3, sys, tarfile, tempfile, threading, time
from datetime import datetime, timedelta
from pathlib import Path

DOSSIER = Path(os.environ.get("STATION_DOSSIER") or Path(__file__).resolve().parent)
DONNEES, FICHIER_CONFIG = DOSSIER / "donnees", DOSSIER / "config.json"
BONNES, REFERENCES, CONTROLES = DONNEES / "bonnes", DONNEES / "references", DONNEES / "controles"
VIDEOS = DONNEES / "videos"
DECISIONS = ("OK", "A VERIFIER", "NON OK")

class Refus(ValueError):
    """Message clair pour l'opérateur."""

def maintenant():
    return datetime.now().isoformat(" ", "seconds")

# ---------- réglages ----------
DEFAUT = json.loads((Path(__file__).resolve().parent / "config.json").read_text(encoding="utf-8"))
NOUVEAUX = dict(nom="VisioCaisse", eclairage="ecran", badge="bdg", camera_auto=True, cameras={}, choix=[], tour_s=0, rayon_m=2.4, demarrage_auto=False, video_images_s=8, video_go=50, usine_cadence_s=0, usine_alerte=3, usine_equipes=["Matin 05:00", "Après-midi 13:00", "Nuit 21:00"], usine_url="", usine_jeton="", usine_dossier="", usine_cle="", simulation_video=False, essai_retour=[], cameras_reseau=[], reseau_ouvert=False)  # absents des anciens config.json
CONFIG = NOUVEAUX | DEFAUT
if FICHIER_CONFIG.exists():
    CONFIG |= json.loads(FICHIER_CONFIG.read_text(encoding="utf-8"))
PRETE = {}  # le port habituel est pris par un autre logiciel : VisioCaisse.exe en prête un, jamais écrit dans config.json
if os.environ.get("STATION_PORT", "").isdigit(): PRETE["port"], CONFIG["port"] = CONFIG["port"], int(os.environ["STATION_PORT"])
BORNES = dict(exposition_us=(20, 1000000), mm_par_pixel=(.005, 5), distance_m=(.05, 50), distance_lumiere_m=(.05, 50), pas_bandes_px=(8, 800),
              attente_lumiere_s=(.2, 20), conservation_jours=(1, 3650), disque_alerte_go=(1, 5000), disque_minimum_go=(1, 1000), video_images_s=(1, 25), video_go=(1, 5000), tour_s=(0, 600), rayon_m=(.02, 10), usine_cadence_s=(0, 3600), usine_alerte=(0, 50))
CAMERA_BORNES = dict(zoom=(1, 8), centre_x=(0, 1), centre_y=(0, 1), largeur=(160, 16384), hauteur=(120, 16384), moyenne=(1, 32)) | {k: (-1e7, 1e7) for k in ("exposition", "gain", "luminosite", "contraste", "saturation", "nettete", "gamma", "focus", "blancs", "zoom_optique", "panoramique", "inclinaison")}

CAMERA_AUTRES = ("teinte", "contrejour", "roulis", "iris", "scintillement", "priorite", "hdr", "stabilisation", "torche", "compression", "nuit", "infrarouge")

def regler_camera(cle, nouveau):
    """Réglages d'une caméra. None = automatique. Renvoie tous les réglages choisis."""
    if not re.fullmatch(r"[a-z]+(-[\w.-]{1,60})?", cle): raise Refus("Caméra inconnue")
    r = dict(CONFIG["cameras"].get(cle, {}))
    for k, v in nouveau.items():
        if k in CAMERA_BORNES:
            a, b = CAMERA_BORNES[k]
            if v is not None and (isinstance(v, bool) or not isinstance(v, (int, float)) or not a <= v <= b): raise Refus(f"{k} : un nombre entre {a} et {b}")
        elif k == "rotation":
            if v not in (0, 90, 180, 270): raise Refus("Rotation : 0, 90, 180 ou 270")
        elif k == "lumiere":
            if v not in ("uv", "blanche", None): raise Refus("Lumière : blanche ou uv")
            v = "uv" if v == "uv" else None
        elif k in ("miroir", "actif", "petits"): v = bool(v)
        elif k in ("profondeur", "polarise"): v = bool(v) or None
        elif k in CAMERA_AUTRES:  # la caméra dit elle-même ses limites : le pilote y ramène la valeur
            if v is not None and (isinstance(v, bool) or not isinstance(v, (int, float)) or not -1e7 <= v <= 1e7): raise Refus(f"{k} : un nombre")
        elif k == "fonctions":
            if v is not None and (not isinstance(v, dict) or len(v) > 300 or not all(re.fullmatch(r"[\w.=| :/+-]{1,300}", a) and isinstance(b, (str, int, float, bool)) and len(str(b)) <= 200 for a, b in v.items())): raise Refus("Fonctions de la caméra incorrectes")
            v = v or None
        elif k == "zone":
            if v is not None:
                if not isinstance(v, list) or len(v) != 4 or any(isinstance(x, bool) or not isinstance(x, (int, float)) or not 0 <= x <= 1 for x in v) or min(v[2] - v[0], v[3] - v[1]) < .1: raise Refus("Cadre de recherche : au moins un dixième de l'image")
                v = [round(float(x), 4) for x in v]
        elif k == "nom": v = str(v).strip()[:30] or None
        else: raise Refus(f"Réglage inconnu : {k}")
        r[k] = v
    r = {k: v for k, v in r.items() if v is not None}
    with VERROU_CONFIG: ecrire_config(cameras=CONFIG["cameras"] | {cle: r})
    return r

VERROU_CONFIG = threading.RLock()  # deux clics en même temps : un seul écrit à la fois

def ecrire_config(**c):
    with VERROU_CONFIG: ecrire(FICHIER_CONFIG, json.dumps(CONFIG | PRETE | c, ensure_ascii=False, indent=2).encode()); CONFIG.update(c)

def regler(nouveau):
    """Vérifie puis enregistre les réglages. L'adresse d'écoute et le port se changent seulement dans config.json."""
    c = {}
    for k, v in nouveau.items():
        if k in BORNES:
            a, b = BORNES[k]
            if isinstance(v, bool) or not isinstance(v, (int, float)) or not a <= v <= b:
                raise Refus(f"{k} : écrire un nombre entre {a} et {b}")
        elif k in ("modeles", "couleurs", "zones"):
            if not isinstance(v, list) or not v or len(set(v)) != len(v) or not all(isinstance(x, str) and re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9 -]{0,29}", x) for x in v):
                raise Refus(f"{k} : une liste de noms différents, lettres sans accent, chiffres, espaces ou tirets")
        elif k == "camera":
            if v not in ("simulation", "basler", "gentl", "genicam", "usb", "reseau", "telephone"):
                raise Refus("Type de caméra inconnu")
        elif k == "telephone_url":
            if not re.fullmatch(r"https?://[A-Za-z0-9.-]+(:\d{1,5})?/[^\s@]*", v):
                raise Refus("Adresse du téléphone : écrire par exemple http://192.168.1.50:8080/photo.jpg")
        elif k == "eclairage":
            if v not in ("ecran", "lampes"):
                raise Refus("Éclairage inconnu")
        elif k == "badge":
            if v not in ("bdg", "tous"):
                raise Refus("Badge inconnu")
        elif k == "nom":
            if not isinstance(v, str) or not 2 <= len(v.strip()) <= 30:
                raise Refus("Nom du programme : 2 à 30 caractères")
            v = v.strip()
        elif k in ("camera_id", "objectif", "lumiere"):
            if not isinstance(v, str) or len(v) > 60:
                raise Refus(f"{k} : 60 caractères au maximum")
        elif k in ("simulation_24mpx", "simulation_video", "camera_auto", "demarrage_auto"):
            v = bool(v)
        elif k == "usine_equipes":
            if not isinstance(v, list) or len(v) > 8 or not all(isinstance(x, str) and re.fullmatch(r"\S.{0,19} ([01]\d|2[0-3]):[0-5]\d", x) for x in v) or len({x[-5:] for x in v}) != len(v): raise Refus("Équipes : un nom puis une heure par ligne, par exemple Matin 05:00")
        elif k == "usine_url":
            if v and not re.fullmatch(r"https?://[A-Za-z0-9.-]+(:\d{1,5})?(/[^\s@]*)?", str(v)): raise Refus("Adresse du logiciel de l'usine : écrire par exemple http://192.168.1.20:8000/resultats")
        elif k == "usine_dossier":
            if v and not (Path(str(v)).is_absolute() and Path(str(v)).is_dir()): raise Refus("Dossier de l'usine introuvable : écrire le chemin complet d'un dossier qui existe")
        elif k == "usine_jeton":
            if not isinstance(v, str) or not re.fullmatch(r"[\x21-\x7e]{0,500}", v): raise Refus("Mot de passe de l'usine : lettres sans accent et chiffres, sans espace")
        else:
            raise Refus(f"Réglage inconnu : {k}")
        c[k] = v
    ecrire_config(**c)

# ---------- fichiers ----------
def ecrire(f, octets):
    """Fichier temporaire, écriture forcée sur le disque, puis remplacement en une fois."""
    t = f.with_name(f.name + ".tmp")
    with open(t, "wb") as s:
        s.write(octets); s.flush(); os.fsync(s.fileno())
    os.replace(t, f)

def libre_go():
    return shutil.disk_usage(DONNEES).free / 1e9

def verifier_place():
    if libre_go() < CONFIG["disque_minimum_go"]:
        raise Refus(f"Disque plein : {libre_go():.1f} Go libres. Libérer de la place avant de continuer".replace(".", ",", 1))

def numero(x):
    x = x.strip().upper()
    if not re.fullmatch(r"[A-Z0-9][A-Z0-9-]{2,19}", x):
        raise Refus("Numéro de voiture : 3 à 20 lettres sans accent, chiffres ou tirets")
    return x

def cle(modele, couleur, zone, camera):
    """Une référence par modèle, couleur, zone et caméra. Sert aussi de chemin de dossier."""
    for v, liste in ((modele, "modeles"), (couleur, "couleurs"), (zone, "zones")):
        if v not in CONFIG[liste]:
            raise Refus("Choisir le modèle, la couleur et la zone dans les listes")
    return "/".join(re.sub(r"[^A-Za-z0-9-]", "_", x) for x in (modele, couleur, zone, camera))

# ---------- base de données ----------
SCHEMA = """
CREATE TABLE IF NOT EXISTS comptes (nom TEXT PRIMARY KEY, role TEXT NOT NULL, secret TEXT NOT NULL, actif INTEGER DEFAULT 1, cree TEXT);
CREATE TABLE IF NOT EXISTS sessions (jeton TEXT PRIMARY KEY, nom TEXT NOT NULL, expire REAL NOT NULL);
CREATE TABLE IF NOT EXISTS bonnes (id INTEGER PRIMARY KEY, cle TEXT, numero TEXT, empreinte TEXT, heure TEXT, par TEXT, actif INTEGER DEFAULT 1);
CREATE TABLE IF NOT EXISTS refs (id INTEGER PRIMARY KEY, cle TEXT, version INTEGER, empreinte TEXT, voitures INTEGER, couverture REAL, heure TEXT, par TEXT, active INTEGER, UNIQUE (cle, version));
CREATE TABLE IF NOT EXISTS controles (id INTEGER PRIMARY KEY, numero TEXT, modele TEXT, couleur TEXT, zone TEXT, camera TEXT, version INTEGER, simulation INTEGER,
  etat TEXT, decision TEXT, raisons TEXT DEFAULT '[]', defauts TEXT DEFAULT '[]', mesures TEXT DEFAULT '{}', operateur TEXT, debut TEXT, fin TEXT,
  avis TEXT, inspecteur TEXT, remarque TEXT, avis_heure TEXT, photos INTEGER DEFAULT 0);
CREATE TABLE IF NOT EXISTS videos (id INTEGER PRIMARY KEY, camera TEXT, nom TEXT, fichier TEXT, debut TEXT, fin TEXT, images INTEGER DEFAULT 0, octets INTEGER DEFAULT 0, simulation INTEGER);
CREATE TABLE IF NOT EXISTS alertes (id INTEGER PRIMARY KEY, video INTEGER, camera TEXT, nom TEXT, heure TEXT, instant REAL, defauts TEXT, image TEXT, simulation INTEGER, vehicule TEXT DEFAULT '', gros INTEGER DEFAULT 0);
CREATE INDEX IF NOT EXISTS alertes_heure ON alertes (heure);
CREATE TABLE IF NOT EXISTS passages (id INTEGER PRIMARY KEY, vehicule TEXT, jour TEXT, equipe TEXT DEFAULT '', debut TEXT, fin TEXT, duree REAL, analyses INTEGER DEFAULT 0, resultat TEXT, defauts TEXT DEFAULT '[]', simulation INTEGER DEFAULT 0, correction INTEGER DEFAULT 0, envoi INTEGER DEFAULT 0);
CREATE INDEX IF NOT EXISTS passages_jour ON passages (jour, id);
CREATE INDEX IF NOT EXISTS passages_vehicule ON passages (vehicule, id);
CREATE INDEX IF NOT EXISTS passages_envoi ON passages (id) WHERE envoi=1;
CREATE TABLE IF NOT EXISTS photos_ia (id INTEGER PRIMARY KEY, nom TEXT, somme TEXT UNIQUE, largeur INTEGER, hauteur INTEGER, sans_defaut INTEGER DEFAULT 0, cadres TEXT DEFAULT '[]', par TEXT, heure TEXT);
CREATE INDEX IF NOT EXISTS par_numero ON controles (numero, id);
CREATE INDEX IF NOT EXISTS par_date ON controles (debut);"""

class Base:
    def __init__(self):
        for d in (BONNES, REFERENCES, CONTROLES, VIDEOS):
            d.mkdir(parents=True, exist_ok=True)
        self.verrou = threading.RLock()
        self.db = sqlite3.connect(DONNEES / "station.db", check_same_thread=False)
        self.db.row_factory = sqlite3.Row
        self.db.execute("PRAGMA journal_mode=WAL"); self.db.execute("PRAGMA synchronous=FULL")  # résiste à une coupure de courant
        self.db.executescript(SCHEMA)
        la = {x["name"] for x in self.db.execute("PRAGMA table_info(alertes)")}
        with self.db:
            for n, t in (("vehicule", "TEXT DEFAULT ''"), ("gros", "INTEGER DEFAULT 0")):  # base d'une ancienne version
                if n not in la: self.db.execute(f"ALTER TABLE alertes ADD COLUMN {n} {t}")
            self.db.execute("CREATE INDEX IF NOT EXISTS alertes_vehicule ON alertes (vehicule, id)")
        with self.db: self.db.execute("UPDATE comptes SET role='utilisateur' WHERE role IN ('operateur', 'qualite')")  # anciens rôles : lecture seule

    def lire(self, sql, *a):
        with self.verrou:
            return [dict(l) for l in self.db.execute(sql, a).fetchall()]

    def un(self, sql, *a):
        return next(iter(self.lire(sql, *a)), None)

    def ecrire(self, *ordres):
        """Plusieurs ordres (sql, valeurs) : tous, ou aucun."""
        with self.verrou, self.db:
            for sql, v in ordres:
                r = self.db.execute(sql, v)
            return r.lastrowid

    def reparer(self):
        """Au démarrage : un contrôle coupé par un arrêt n'est jamais OK."""
        for d in [*CONTROLES.glob("*/*.tmp"), *BONNES.glob("*/*/*/*/*.tmp")]:
            shutil.rmtree(d, ignore_errors=True)
        for f in REFERENCES.rglob("*.tmp"):
            f.unlink()
        self.ecrire(("UPDATE controles SET etat='fini', decision='A VERIFIER', fin=?, raisons=? WHERE etat='en cours'",
                     (maintenant(), json.dumps(["Contrôle interrompu par un arrêt de la station : à refaire"], ensure_ascii=False))),
                    ("DELETE FROM sessions WHERE expire<?", (time.time(),)))
        for x in self.lire("SELECT * FROM videos WHERE fin IS NULL"):  # vidéo coupée par un arrêt brutal : ce qui est écrit reste lisible
            f = VIDEOS / x["fichier"]; n = f.stat().st_size if f.is_file() else 0
            if n > 1000: self.ecrire(("UPDATE videos SET fin=?, octets=? WHERE id=?", (f"{datetime.fromtimestamp(f.stat().st_mtime):%Y-%m-%d %H:%M:%S}", n, x["id"])))
            else: f.unlink(missing_ok=True); self.ecrire(("DELETE FROM videos WHERE id=?", (x["id"],)))

    def controle(self, id):
        c = self.un("SELECT * FROM controles WHERE id=?", id)
        return ouvrir(c) if c else None

    def reference(self, k):
        return self.un("SELECT * FROM refs WHERE cle=? AND active=1", k)

    def effacer_photos(self, a):
        for f in photos_defaut(a): f.unlink(missing_ok=True)
        self.ecrire(("UPDATE alertes SET image='', gros=0 WHERE id=?", (a["id"],)))

    # ce que l'admin peut effacer : la table, sa date, ce qui est fini (le reste est en cours et ne part pas), et la colonne du véhicule
    GARDE = dict(defauts=("alertes", "heure", "1", "vehicule"), videos=("videos", "debut", "fin IS NOT NULL", "NULL"), controles=("controles", "debut", "etat='fini'", "numero"), production=("passages", "debut", "fin IS NOT NULL AND envoi<>1", "vehicule"))

    def historique(self, avant=""):
        """Ce que la station garde : nombre, octets, date du plus ancien. avant (AAAA-MM-JJ) : ce qui partirait en effaçant seulement ce qui est plus vieux que ce jour."""
        poids = lambda d: sum(f.stat().st_size for f in d.iterdir() if f.is_file()) if d.is_dir() else 0; o = {}
        tailles = dict(defauts=[(d.name, sum(f.stat().st_size for f in d.glob("*.jpg"))) for d in VIDEOS.glob("*") if d.is_dir()], videos=[(v["debut"], v["octets"]) for v in self.lire("SELECT debut, octets FROM videos WHERE fin IS NOT NULL")], controles=[(c["debut"], poids(dossier_controle(c))) for c in self.lire("SELECT id, debut FROM controles WHERE photos=1 AND etat='fini'")], production=[])
        for k, (table, date, fini, _) in self.GARDE.items():
            tout, choisis = (self.un(f"SELECT count(*) n, min({date}) depuis FROM {table} WHERE {fini} AND (?='' OR {date}<?)", a, a) for a in ("", avant))
            o[k] = dict(n=tout["n"], depuis=tout["depuis"], octets=sum(x for _, x in tailles[k]), choisis=choisis["n"], octets_choisis=sum(x for j, x in tailles[k] if not avant or j < avant))
        return o

    def effacer_historique(self, quoi, avant="", vehicule=None):
        """Efface pour toujours, à la demande de l'admin. avant (AAAA-MM-JJ) : seulement ce qui est plus vieux ; vide : tout. vehicule : seulement le sien.
        Restent toujours : ce qui est en cours, les résultats qui attendent de partir à l'usine, les comptes, les réglages, l'apprentissage et l'IA. Renvoie (nombre effacé par sorte, nombre de fichiers ouverts qui n'ont pas pu partir)."""
        n, restes = {}, 0
        for k in quoi:
            table, date, fini, col = self.GARDE[k]; faits = []
            for x in self.lire(f"SELECT * FROM {table} WHERE {fini} AND (?='' OR {date}<?) AND (? IS NULL OR {col}=?)", avant, avant, vehicule, vehicule):
                try:  # les fichiers d'abord : une coupure de courant ne laisse pas un fichier perdu que personne n'efface
                    if k == "defauts" and x["image"]: [f.unlink(missing_ok=True) for f in photos_defaut(x)]
                    elif k == "videos": (VIDEOS / x["fichier"]).unlink(missing_ok=True)
                    elif k == "controles" and (d := dossier_controle(x)).is_dir(): shutil.rmtree(d)
                    faits.append((x["id"],))
                except OSError: restes += 1  # Windows : une vidéo en lecture dans une page ne s'efface pas, elle garde sa ligne
            with self.verrou, self.db: self.db.executemany(f"DELETE FROM {table} WHERE id=?", faits)
            n[k] = len(faits)
        for d in [*VIDEOS.glob("*"), *CONTROLES.glob("*")]:
            try: d.rmdir()  # seulement un dossier vide
            except OSError: pass
        with self.verrou:
            try: self.db.execute("VACUUM"); self.db.execute("PRAGMA wal_checkpoint(TRUNCATE)").fetchall()  # la place est rendue au disque
            except sqlite3.OperationalError: pass
        return n, restes

    def purger(self):
        """Efface les photos trop anciennes. Les résultats restent dans l'historique."""
        limite = (datetime.now() - timedelta(days=CONFIG["conservation_jours"])).isoformat(" ", "seconds")
        l = self.lire("SELECT id, debut FROM controles WHERE photos=1 AND debut<?", limite)
        for c in l:
            shutil.rmtree(dossier_controle(c), ignore_errors=True)
            self.ecrire(("UPDATE controles SET photos=0 WHERE id=?", (c["id"],)))
        for a in self.lire("SELECT id, image, gros FROM alertes WHERE image<>'' AND heure<?", limite): self.effacer_photos(a)  # photos de défauts : par durée seulement, une vidéo effacée ne les emporte pas
        # vidéos : les plus anciennes partent d'abord, par durée puis par place
        v = self.lire("SELECT * FROM videos WHERE fin IS NOT NULL ORDER BY id"); place = sum(x["octets"] for x in v)
        for x in v:
            if x["debut"] >= limite and place <= CONFIG["video_go"] * 1e9 and libre_go() > CONFIG["disque_minimum_go"] + 1: break
            (VIDEOS / x["fichier"]).unlink(missing_ok=True); place -= x["octets"]; self.ecrire(("DELETE FROM videos WHERE id=?", (x["id"],)))
        return len(l)

def photos_defaut(a):
    """Les fichiers d'une photo de défaut : l'image entière, puis un gros plan par défaut nouveau."""
    f = VIDEOS / a["image"]; return [f, *(f.with_name(f"{f.stem}-{k}.jpg") for k in range(1, a["gros"] + 1))]

def ouvrir(c):
    return c | {k: json.loads(c[k]) for k in ("raisons", "defauts", "mesures")}

def dossier_controle(c):
    return CONTROLES / c["debut"][:7] / str(c["id"])

def fichier_reference(k, version):
    return REFERENCES / k / f"v{version:04d}.npz"

# ---------- sauvegarde ----------
def _somme(f):
    with open(f, "rb") as s:
        return hashlib.file_digest(s, "sha256").hexdigest()

def sauver(destination, dire=print):
    """Copie la base, les réglages, les références et les photos dans une seule archive vérifiée."""
    destination = Path(destination).resolve()
    if not destination.is_dir():
        raise Refus(f"Dossier introuvable : {destination}. Brancher la clé USB")
    if destination.is_relative_to(DONNEES.resolve()):
        raise Refus("Choisir un dossier en dehors de la station, par exemple une clé USB")
    nom = destination / f"station-caisse-{datetime.now():%Y-%m-%d-%Hh%M%S}.tar.gz"; tmp = nom.with_name(nom.name + ".tmp")
    fichiers = [f for d in (BONNES, REFERENCES, CONTROLES, DONNEES / "exemples", DONNEES / "photos_ia", DONNEES / "modele_photos") for f in d.rglob("*") if f.is_file() and ".tmp" not in str(f.relative_to(DONNEES))] + sorted(VIDEOS.glob("*/*.jpg"))  # les photos de défauts, pas les vidéos
    besoin = sum(f.stat().st_size for f in fichiers) + (DONNEES / "station.db").stat().st_size
    if shutil.disk_usage(destination).free < besoin * 1.02 + 1e7:
        raise Refus(f"Pas assez de place : il faut {besoin / 1e9:.1f} Go".replace(".", ","))
    with tempfile.TemporaryDirectory() as t:
        copie = Path(t) / "station.db"
        a, b = sqlite3.connect(DONNEES / "station.db"), sqlite3.connect(copie)
        with b:
            a.backup(b)  # copie correcte même pendant le travail
        b.execute("DELETE FROM sessions"); b.commit(); a.close(); b.close()
        liste = [(copie, "donnees/station.db"), *((f, "donnees/" + f.relative_to(DONNEES).as_posix()) for f in fichiers)]
        if FICHIER_CONFIG.exists():
            liste.append((FICHIER_CONFIG, "config.json"))
        sommes = {}
        try:
            with tarfile.open(tmp, "w:gz", compresslevel=1) as z:
                for f, n in liste:
                    try:
                        sommes[n] = _somme(f); z.add(f, n)
                    except FileNotFoundError:
                        sommes.pop(n, None)  # photo effacée entre-temps
                o = json.dumps(sommes).encode(); i = tarfile.TarInfo("sommes.json"); i.size = len(o); z.addfile(i, io.BytesIO(o))
            with open(tmp, "r+b") as s:
                os.fsync(s.fileno())
            _verifier(tmp); os.replace(tmp, nom)
        finally:
            tmp.unlink(missing_ok=True)
    dire(f"Sauvegarde vérifiée : {nom} ({nom.stat().st_size / 1e6:.0f} Mo)")
    return nom

def _verifier(archive, vers=None):
    """Relit toute l'archive et compare chaque fichier à son empreinte."""
    vu, sommes = {}, None
    try:
        with tarfile.open(archive, "r:gz") as z:
            for m in z:
                if not m.isfile() or not re.fullmatch(r"config\.json|sommes\.json|donnees/[\w./ -]+", m.name) or ".." in m.name.split("/"):
                    raise Refus("Archive refusée : contenu inattendu")
                s = z.extractfile(m)
                if m.name == "sommes.json":
                    sommes = json.load(s); continue
                h = hashlib.sha256(); f = None
                if vers:
                    f = vers / m.name; f.parent.mkdir(parents=True, exist_ok=True); f = open(f, "wb")
                while b := s.read(1 << 20):
                    h.update(b)
                    if f: f.write(b)
                if f: f.close()
                vu[m.name] = h.hexdigest()
    except (tarfile.TarError, EOFError, OSError, ValueError) as e:
        raise e if isinstance(e, Refus) else Refus("Archive abîmée ou illisible")
    if sommes is None or vu != sommes or "donnees/station.db" not in vu:
        raise Refus("Archive incomplète ou modifiée")

def station_allumee():
    import socket
    try:
        socket.create_connection(("127.0.0.1", CONFIG["port"]), 1).close(); return True
    except OSError:
        return False

def restaurer(archive, dire=print):
    """Remplace les données par celles de l'archive. Les données actuelles sont mises de côté, pas effacées."""
    if not Path(archive).is_file():
        raise Refus(f"Archive introuvable : {archive}")
    if station_allumee():
        raise Refus("Arrêter la station avant de restaurer (sudo systemctl stop station)")
    t = Path(tempfile.mkdtemp(prefix="restauration-", dir=DOSSIER))
    try:
        _verifier(archive, t)
        cote = DOSSIER / f"donnees-avant-{datetime.now():%Y%m%d-%H%M%S}"
        if DONNEES.exists():
            os.replace(DONNEES, cote)
        try:
            os.replace(t / "donnees", DONNEES)
        except OSError:
            if cote.exists(): os.replace(cote, DONNEES)
            raise
        if (t / "config.json").exists():
            os.replace(t / "config.json", FICHIER_CONFIG)
    finally:
        shutil.rmtree(t, ignore_errors=True)
    dire(f"Restauration réussie. Anciennes données gardées dans : {cote.name}")

if __name__ == "__main__":
    try:
        if len(sys.argv) != 3 or sys.argv[1] not in ("sauver", "restaurer"):
            raise Refus(__doc__)
        (sauver if sys.argv[1] == "sauver" else restaurer)(sys.argv[2])
    except (Refus, OSError) as e:
        sys.exit(str(e))
