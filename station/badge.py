"""Lit le badge d'un véhicule dans l'image. Dans l'usine, c'est le BDG du dossier véhicule : un code-barres de 8 chiffres. Tout se passe sur cet ordinateur."""
import re
import cv2, numpy as np
import base as B

try:
    import zxingcpp as Z
    BARRES = [Z.BarcodeFormat.Code128, Z.BarcodeFormat.Code39, Z.BarcodeFormat.Code93]  # pas les codes des magasins : un emballage n'est pas un véhicule
    FORMATS = [Z.BarcodeFormat.QRCode, Z.BarcodeFormat.DataMatrix, Z.BarcodeFormat.Aztec, Z.BarcodeFormat.PDF417, *BARRES]
except ImportError: Z = None  # ancienne installation : les QR codes seulement
LARGE = 2600  # au-delà, l'image est réduite : un badge tenu devant la caméra reste bien assez grand
FORCE = .5  # en dessous, rien ne ressemble à des barres
BDG = re.compile(r"(?:BDG\W*)?(\d{8})")  # la même feuille porte aussi le VIN et le VIS : ils ont des lettres, ils ne sont jamais pris pour le badge

def numero(texte):
    """Le numéro écrit sur le badge, ou rien si ce n'est pas un numéro de véhicule (une adresse internet, par exemple)."""
    try: return B.numero(re.sub(r"[\s_./]+", "-", texte.strip()))
    except B.Refus: return ""

def penches(g):
    """Les codes-barres penchés. Des barres font beaucoup de bords, tous dans le même sens : trouver où, et de combien elles penchent, puis redresser seulement cet endroit."""
    e = min(1, 640 / max(g.shape)); x, y = cv2.Sobel(g, cv2.CV_32F, 1, 0), cv2.Sobel(g, cv2.CV_32F, 0, 1); n = 1 / (x * x + y * y + 3600); petit = lambda v: cv2.boxFilter(cv2.resize(v * n, None, fx=e, fy=e, interpolation=cv2.INTER_AREA), -1, (25, 25))
    a, b, c = petit(x * x), petit(y * y), petit(x * y); force = np.sqrt((a - b)**2 + 4 * c * c); sens = .5 * np.arctan2(2 * c, a - b)  # force : part de l'endroit couverte de bords parallèles, de 0 à 1. Un seul bord, même fort, compte peu
    reste = 3
    while reste:  # les endroits les plus rayés d'abord ; un code lu donne droit à trois endroits de plus
        _, m, _, (u, v) = cv2.minMaxLoc(force)
        if m < FORCE: return
        reste -= 1; t = float(sens[v, u]); d = np.array([np.cos(t), np.sin(t)]); caches = [((u, v) - 60 * d, (u, v) + 60 * d)]
        for k in (2., 1.2):
            M = cv2.getRotationMatrix2D((u / e, v / e), np.degrees(t), k); l, h = int(.92 * k * max(g.shape)), int(104 * k / e); M[:, 2] += (l / 2 - u / e, h / 2 - v / e)
            if lus := Z.read_barcodes(cv2.warpAffine(g, M, (l, h), flags=cv2.INTER_CUBIC, borderValue=128), formats=BARRES, try_rotate=False):
                reste = 3; yield from (x.text for x in lus); R = cv2.invertAffineTransform(M); p = [[(z.top_left.x + z.bottom_left.x) / 2, (z.top_left.y + z.bottom_left.y) / 2, (z.top_right.x + z.bottom_right.x) / 2, (z.top_right.y + z.bottom_right.y) / 2] for z in (x.position for x in lus)]
                caches += [tuple(e * (R[:, :2] @ q + R[:, 2]) for q in (np.array(z[:2]), np.array(z[2:]))) for z in p]; break
        q = np.zeros(force.shape, np.uint8); [cv2.line(q, *(tuple(int(i) for i in z) for z in c), 1, 40) for c in caches]; force[q > 0] = 0  # un code déjà lu ne cache plus les autres

def lire(img, tous=None):
    """Le numéro du badge visible, ou rien. Marche aussi penché, et quand la caméra est en miroir. tous : prendre n'importe quel code, pas seulement un BDG."""
    g = img if img.ndim == 2 else cv2.cvtColor(img, cv2.COLOR_BGR2GRAY); tous = B.CONFIG["badge"] == "tous" if tous is None else tous
    if (k := LARGE / g.shape[1]) < 1: g = cv2.resize(g, None, fx=k, fy=k, interpolation=cv2.INTER_AREA)
    for f in (lambda: (x.text for x in Z.read_barcodes(g, formats=FORMATS)), lambda: penches(g)) if Z else (lambda: cv2.QRCodeDetectorAruco().detectAndDecodeMulti(g)[1],):
        autre = ""
        for x in f():
            if m := BDG.fullmatch(x.strip()): return m[1]
            autre = autre or numero(x)
        if tous and autre: return autre
    return ""
