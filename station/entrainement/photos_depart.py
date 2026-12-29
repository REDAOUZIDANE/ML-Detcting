"""Fabrique l'IA de départ : elle cherche les rayures et les autres défauts sur n'importe quelle caméra, avant les photos de l'admin.
Elle apprend avec de vraies photos libres de droits, des défauts dessinés sur la peinture de vraies voitures, et des tôles dessinées (voir SOURCES).
Voir des dessins : python entrainement/photos_depart.py voir DOSSIER
Préparer les photos : python entrainement/photos_depart.py preparer DOSSIER   (sous-dossiers « auto », « propre », « metal », « avion », « sain » et « peinture »)
Entraîner : python entrainement/photos_depart.py entrainer POIDS_COCO.pt DOSSIER SORTIE [étapes] [images par étape] [programmes]
Les poids COCO choisissent le réseau : ResNet-50 (forte, avec une carte graphique NVIDIA) ou MobileNet (légère). Coupé en route, l'entraînement reprend où il en était.
Mélanger : python entrainement/photos_depart.py melanger SORTIE.pt POIDS.pt POIDS.pt ..."""
import ctypes, hashlib, json, os, re, sys, time
from collections import deque
from concurrent.futures import ProcessPoolExecutor
from datetime import date
from pathlib import Path
sys.path[:0] = [str(Path(__file__).resolve().parent.parent), str(Path(__file__).resolve().parent)]
import cv2, numpy as np
import uv
from simulation import TYPES

SOURCES = ["Car Parts and Car Damages (Humans in the Loop, DrBimmer), licence MIT : huggingface.co/datasets/DrBimmer/car-parts-and-damage-dataset",
           "Metal Surface Defect v1 (rltjr, d'après MSDD-Prompt-Learning), licence CC BY 4.0, noms des défauts adaptés : huggingface.co/datasets/rltjr/metal-surface-defect-v1"]
AUTO = {"Scratch": "rayure", "Dent": "bosse", "Cracked": "fissure", "Paint chip": "eclat", "Flaking": "eclat", "Corrosion": "tache"}  # le reste (pièce cassée ou absente) : à éviter
SOURCES += ["AUDID-Public : An Anonymized Aircraft Surface Defect Dataset v1.0 (X. Yu, 2026), licence CC BY 4.0 : doi.org/10.5281/zenodo.24829138",
            "Open Images V7, photos ordinaires sans défaut (voitures, intérieurs), photos sous licence CC BY 2.0 : storage.googleapis.com/openimages/web",
            "A Public Image Dataset for Surface Defect Detection of Water-Based Coated Wood Products v1 (N. Jia, K. Chen, C. Liu, N. Wang, 2025), licence CC BY 4.0, noms des défauts adaptés : doi.org/10.5281/zenodo.15679291"]
CARROSSERIE = {"Hood", "Front-door", "Back-door", "Fender", "Quarter-panel", "Front-bumper", "Back-bumper", "Trunk", "Roof", "Rocker-panel"}
PEINTURE = ["eclat", "bosse", "fissure", "rayure"]  # petit trou, cloque, fissure, rayure
METAL = ["tache", "fissure", "tache", "eclat", "rayure", "tache"]  # tache sombre, pli, oxydation, trou, rayure, tache
COTE, BORD = 800, 14  # taille de la vue ; un cadre fait au moins 14 pixels de large

def lisse(r, h, l, s, force=1.):
    """Bruit doux, de moyenne 0 et d'écart « force »."""
    k = max(1, int(s / 2)); x = cv2.GaussianBlur(r.normal(0, 1, (h // k + 3, l // k + 3)).astype(np.float32), (0, 0), max(.6, s / k))
    x = cv2.resize(x, (l, h), interpolation=cv2.INTER_CUBIC); return x * force / (x.std() + 1e-6)

def tole(r, h, l):
    """Une surface : peinture, métal brossé, galvanisé, acier laminé ou plastique mat."""
    g = np.full((h, l), r.uniform(.15, .8), np.float32) + lisse(r, h, l, r.uniform(120, 400), r.uniform(0, .1)); t = r.integers(5)
    if t == 0: g += lisse(r, h, l, r.uniform(2, 6), r.uniform(0, .012))
    elif t == 1:  # brossé : fines lignes toutes dans le même sens
        n = cv2.blur(r.normal(0, 1, (h + 300, l + 300)).astype(np.float32), (int(r.integers(40, 250)), 1)); n = n / n.std() * r.uniform(.01, .05)
        a = r.choice([0, 90, r.uniform(0, 180)]); c = (l / 2 + 150, h / 2 + 150); g += cv2.warpAffine(n, cv2.getRotationMatrix2D(c, a, 1), (l + 300, h + 300), borderMode=cv2.BORDER_REFLECT)[150:150 + h, 150:150 + l]
    elif t == 2:  # galvanisé : fleurs de zinc
        p = r.uniform(0, 1, (int(r.integers(150, 900)), 2)) * (l, h); m = np.full((h, l), 255, np.uint8); m[p[:, 1].astype(int), p[:, 0].astype(int)] = 0
        _, q = cv2.distanceTransformWithLabels(m, cv2.DIST_L2, 5); g += cv2.GaussianBlur(r.normal(0, r.uniform(.01, .05), q.max() + 1).astype(np.float32)[q], (0, 0), 1.2)
    elif t == 3: g += lisse(r, h, l, r.uniform(10, 50), r.uniform(.01, .05)) + lisse(r, h, l, 2, r.uniform(.005, .025))
    else: g += lisse(r, h, l, 1.2, r.uniform(.005, .03))
    return g

def courbe(r, h, l, longueur, tordu):
    """Points d'une ligne un peu courbe, au hasard dans la vue."""
    n = max(8, int(longueur / 6)); a = r.uniform(0, 2 * np.pi) + np.cumsum(r.normal(0, tordu, n)) + np.linspace(0, r.normal(0, .5), n); p = np.cumsum(np.column_stack([np.cos(a), np.sin(a)]) * longueur / n, 0)
    p -= p.mean(0); return p + (r.uniform(.05, .95) * l, r.uniform(.05, .95) * h)

def trait(h, l, p, e):
    """Masque lisse d'une ligne ; e : épaisseur en pixels à chaque point (dessin 4 fois plus précis)."""
    m = np.zeros((h, l), np.float32); a, b = np.floor(p.min(0) - 8).astype(int).clip(0), np.ceil(p.max(0) + 8).astype(int); b = np.minimum(b, (l, h))
    if (b - a < 4).any(): return m
    k = 3; v = np.zeros(((b[1] - a[1]) * k, (b[0] - a[0]) * k), np.uint8); q = (p - a) * k
    for i in range(len(q) - 1):
        if e[i] > .15: cv2.line(v, *(tuple(int(z) for z in np.round(q[j] * 16)) for j in (i, i + 1)), int(min(255, 90 + 165 * e[i])), max(1, round(e[i] * k)), cv2.LINE_AA, 4)
    m[a[1]:b[1], a[0]:b[0]] = cv2.resize(v, tuple(int(z) for z in b - a), interpolation=cv2.INTER_AREA).astype(np.float32) / 255; return m

def tache(r, h, l, taille, rugueux=.25, allonge=1.):
    """Masque lisse d'une forme irrégulière."""
    x, y = r.uniform(.05, .95) * l, r.uniform(.05, .95) * h; R = int(taille * 1.6 * allonge + 6); m = np.zeros((h, l), np.float32); a, b, c, d = max(0, int(y) - R), min(h, int(y) + R), max(0, int(x) - R), min(l, int(x) + R)
    v, u = np.mgrid[a:b, c:d].astype(np.float32); u, v = u - x, (v - y); q = r.uniform(0, np.pi); u, v = u * np.cos(q) + v * np.sin(q), (-u * np.sin(q) + v * np.cos(q)) / allonge
    an = np.arctan2(v, u); e = np.hypot(u, v) * (1 + sum(rugueux / k * np.sin(k * an + r.uniform(0, 6.3)) for k in (2, 3, 5, 8))); m[a:b, c:d] = 1 / (1 + np.exp(np.clip((e - taille / 2) / r.uniform(.5, 1.2), -40, 40))); return m

def defaut(r, g, t):
    """Dessine un défaut sur g, et renvoie son masque."""
    h, l = g.shape; s = 1 if r.random() < .6 else -1; lu = lambda a, b: float(np.exp(r.uniform(np.log(a), np.log(b))))
    if t == "rayure":
        p = courbe(r, h, l, lu(30, 600), r.choice([.004, .02, .06])); n = len(p); e = lu(.5, 4) * np.sin(np.linspace(.15, np.pi - .15, n))**.5 * r.uniform(.6, 1.2, n)
        if r.random() < .35: e *= cv2.blur((r.random(n) < .8).astype(np.float32)[:, None], (1, 3))[:, 0]  # rayure interrompue
        m = trait(h, l, p, e); c = lu(.05, .5) * s
        for _ in range(int(r.integers(1, 6)) if r.random() < .25 else 0): m = np.maximum(m, trait(h, l, p + r.normal(0, 9, 2), e * r.uniform(.3, 1)) * r.uniform(.4, 1))  # frottement : plusieurs traits
        g += c * m
        if r.random() < .5: g -= .5 * c * np.roll(m, tuple(int(z) for z in r.integers(-2, 3, 2)), (0, 1)) * (m < .3)  # bord soulevé : ombre d'un côté
    elif t == "fissure":
        p = courbe(r, h, l, lu(40, 400), .45); m = trait(h, l, p, np.full(len(p), lu(.7, 3)) * r.uniform(.5, 1.2, len(p)))
        for _ in range(int(r.integers(0, 4))):
            q = courbe(r, h, l, lu(15, 90), .5); m = np.maximum(m, trait(h, l, q - q[0] + p[r.integers(len(p))], np.full(len(q), 1.)))
        g -= lu(.12, .5) * m
    elif t == "eclat":
        m = tache(r, h, l, lu(5, 45), .35); g += (lu(.1, .5) * s + lisse(r, h, l, 3, .03)) * m; g -= .12 * s * (cv2.dilate(m, np.ones((3, 3))) - m)
    elif t == "tache": m = tache(r, h, l, lu(20, 160), .4, r.uniform(1, 2)); g += (lu(.04, .3) * s + lisse(r, h, l, 12, .03)) * m
    elif t == "bosse":
        m = tache(r, h, l, lu(30, 220), .06, r.uniform(1, 1.6)); q = cv2.GaussianBlur(m, (0, 0), max(2, float(np.sqrt(m.sum())) / 5)); a = r.uniform(0, 6.3); d = np.cos(a) * cv2.Sobel(q, 5, 1, 0) + np.sin(a) * cv2.Sobel(q, 5, 0, 1); g += d / (np.abs(d).max() + 1e-6) * lu(.06, .3); m = q / (q.max() + 1e-6) * (q > .25 * q.max())
    else:  # coulure
        x, y, w, n = r.uniform(.05, .95) * l, r.uniform(.05, .8) * h, lu(5, 25), lu(40, 260); v, u = np.mgrid[:h, :l].astype(np.float32); u, v = u - x, (v - y) / n
        w = w * (.7 + .6 * np.clip(v, 0, 1)); m = np.exp(-(u / w)**2) * (v > 0) * (v < 1); m = cv2.GaussianBlur(m, (0, 0), 1.5); d = cv2.Sobel(m, 5, 1, 0); g += d / (np.abs(d).max() + 1e-6) * lu(.05, .25) + .03 * m
    return m

def piege(r, g):
    """Ce qui ressemble à un défaut et n'en est pas : bords, joints, trous, reflets, texte, ombres."""
    h, l = g.shape; t = r.integers(7); c = float(r.uniform(-.5, .5)); x, y = int(r.integers(l)), int(r.integers(h))
    if t == 0:  # joint ou bord droit, d'un côté à l'autre
        a = r.uniform(0, np.pi); d = np.array([np.cos(a), np.sin(a)]) * 2000; e = int(r.integers(2, 22)); q = [tuple(int(z) for z in (x, y) + s * d) for s in (-1, 1)]; m = np.zeros((h, l), np.float32); cv2.line(m, *q, 1., e, cv2.LINE_AA); g += c * cv2.GaussianBlur(m, (0, 0), r.uniform(.6, 2))
    elif t == 1:  # trous et vis, bien ronds
        R = int(r.integers(8, 45))
        for k in range(int(r.integers(1, 5))): cv2.circle(g, (x + k * int(r.integers(60, 200)), y), R, float(r.uniform(0, .25)), -1, cv2.LINE_AA); cv2.circle(g, (x, y), R + 3, float(r.uniform(.3, .9)), 2, cv2.LINE_AA)
    elif t == 2: m = np.zeros((h, l), np.float32); cv2.ellipse(m, (x, y), (int(r.integers(30, 300)), int(r.integers(10, 120))), float(r.uniform(0, 180)), 0, 360, 1., -1); g += abs(c) * cv2.GaussianBlur(m, (0, 0), r.uniform(12, 50))  # reflet doux
    elif t == 3: m = np.zeros((h, l), np.uint8); cv2.putText(m, "".join(r.choice([*"ABCDEFHKLMNPRSTVX0123456789-"], int(r.integers(3, 11)))), (x // 2, y), int(r.integers(0, 4)), float(r.uniform(.6, 3)), 255, int(r.integers(1, 5)), cv2.LINE_AA); g += c / 255 * m
    elif t == 4: q = r.uniform(0, 1, (int(r.integers(3, 6)), 2)) * (l, h); m = np.zeros((h, l), np.float32); cv2.fillPoly(m, [cv2.convexHull(q.astype(np.int32))], 1.); g += c * .6 * cv2.GaussianBlur(m, (0, 0), r.uniform(.8, 25))  # autre pièce, ou ombre
    elif t == 5: g[:] = np.where(np.sin((np.arange(l) * r.uniform(-1, 1) + np.arange(h)[:, None] * r.uniform(-1, 1)) * r.uniform(.03, .4)) > 0, g, g + c * .4) if r.random() < .3 else g  # rayures régulières d'un décor
    else: cv2.ellipse(g, (x, y), (int(r.integers(50, 350)), int(r.integers(50, 350))), float(r.uniform(0, 180)), 0, int(r.integers(120, 361)), float(r.uniform(0, 1)), int(r.integers(2, 14)), cv2.LINE_AA)  # bord arrondi

def image(graine):
    """Renvoie (photo grise, cadres, types)."""
    r = np.random.default_rng(graine); h, l = COTE, COTE; g = tole(r, h, l); b, t = [], []
    for _ in range(int(r.integers(0, 4))): piege(r, g)
    dehors = np.zeros((h, l), bool)
    if r.random() < .5:  # la pièce ne remplit pas l'image : autour, un décor chargé
        q = np.array([[0, 0], [l, 0], [l, h], [0, h]], np.float32) + r.uniform(-.05, .38, (4, 2)) * [[l, h], [-l, h], [-l, -h], [l, -h]]; m = np.zeros((h, l), np.uint8); cv2.fillPoly(m, [q.astype(np.int32)], 1); fond = tole(r, h, l)
        for _ in range(int(r.integers(3, 14))): piege(r, fond)
        dehors = m == 0; g[dehors] = fond[dehors]
    for _ in range(int(r.integers(1, 5)) if r.random() < .78 else 0):
        n = str(r.choice(TYPES[1:], p=[.12, .42, .14, .12, .08, .12])); avant = g.copy(); m = defaut(r, g, n); g[dehors] = avant[dehors]; ou = (m > .12) & ~dehors & (np.abs(g - avant) > .012)
        if n in ("bosse", "coulure"): ou = (m > .25) & ~dehors
        if ou.sum() < 12: g[:] = avant; continue
        y, x = np.nonzero(ou); x1, x2, y1, y2 = x.min(), x.max() + 1, y.min(), y.max() + 1; c = np.s_[max(0, y1 - 15):y2 + 15, max(0, x1 - 15):x2 + 15]
        if np.abs(g - avant)[ou].mean() < max(.035, 1.1 * float((avant[c] - cv2.GaussianBlur(avant[c], (0, 0), 6)).std())): g[:] = avant; continue  # invisible à l'œil : ne pas apprendre à l'inventer
        if (ou.sum() < .5 * ((m > .12).sum() + 1)) and n != "bosse" and dehors.any() and max(x2 - x1, y2 - y1) < 20: g[:] = avant; continue
        b.append((x1, y1, x2, y2)); t.append(TYPES.index(n))
    if r.random() < .5: g *= 1 + lisse(r, h, l, 500, r.uniform(0, .15))
    g = cv2.GaussianBlur(np.clip(g, 0, 1.1), (0, 0), r.uniform(.4, 1.4)); g = np.clip(g, 0, 1)**r.uniform(.7, 1.4); g = np.clip(g * r.uniform(.6, 1.15) + r.normal(0, r.uniform(.002, .03), g.shape), 0, 1)
    i = (g * 255).astype(np.uint8)
    if r.random() < .6: i = cv2.imdecode(cv2.imencode(".jpg", i, [cv2.IMWRITE_JPEG_QUALITY, int(r.integers(45, 95))])[1], 0)
    return i, elargir(np.array(b, np.float32).reshape(-1, 4), h, l), np.array(t, np.int64)

def elargir(b, h, l, bord=BORD):
    """Une rayure très fine donne un cadre trop mince pour le réseau : au moins « bord » pixels."""
    b = b.copy()
    for i, n in ((0, l), (1, h)): c, d = (b[:, i] + b[:, i + 2]) / 2, np.maximum(b[:, i + 2] - b[:, i], bord) / 2; b[:, i], b[:, i + 2] = (c - d).clip(0, n), (c + d).clip(0, n)
    return b

if __name__ == "__main__" and sys.argv[1:2] == ["voir"]:
    t = time.time(); v = []
    for k in range(12):
        i, b, n = image(10**6 + k); i = cv2.cvtColor(i, cv2.COLOR_GRAY2BGR)
        for (x, y, x2, y2), j in zip(b.astype(int), n): cv2.rectangle(i, (x, y), (x2, y2), (0, 0, 255), 2); cv2.putText(i, TYPES[j], (x, max(12, y - 4)), 0, .7, (0, 0, 255), 2)
        v.append(cv2.resize(i, (480, 480), interpolation=cv2.INTER_AREA))
    cv2.imwrite(str(Path(sys.argv[2]) / "depart.png"), np.vstack([np.hstack(v[k:k + 4]) for k in (0, 4, 8)])); print(round((time.time() - t) / 12, 2), "s par image")

# ---------- vraies photos ----------
def preparer(d):
    """Une seule liste : photo, cadres [x1, y1, x2, y2] en pixels, types (0 = à éviter), et son rôle : apprendre, régler le seuil, ou l'examen final."""
    d = Path(d); l = []; lire = lambda f: cv2.imdecode(np.fromfile(f, np.uint8), cv2.IMREAD_GRAYSCALE); somme = lambda f: hashlib.sha256(f.read_bytes()).hexdigest(); dixieme = lambda x: int(hashlib.sha256(x.encode()).hexdigest(), 16) % 10
    def ajouter(f, b, t, source, role, **k): l.append(dict(fichier=str(f), cadres=[[float(v) for v in x] for x in b], types=t, source=source, role=role, **k))
    pieces = {somme(f): d / "propre" / "ann" / (f.name + ".json") for f in (d / "propre" / "img").glob("*")}  # les mêmes photos, avec le contour de chaque pièce
    contour = lambda o: o["points"]["exterior"]
    for f in sorted((d / "auto" / "ann").glob("*.json")):
        p = d / "auto" / "img" / f.name[:-5]; i = lire(p) if p.is_file() else None; j = json.loads(f.read_text(encoding="utf-8")); n = int("".join(c for c in f.name.split(".")[0] if c.isdigit())) % 100
        if i is None or i.shape != (j["size"]["height"], j["size"]["width"]): continue
        b = [(*np.min(contour(o), 0), *np.max(contour(o), 0)) for o in j["objects"]]; t = [TYPES.index(AUTO[o["classTitle"]]) if o["classTitle"] in AUTO else 0 for o in j["objects"]]
        q = pieces.get(somme(p)); q = [contour(o) for o in json.loads(q.read_text(encoding="utf-8"))["objects"] if o["classTitle"] in CARROSSERIE] if q and q.is_file() else []
        ajouter(p, b, t, "auto", "examen" if n >= 88 else "seuil" if n >= 80 else "apprendre", carrosserie=q)  # des numéros voisins montrent parfois la même voiture : ils restent ensemble
    for f in sorted((d / "metal" / "labels").glob("*/*.txt")):
        p = d / "metal" / "images" / f.parent.name / (f.stem + ".jpg"); i = lire(p) if p.is_file() else None
        if i is None: continue
        b, t = [], []
        for x in f.read_text().splitlines():
            v = np.array(x.split(), float); q = v[1:].reshape(-1, 2) * i.shape[::-1]; b.append((*q.min(0), *q.max(0))); t.append(TYPES.index(METAL[int(v[0])]))
        if any((x[2] - x[0]) * (x[3] - x[1]) > .15 * i.size for x in b): continue  # un cadre autour de presque toute la pièce : il apprendrait à tout entourer
        ajouter(p, b, t, "metal", "examen" if f.parent.name == "test" else "seuil" if dixieme(re.sub(r"_CAM.*|_png.*", "", re.sub(r"^\d+_", "", p.name))) == 0 else "apprendre")  # découpé par pièce
    vus = set()
    for f in sorted((d / "avion").glob("**/labels/*.txt"), key=lambda f: (f.parts[-3] != "test", f)):
        p = next((x for x in (f.parent.parent / "images").glob(f.stem + ".*")), None); i = lire(p) if p else None
        if i is None or (s := somme(p)) in vus: continue  # quelques photos sont en double
        vus.add(s); v = np.array([x.split() for x in f.read_text().splitlines() if x.strip()], float).reshape(-1, 5); h, k = i.shape
        ajouter(p, np.column_stack([v[:, 1] - v[:, 3] / 2, v[:, 2] - v[:, 4] / 2, v[:, 1] + v[:, 3] / 2, v[:, 2] + v[:, 4] / 2]) * [k, h, k, h], [[1, 4, 0][int(x)] for x in v[:, 0]], "avion", "examen" if f.parts[-3] == "test" else "apprendre")  # bosse, fissure, rivet abîmé : à éviter
    for p in sorted((d / "sain" / "img").glob("*.jpg")): n = dixieme(p.name); ajouter(p, [], [], "sain", "examen" if n < 2 else "seuil" if n == 2 else "apprendre")
    for f in sorted((d / "peinture" / "ann").glob("*.txt")):
        p = d / "peinture" / "img" / (f.stem + ".jpg"); i = lire(p) if p.is_file() else None
        if i is None: continue
        v = np.array([x.split()[:5] for x in f.read_text().splitlines() if x.strip()], float).reshape(-1, 5); h, k = i.shape
        ajouter(p, np.column_stack([v[:, 1] - v[:, 3] / 2, v[:, 2] - v[:, 4] / 2, v[:, 1] + v[:, 3] / 2, v[:, 2] + v[:, 4] / 2]) * [k, h, k, h], [TYPES.index(PEINTURE[int(x)]) for x in v[:, 0]], "peinture", {2: "seuil", 4: "examen"}.get((int(f.stem) - 1) // 16 % 5, "apprendre"))  # des numéros voisins montrent la même planche : ils restent ensemble
    (d / "photos.json").write_text(json.dumps(l), encoding="utf-8")
    for k in dict.fromkeys(p["source"] for p in l): print(k, {e: (sum(p["role"] == e for p in l if p["source"] == k), {TYPES[j] if j else "à éviter": n for j in range(7) if (n := sum(p["types"].count(j) for p in l if p["source"] == k and p["role"] == e))}) for e in ("apprendre", "seuil", "examen")}, "| avec carrosserie", sum(bool(p.get("carrosserie")) for p in l if p["source"] == k and p["role"] == "apprendre"))

def ouvrir(p):
    i = cv2.imdecode(np.fromfile(p["fichier"], np.uint8), cv2.IMREAD_GRAYSCALE)
    for c in p.get("effacer", ()): x, y, x2, y2 = (int(v) for v in c); z = np.s_[max(0, y - 14):y2 + 14, max(0, x - 14):x2 + 14]; m = np.zeros_like(i); m[max(0, y - 3):y2 + 3, max(0, x - 3):x2 + 3] = 1; i[z] = cv2.inpaint(i[z], m[z], 5, cv2.INPAINT_TELEA)  # un vrai défaut, sur une photo dite sans défaut
    return i, np.array(p["cadres"], np.float32).reshape(-1, 4), np.array(p["types"], np.int64)

def vue(r, i, b, t, cote=COTE, masque=None, pieges=()):
    """Une vue de la photo : entière ou de près, retournée, plus claire ou plus sombre. Renvoie (0 à 1, cadres, types), puis le masque s'il y en a un.
    pieges : des endroits sans défaut qui ont déjà trompé une IA, à revoir plus souvent."""
    h, l = i.shape; c = max(h, l); trompe = pieges[r.integers(len(pieges))] if len(pieges) and r.random() < .6 else None
    if trompe is not None: c = int(min(c, max(200, min(h, l) * np.exp(r.uniform(np.log(.35), np.log(1.1))))))
    elif r.random() < .7 and c > 400: c = int(np.exp(r.uniform(np.log(280), np.log(min(1400, c)))))
    ch, cl = min(h, c), min(l, c); y, x = int(r.integers(0, h - ch + 1)), int(r.integers(0, l - cl + 1))
    if trompe is not None or (t > 0).any() and r.random() < .85:  # garder ce piège, ou un défaut, dans la vue
        d = trompe if trompe is not None else b[r.choice(np.flatnonzero(t > 0))]; x = int(np.clip((d[0] + d[2]) / 2 - cl * r.uniform(.25, .75), 0, l - cl)); y = int(np.clip((d[1] + d[3]) / 2 - ch * r.uniform(.25, .75), 0, h - ch))
    v = i[y:y + ch, x:x + cl]; e = cote / max(v.shape); v = cv2.resize(v, None, fx=e, fy=e, interpolation=cv2.INTER_AREA if e < 1 else cv2.INTER_LINEAR)
    if masque is not None: masque = cv2.resize(masque[y:y + ch, x:x + cl], v.shape[::-1], interpolation=cv2.INTER_NEAREST)
    if len(b):
        q = (b - [x, y, x, y]) * e; aire = (q[:, 2] - q[:, 0]) * (q[:, 3] - q[:, 1]); q[:, 0::2] = q[:, 0::2].clip(0, v.shape[1]); q[:, 1::2] = q[:, 1::2].clip(0, v.shape[0]); w, k = q[:, 2] - q[:, 0], q[:, 3] - q[:, 1]
        ok = (w > 1) & (k > 1) & (w * k > .25 * aire); b, t = q[ok], t[ok]
    if r.random() < .5: v = v[:, ::-1]; masque = None if masque is None else masque[:, ::-1]; b = np.column_stack([v.shape[1] - b[:, 2], b[:, 1], v.shape[1] - b[:, 0], b[:, 3]])
    if r.random() < .3: v = v[::-1]; masque = None if masque is None else masque[::-1]; b = np.column_stack([b[:, 0], v.shape[0] - b[:, 3], b[:, 2], v.shape[0] - b[:, 1]])
    v = v.astype(np.float32) / 255 * r.uniform(.7, 1.3) + r.uniform(-.08, .08) + r.normal(0, r.uniform(0, .02), v.shape)
    o = np.clip(v, 0, 1).astype(np.float32), elargir(b.astype(np.float32).reshape(-1, 4), *v.shape), t; return o if masque is None else (*o, masque)

def vraie(graine, p):
    """Une vue d'une vraie photo, en évitant les pièces cassées ou absentes (ni défaut appris, ni tôle bonne)."""
    r = np.random.default_rng(graine); mieux = None; o = ouvrir(p)
    for _ in range(6):
        v, b, t = vue(r, *o, pieges=p.get("pieges", ())); z = float(((b[:, 2] - b[:, 0]) * (b[:, 3] - b[:, 1]))[t == 0].sum()) / v.size
        if mieux is None or z < mieux[0]: mieux = (z, v, b[t > 0], t[t > 0])
        if z < .05: break
    return mieux[1:]

def peindre(graine, p):
    """Des défauts dessinés sur la vraie peinture d'une vraie voiture, seulement sur la carrosserie ; ses vrais défauts restent."""
    r = np.random.default_rng(graine); i, b, t = ouvrir(p); m = np.zeros(i.shape, np.uint8)
    for q in p["carrosserie"]: cv2.fillPoly(m, [np.array(q, np.int32)], 1)
    for _ in range(8):
        v, c, n, k = vue(r, i, b, t, masque=m); casse = float(((c[:, 2] - c[:, 0]) * (c[:, 3] - c[:, 1]))[n == 0].sum()) / v.size
        if casse < .05 and k.mean() > .15: break
    c, n = [*c[n > 0]], [*n[n > 0]]; atelier_ = r.random() < .6; bords = aretes(v) if atelier_ else (); ou = k.astype(bool); k = cv2.erode(k.astype(np.uint8), np.ones((9, 9))) > 0; g = v.copy()
    if atelier_: x, y = poser(r, g, ou, dessiner_atelier(r, bords), int(r.integers(1, 5))); c += x; n += y
    for _ in range(0 if atelier_ else int(r.integers(1, 5))):
        q = str(r.choice(TYPES[1:], p=[.1, .6, .12, .05, .05, .08])); avant = g.copy(); d = defaut(r, g, q); g[~k] = avant[~k]; ou = (d > (.25 if q in ("bosse", "coulure") else .12)) & k
        if q not in ("bosse", "coulure"): ou &= np.abs(g - avant) > .012
        if ou.sum() < 12: g = avant; continue
        y, x = np.nonzero(ou); x1, x2, y1, y2 = x.min(), x.max() + 1, y.min(), y.max() + 1; z = np.s_[max(0, y1 - 15):y2 + 15, max(0, x1 - 15):x2 + 15]
        if np.abs(g - avant)[ou].mean() < max(.035, 1.1 * float((avant[z] - cv2.GaussianBlur(avant[z], (0, 0), 6)).std())) or ou.sum() < .5 * ((d > .12).sum() + 1) and q != "bosse": g = avant; continue  # invisible, ou coupé par le bord
        c.append((x1, y1, x2, y2)); n.append(TYPES.index(q))
    return np.clip(g, 0, 1).astype(np.float32), elargir(np.array(c, np.float32).reshape(-1, 4), *g.shape), np.array(n, np.int64)

def arrondi(h, l, r_, bord=0):
    """Masque d'un rectangle à coins ronds."""
    m = np.zeros((h, l), np.uint8); a, b = bord, bord + r_; cv2.rectangle(m, (b, a), (l - 1 - b, h - 1 - a), 1, -1); cv2.rectangle(m, (a, b), (l - 1 - a, h - 1 - b), 1, -1)
    for x in (b, l - 1 - b):
        for y in (b, h - 1 - b): cv2.circle(m, (x, y), r_, 1, -1)
    return m > 0

def telephone(r, decor):
    """Un téléphone à plat, de face (verre noir, écran éteint ou allumé) ou de dos. decor : une photo, pour les reflets et l'écran."""
    h, l = int(r.integers(760, 960)), 440; ray = int(r.integers(18, 62)); forme = arrondi(h, l, ray); d = cv2.resize(decor, (l, h), interpolation=cv2.INTER_AREA)
    if r.random() < .55:  # de face
        g = np.full((h, l), r.uniform(.02, .16), np.float32); e = arrondi(h, l, max(4, ray - 12), int(r.integers(6, 22)))
        if r.random() < .22: g[e] = (d * r.uniform(.4, 1.))[e]  # écran allumé
        else: g[e] += r.uniform(0, .05)
        x = l // 2; cv2.circle(g, (x, int(r.integers(28, 46))), int(r.integers(6, 11)), .01, -1, cv2.LINE_AA) if r.random() < .6 else cv2.ellipse(g, (x, 30), (int(r.integers(35, 80)), 14), 0, 0, 360, .01, -1, cv2.LINE_AA)
        g += cv2.GaussianBlur(d, (0, 0), r.uniform(2, 14)) * r.uniform(.02, .45)  # la pièce se reflète dans le verre
    else:  # de dos
        g = np.full((h, l), r.uniform(.06, .9), np.float32) + lisse(r, h, l, r.uniform(150, 400), r.uniform(0, .08)); g += cv2.GaussianBlur(d, (0, 0), r.uniform(12, 40)) * r.uniform(0, .25)
        a, b = int(r.integers(120, 300)), int(r.integers(110, 330)); y, x = int(r.integers(18, 46)), int(r.integers(18, max(19, l - b - 17))); m = arrondi(a, b, int(r.integers(14, 50))); z = g[y:y + a, x:x + b]; z[m] = z[m] * r.uniform(.6, 1.3) + r.uniform(-.05, .05); R = int(r.integers(20, 48))
        for k in range(int(r.integers(1, 5))):
            c = (x + int((.3 + .42 * (k % 2)) * b), y + int((.27 + .45 * (k // 2)) * a)); cv2.circle(g, c, R + 6, float(r.uniform(.2, .8)), -1, cv2.LINE_AA); cv2.circle(g, c, R, .03, -1, cv2.LINE_AA); cv2.circle(g, (c[0] - R // 3, c[1] - R // 3), max(2, R // 6), float(r.uniform(.3, .9)), -1, cv2.LINE_AA)
        if r.random() < .6: cv2.ellipse(g, (l // 2, int(h * r.uniform(.4, .55))), (int(r.integers(18, 44)),) * 2, 0, 0, 360, float(g.mean() + r.uniform(-.2, .3)), int(r.choice([-1, 3])), cv2.LINE_AA)
        if r.random() < .4: z = np.zeros((h, l), np.uint8); cv2.putText(z, "".join(r.choice([*"ABCDEGIMNORSTUX"], 7)), (int(r.integers(60, 200)), int(h * r.uniform(.7, .93))), 0, float(r.uniform(.6, 1.5)), 255, 2, cv2.LINE_AA); g += z / 255 * r.uniform(-.2, .3)
    if r.random() < .5:  # reflet d'une fenêtre ou d'une lampe : bord droit et doux, pas un défaut
        m = np.zeros((h, l), np.float32); x, y = r.uniform(0, l), r.uniform(0, h); w, k, a = r.uniform(40, 260), r.uniform(60, 420), r.uniform(-.5, .5); q = np.array([[-w, -k], [w, -k], [w, k], [-w, k]]) / 2 @ np.array([[np.cos(a), np.sin(a)], [-np.sin(a), np.cos(a)]]) + (x, y); cv2.fillPoly(m, [q.astype(np.int32)], 1.); g += cv2.GaussianBlur(m, (0, 0), r.uniform(1, 20)) * r.uniform(.05, .6)
    for _ in range(int(r.integers(0, 5))): g += tache(r, h, l, float(r.uniform(30, 110)), .1, r.uniform(1, 1.6)) * r.uniform(-.03, .05)  # traces de doigts : pas un défaut
    return g.astype(np.float32), forme

def tenir(graine, p):
    """Un téléphone tenu devant la caméra, devant une vraie photo d'intérieur. Presque un sur deux n'a aucun défaut."""
    r = np.random.default_rng(graine); i = ouvrir(p)[0]; zero = np.zeros((0, 4), np.float32), np.zeros(0, np.int64); v, *_ = vue(r, i, *zero); h, l = v.shape; g, forme = telephone(r, cv2.flip(i, 1).astype(np.float32) / 255); H, L = g.shape
    ht = r.uniform(.45, 1.25) * h; c = np.array([l * r.uniform(.3, .7), h * r.uniform(.35, .65)]); a = r.normal(0, .35) + (np.pi / 2 if r.random() < .25 else 0); coins = np.array([[-L, -H], [L, -H], [L, H], [-L, H]], np.float32) / 2 * ht / H
    q = (coins @ np.array([[np.cos(a), np.sin(a)], [-np.sin(a), np.cos(a)]]) + c + r.normal(0, .035 * ht, (4, 2))).astype(np.float32); M = cv2.getPerspectiveTransform(np.array([[0, 0], [L, 0], [L, H], [0, H]], np.float32), q); w = lambda x: cv2.warpPerspective(x, M, (l, h), flags=cv2.INTER_AREA)
    dedans = w(forme.astype(np.float32)); doigts = np.zeros((h, l), np.float32)
    for _ in range(int(r.integers(1, 5))):  # des doigts passent devant les bords
        k = int(r.integers(4)); s = r.uniform(.1, .9); b = q[k] * (1 - s) + q[(k + 1) % 4] * s; n = c - b; n = n / (np.linalg.norm(n) + 1e-6); e = ht * r.uniform(.05, .085); cv2.line(doigts, *(tuple(int(z) for z in b + n * d) for d in (-ht * .35, ht * r.uniform(0, .1))), 1., max(3, int(e)), cv2.LINE_AA)
    doigts = cv2.GaussianBlur(doigts, (0, 0), 1.2); net = (dedans > .9) & (doigts < .1); cadres, types = [], []
    for _ in range(int(r.integers(1, 7)) if r.random() < .56 else 0):
        t = str(r.choice(["rayure", "fissure", "eclat"], p=[.8, .12, .08])); avant = g.copy(); m = defaut(r, g, t); m[~forme] = 0; x = np.clip(w(m), 0, 1); fond = w(np.clip(avant, 0, 1.2)); ecart = np.abs(w(np.clip(g, 0, 1.2)) - fond); ou = (x > .12) & net & (ecart > .02)
        if ou.sum() < 14 or ou.sum() < .4 * ((x > .12).sum() + 1): g = avant; continue  # caché par un doigt ou hors du téléphone
        y, z = np.nonzero(ou); autour = np.s_[max(0, y.min() - 12):y.max() + 13, max(0, z.min() - 12):z.max() + 13]
        if ecart[ou].mean() < max(.05, 1.2 * float((fond - cv2.GaussianBlur(fond, (0, 0), 6))[autour].std())): g = avant; continue  # noyé dans l'image : personne ne le verrait
        cadres.append((z.min(), y.min(), z.max() + 1, y.max() + 1)); types.append(TYPES.index(t))
    bord = cv2.GaussianBlur(cv2.morphologyEx(dedans, cv2.MORPH_GRADIENT, np.ones((3, 3))), (0, 0), .8) * r.uniform(-.2, .5); v = v * (1 - dedans) + np.clip(w(np.clip(g, 0, 1.2)), 0, 1.2) * dedans + bord; peau = r.uniform(.3, .8) + lisse(r, h, l, 30, .03); v = v * (1 - doigts) + peau * doigts
    return np.clip(v, 0, 1).astype(np.float32), elargir(np.array(cadres, np.float32).reshape(-1, 4), h, l), np.array(types, np.int64)

def visibles(v, b):
    """Vrai si chaque défaut ressort encore de ce qui l'entoure : ne jamais apprendre à inventer un défaut noyé dans le bruit."""
    d = np.abs(v - cv2.GaussianBlur(v, (0, 0), 6)); h, l = v.shape
    for x, y, x2, y2 in np.asarray(b, int).reshape(-1, 4):
        if np.percentile(d[max(0, y):y2, max(0, x):x2], 98) < 2.2 * np.percentile(d[max(0, y - 25):y2 + 25, max(0, x - 25):x2 + 25], 75) + .02: return False
    return True

def abimer(graine, v, b, t):
    """Une image de caméra d'atelier n'est jamais parfaite : flou, bougé, compression, lumière."""
    r = np.random.default_rng(graine + 1); v = v.astype(np.float32)
    if r.random() < .08 and len(v): u = uv.imiter(r, v); u = uv.reveler((u * 255).astype(np.uint8)).astype(np.float32) / 255 if r.random() < .85 else u; v = u if visibles(u, b) else v  # comme sous une lampe UV
    if r.random() < .3: v = np.clip(v, 0, 1)**r.uniform(.6, 1.6)
    if r.random() < .25: v = cv2.GaussianBlur(v, (0, 0), r.uniform(.4, 1.3))
    elif r.random() < .12: n = int(r.integers(3, 8)); q = np.zeros((n, n), np.float32); cv2.line(q, *((0, n // 2), (n - 1, n // 2)) if r.random() < .5 else ((n // 2, 0), (n // 2, n - 1)), 1.); v = cv2.filter2D(v, -1, q / q.sum())
    if r.random() < .3: v = np.clip(v + r.normal(0, r.uniform(.005, .03), v.shape), 0, 1)
    if r.random() < .4: v = cv2.imdecode(cv2.imencode(".jpg", (np.clip(v, 0, 1) * 255).astype(np.uint8), [cv2.IMWRITE_JPEG_QUALITY, int(r.integers(35, 95))])[1], 0) / 255
    return np.clip(v, 0, 1).astype(np.float32), b, t

# ---------- défauts d'atelier : tôles laquées, éclats, frottements, bords écaillés ----------
def aretes(g):
    """Les longs bords droits de l'image : c'est là que la peinture s'écaille."""
    c = cv2.Canny((cv2.GaussianBlur(g, (0, 0), 1.5).clip(0, 1) * 255).astype(np.uint8), 30, 90); q = cv2.HoughLinesP(c, 1, np.pi / 180, 90, minLineLength=130, maxLineGap=10)
    return np.zeros((0, 4), np.float32) if q is None else q.reshape(-1, 4).astype(np.float32)

def abime_atelier(r, g, t, bords=()):
    """Dessine sur g un défaut comme ceux d'une ligne de montage, et renvoie son masque : la peinture part jusqu'à l'apprêt, plus clair ou plus sombre."""
    h, l = g.shape; lu = lambda a, b: float(np.exp(r.uniform(np.log(a), np.log(b)))); s = 1 if r.random() < .78 else -1
    if t == "longue":  # bouts pointus, bords irréguliers, parfois une petite coupure
        p = courbe(r, h, l, lu(50, 520), r.choice([.002, .01, .03])); n = len(p); k = np.linspace(0, 1, n); e = lu(1.4, 9) * np.clip(np.minimum(k, 1 - k) * r.uniform(2.5, 12), .12, 1) * np.clip(1 + cv2.blur(r.normal(0, .5, (n, 1)).astype(np.float32), (1, 3))[:, 0], .3, 1.7)
        if r.random() < .5: k = int(r.integers(n)); e[k:k + int(r.integers(1, max(2, n // 8)))] = 0
        m = trait(h, l, p, e); c = lu(.12, .6) * s; g += c * m
        if r.random() < .4: g += .35 * c * np.roll(m, tuple(int(z) for z in r.integers(-2, 3, 2)), (0, 1)) * (m < .3) * r.choice([-1, 1])
    elif t == "fine":  # un cheveu, très long, qui s'efface par endroits
        p = courbe(r, h, l, lu(110, 760), r.choice([.0005, .002, .008])); m = trait(h, l, p, np.full(len(p), lu(.5, 1.6))) * np.clip(r.uniform(.35, .9) + lisse(r, h, l, 120, r.uniform(0, .3)), .05, 1); g += lu(.1, .5) * s * m
    elif t == "frottement":  # beaucoup de petits traits serrés, presque dans le même sens
        o = r.uniform(.05, .95, 2) * (l, h); a = r.uniform(0, np.pi); R = lu(5, 34); m = np.zeros((h, l), np.float32)
        def petit(q, n, b, e): d = np.array([np.cos(b), np.sin(b)]) * n / 2; return trait(h, l, np.linspace(q - d, q + d, 6), np.full(6, e))
        for _ in range(int(r.integers(5, 28))): m = np.maximum(m, petit(o + r.normal(0, R, 2) * (1, .7), lu(4, 26), a + r.normal(0, .15) + (np.pi / 2 if r.random() < .15 else 0), lu(.6, 2.6)) * r.uniform(.3, 1))
        for _ in range(int(r.integers(1, 4)) if r.random() < .5 else 0): m = np.maximum(m, petit(o + r.normal(0, 1.2 * R, 2), lu(20, 80), r.uniform(0, np.pi), lu(.5, 1.3)) * r.uniform(.4, 1))
        g += lu(.1, .45) * s * m
    elif t == "bord" and len(bords):  # une bande déchirée le long d'une arête
        q = bords[r.integers(len(bords))].astype(float); a, b = q[:2], q[2:]; L = float(np.hypot(*(b - a))); u = (b - a) / L; n = np.array([-u[1], u[0]]) * r.choice([-1, 1]); c = min(L, lu(45, 520)); d = r.uniform(0, L - c); k = np.arange(0, c, 1.5)
        w = lu(2.5, 14); f = lambda z: np.interp(k, np.arange(0, c + z, z), r.normal(0, 1, len(np.arange(0, c + z, z)))); e = np.clip(w * (1 + .3 * f(40) + r.uniform(.1, .45) * f(4)) * np.clip(np.minimum(k, c - k) / (.12 * c + 1), 0, 1), .3, None)
        bas = a + u * (d + k)[:, None] + n * r.uniform(-1.5, 2.5); haut = bas + n * e[:, None]; q = np.vstack([bas, haut[::-1]]); x, y = (q.min(0) - 3).astype(int).clip(0), np.minimum((q.max(0) + 4).astype(int), (l, h)); m = np.zeros((h, l), np.float32)
        if (y - x < 3).any(): return m
        z = np.zeros(((y[1] - x[1]) * 3, (y[0] - x[0]) * 3), np.uint8); cv2.fillPoly(z, [np.round((q - x) * 3).astype(np.int32)], 255, cv2.LINE_AA); m[x[1]:y[1], x[0]:y[0]] = cv2.resize(z, tuple(int(i) for i in y - x), interpolation=cv2.INTER_AREA).astype(np.float32) / 255
        v = float(g[m > .5].mean()) if (m > .5).any() else .5; c = lu(.15, .6); v = v - c if v - c > 0 and (r.random() < .6 or v + c > 1) else v + c; g[:] = g * (1 - m) + v * m
        if r.random() < .6: g += trait(h, l, haut, np.full(len(haut), lu(.5, 1.7))) * r.uniform(.1, .45)  # la cassure brille
    else:  # éclat : une petite forme nette
        m = tache(r, h, l, lu(6, 34), r.uniform(.1, .4), r.uniform(1, 2.4)); g += lu(.12, .6) * s * m; g -= r.uniform(-.1, .15) * s * (cv2.dilate(m, np.ones((3, 3))) - m)
    return m

def poser(r, g, ou, faire, n):
    """Pose jusqu'à n défauts sur g, seulement là où « ou » est vrai, et seulement s'ils se voient. faire(g) dessine et renvoie (masque, type)."""
    b, t = [], []
    for _ in range(n):
        avant = g.copy(); m, j = faire(g); g[~ou] = avant[~ou]; k = (m > .12) & ou & (np.abs(g - avant) > .012)
        if k.sum() < 12: g[:] = avant; continue
        y, x = np.nonzero(k); x1, x2, y1, y2 = x.min(), x.max() + 1, y.min(), y.max() + 1; z = np.s_[max(0, y1 - 15):y2 + 15, max(0, x1 - 15):x2 + 15]; bruit = float(np.median(np.abs(avant[z] - cv2.GaussianBlur(avant[z], (0, 0), 6))))
        if np.abs(g - avant)[k].mean() < max(.03, 1.8 * bruit) or k.sum() < .5 * ((m > .12).sum() + 1): g[:] = avant; continue  # personne ne le verrait, ou coupé par le bord de la tôle
        b.append((x1, y1, x2, y2)); t.append(j)
    return b, t

def dessiner_atelier(r, bords):
    def faire(g): t = str(r.choice(["longue", "fine", "frottement", "eclat", "bord"], p=[.27, .2, .15, .24, .14])); return abime_atelier(r, g, t, bords), TYPES.index("eclat" if t in ("eclat", "bord") else "rayure")
    return faire

def laque(r, i):
    """Une tôle laquée : elle reflète la photo i (sol, lampes, gens) comme un miroir un peu flou. Renvoie (image, où est la tôle)."""
    lu = lambda a, b: float(np.exp(r.uniform(np.log(a), np.log(b)))); zero = np.zeros((0, 4), np.float32), np.zeros(0, np.int64); v = vue(r, i, *zero)[0]; h, l = v.shape; Y, X = np.mgrid[:h, :l].astype(np.float32)
    d = cv2.GaussianBlur(v, (0, 0), lu(.7, 7)); a = r.uniform(0, 16); d = cv2.remap(d, X + lisse(r, h, l, r.uniform(120, 400), a), Y + lisse(r, h, l, r.uniform(120, 400), a), cv2.INTER_LINEAR, borderMode=cv2.BORDER_REFLECT)  # la tôle est courbe
    k = r.uniform(.15, .85); g = r.uniform(.03, .65) * (1 - .6 * k) + k * d + lisse(r, h, l, r.uniform(150, 500), r.uniform(0, .1)); tole_ = np.ones((h, l), bool)
    if r.random() < .3: g += lisse(r, h, l, 1.2, r.uniform(.01, .07)) * np.clip(g * 1.6, .3, 1)  # paillettes
    def droite(): a = r.uniform(0, np.pi); q = r.uniform(.1, .9, 2) * (l, h); u, w = (X - q[0]) * np.cos(a) + (Y - q[1]) * np.sin(a), -(X - q[0]) * np.sin(a) + (Y - q[1]) * np.cos(a); return w + r.normal(0, 2.5e-4) * u * u, u  # (distance à une ligne un peu courbe, position le long de la ligne)
    for _ in range(int(r.integers(0, 4))):  # plis de la carrosserie
        w, u = droite(); e = lu(6, 90); g += r.uniform(-.3, .3) * np.exp(-(w / e)**2)
        if r.random() < .35:  # une lampe se reflète sur le pli : clair, fin, parallèle au pli. Ce n'est pas une rayure
            o, c, n = r.uniform(-e, e), r.uniform(-l / 2, l / 2), lu(40, 500); g += r.uniform(.1, .5) * np.exp(-((w - o) / lu(.8, 5))**2) * np.clip((n - np.abs(u - c)) / (.35 * n), 0, 1)
    if r.random() < .35: w, _ = droite(); e = lu(2, 11); z = np.abs(w); g = np.where(z < e, r.uniform(0, .12), g + r.uniform(0, .3) * np.exp(-((z - e) / 1.6)**2)); tole_ &= z > e + 3  # espace entre deux tôles
    if r.random() < .55:  # la tôle s'arrête : derrière, le sol, un joint ou du cuir
        w, _ = droite(); w = w if (w < 0).mean() > .4 else -w; f = cv2.flip(v, 1) if r.random() < .6 else tole(r, h, l); f = f if f.shape == g.shape else tole(r, h, l); e = lu(1, 9); g = np.where(w > 0, f, g + r.uniform(-.2, .4) * (w > -e)); tole_ &= w < -e - 2
    for _ in range(int(r.integers(0, 3))):
        avant = g.copy(); piege(r, g); tole_ &= np.abs(g - avant) < .05
    return g.astype(np.float32), tole_

def reflet(graine, p):
    """Défauts d'atelier dessinés, nets, sur une tôle qui reflète ce qui l'entoure. Trois fois sur dix il n'y en a pas : un reflet n'est pas un défaut."""
    r = np.random.default_rng(graine); g, ou = laque(r, ouvrir(p)[0]); b, t = poser(r, g, ou, dessiner_atelier(r, aretes(g)), int(r.integers(1, 6)) if r.random() < .7 else 0)
    return np.clip(g, 0, 1).astype(np.float32), elargir(np.array(b, np.float32).reshape(-1, 4), *g.shape), np.array(t, np.int64)

# ---------- vraies photos d'atelier ----------
def epais(p, l): return np.vstack([np.linspace(a, b, max(2, int(np.hypot(*(np.subtract(b, a))) / 2))) for a, b in zip(p[:-1], p[1:])]).astype(np.float32), float(l)

def lire_atelier(p):
    """Une photo d'atelier : (image, la même sans ses défauts, liste de (type, lignes)). Les endroits douteux sont effacés dans les deux."""
    i = cv2.imdecode(np.fromfile(p["fichier"], np.uint8), 0); m = np.zeros(i.shape, np.uint8); [cv2.rectangle(m, tuple(x[:2]), tuple(x[2:]), 1, -1) for x in p["douteux"]]; i = cv2.inpaint(i, m, 5, cv2.INPAINT_TELEA); m[:] = 0
    d = [(TYPES.index(x["type"]), [epais(x["points"], x["large"])]) for x in p["defauts"]]; d = [(d[0][0], [y for x in d for y in x[1]])] if p["un"] and d else d
    for _, q in d: [cv2.polylines(m, [np.round(x).astype(np.int32)], False, 1, int(e) + 7) for x, e in q]
    return i, cv2.inpaint(i, m, 5, cv2.INPAINT_TELEA), d

def atelier(graine, p):
    """Une vue d'une vraie photo d'atelier : tournée, penchée, de près ou de loin. Une fois sur quatre, la même tôle sans ses défauts."""
    r = np.random.default_rng(graine); i, propre, d = lire_atelier(p); H, L = i.shape; sans = not d or r.random() < .25; h, l = (COTE, int(COTE * r.uniform(.56, 1)))[::1 if r.random() < .5 else -1]; c = float(np.exp(r.uniform(np.log(260), np.log(1.1 * max(H, L)))))
    a = r.uniform(-np.pi, np.pi) if r.random() < .5 else r.normal(0, .2); o = r.uniform(0, 1, 2) * (L, H)
    if d and r.random() < .65: x = d[r.integers(len(d))][1][0][0]; o = x[r.integers(len(x))] + r.uniform(-.4, .4, 2) * c * (l / COTE, h / COTE)
    elif p.get("pieges") and r.random() < .7: x = p["pieges"][r.integers(len(p["pieges"]))]; o = np.array([x[0] + x[2], x[1] + x[3]]) / 2 + r.uniform(-.35, .35, 2) * c * (l / COTE, h / COTE)
    q = np.array([[-l, -h], [l, -h], [l, h], [-l, h]], np.float32) / COTE * c / 2; q = q + r.normal(0, .03 * c, (4, 2)); q = (q * (r.choice([-1, 1]), 1)) @ np.array([[np.cos(a), np.sin(a)], [-np.sin(a), np.cos(a)]]) + o
    M = cv2.getPerspectiveTransform(q.astype(np.float32), np.array([[0, 0], [l, 0], [l, h], [0, h]], np.float32)); s = COTE / c; src = propre if sans else i; src = cv2.GaussianBlur(src, (0, 0), .45 / s) if s < .7 else src
    v = cv2.warpPerspective(src, M, (l, h), flags=cv2.INTER_LINEAR if s < 1.2 else cv2.INTER_CUBIC, borderValue=float(r.uniform(0, 255))).astype(np.float32) / 255; b, t = [], []
    for j, lignes in ([] if sans else d):
        z = [(cv2.perspectiveTransform(x[None], M)[0], e * s / 2) for x, e in lignes]; n = sum(len(x) for x, _ in z); z = [(x[k], e) for x, e in z if (k := ((x > -e) & (x < (l + e, h + e))).all(1)).any()]
        if sum(len(x) for x, _ in z) < .25 * n: continue
        b.append((min((x[:, 0] - e).min() for x, e in z), min((x[:, 1] - e).min() for x, e in z), max((x[:, 0] + e).max() for x, e in z), max((x[:, 1] + e).max() for x, e in z))); t.append(j)
    v = v * r.uniform(.6, 1.35) + r.uniform(-.1, .1); v = 1 - v if r.random() < .15 else v
    return np.clip(v, 0, 1).astype(np.float32), elargir(np.array(b, np.float32).reshape(-1, 4).clip(0, [l, h, l, h]), h, l), np.array(t, np.int64)

_pieces = {}
def pieces(l):
    """Les vrais défauts, détachés de leur tôle : [(ce qu'ils ajoutent à la peinture, masque, type)]."""
    cle = tuple(p["nom"] for p in l)
    if cle not in _pieces:
        o = []
        for p in l:
            i, propre, d = lire_atelier(p)
            for j, q in d if p["nom"] != "bord" else ():
                m = np.zeros(i.shape, np.uint8); [cv2.polylines(m, [np.round(x).astype(np.int32)], False, 255, int(e) + 5) for x, e in q]; y, x = np.nonzero(m); z = np.s_[max(0, y.min() - 4):y.max() + 5, max(0, x.min() - 4):x.max() + 5]
                o.append(((i[z].astype(np.float32) - propre[z]) / 255 * cv2.GaussianBlur(m[z].astype(np.float32) / 255, (0, 0), 1), m[z].astype(np.float32) / 255, j))
        _pieces[cle] = o
    return _pieces[cle]

def petites(l):
    """Les petits défauts des photos de peinture, détachés de leur planche. Seulement sur une peinture bien lisse : ailleurs, on emporterait les veines du bois."""
    if "petites" not in _pieces:
        o = []
        for p in l:
            i, b, t = ouvrir(p); i = i.astype(np.float32); H, L = i.shape
            for (x, y, x2, y2), j in zip(b.astype(int), t):
                a, c, e, f = max(0, x - 9), max(0, y - 9), min(L, x2 + 9), min(H, y2 + 9); z = i[c:f, a:e]; tour = np.ones(z.shape, bool); tour[y - c - 2:y2 - c + 2, x - a - 2:x2 - a + 2] = False; Y, X = np.mgrid[:z.shape[0], :z.shape[1]].astype(np.float32)
                if min(z.shape) < 12 or tour.sum() < 60: continue
                q = np.column_stack([X[tour], Y[tour], np.ones(tour.sum())]); k = np.linalg.lstsq(q, z[tour], rcond=None)[0]; d = z - (k[0] * X + k[1] * Y + k[2]); s = float(d[tour].std())
                if s > 3.2: continue
                m = cv2.dilate((np.abs(cv2.GaussianBlur(d, (0, 0), .7)) > max(4, 2.6 * s)).astype(np.uint8) * (~tour), np.ones((3, 3))); n, lab, st, _ = cv2.connectedComponentsWithStats(m); m = np.isin(lab, [q for q in range(1, n) if st[q][4] > 14]).astype(np.float32)
                if m.sum() < 16: continue
                m = cv2.GaussianBlur(m, (0, 0), .8); o.append((d / 255 * m, m, int(j)))
        _pieces["petites"] = o
    return _pieces["petites"]

def greffe(graine, p, vrais, peinture=()):
    """De vrais défauts, recollés sur une autre tôle : tournés, agrandis ou réduits, plus ou moins marqués. Une fois sur deux, les petits défauts des photos de peinture."""
    r = np.random.default_rng(graine); g, ou = laque(r, ouvrir(p)[0]); h, l = g.shape; petit = len(peinture) > 0 and (not vrais or r.random() < .5); bouts = petites(peinture) if petit else pieces(vrais)
    def coller(g):
        d, m, j = bouts[r.integers(len(bouts))]; s = float(np.exp(r.uniform(np.log(.5), np.log(2.2)))); a = r.uniform(0, 360); H, L = d.shape; M = cv2.getRotationMatrix2D((L / 2, H / 2), a, s); M[:, 2] += r.uniform(.08, .92, 2) * (l, h) - (L / 2, H / 2); w = lambda x: cv2.warpAffine(x, M, (l, h), flags=cv2.INTER_LINEAR if s > .8 else cv2.INTER_AREA)
        k = w(d); g += k * min(r.uniform(.7, 3 if petit else 1.5), max(.7, .45 / (float(np.abs(k).max()) + 1e-6))) * (-1 if r.random() < .15 else 1); return w(m) * (np.abs(k) > .02), j
    b, t = poser(r, g, ou, coller, int(r.integers(1, 8 if petit else 5))); return np.clip(g, 0, 1).astype(np.float32), elargir(np.array(b, np.float32).reshape(-1, 4), h, l), np.array(t, np.int64)

def melange(graine, l):
    """Sur cent images : 16 voitures abîmées, 7 avec des défauts dessinés dessus, 13 photos ordinaires sans défaut, 10 téléphones, 4 pièces de métal, 3 avions, 11 vraies photos d'atelier, 10 vrais défauts recollés ailleurs, 15 tôles laquées, 8 peintures à petits défauts, 3 dessins.
    Sans photo d'atelier, les tôles laquées prennent leur place."""
    r = np.random.default_rng(graine); k = r.random(); un = lambda s: l[s][r.integers(len(l[s]))]
    for s, part, f in (("auto", .16, vraie), ("peinte", .23, peindre), ("sain", .36, vraie), ("telephone", .46, tenir), ("metal", .50, vraie), ("avion", .53, vraie), ("atelier", .64, atelier), ("greffe", .74, lambda g, p: greffe(g, p, l.get("vrais"), l.get("peinture", ()))), ("peinture", .82, vraie), ("reflet", .97, reflet)):
        if k < part and l.get(s): return abimer(graine, *f(graine, un(s)))
    i, b, t = image(graine); return i.astype(np.float32) / 255, b, t

# ---------- entraînement et examen ----------
_listes = {}
def installer(l): global _listes; _listes = l; cv2.setNumThreads(1)
def fabriquer(graine): return melange(graine, _listes)

def flux(ex, n, avance=16):
    """Images fabriquées par plusieurs programmes, avec peu d'images en attente."""
    f = deque(ex.submit(fabriquer, k) for k in range(min(n, avance)))
    for k in range(n):
        yield f.popleft().result()
        if k + avance < n: f.append(ex.submit(fabriquer, k + avance))

def juger(m, images, seuils=(.4, .5, .6, .7)):
    """Images jamais apprises : défauts trouvés par type, cadres en trop, et images sans défaut avec une fausse alarme."""
    import torch
    m.eval(); vus = {s: np.zeros((len(TYPES), 3), int) for s in seuils}; trop = dict.fromkeys(seuils, 0); faux = dict.fromkeys(seuils, 0); propres = n = 0
    with torch.inference_mode():
        for i, b, t in images:
            n += 1; o = m([torch.from_numpy(i.astype(np.float32) / 255)[None].expand(3, -1, -1)])[0]; propres += not len(b)
            for s in seuils:
                k = o["scores"] >= s; q, y = o["boxes"][k].numpy(), o["labels"][k].numpy(); pris = np.zeros(len(q), bool)
                for c, j in zip(b, t):
                    w = (np.minimum(q[:, 2:], c[2:]) - np.maximum(q[:, :2], c[:2])).clip(0).prod(1) / np.maximum(1, np.minimum((q[:, 2:] - q[:, :2]).prod(1), (c[2:] - c[:2]).prod())) > .3; pris |= w
                    vus[s][j] += (1, w.any(), (y[w] == j).any())
                trop[s] += int((~pris).sum()); faux[s] += not len(b) and len(q) > 0
    return {str(s): dict(images=n, trouves={TYPES[j]: f"{vus[s][j][1]}/{vus[s][j][0]}" for j in range(1, len(TYPES))}, total=int(vus[s][1:, 0].sum()), vus=int(vus[s][1:, 1].sum()), bon_nom=int(vus[s][1:, 2].sum()), en_trop=trop[s], sans_defaut=propres, dont_fausse_alarme=faux[s]) for s in seuils}

def bilan(m, l, role, seuils=(.3, .4, .5, .6, .7, .8), dessins=60):
    """Le même examen pour chaque sorte de photo. « seuil » sert à choisir la confiance demandée ; « examen » reste intact jusqu'à la fin."""
    o = {s: juger(m, (ouvrir(p) for p in l if p["role"] == role and p["source"] == s), seuils) for s in dict.fromkeys(p["source"] for p in l if p["role"] == role)}
    return o | dict(dessins=juger(m, (image((5 if role == "examen" else 7) * 10**6 + k) for k in range(dessins)), seuils))

def resume(b, s): return " | ".join(f"{k} {x['vus']}/{x['total']}, {x['en_trop']} en trop" if (x := v[str(s)])["total"] else f"{k} {x['dont_fausse_alarme']}/{x['images']} fausses alarmes" for k, v in b.items())

class Ailleurs:
    """Le réseau reste sur la carte graphique ; les résultats reviennent."""
    def __init__(s, m): s.m = m
    def eval(s): s.m.eval()
    def __call__(s, l):
        import torch
        E = next(s.m.parameters()).device.type
        with torch.autocast(E, dtype=torch.float16, enabled=E == "cuda"): r = s.m([x.to(E) for x in l])
        return [{k: v.float().cpu() if v.is_floating_point() else v.cpu() for k, v in o.items()} for o in r]

def courant():
    """(branché ou non, charge en %) ; un ordinateur sans batterie est toujours branché."""
    if sys.platform != "win32": return True, 100
    b = (ctypes.c_ubyte * 12)(); ctypes.windll.kernel32.GetSystemPowerStatus(b); return b[0] != 0, b[2]

def eveil(oui):
    if sys.platform == "win32": ctypes.windll.kernel32.SetThreadExecutionState(0x80000001 if oui else 0x80000000)

def pieger(poids, dossier, atelier_=None):
    """Cherche ce qui trompe une première IA là où il n'y a pas de défaut : la suivante regardera ces endroits plus souvent. atelier_ : une liste de photos d'atelier, à la place des photos ordinaires."""
    import torch, photos_entrainer as P
    d = Path(dossier); f = d / "pieges.json"; o = json.loads(f.read_text(encoding="utf-8")) if f.is_file() else {}; E = "cuda" if torch.cuda.is_available() else "cpu"; m = P.relire(Path(poids)).to(E); t = time.time()
    l = json.loads(Path(atelier_).read_text(encoding="utf-8")) if atelier_ else [p for p in json.loads((d / "photos.json").read_text(encoding="utf-8")) if p["source"] == "sain" and p["role"] == "apprendre"]
    for p in l:
        i = cv2.imdecode(np.fromfile(p["fichier"], np.uint8), 0); q = []; eviter = [*p.get("douteux", []), *([min(v[0] for v in x["points"]) - x["large"], min(v[1] for v in x["points"]) - x["large"], max(v[0] for v in x["points"]) + x["large"], max(v[1] for v in x["points"]) + x["large"]] for x in p.get("defauts", []))]
        for s in (800, 1600):  # les deux regards de la station
            m.transform.min_size, m.transform.max_size = (s,), int(s * 1333 / 800); e = max(1, max(i.shape) / (1333 * s / 800)); v = cv2.resize(i, None, fx=1 / e, fy=1 / e, interpolation=cv2.INTER_AREA) if e > 1 else i
            with torch.inference_mode(), torch.autocast(E, dtype=torch.float16, enabled=E == "cuda"): r = m([torch.from_numpy(v.astype(np.float32) / 255).to(E)[None].expand(3, -1, -1)])[0]
            q += [[round(float(z), 1) for z in b] for b, n in zip((r["boxes"] * e).float().cpu().numpy(), r["scores"].tolist()) if n >= .35 and not any(min(b[2], z[2]) > max(b[0], z[0]) and min(b[3], z[3]) > max(b[1], z[1]) for z in eviter)][:12]
        o[p["fichier"]] = q
    f.write_text(json.dumps(o), encoding="utf-8"); print(len(l), "photos,", sum(bool(o[p["fichier"]]) for p in l), "avec un piège,", sum(len(o[p["fichier"]]) for p in l), "pièges,", round(time.time() - t), "s")

def entrainer(coco, dossier, sortie, tours=14000, lot=2, ouvriers=3, arret=0, atelier_=1):
    import torch, photos_entrainer as P
    E = "cuda" if torch.cuda.is_available() else "cpu"; S = Path(sortie); S.mkdir(parents=True, exist_ok=True); reprise = S / "reprise.pt"; l = json.loads((Path(dossier) / "photos.json").read_text(encoding="utf-8")); q = Path(dossier) / "pieges.json"; pieges = json.loads(q.read_text(encoding="utf-8")) if q.is_file() else {}
    q = Path(dossier) / "a_effacer.json"; effacer = json.loads(q.read_text(encoding="utf-8")) if q.is_file() else {}  # vrais défauts trouvés à l'œil sur des photos dites sans défaut : effacés, ou toute la photo écartée
    a = [p | dict(pieges=pieges.get(p["fichier"], []), effacer=effacer.get(p["fichier"], [])) for p in l if p["role"] == "apprendre" and effacer.get(p["fichier"]) != "photo"]; listes = {s: [p for p in a if p["source"] == s] for s in ("auto", "metal", "avion", "sain", "peinture")}; listes["peinte"] = [p for p in listes["auto"] if p["carrosserie"]]; listes["telephone"] = listes["reflet"] = listes["greffe"] = listes["sain"]; q = Path(dossier) / "atelier" / "atelier.json"
    if atelier_ and q.is_file():  # vraies photos d'atelier : celles avec un défaut comptent trois fois plus que les feuilles et les tôles sans défaut
        q = [p | dict(pieges=pieges.get(p["fichier"], [])) for p in json.loads(q.read_text(encoding="utf-8"))]; listes["vrais"] = [p for p in q if p["defauts"]]; listes["atelier"] = 3 * listes["vrais"] + [p for p in q if not p["defauts"]]; propres = []
        for p in listes["vrais"]: x = S / f"propre-{p['nom']}.png"; cv2.imencode(".png", lire_atelier(p)[1])[1].tofile(x); propres.append(dict(fichier=str(x), cadres=[], types=[]))
        listes["reflet"] = listes["greffe"] = listes["sain"] + max(1, len(listes["sain"]) // (3 * len(propres))) * propres
    elif not listes["peinture"]: listes["greffe"] = []
    print({k: len(v) for k, v in listes.items()}, E, flush=True)
    poids = torch.load(coco, weights_only=True, map_location="cpu"); forte = P.est_forte(poids); torch.manual_seed(1); torch.set_num_threads(2 if E == "cuda" else 10)
    m = P.vide(forte); suite = len(poids["roi_heads.box_predictor.cls_score.bias"]) == len(TYPES); m.load_state_dict({k: v.float() if v.is_floating_point() else v for k, v in poids.items() if suite or "box_predictor" not in k}, strict=suite); del poids  # suite : elle connaît déjà nos défauts, on la perfectionne doucement
    pret = lambda: (P.preparer(m), setattr(m.roi_heads.fg_bg_sampler, "batch_size_per_image", 256 if E == "cuda" else 96)); pret(); m.to(E)
    p = {n: x for n, x in m.named_parameters() if x.requires_grad}; g = [[x for n, x in p.items() if n.startswith("backbone.body")], [x for n, x in p.items() if not n.startswith("backbone.body")]]
    pas = (1.5e-4 if forte else 4e-4) * (.4 if suite else 1); o = torch.optim.AdamW([dict(params=g[0], lr=pas / 2), dict(params=g[1], lr=pas)], weight_decay=1e-3); s = torch.optim.lr_scheduler.OneCycleLR(o, [pas / 2, pas], tours, pct_start=.06); ech = torch.amp.GradScaler(E, enabled=E == "cuda")
    lisse_ = {n: x.detach().clone() for n, x in p.items()}; k0 = 0  # moyenne des poids au fil des étapes : plus stable que les derniers
    if reprise.is_file(): z = torch.load(reprise, weights_only=True, map_location=E); m.load_state_dict(z["m"]); o.load_state_dict(z["o"]); s.load_state_dict(z["s"]); ech.load_state_dict(z["e"]); lisse_, k0 = z["l"], z["k"]; print("REPRISE à l'étape", k0, flush=True); del z
    def sauver(k): torch.save(dict(m=m.state_dict(), o=o.state_dict(), s=s.state_dict(), e=ech.state_dict(), l=lisse_, k=k), S / "reprise.tmp"); os.replace(S / "reprise.tmp", reprise)
    def avec_lisse(f):
        vrais = {n: x.detach().clone() for n, x in p.items()}
        with torch.no_grad(): [x.copy_(lisse_[n]) for n, x in p.items()]
        q = f()
        with torch.no_grad(): [x.copy_(vrais[n]) for n, x in p.items()]
        pret(); return q
    eveil(True); t, moy = time.time(), 0.
    with ProcessPoolExecutor(ouvriers, initializer=installer, initargs=(listes,)) as ex:
        f = deque(ex.submit(fabriquer, n) for n in range(k0 * lot, k0 * lot + 5 * lot)); n = k0 * lot + 5 * lot
        for k in range(k0, tours):
            if k % 10 == 0 and (c := courant())[0] is False and c[1] <= 30:  # la batterie d'abord
                sauver(k); print(f"PAUSE : batterie {c[1]} %, étape {k}", flush=True); eveil(False); d = time.time()
                while not courant()[0]: time.sleep(5)
                eveil(True); t += time.time() - d; print("REPRISE : ordinateur branché", flush=True)
            x, y = [], []
            for _ in range(lot): i, b, j = f.popleft().result(); f.append(ex.submit(fabriquer, n)); n += 1; x.append(torch.from_numpy(i).to(E)[None].expand(3, -1, -1)); y.append(dict(boxes=torch.from_numpy(b).to(E), labels=torch.from_numpy(j).to(E)))
            with torch.autocast(E, dtype=torch.float16, enabled=E == "cuda"): perte = sum(m(x, y).values())
            o.zero_grad()
            if torch.isfinite(perte): ech.scale(perte).backward(); ech.unscale_(o); torch.nn.utils.clip_grad_norm_(p.values(), 5.); ech.step(o); ech.update(); moy += perte.item()
            s.step(); z = min(.999, (1 + k) / (10 + k))
            with torch.no_grad(): [lisse_[q].lerp_(v, 1 - z) for q, v in p.items()]
            if k % 100 == 99: print(f"{k + 1}/{tours}  perte {moy / 100:.3f}  {time.time() - t:.0f} s", flush=True); moy = 0.
            if k + 1 in ({tours // 2} if suite else {tours // 4, tours // 2, tours * 3 // 4}): print("  essai @0.5 :", resume(avec_lisse(lambda: (P.garder(m, S / "en-cours.pt"), bilan(Ailleurs(m), [x for x in l if x["source"] in ("auto", "sain")], "seuil", (.5,), 20))[1]), .5), flush=True)
            if k % 800 == 799 or k + 1 == arret: sauver(k + 1)
            if k + 1 == arret: print("ARRET", arret, flush=True); return
        for x in f: x.cancel()
    b = avec_lisse(lambda: (P.garder(m, S / "ia.pt"), bilan(Ailleurs(m), l, "seuil"))[1]); (S / "seuil.json").write_text(json.dumps(b, ensure_ascii=False), encoding="utf-8")
    for z in b["auto"]: print(f"essai @{z} :", resume(b, z), flush=True)
    print(f"FINI {time.time() - t:.0f} s", flush=True)

def melanger(sortie, *poids):
    """La moyenne de plusieurs IA parties des mêmes poids : elle garde ce que chacune sait, et se trompe moins. L'IA fournie en mélange quatre : trois faites avec cette recette, une avec la version d'avant."""
    import torch
    l = [torch.load(f, weights_only=True, map_location="cpu") for f in poids]; torch.save({k: (sum(x[k].float() for x in l) / len(l)).half() if v.is_floating_point() else v for k, v in l[0].items()}, sortie)

if __name__ == "__main__" and sys.argv[1:2] == ["melanger"]: melanger(*sys.argv[2:])
if __name__ == "__main__" and sys.argv[1:2] == ["preparer"]: preparer(sys.argv[2])
if __name__ == "__main__" and sys.argv[1:2] == ["pieger"]: pieger(*sys.argv[2:5])
if __name__ == "__main__" and sys.argv[1:2] == ["entrainer"]:
    if sys.platform == "win32": ctypes.windll.kernel32.SetPriorityClass(ctypes.c_void_p(-1), 0x4000)  # l'ordinateur reste utilisable
    entrainer(*sys.argv[2:5], *map(int, sys.argv[5:10]))
