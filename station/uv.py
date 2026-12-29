"""Lumière ultraviolette (UV) : ce que la station change quand une caméra regarde sous une lampe UV.
Deux montages, le même réglage :
- UV réfléchi : caméra sensible à l'UV et lampe UV. Le vernis paraît noir, et ce qui accroche la lumière brille : rayures fines, poussières.
- Fluorescence : caméra normale avec un filtre qui coupe l'UV. La peinture brille un peu ; colle, graisse, mastic et reprises de peinture brillent autrement.
L'image est pâle et bruitée : on garde la bonne couleur, on enlève la tache de la lampe, puis on étire ce qui dépasse du bruit."""
import cv2, numpy as np

NIVEAU, BRUIT, FORCE = 118, 3.2, 9  # gris du fond, bruit voulu dans l'image rendue, agrandissement maximum du contraste

def gris(i):
    """La fluorescence n'a souvent qu'une couleur, le bleu ou le vert : le gris habituel ne compte que 11 % du bleu. Ici, la couleur la plus lumineuse compte le plus."""
    if i.ndim == 2: return i
    m = i[::8, ::8].reshape(-1, 3).astype(np.float32).mean(0) + 1; p = m**2 / (m**2).sum(); return cv2.transform(i, p[None].astype(np.float32))

def jour(i):
    """Vrai si l'image a l'air éclairée par une lumière normale. Sous une lampe UV, une seule couleur domine partout. Une lumière normale laisse toujours des endroits clairs et sans couleur : un mur, un reflet, du métal. Une caméra sans couleur ne peut pas le dire."""
    if i.ndim == 2: return False
    p = i[::8, ::8].reshape(-1, 3).astype(np.float32); m = np.sort(p.mean(0)); haut, bas = p.max(1), p.min(1)
    return bool(m[2] > 45 and m[0] > .62 * m[2] or ((haut > 90) & (haut < 250) & (bas > .75 * haut)).mean() > .02)

def bruit(g):
    """Écart type du bruit d'une image, sans compter ses détails."""
    h, l = g.shape; k = max(1, h // 420); d = np.hstack([cv2.Laplacian(np.ascontiguousarray(g[y:y + 60]), cv2.CV_32F, ksize=1)[1:-1:2, ::k].ravel() for y in range(0, h - 60, max(60, h // 7))]) if h > 120 else cv2.Laplacian(g, cv2.CV_32F, ksize=1)  # sept bandes suffisent
    return float(np.median(np.abs(d)) * 1.4826 / np.sqrt(20)) + 1e-3

def reveler(g):
    """Le fond devient un gris uni, et tout ce qui dépasse du bruit ressort, clair ou sombre."""
    h, l = g.shape; k = max(1, max(h, l) // 480); p = cv2.resize(g, (l // k, h // k), interpolation=cv2.INTER_AREA).astype(np.float32); a, b = p.shape
    f = cv2.resize(cv2.medianBlur(p, 5), (max(8, b // 6), max(8, a // 6)), interpolation=cv2.INTER_AREA); f = cv2.resize(cv2.GaussianBlur(f, (0, 0), max(f.shape) / 14, borderType=cv2.BORDER_REPLICATE), (b, a), interpolation=cv2.INTER_CUBIC)  # la lumière de la lampe, sans les détails
    d = p - f; s = max(bruit(g), 1.4826 * float(np.median(np.abs(d - np.median(d)))) / 2); force = min(FORCE, max(1., BRUIT / s))
    return cv2.addWeighted(g, force, cv2.resize(f, (l, h), interpolation=cv2.INTER_LINEAR), -force, NIVEAU, dtype=cv2.CV_8U)

def voir(i): return reveler(gris(i))

class Moyenne:
    """La pièce ne bouge pas : la moyenne des dernières images efface le bruit. Elle bouge : on repart de zéro, donc rien ne bave."""
    def __init__(self, n): self.n, self.k, self.m, self.petit = n, 0, None, None
    def ajouter(self, i):
        p = cv2.resize(i, (max(8, i.shape[1] // 16), max(8, i.shape[0] // 16)), interpolation=cv2.INTER_AREA).astype(np.float32)
        if self.m is None or self.m.shape != i.shape or float(np.percentile(np.abs(p - self.petit), 98)) > 2 + .04 * float(self.petit.mean()): self.k, self.m, self.petit = 1, i.astype(np.float32), p; return i
        self.k = min(self.k + 1, self.n); cv2.accumulateWeighted(i, self.m, 1 / self.k); cv2.accumulateWeighted(p, self.petit, 1 / self.k); return cv2.convertScaleAbs(self.m)

def imiter(r, v):
    """Une photo normale (0 à 1) changée comme sous une lampe UV : pour l'entraînement et la simulation. C'est une imitation, pas une vraie image UV."""
    h, l = v.shape; v = v.astype(np.float32); d = v - cv2.GaussianBlur(v, (0, 0), r.uniform(5, 16)); y, x = np.mgrid[:h, :l].astype(np.float32); c, e = r.uniform(.1, .9, 2) * (l, h), r.uniform(.5, 1.6) * max(h, l); lampe = np.exp(-((x - c[0])**2 + (y - c[1])**2) / (2 * e * e))
    if r.random() < .6: g = (r.uniform(.05, .25) + r.uniform(.5, 1.3) * np.abs(d) + r.uniform(.1, .6) * np.maximum(d, 0)) * lampe  # UV réfléchi : fond noir, ce qui accroche la lumière brille
    else: g = (r.uniform(.2, .5) + r.uniform(.4, 1.) * d * (-1 if r.random() < .6 else 1)) * lampe  # fluorescence : fond doux
    g = cv2.GaussianBlur(np.clip(g, 0, 1), (0, 0), r.uniform(.3, .9)); return np.clip(g + r.normal(0, 1, g.shape).astype(np.float32) * (np.sqrt(g) * r.uniform(.005, .035) + .002), 0, 1).astype(np.float32)

_lampe = {}
def eclairer(i):
    """La vidéo d'essai et la caméra simulée, vues comme sous une lampe UV : fond noir, et ce qui accroche la lumière brille. Une imitation, toujours marquée SIMULATION."""
    g = cv2.cvtColor(i, cv2.COLOR_BGR2GRAY) if i.ndim == 3 else i; h, l = g.shape
    if (h, l) not in _lampe:
        _lampe.clear(); y, x = np.mgrid[:h, :l].astype(np.float32); r = np.random.default_rng(3); q = np.exp(-((x - .55 * l)**2 + (y - .45 * h)**2) / (2 * (.55 * l)**2))
        _lampe[h, l] = (191.25 * q).round().astype(np.uint8), [np.clip(22 * q + r.normal(0, 2.6, (h, l)), 0, 255).round().astype(np.uint8) for _ in range(4)]  # tout en 8 bits : la vidéo reste fluide
    lampe, fonds = _lampe[h, l]; p = cv2.GaussianBlur(cv2.resize(g, (max(1, l // 4), max(1, h // 4)), interpolation=cv2.INTER_AREA), (0, 0), 2.2)
    return cv2.add(cv2.multiply(cv2.absdiff(g, cv2.resize(p, (l, h), interpolation=cv2.INTER_NEAREST)), lampe, scale=1 / 255), fonds[int(np.random.randint(4))])
