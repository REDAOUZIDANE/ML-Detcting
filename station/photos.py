"""Photos de défauts données par l'admin : les ranger, entourer les défauts, entraîner l'IA, puis chercher.
Cette deuxième IA regarde directement la photo. Elle peut ajouter un défaut, jamais en effacer un."""
import hashlib, importlib.util, json, os, shutil, subprocess, sys, threading
from pathlib import Path
import cv2, numpy as np
import base as B, points as PT, vite
from base import DONNEES, Refus
from simulation import TYPES

DOSSIER, SORTIE = DONNEES / "photos_ia", DONNEES / "modele_photos"
MODELE, FICHE = SORTIE / "photos.pt", SORTIE / "fiche.json"
RACINE = Path(__file__).resolve().parent
# IA de départ : photos publiques et dessins, aucune photo de la station. La légère marche sur tous les ordinateurs, la forte demande une carte graphique NVIDIA.
DEPART, FICHE_DEPART = RACINE / "modele" / "depart-photos.pt", RACINE / "modele" / "depart-photos.json"
FORTE, FICHE_FORTE = RACINE / "modele" / "forte-photos.pt", RACINE / "modele" / "forte-photos.json"
MINIMUM, CONSEILLE, TROP = 20, 300, 60_000_000  # photos encadrées, photos encadrées, octets
CARREAU, RECOUVRE = 1280, 160
PRES, FOIS, SUR, DOUTES = 260, 2.2, .9, (14, 8)  # second regard : côté minimum en pixels, marge autour du défaut, part gardée du premier regard, nombre de doutes par image (carte, processeur)
FOIS_GRAND, PETIT, PRES_GRAND, SUR_GRAND, PLUS = 2, 64, 400, .6, .35  # grand regard, pour les petits défauts : agrandissement, côté maximum d'un défaut (en pixels du regard normal), côté minimum vu de près, confiance demandée de près, et confiance demandée en plus
POINTS, PRES_POINT, POIDS, SUR_POINT, SUR_REFLET, DOUTES_POINT = 60, (160, 260), .65, .45, .65, (40, 24)  # défauts minuscules : points jugés par image, les deux côtés vus de près (en pixels), poids du petit réseau, note demandée, note demandée à ce qui ressemble à un reflet, et points vus de près par image (carte, processeur)
MILIEU = 2 * CARREAU - RECOUVRE  # pièce qui tourne : la partie bien en face de la caméra, regardée de près
_verrou, _reseau, _carte = threading.RLock(), (None, None), None  # _carte : None = pas encore regardé

def carte():
    """Vrai si une carte graphique NVIDIA marche et a de la place."""
    global _carte
    with _verrou:
        if _carte is None:
            import torch
            try: _carte = torch.cuda.is_available() and torch.cuda.mem_get_info()[0] > 1.5e9 and float(torch.ones(2, device="cuda").sum()) == 2
            except Exception: _carte = False
        return _carte

def changer_carte(v):
    """Libère la carte graphique (False), ou la laisse revenir (None)."""
    global _reseau, _carte
    with _verrou:
        _reseau, _carte = (None, None), v
        if "torch" in sys.modules: import gc, torch; gc.collect(); torch.cuda.empty_cache()

def depart():
    """L'IA de départ de cet ordinateur : (modèle, fiche)."""
    return (FORTE, FICHE_FORTE) if FORTE.is_file() and FICHE_FORTE.is_file() and pret() and carte() else (DEPART, FICHE_DEPART)

def fiche_depart():
    f = depart()[1]; return json.loads(f.read_text(encoding="utf-8")) if f.is_file() else {}

def fiche():
    return json.loads(FICHE.read_text(encoding="utf-8")) if FICHE.is_file() and MODELE.is_file() else {}

def version():
    return fiche().get("version", "")

def active():
    """L'IA qui regarde le direct : celle de l'admin si elle existe, sinon celle de départ."""
    if v := version(): return v
    return "depart" if pret() and all(x.is_file() for x in depart()) else ""

def seuil():
    """Confiance demandée pour montrer un défaut. Pour l'IA de départ, elle vient de son examen."""
    return .5 if version() else fiche_depart().get("seuil", .5)

def pret():
    return all(importlib.util.find_spec(x) for x in ("torch", "torchvision"))

# ---------- rangement ----------
def ajouter(base, octets, nom, par):
    if len(octets) > TROP: raise Refus("Photo trop lourde : 60 Mo au maximum")
    B.verifier_place(); s = hashlib.sha256(octets).hexdigest()
    if base.un("SELECT 1 x FROM photos_ia WHERE somme=?", s): raise Refus("Photo déjà ajoutée")
    try: i = cv2.imdecode(np.frombuffer(octets, np.uint8), cv2.IMREAD_COLOR)
    except cv2.error: i = None
    if i is None or min(i.shape[:2]) < 64: raise Refus("Ce fichier n'est pas une photo lisible (JPG, PNG, BMP ou WEBP)")
    DOSSIER.mkdir(exist_ok=True); h, l = i.shape[:2]; f = DOSSIER / f"{s[:24]}.jpg"
    B.ecrire(f, cv2.imencode(".jpg", i, [cv2.IMWRITE_JPEG_QUALITY, 94])[1].tobytes())
    return base.ecrire(("INSERT INTO photos_ia (nom, somme, largeur, hauteur, par, heure) VALUES (?,?,?,?,?,?)", (Path(nom).name[:80] or "photo", s, l, h, par, B.maintenant())))

def ouvrir(p):
    return {k: p[k] for k in ("id", "nom", "largeur", "hauteur", "sans_defaut")} | dict(cadres=json.loads(p["cadres"]))

def fichier(base, id):
    p = base.un("SELECT somme FROM photos_ia WHERE id=?", id)
    if not p or not (f := DOSSIER / f"{p['somme'][:24]}.jpg").is_file(): raise Refus("Photo inconnue")
    return f

def encadrer(base, id, cadres, sans_defaut):
    """cadres : [{type, x, y, l, h}], de 0 à 1 par rapport à la photo."""
    o = []
    for c in cadres[:200]:
        x, y, l, h = (float(c[k]) for k in "xylh")
        if c["type"] not in TYPES[1:] or not (0 <= x < 1 and 0 <= y < 1 and 0 < l <= 1.0001 - x and 0 < h <= 1.0001 - y): raise Refus("Cadre incorrect")
        o.append(dict(type=c["type"], x=round(x, 5), y=round(y, 5), l=round(l, 5), h=round(h, 5)))
    fichier(base, id); base.ecrire(("UPDATE photos_ia SET cadres=?, sans_defaut=? WHERE id=?", (json.dumps(o), int(bool(sans_defaut) and not o), id)))

def effacer(base, id):
    f = fichier(base, id); base.ecrire(("DELETE FROM photos_ia WHERE id=?", (id,))); f.unlink(missing_ok=True)

def faites(base):
    return base.lire("SELECT * FROM photos_ia WHERE cadres<>'[]' OR sans_defaut=1 ORDER BY id")

# ---------- entraînement (dans un autre programme, pour garder la station rapide) ----------
def entrainer(base, dire, avancer):
    if not pret(): raise Refus("Outils d'entraînement absents : fermer la station, puis relancer DEMARRER.bat avec internet")
    l = faites(base)
    if len(l) < MINIMUM or sum(p["cadres"] != "[]" for p in l) < MINIMUM // 2:
        raise Refus(f"{len(l)} photos prêtes. Il en faut au moins {MINIMUM}, dont {MINIMUM // 2} avec un défaut entouré, et mieux {CONSEILLE}")
    B.verifier_place(); t = DONNEES / "entrainement.tmp"; shutil.rmtree(t, ignore_errors=True); t.mkdir()
    try:
        changer_carte(False)  # la carte graphique est pour l'entraînement ; pendant ce temps, l'IA légère regarde le direct
        (t / "photos.json").write_text(json.dumps([ouvrir(p) | dict(fichier=str(fichier(base, p["id"]))) for p in l]), encoding="utf-8")
        p = subprocess.Popen([sys.executable, str(RACINE / "entrainement" / "photos_entrainer.py"), str(t), str(MODELE)], cwd=RACINE, env=os.environ | dict(PYTHONUTF8="1"), text=True, encoding="utf-8",
                             stdout=subprocess.PIPE, stderr=subprocess.STDOUT, creationflags=subprocess.BELOW_NORMAL_PRIORITY_CLASS if sys.platform == "win32" else 0)
        fin = []
        try:
            for x in p.stdout:
                x = x.strip(); fin = [*fin, x][-15:]
                if x.startswith("AVANCE "): avancer(float(x[7:]))
                elif x.startswith("DIRE "): dire(x[5:])
            if p.wait():
                (DONNEES / "erreurs.txt").open("a", encoding="utf-8").write("\n".join(fin) + "\n")
                raise Refus("Mémoire insuffisante : fermer les autres logiciels" if any("memory" in x.lower() for x in fin) else "L'entraînement a échoué, détails dans donnees/erreurs.txt")
        finally:
            if p.poll() is None: p.kill(); p.wait()  # arrêté par l'admin : l'ancien modèle reste en service
            p.stdout.close()
        f = json.loads((t / "fiche.json").read_text(encoding="utf-8"))
        if not f["garde"]:
            dire(f"Nouveau modèle moins bon que l'ancien sur les photos d'essai : l'ancien reste en service"); return False
        SORTIE.mkdir(exist_ok=True); os.replace(t / "photos.pt", MODELE); B.ecrire(FICHE, json.dumps(f, ensure_ascii=False).encode()); return True
    finally:
        changer_carte(None); shutil.rmtree(t, ignore_errors=True)

# ---------- recherche ----------
def preparer():
    """Dès l'ouverture, en arrière-plan : charge l'IA et lui montre une image d'essai. Le premier START répond alors tout de suite."""
    try:
        if not active(): return
        import torch, torchvision  # le plus long : sans bloquer les pages
        g = np.full((1440, 2560), 128, np.uint8); [cv2.circle(g, (300 * k, 200 * k), 3, 20, -1) for k in range(1, 7)]; cv2.line(g, (1500, 300), (1900, 420), 40, 3); chercher(g, seuil())
    except Exception: pass  # la recherche dira elle-même ce qui ne va pas

def _charger():
    global _reseau
    f = MODELE if version() else depart()[0]; ou = "cuda" if carte() else "cpu"; v = (str(f), f.stat().st_mtime_ns, ou)  # un nouveau modèle est pris tout de suite, sans relancer
    if _reseau[0] != v:
        sys.path.insert(0, str(RACINE / "entrainement"))
        import photos_entrainer as P
        _reseau = (None, None); m = P.relire(f); _reseau = (v, m.to(ou) if ou == "cuda" else vite.accelerer(m))
    return _reseau[1], ou

def zone_milieu(l):
    """Part de la largeur regardée de près quand la pièce tourne : chaque point y passe à son tour."""
    return ((l - MILIEU) / 2 / l, (l + MILIEU) / 2 / l) if l > 1.25 * MILIEU else (0, 1)

def longueur(gris, b):
    """Longueur du défaut en pixels. Un petit cadre est plus grand que son défaut : mesurer dedans."""
    x, y, l, h = b; g = gris[max(0, y - 6):y + h + 6, max(0, x - 6):x + l + 6].astype(np.float32)
    if max(l, h) > 40 or g.size < 64: return max(l, h)
    d = np.abs(cv2.GaussianBlur(g, (0, 0), .7) - np.median(g)); d[:4] = d[-4:] = 0; d[:, :4] = d[:, -4:] = 0
    if d.max() < 6: return max(l, h)  # trop pâle pour mesurer
    _, lab, st, _ = cv2.connectedComponentsWithStats((d > d.max() / 2).astype(np.uint8)); s = st[lab[np.unravel_index(d.argmax(), d.shape)]]; return min(max(l, h), int(np.ceil(np.hypot(s[2], s[3]))))

def chercher(gris, seuil=.5, tourne=False, fin=True, dire=None, uv=False, brut=None):
    """Photo entière, puis carreaux à pleine taille : une petite rayure reste visible sur 24 mégapixels.
    tourne : les carreaux du milieu seulement, deux fois plus vite. fin : regarder aussi en deux fois plus grand, pour les tout petits défauts.
    dire(part faite, défauts déjà vus) : pour montrer les gros défauts sans attendre la fin. uv : sous une lampe UV, une vraie rayure brille comme un reflet. brut : l'image d'avant le traitement UV, en couleurs si la caméra en a : une lampe y reste blanche."""
    import torch
    try: return _chercher(torch, gris, seuil, tourne, fin and not tourne, dire, uv, gris if brut is None else brut)
    except torch.OutOfMemoryError: changer_carte(False); return _chercher(torch, gris, seuil if version() else fiche_depart().get("seuil", .5), tourne, fin and not tourne, dire, uv, gris if brut is None else brut)  # carte pleine : le processeur prend la suite

def _chercher(torch, gris, seuil, tourne, fin, dire, uv, brut):
    h, l = gris.shape; vues = [(0, 0, h, l)]; z = zone_milieu(l) if tourne else (0, 1); x0, l0 = round(z[0] * l), round((z[1] - z[0]) * l); o = []
    with _verrou, torch.inference_mode():
        m, ou = _charger(); deux = not version()  # l'IA de départ vérifie de près ce qu'elle voit ; celle de l'admin, non : son examen dit déjà ce qu'elle vaut. Le grand regard ajoute des défauts aux deux
        if max(h, l) > (2000 if fin else 1.25 * CARREAU):
            vues += [(a, x0 + b, i, j) for a, i in _places(h) for b, j in _places(l0)]
        paquets = lambda v: [v[k:k + 5] for k in range(0, len(v), 5)]; etapes = [(1, vues[:1])] + [(1, v) for v in paquets(vues[1:])] + ([(FOIS_GRAND, v) for v in paquets(vues[1:] or vues)] if fin else [])
        for k, (fois, vus) in enumerate(etapes):
            if k and dire: dire(k / len(etapes), _ranger(gris, _sans_lampes(brut, o), seuil))
            plus = PLUS if fois > 1 else 0; revoir = deux or fois > 1; bas = max(.15, 2 * (seuil + plus) - 1) if revoir else seuil; c = []  # en dessous de « bas », le second regard ne peut plus rien changer
            for a, b, i, j in vus:
                v = gris[a:a + i, b:b + j]; e = min(800 / min(v.shape), 1333 / max(v.shape))
                if v.max() < 40: continue  # noir : rien à voir
                c += [dict(boite=[x + b, y + a, w, g], note=s, type=t) for (x, y, w, g), s, t in _regard(torch, m, ou, v, fois) if s >= bas and (fois == 1 or max(w, g) * e <= PETIT)]
            if not revoir: o += c; continue
            c = [c[i] for i in _nms(c, bas)]; doutes = (c if ou == "cuda" or fois > 1 else [x for x in c if x["note"] * SUR < seuil])[:DOUTES[ou != "cuda"]]  # sans carte graphique, au premier regard : seulement ceux qui en ont besoin
            for x, n in zip(doutes, _de_pres(torch, m, ou, gris, [x["boite"] for x in doutes], PRES if fois == 1 else PRES_GRAND)): x.update(note=max((x["note"] + n) / 2, x["note"] * SUR) if fois == 1 or n >= SUR_GRAND else 0, plus=plus)
            o += [x for x in c if ("plus" in x or x["note"] * SUR >= seuil and fois == 1) and x["note"] >= seuil + plus]
            if fin and not k and PT.pret(): o += _points(torch, m, ou, gris, o, seuil, uv)
    return _ranger(gris, _sans_lampes(brut, o), seuil)

def _sans_lampes(brut, o):
    """Une lampe qui se reflète ressemble à un éclat ou à une bosse, et l'IA en est souvent très sûre : une lampe n'est jamais un défaut."""
    return [x for x in o if not (PT.lampe(brut, x["boite"]) if brut.ndim == 2 else PT.blanche(brut, x["boite"]))]

def _places(n):
    """Où couper une image de n pixels : des carreaux égaux, un peu l'un sur l'autre. Rend [(début, taille)]."""
    k = max(1, int(np.ceil((n - RECOUVRE) / (1.15 * CARREAU - RECOUVRE)))); t = min(n, -(-(n + (k - 1) * RECOUVRE) // k)); return [(round(i * (n - t) / max(1, k - 1)), t) for i in range(k)]

def _points(torch, m, ou, gris, o, seuil, uv=False):
    """Les défauts minuscules, que les regards manquent : le petit réseau juge chaque point isolé, puis l'IA voit de près ceux qui ressemblent à un défaut."""
    c = [b for b in PT.trouver(gris, POINTS) if not any(_commun(b, x["boite"]) > .3 for x in o)]
    c = sorted((dict(boite=b, note=s, type=t) for b, (s, t) in zip(c, PT.juger(gris, c, ou)) if s >= SUR_POINT ** (1 / POIDS)), key=lambda x: -x["note"])[:DOUTES_POINT[ou != "cuda"]]  # en dessous, le regard de près ne peut plus suffire
    for x, *n in zip(c, *(_a_quatre(torch, m, ou, gris, [x["boite"] for x in c], k) for k in PRES_POINT)): x["note"] = x["note"] ** POIDS * float(np.mean(n)) ** (1 - POIDS)
    return [x | dict(note=seuil + (1 - seuil) * (x["note"] - SUR_POINT) / (1 - SUR_POINT)) for x in c if x["note"] >= SUR_REFLET or x["note"] >= SUR_POINT and (uv or not PT.reflet(gris, x["boite"]))]  # le reflet d'une lampe ressemble à un éclat : l'IA doit en être plus sûre

def _a_quatre(torch, m, ou, gris, cadres, mini):
    """Les points vus de près, quatre dans une seule image : quatre fois moins de travail. Rend la confiance de chacun, 0 si l'IA n'y voit plus rien."""
    h, l = gris.shape; notes, vues = [0.] * len(cadres), []
    for k in range(0, len(cadres), 4):
        g, morceaux = np.full((800, 800), 127, np.uint8), []
        for q, (x, y, a, b) in enumerate(cadres[k:k + 4]):
            c = int(min(h, l, max(mini, FOIS * max(a, b)))); x0, y0, X, Y = int(min(max(x + (a - c) / 2, 0), l - c)), int(min(max(y + (b - c) / 2, 0), h - c)), q % 2 * 400, q // 2 * 400
            g[Y:Y + 400, X:X + 400] = cv2.resize(gris[y0:y0 + c, x0:x0 + c], (400, 400), interpolation=cv2.INTER_CUBIC if c < 400 else cv2.INTER_AREA); morceaux.append((k + q, X, Y, x0, y0, c / 400))
        vues.append((g, morceaux))
    for k in range(0, len(vues), 4):
        with torch.autocast("cuda", enabled=ou == "cuda"): r = m([torch.from_numpy(g.astype(np.float32) / 255).to(ou)[None].expand(3, -1, -1) for g, _ in vues[k:k + 4]])
        for (_, morceaux), p in zip(vues[k:k + 4], r):
            p = list(zip(p["boxes"].tolist(), p["scores"].tolist()))
            for n, X, Y, x0, y0, e in morceaux: notes[n] = max((s for (x1, y1, x2, y2), s in p if X <= (x1 + x2) / 2 < X + 400 and Y <= (y1 + y2) / 2 < Y + 400 and _commun([(x1 - X) * e + x0, (y1 - Y) * e + y0, (x2 - x1) * e, (y2 - y1) * e], cadres[n]) > .4), default=0.)
    return notes

def _ranger(gris, o, seuil):
    """La liste finale : un seul cadre par défaut, avec sa longueur."""
    o = [o[i] for i in _nms(o, seuil)]; ordre = lambda x: x["note"] - x.get("plus", 0)
    def dedans(a, b):
        """a est un morceau de b. Un petit défaut d'un autre type, dans le grand cadre d'une rayure en biais, est un vrai défaut de plus."""
        (_, _, w, e), (_, _, i, j) = a["boite"], b["boite"]; return a is not b and ordre(a) <= ordre(b) and _commun(a["boite"], b["boite"]) > .8 and (a["type"] == b["type"] or 4 * w * e >= i * j)
    return [dict(type=a["type"], ia=round(a["note"], 2), boite=(q := [int(v) for v in a["boite"]]), cote=longueur(gris, q)) for a in o if not any(dedans(a, b) for b in o)]

def _nms(c, seuil):
    """Le même défaut entouré deux fois : garder le cadre le plus sûr. Rend les numéros, du plus sûr au moins sûr."""
    return [int(i) for i in cv2.dnn.NMSBoxes([x["boite"] for x in c], [x["note"] - x.get("plus", 0) for x in c], seuil, .4)] if c else []

def _regard(torch, m, ou, v, fois):
    """Un regard sur une image, agrandie « fois » fois. Rend [((x, y, largeur, hauteur), confiance, type)]."""
    r, e = m.transform, max(1, max(v.shape) / (1333 * fois)); avant = r.min_size, r.max_size
    if e > 1: v = cv2.resize(v, None, fx=1 / e, fy=1 / e, interpolation=cv2.INTER_AREA)
    try:
        r.min_size, r.max_size = (800 * fois,), 1333 * fois
        with torch.autocast("cuda", enabled=ou == "cuda"): r = m([torch.from_numpy(v.astype(np.float32) / 255).to(ou)[None].expand(3, -1, -1)])[0]
    finally: m.transform.min_size, m.transform.max_size = avant
    return [((x, y, x2 - x, y2 - y), s, TYPES[t]) for (x, y, x2, y2), s, t in zip((r["boxes"] * e).tolist(), r["scores"].tolist(), r["labels"].tolist())]

def _de_pres(torch, m, ou, gris, cadres, mini=PRES):
    """Second regard : chaque doute est agrandi et montré seul à l'IA. Rend sa confiance de près, 0 si elle n'y voit plus rien."""
    h, l = gris.shape; vues, notes = [], []
    for x, y, a, b in cadres:
        c = int(min(h, l, max(mini, FOIS * max(a, b)))); vues.append((int(min(max(x + (a - c) / 2, 0), l - c)), int(min(max(y + (b - c) / 2, 0), h - c)), c))
    for k in range(0, len(vues), 4):
        with torch.autocast("cuda", enabled=ou == "cuda"):
            r = m([torch.from_numpy(cv2.resize(gris[y:y + c, x:x + c], (800, 800), interpolation=cv2.INTER_CUBIC if c < 800 else cv2.INTER_AREA).astype(np.float32) / 255).to(ou)[None].expand(3, -1, -1) for x, y, c in vues[k:k + 4]])
        for (x, y, c), p, d in zip(vues[k:k + 4], r, cadres[k:k + 4]):
            q = (p["boxes"] * c / 800).tolist(); notes.append(max((s for (x1, y1, x2, y2), s in zip(q, p["scores"].tolist()) if _commun([x1 + x, y1 + y, x2 - x1, y2 - y1], d) > .4), default=0))
    return notes

def signatures(gris, cadres):
    """Ce que l'IA ressent devant chaque cadre, en 1024 nombres. Deux choses qui se ressemblent ont des signatures proches, de loin comme de près : c'est la base de la mémoire (memoire.py)."""
    import torch
    h, l = gris.shape; o = []
    with _verrou, torch.inference_mode():
        m, ou = _charger(); tete = m.tete if hasattr(m, "tete") else m.roi_heads.box_head
        for k in range(0, len(cadres), 4):
            vues, boites = [], []
            for x, y, a, b in cadres[k:k + 4]:
                c = int(min(h, l, max(PRES, FOIS * max(a, b)))); x0, y0, e = int(min(max(x + (a - c) / 2, 0), l - c)), int(min(max(y + (b - c) / 2, 0), h - c)), 800 / c
                vues.append(torch.from_numpy(cv2.resize(gris[y0:y0 + c, x0:x0 + c], (800, 800), interpolation=cv2.INTER_CUBIC if c < 800 else cv2.INTER_AREA).astype(np.float32) / 255).to(ou)[None].expand(3, -1, -1)); boites.append(torch.tensor([[(x - x0) * e, (y - y0) * e, (x + a - x0) * e, (y + b - y0) * e]], device=ou, dtype=torch.float32))
            with torch.autocast("cuda", enabled=ou == "cuda"): t, _ = m.transform(vues); o.append(tete(m.roi_heads.box_roi_pool(m.backbone(t.tensors), boites, t.image_sizes)).float().cpu().numpy())
    v = np.concatenate(o) if o else np.zeros((0, 1024), np.float32); return v / np.maximum(np.linalg.norm(v, axis=1, keepdims=True), 1e-6)

def _commun(a, b):
    """Part du plus petit cadre couverte par l'autre."""
    l, h = min(a[0] + a[2], b[0] + b[2]) - max(a[0], b[0]), min(a[1] + a[3], b[1] + b[3]) - max(a[1], b[1])
    return max(0, l) * max(0, h) / max(1, min(a[2] * a[3], b[2] * b[3]))

def reunir(defauts, vus, seuil, mm, dedans):
    """Ajoute ce que l'IA des photos a vu et que les autres n'ont pas vu."""
    o = [dict(d) for d in defauts]
    for v in vus:
        x, y, l, h = v["boite"]; cx, cy = x + l // 2, y + h // 2
        if not dedans[min(max(cy, 0), dedans.shape[0] - 1), min(max(cx, 0), dedans.shape[1] - 1)]: continue
        m = [d for d in o if _commun(v["boite"], d["boite"]) > .3]
        for d in m: d["photo"] = max(v["ia"], d.get("photo", 0))
        if not m: o.append(dict(type=v["type"], ia=v["ia"], photo=v["ia"], par="photo", taille_mm=round(v["cote"] * mm, 1), x=cx, y=cy, force=round(v["ia"] / seuil, 1), boite=v["boite"]))
    return o
