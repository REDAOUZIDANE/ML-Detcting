"""IA : un petit réseau de neurones lit les cartes d'écart (z = écart avec les voitures bonnes / dispersion).
Il trouve les défauts trop faibles pour un simple seuil, et leur donne un nom. Il marche sans internet et sans carte graphique.
Il peut ajouter un défaut. Il ne peut jamais en effacer un."""
import functools, hashlib, json, threading
from pathlib import Path
import cv2, numpy as np
from base import Refus
from simulation import TYPES

DOSSIER = Path(__file__).resolve().parent / "modele"
MODELE, FICHE = DOSSIER / "defauts.onnx", DOSSIER / "fiche.json"
CARREAU, MARGE = 512, 64   # le réseau travaille par carreaux, à la moitié de la taille de la photo
SEUIL, NOMMER = .5, .6     # probabilité pour signaler, puis pour changer le nom
SURE, ETENDUE = .95, 28    # pour signaler seule un défaut que les seuils ne voient pas : très sûre, et sur une vraie surface (environ 13 mm²)
ERREUR_MM = 1.4            # erreur de mesure de l'IA : elle travaille à la moitié de la taille
_verrou, _reseau = threading.Lock(), None

@functools.cache
def version():
    """Empreinte du modèle : un autre modèle demande un nouvel apprentissage."""
    return hashlib.sha256(MODELE.read_bytes()).hexdigest()[:8] if MODELE.is_file() else ""

def fiche():
    return json.loads(FICHE.read_text(encoding="utf-8")) if FICHE.is_file() else {}

def coder(z):
    """Écart signé -> 0 à 255 (128 = normal). Le logarithme garde les petits et les grands écarts."""
    return np.clip(128 + 28 * np.sign(z) * np.log1p(np.abs(z)), 0, 255).astype(np.uint8)

def entree(blanc, raye, mat, dedans=None):
    """Trois cartes : écart de la photo blanche, écart des bandes, zones sans mesure de bosse."""
    x = np.dstack([coder(blanc), np.full(blanc.shape, 128, np.uint8) if raye is None else coder(raye), np.where(mat > 0, 255, 0).astype(np.uint8)])
    if raye is not None: x[mat > 0, 1] = 128
    if dedans is not None: x[dedans == 0] = (128, 128, 255)
    return x

def replier(x):
    """[h, l, 3] -> [12, h/2, l/2] : quatre pixels voisins deviennent quatre couches, rien n'est perdu."""
    h, l = x.shape[0] // 2, x.shape[1] // 2
    return x[:2 * h, :2 * l].reshape(h, 2, l, 2, 3).transpose(1, 3, 4, 0, 2).reshape(12, h, l)

def chercher(x):
    """Renvoie (probabilité d'un défaut, type le plus probable), à la moitié de la taille."""
    global _reseau
    with _verrou:
        if _reseau is None:
            if not MODELE.is_file(): raise Refus("Modèle d'IA absent : recopier le dossier « modele »")
            _reseau = cv2.dnn.readNetFromONNX(np.frombuffer(MODELE.read_bytes(), np.uint8))
        q = replier(x); _, h, l = q.shape; u = CARREAU - 2 * MARGE
        nh, nl = -(-h // u) * u, -(-l // u) * u; vide = np.array([128, 128, 255] * 4, np.uint8)[:, None, None]
        g = np.broadcast_to(vide, (12, nh + 2 * MARGE, nl + 2 * MARGE)).copy(); g[:, MARGE:MARGE + h, MARGE:MARGE + l] = q
        p, t = np.zeros((nh, nl), np.float32), np.zeros((nh, nl), np.uint8)
        for a in range(0, nh, u):
            for b in range(0, nl, u):
                _reseau.setInput((g[None, :, a:a + CARREAU, b:b + CARREAU].astype(np.float32) - 128) / 64)
                o = _reseau.forward()[0, :, MARGE:-MARGE, MARGE:-MARGE]
                p[a:a + u, b:b + u] = 1 - o[0]; t[a:a + u, b:b + u] = o[1:].argmax(0) + 1
    return p[:h, :l], t[:h, :l]

def seuils(plus_haut):
    """Seuil par endroit, d'après ce que l'IA a cru voir sur les voitures bonnes jugées sans elles-mêmes."""
    return np.maximum(SEUIL, cv2.dilate(plus_haut, np.ones((15, 15))) * 1.1 + .05).astype(np.float16)

COTE = 160  # morceau gardé autour d'un défaut, pour entraîner l'IA plus tard

def morceaux(x, p, defauts):
    """Pour chaque défaut : la carte autour de lui, et où il se trouve (1 = le défaut, 255 = incertain, 0 = tôle)."""
    h, l = p.shape; o = []
    if min(h, l) < COTE: return o
    fort = (p > .3) | (np.abs(x[:2 * h, :2 * l, :2].astype(np.int16) - 128).max(2).reshape(h, 2, l, 2).max((1, 3)) > 33)
    for n, d in enumerate(defauts):
        a, b = (int(np.clip(d[k] // 2 - COTE // 2, 0, m - COTE)) for k, m in (("y", h), ("x", l))); v = np.zeros((h, l), np.uint8)
        for q in [*defauts[:n], *defauts[n + 1:], d]:
            i, j, c, e = (t // 2 for t in q["boite"]); w = v[max(0, j):j + e + 1, max(0, i):i + c + 1]; w[:] = 255
            if q is d: w[fort[max(0, j):j + e + 1, max(0, i):i + c + 1]] = 1; cadre = (max(0, j) - a, j + e + 1 - a, max(0, i) - b, i + c + 1 - b)
        o.append(dict(x=x[2 * a:2 * (a + COTE), 2 * b:2 * (b + COTE)], y=v[a:a + COTE, b:b + COTE], cadre=np.clip(cadre, 0, COTE)))
    return o

def etiqueter(source, sortie, nom):
    """L'inspecteur a confirmé le type, ou dit « fausse alarme » : l'exemple est prêt pour l'entraînement."""
    with np.load(source) as z: x, y, (a, b, c, d) = z["x"], z["y"].copy(), z["cadre"]
    if nom == "fausse": y[a:b, c:d] = 0
    else: y[y == 1] = TYPES.index(nom)
    sortie.parent.mkdir(exist_ok=True); t = sortie.with_name("tmp-" + sortie.name + ".tmp")
    with open(t, "wb") as f: np.savez_compressed(f, x=x, y=y)
    t.replace(sortie)

def zones(p, t, seuil, mm):
    """Taches de probabilité -> défauts (type, confiance, taille, cadre en pixels de la photo, masque)."""
    _, lab, st, _ = cv2.connectedComponentsWithStats((p > seuil * .5).astype(np.uint8), connectivity=8); o = []
    for j in range(1, len(st)):
        x, y, l, h, n = (int(v) for v in st[j]); c = np.s_[y:y + h, x:x + l]; ici = lab[c] == j; z = p[c] * ici
        force = float((z / seuil[c]).max())
        if n < 4 or force < 1: continue
        votes = np.bincount(t[c][ici], z[ici], len(TYPES)); k = int(votes[1:].argmax()) + 1
        yy, xx = np.nonzero(z > .5 * z.max()); cote = max(cv2.minAreaRect(np.column_stack([xx, yy]).astype(np.float32))[1]) + 1
        o.append(dict(type=TYPES[k], ia=round(float(votes[k] / votes.sum() * z.max()), 2), taille_mm=round(float(cote * 2 * mm), 1), x=2 * x + l, y=2 * y + h, force=round(force, 1), boite=[2 * x, 2 * y, 2 * l, 2 * h], masque=(c, ici), sure=bool(z.max() >= SURE and (z > SEUIL).sum() >= ETENDUE)))
    return o

def reunir(defauts, zones, petit):
    """Seuils + IA. L'IA ajoute, nomme et mesure. Un défaut de 2,5 mm ou plus reste toujours à 2,5 mm ou plus."""
    reste, o = list(defauts), []
    for z in zones:
        (sy, sx), ici = z.pop("masque"); sure = z.pop("sure")
        def touche(d):
            x, y, l, h = d["boite"]; a, b = max(0, y // 2 - sy.start), max(0, x // 2 - sx.start)
            return bool(ici[a:max(0, (y + h) // 2 + 1 - sy.start), b:max(0, (x + l) // 2 + 1 - sx.start)].any())
        m = [d for d in reste if touche(d)]
        if not m:
            if sure: o.append(z | dict(par="ia"))
            continue
        reste = [d for d in reste if d not in m]; fort = max(m, key=lambda d: d["force"]); d = dict(fort, ia=z["ia"], par="deux")
        grand = max(x["taille_mm"] for x in m); a, b = (min(x["boite"][i] for x in m) for i in (0, 1)); c, e = (max(x["boite"][i] + x["boite"][i + 2] for x in m) for i in (0, 1))
        if z["ia"] >= NOMMER and not (max(grand, z["taille_mm"] - ERREUR_MM) < 5 and (d["type"], z["type"]) == ("eclat", "rayure")): d["type"] = z["type"]  # si petit, les seuils voient mieux si c'est rond
        if grand < petit: d["taille_mm"] = z["taille_mm"] if sure or z["taille_mm"] >= petit + ERREUR_MM else grand  # une poussière reste une poussière
        else: d["taille_mm"] = grand if len(m) == 1 and d["type"] == fort["type"] != "bosse" else max(z["taille_mm"], petit)
        if len(m) > 1: d |= dict(boite=[a, b, c - a, e - b], x=(a + c) // 2, y=(b + e) // 2)
        o.append(d)
    return o + [d | dict(ia=0.0, par="seuil") for d in reste]
