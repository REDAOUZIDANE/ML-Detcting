"""Les défauts minuscules : un trou, un grain ou un éclat de quelques pixels. Sur une grande image, l'IA des photos les manque.
Un calcul repère chaque petit accident isolé sur une surface lisse, à la taille réelle de la caméra. Un petit réseau dit ensuite si c'est un défaut, un reflet ou rien."""
import threading
from pathlib import Path
import cv2, numpy as np
MODELE = Path(__file__).resolve().parent / "modele" / "points.pt"
GRAND, COTE, ALLER = 72, 64, 30  # taille maximum d'un point, côté de la vignette, marge regardée autour : en pixels
_verrou, _reseau = threading.Lock(), None

def trouver(g, combien=60, mini=10, k=5., plein=.03):
    """Les petits accidents isolés, du plus net au moins net : [[x, y, largeur, hauteur]].
    mini : écart de lumière minimum ; k : combien de fois plus fort que le grain autour ; plein : part du voisinage qui peut être agitée aussi."""
    h, l = g.shape
    if min(h, l) < 90: return []
    e = cv2.absdiff(g, cv2.medianBlur(g, 41)); d = cv2.medianBlur(cv2.resize(e, (l // 2, h // 2), interpolation=cv2.INTER_AREA), 61); f = cv2.GaussianBlur(e, (0, 0), .8)
    s = cv2.resize(cv2.LUT(d, np.clip(1.4826 * k * np.arange(256) + 3, mini, 255).astype(np.uint8)), (l, h), interpolation=cv2.INTER_LINEAR)
    m = cv2.morphologyEx((f > s).astype(np.uint8), cv2.MORPH_CLOSE, np.ones((7, 7), np.uint8)); q = cv2.connectedComponentsWithStats(m)[2][1:]; c = q[:, 2:4].max(1); q = q[(c <= GRAND) & (c >= 3) & (q[:, 4] >= 4)]
    if not len(q): return []
    x, y, w, i, a = q.T; r = ALLER + np.maximum(w, i); x1, y1, x2, y2 = np.maximum(0, x - r), np.maximum(0, y - r), np.minimum(l, x + w + r), np.minimum(h, y + i + r); aire = (x2 - x1) * (y2 - y1) - w * i
    somme = lambda t, a, b, c, d: t[d, c] - t[b, c] - t[d, a] + t[b, a]; autres = (somme(cv2.integral(m), x1, y1, x2, y2) - a) / aire; t = cv2.integral(e); autour = (somme(t, x1, y1, x2, y2) - somme(t, x, y, x + w, y + i)) / aire
    garde = np.flatnonzero(autres <= plein); garde = garde[np.argsort(autres[garde], kind="stable")][:3000]
    net = np.array([f[y[n]:y[n] + i[n], x[n]:x[n] + w[n]].max() for n in garde], np.float32) / (autour[garde] + 3) * (1 - autres[garde] / plein); return [[int(v) for v in q[n, :4]] for n in garde[np.argsort(-net, kind="stable")][:combien]]

def _coupe(g, cx, cy, c):
    """Un carré de côté c autour d'un point. Au bord de l'image, le dernier pixel est répété."""
    h, l = g.shape; a, b = int(round(cx - c / 2)), int(round(cy - c / 2)); x, y = np.clip(np.arange(a, a + c), 0, l - 1), np.clip(np.arange(b, b + c), 0, h - 1)
    return g[b:b + c, a:a + c] if a >= 0 and b >= 0 and a + c <= l and b + c <= h else g[np.ix_(y, x)]

def vignette(g, b, c=COTE):
    """Deux vues du même point : à sa taille, et ce qui est autour, trois fois plus large."""
    x, y = b[0] + b[2] / 2, b[1] + b[3] / 2; return np.stack([_coupe(g, x, y, c), cv2.resize(_coupe(g, x, y, 3 * c), (c, c), interpolation=cv2.INTER_AREA)])

def reflet(g, b):
    """Vrai si ce point ressemble au reflet d'une lampe : plus clair que le fond, et blanc comme une lampe, ou large et sans bord net. Il peut encore être un défaut : l'IA devra seulement en être plus sûre."""
    x, y, w, h = b; a, c = max(0, x - 14), max(0, y - 14); z = cv2.GaussianBlur(g[c:y + h + 14, a:x + w + 14].astype(np.float32), (0, 0), .8); ici = np.s_[y - c:y - c + h, x - a:x - a + w]
    autour = np.ones(z.shape, bool); autour[max(0, y - c - 3):y - c + h + 3, max(0, x - a - 3):x - a + w + 3] = False; fond = float(np.median(z[autour] if autour.any() else z)); blanc = float(z[ici].max()); haut = blanc - fond
    if haut <= fond - float(z[ici].min()): return False
    pente = float(np.hypot(cv2.Sobel(z, cv2.CV_32F, 1, 0), cv2.Sobel(z, cv2.CV_32F, 0, 1))[ici].max()) / 8
    return blanc >= 245 and haut >= 50 or max(w, h) >= 8 and pente < .3 * haut

def lampe(g, b):
    """Vrai si ce cadre montre une lampe dans un reflet : un cœur blanc saturé, plutôt rond, dont la lumière s'éteint en douceur tout autour. Un éclat blanc a un bord net."""
    x, y, w, h = (int(v) for v in b); m = int(min(max(w, h, 12), 60)); a, c = max(0, x - m), max(0, y - m); z = cv2.GaussianBlur(g[c:y + h + m, a:x + w + m].astype(np.float32), (0, 0), .8); d = z[y - c:y - c + h, x - a:x - a + w]
    if not d.size or d.max() < 245: return False
    autour = np.ones(z.shape, bool); autour[max(0, y - c - 3):y - c + h + 3, max(0, x - a - 3):x - a + w + 3] = False; fond = float(np.median(z[autour] if autour.any() else z)); haut = float(d.max()) - fond
    if haut < 50: return False
    _, lab, st, _ = cv2.connectedComponentsWithStats((d >= min(250, d.max())).astype(np.uint8)); k = 1 + int(st[1:, 4].argmax()); l, e, aire = (int(v) for v in st[k, 2:5])
    if aire < 20 or max(l, e) > 3 * min(l, e): return False
    r = cv2.distanceTransform((lab != k).astype(np.uint8), cv2.DIST_L2, 5); profil = [float(np.median(d[v])) if (v := np.abs(r - n) <= .7).any() else fond for n in range(1, 25)]; sous = lambda p: next((n for n, v in enumerate(profil) if v < fond + p * haut), 24)
    return sous(.2) - sous(.8) >= 5

def blanche(i, b):
    """Sous une lampe UV, ce qui brille a une couleur. Un point tout blanc dans l'image d'origine est donc le reflet d'une lampe, même minuscule. i : l'image en couleurs."""
    x, y, w, h = (int(v) for v in b); z = i[max(0, y - 2):y + h + 2, max(0, x - 2):x + w + 2].min(2); return z.size > 0 and int((z >= 245).sum()) >= 4 and int(z.max()) - float(np.median(z)) >= 50

def reseau():
    """Le petit réseau : deux yeux, un pour chaque vue. Il connaît les mêmes défauts que l'IA des photos."""
    import torch; from torch import nn
    from simulation import TYPES
    bloc = lambda a, b: [y for x in (a, b) for y in (nn.Conv2d(x, b, 3, 1, 1, bias=False), nn.BatchNorm2d(b), nn.ReLU(True))]
    oeil = lambda l: nn.Sequential(*bloc(2, l[0]), *(y for a, b in zip(l, l[1:]) for y in (nn.MaxPool2d(2), *bloc(a, b))))
    class Reseau(nn.Module):
        def __init__(s, l=(16, 32, 64, 128)): super().__init__(); s.pres, s.loin = oeil(l), oeil(l); s.fin = nn.Sequential(nn.Dropout(.3), nn.Linear(4 * l[-1], 160), nn.ReLU(True), nn.Dropout(.3), nn.Linear(160, len(TYPES)))
        def forward(s, x): return s.fin(torch.cat([m for v in (s.pres(x[:, :2]), s.loin(x[:, 2:])) for m in (v.mean((2, 3)), v[:, :, 2:6, 2:6].amax((2, 3)))], 1))
    return Reseau()

def preparer(x):
    """x : (n, 2, 64, 64), de 0 à 255. Chaque vue passe deux fois : sans la couleur du fond, puis telle quelle, car un reflet se reconnaît à son blanc."""
    import torch
    x = x.float(); f = x[:, 0].flatten(1).median(1).values[:, None, None]; return torch.stack([y for v in (x[:, 0], x[:, 1]) for y in (((v - f) / 40).clamp(-3, 3), v / 128 - 1)], 1)

def pret(): return MODELE.is_file()

def juger(g, cadres, ou="cpu"):
    """Pour chaque point : (part de défaut de 0 à 1, son type)."""
    global _reseau
    if not cadres: return []
    import torch
    from simulation import TYPES
    with _verrou, torch.inference_mode():
        if _reseau is None or _reseau[0] != (v := (MODELE.stat().st_mtime_ns, ou)):
            m = reseau(); m.load_state_dict({k: x.float() if x.is_floating_point() else x for k, x in torch.load(MODELE, map_location="cpu", weights_only=True).items()}); m.eval(); _reseau = ((MODELE.stat().st_mtime_ns, ou), m.to(ou))
        n = _reseau[1](preparer(torch.from_numpy(np.array([vignette(g, b) for b in cadres])).to(ou))).softmax(1).cpu().numpy()
    return [(float(1 - x[0]), TYPES[1 + int(x[1:].argmax())]) for x in n]
