"""Panneaux de carrosserie fabriqués par l'ordinateur, pour essayer sans matériel.
Ce ne sont PAS de vraies voitures : un bon résultat ici ne prouve rien sur une vraie tôle."""
from concurrent.futures import ThreadPoolExecutor
import cv2, numpy as np

TYPES = ("fond", "bosse", "rayure", "eclat", "fissure", "coulure", "tache")  # numéros des défauts pour l'IA
FORME = dict(rx=18000, ry=5000, pli=2.2, pli_y=.63, pli_l=9, pente=.03, peau=.012, joint=.903, poignee=(.315, .19, 75, 14), couleur=.23, grain=.02, reflet=.42, bande=24, bas=.95, atelier=0)

def forme(r):
    """Un autre panneau : autre galbe, autre pli, autre poignée, autre couleur. Sert à entraîner et à essayer l'IA."""
    u = r.uniform
    return dict(rx=u(9000, 40000), ry=u(3500, 12000), pli=u(-3, 3), pli_y=u(.4, .8), pli_l=u(6, 16), pente=u(-.08, .08), peau=u(.004, .02), joint=u(.8, .95), poignee=(u(.25, .65), u(.12, .3), u(55, 90), u(10, 17)),
                couleur=u(.06, .5), grain=u(.006, .03), reflet=u(.25, .5), bande=u(19, 30), bas=u(.88, .97), atelier=u(0, .035))

BANDE = 384  # lignes calculées à la fois : peu de mémoire, même avec 24 Mpx

def fissure(x, y, s):
    """Ligne brisée avec une ou deux branches : segments (x1, y1, x2, y2) en mm autour du centre."""
    g = np.random.default_rng(int(abs(x * 1000 + y * 7))); o = []
    def suivre(p, a, reste):
        while reste > 0:
            n = min(reste, s / 7); a += g.normal(0, .45); q = p + n * np.array([np.cos(a), np.sin(a)]); o.append((*p, *q)); reste -= n; p = q
            if len(o) in (3, 5) and g.random() < .7: suivre(p, a + g.choice([-1, 1]) * g.uniform(.6, 1.1), s * .25)
    a = g.uniform(0, 6.28); suivre(-s / 2 * np.array([np.cos(a), np.sin(a)]), a, s)
    return o

def panneau(r, defauts=(), largeur=1400, hauteur=1400, mm=.34, flou=0.0, decalage=4.0, forme=FORME, verite=False):
    """Renvoie (photo blanche, photo à bandes), et avec verite=True l'image des vrais défauts.
    r : générateur NumPy. defauts : (type, x_mm, y_mm, taille_mm, force).
    force = profondeur en mm (bosse), largeur en mm (rayure, fissure), relief en mm (coulure), contraste (tache), rien pour un éclat.
    Un sixième champ facultatif règle le contraste d'une rayure ou d'un éclat ; la rayure est alors courbe."""
    F = forme
    W, H = largeur * mm, hauteur * mm
    dx, dy = r.uniform(-decalage, decalage, 2); a = np.deg2rad(r.uniform(-.25, .25))
    ca, sa, cx, cy = np.cos(a), np.sin(a), W / 2, H / 2
    peau = cv2.GaussianBlur(r.normal(0, F['peau'], (hauteur // 8 + 1, largeur // 8 + 1)).astype(np.float32), (0, 0), 3)
    peau = cv2.resize(peau, (largeur, hauteur), interpolation=cv2.INTER_CUBIC)
    joint_x, eclairage, phase = F['joint'] * W + r.normal(0, .25), r.uniform(.93, 1.07), r.uniform(-3, 3)
    teinte = [float(r.uniform(.15, .3)) * (1 if r.random() < .75 else -.7) for _ in defauts]  # rayure claire ou sombre
    poussieres = [[(int(r.integers(largeur)), int(r.integers(hauteur))) for _ in range(r.integers(0, 4))] for _ in (0, 1)]
    graines = r.integers(0, 2**32, hauteur // BANDE + 1)
    sorties = [np.zeros((hauteur, largeur), np.uint8) for _ in range(2 + verite)]
    lueurs = [(r.uniform(0, W), r.uniform(0, H), r.uniform(25, 90), r.uniform(0, F['atelier'])) for _ in range(3)] if F['atelier'] else []  # reflets de l'atelier
    px, py, pl, ph = F['poignee']
    blur = float(np.hypot(.75, flou)); marge = 6 + int(4 * blur)

    def calculer(k):
        y0, y1 = k * BANDE, min(hauteur, (k + 1) * BANDE)
        h0, h1 = max(0, y0 - marge), min(hauteur, y1 + marge)
        g = np.random.default_rng(graines[k])
        X = (np.arange(largeur, dtype=np.float32) * mm)[None]; Y = (np.arange(h0, h1, dtype=np.float32) * mm)[:, None]
        U = (X - cx) * ca + (Y - cy) * sa + cx - dx; V = -(X - cx) * sa + (Y - cy) * ca + cy - dy
        z = -(U - cx)**2 / F['rx'] - (V - cy)**2 / F['ry'] + F['pli'] * np.tanh((V - F['pli_y'] * H - F['pente'] * U) / F['pli_l']) + peau[h0:h1]
        alb = F['couleur'] + cv2.GaussianBlur(g.normal(0, F['grain'], z.shape).astype(np.float32), (0, 0), .7)
        vrai = np.zeros(z.shape, np.uint8)
        for (t, x, y, s, p, *plus), c in zip(defauts, teinte):
            R = s * 1.6 + 6
            if y + R + 10 < h0 * mm or y - R - 10 > h1 * mm:
                continue
            j0, j1 = max(0, int((x - R - 10) / mm)), max(1, int((x + R + 10) / mm))
            u, v = U[:, j0:j1] - x, V[:, j0:j1] - y; d2 = u * u + v * v; A = alb[:, j0:j1]; ou = None; c = plus[0] if plus else c
            if t == "bosse":
                z[:, j0:j1] -= p * np.exp(-d2 / (2 * (s / 2.5)**2)); ou = d2 < s * s / 4
            elif t == "eclat":
                m = 1 / (1 + np.exp(np.clip((np.sqrt(d2) * (1 + .15 * np.sin(5 * np.arctan2(v, u))) - s / 2) / .12, -40, 40)))
                A[:] = A * (1 - m) + (F['couleur'] + plus[0] if plus else .55) * m; z[:, j0:j1] -= .08 * m; ou = m > .3
            elif t == "rayure":
                q = x % 3.14; lu, lv = u * np.cos(q) + v * np.sin(q), -u * np.sin(q) + v * np.cos(q)
                lv = lv + (np.sin(x * 7 + y) * lu * lu / (3 * s) if plus else 0)
                m = np.exp(-(lv / (p / 2))**4) * (np.abs(lu) < s / 2); A += c * m; ou = (np.abs(lv) < p / 2 + .4) & (np.abs(lu) < s / 2)
            elif t == "fissure":
                e = np.full(u.shape, 1e9, np.float32)
                for xa, ya, xb, yb in fissure(x, y, s):
                    ex, ey = xb - xa, yb - ya; f = np.clip(((u - xa) * ex + (v - ya) * ey) / (ex * ex + ey * ey + 1e-9), 0, 1); e = np.minimum(e, np.hypot(u - xa - f * ex, v - ya - f * ey))
                m = np.exp(-(e / (p / 2))**4); A[:] = A * (1 - .75 * m); ou = e < p / 2 + .4
            elif t == "coulure":  # goutte de peinture : relief allongé, plus épais en bas
                w = 1.3 + s * .035 + .5 * np.clip(v / s + .5, 0, 1); m = np.exp(-(u / w)**2) / (1 + np.exp(np.clip((np.abs(v) - s / 2) / .6, -40, 40))); z[:, j0:j1] += p * m * (1 + .6 * np.clip(v / s + .5, 0, 1)); A -= .04 * m; ou = m > .25
            elif t == "tache":  # rouille, colle, saleté : bord irrégulier, sans relief
                an = np.arctan2(v, u); e = np.sqrt(d2) * (1 + .18 * np.sin(3 * an + x) + .1 * np.sin(5 * an + y)); m = 1 / (1 + np.exp(np.clip((e - s / 2) / .5, -40, 40)))
                A += p * m * (.75 + .25 * np.sin(u * 1.7 + x) * np.sin(v * 1.3 + y)); ou = m > .3
            if ou is not None: vrai[:, j0:j1][ou] = TYPES.index(t)
        joint = 1 / (1 + np.exp(np.clip((np.abs(U - joint_x) - 2.2) / .25, -40, 40)))
        poignee = (np.abs(U - px * W) / pl)**4 + (np.abs(V - py * H) / ph)**4 < 1
        plastique = V > F['bas'] * H  # baguette mate : aucun reflet
        gx = cv2.Sobel(z.astype(np.float32), 5, 1, 0, ksize=3) / 8 / mm; gy = cv2.Sobel(z.astype(np.float32), 5, 0, 1, ksize=3) / 8 / mm
        u = X * 1.5 + 2 * gx * 1500 + phase  # le reflet bouge de 2 x pente x distance (1,50 m)
        for n, raye in enumerate((0, 1)):
            L = .5 + .5 * np.tanh(2.5 * np.sin(2 * np.pi * u / F['bande'])) if raye else np.full_like(u, .8)
            i = (alb * .75 + F['reflet'] * L * np.exp(-(gy * 3000 / 1400)**2)) * (1 - joint) + .02 * joint
            i = np.where(poignee, .12 + .25 * np.exp(-((V - py * H + 4) / 4)**2), i); i = np.where(plastique, .1, i)
            for lx, ly, ls, lf in lueurs: i = i + lf * np.exp(-((X - lx)**2 + (Y - ly)**2) / (2 * ls * ls))
            i = cv2.GaussianBlur(i.astype(np.float32), (0, 0), blur)
            for qx, qy in poussieres[n]:
                if h0 <= qy < h1:
                    cv2.circle(i, (qx, qy - h0), 1, .45, -1, cv2.LINE_AA)
            i *= 230 * eclairage; i += g.normal(0, 1, i.shape).astype(np.float32) * np.sqrt(1 + np.maximum(i, 0) / 40)
            sorties[n][y0:y1] = np.clip(i[y0 - h0:y1 - h0], 0, 255)
        if verite: sorties[2][y0:y1] = (vrai * ~(poignee | plastique | (joint > .3)))[y0 - h0:y1 - h0]

    with ThreadPoolExecutor(6) as p:
        list(p.map(calculer, range(-(-hauteur // BANDE))))
    return sorties

def places(r, n, largeur=1400, hauteur=1400, mm=.34, ecart=45, forme=FORME):
    """Positions de défauts sur la tôle peinte, loin de la poignée, du joint et des bords."""
    W, H, l = largeur * mm, hauteur * mm, []; px, py, pl, ph = forme['poignee']
    while len(l) < n:
        x, y = r.uniform(30, forme['joint'] * W - 25), r.uniform(30, forme['bas'] * H - 30)
        poignee = abs(x - px * W) < pl + 25 and abs(y - py * H) < ph + 24
        if not poignee and all((x - a)**2 + (y - b)**2 > ecart**2 for a, b in l):
            l.append((float(x), float(y)))
    return l
