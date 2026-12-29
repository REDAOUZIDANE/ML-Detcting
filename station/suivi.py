"""Suit les défauts sur une pièce qui bouge : chaque défaut garde son carré rouge et compte une seule fois.
Entre deux images, le programme regarde de combien la pièce a avancé, et déplace les carrés d'autant."""
import collections, threading
import cv2, numpy as np

LARGE = 720       # largeur de l'image réduite, pour aller vite
CACHE = 2         # recherches sans revoir un défaut avant de cacher son carré
MEMOIRE = 30      # secondes : un défaut revu avant ce délai est le même
PROCHE = .06      # part de la largeur : deux défauts plus proches sont le même
GLISSE, PART, OUBLI = 5., .12, 40.  # un reflet : il a glissé sur la pièce de plus de GLISSE pixels de l'image réduite, plus une part du chemin de la pièce. Après ce chemin sans glisser, il est pardonné
ACCORD = .6       # part des repères de la pièce qui doivent bouger ensemble
PREUVE, ATTENTE = 8., 1.  # pièce qui bouge : confirmer après ce chemin (en pixels de l'image réduite), ou après ces secondes

class Suivi:
    def __init__(self):
        self.verrou = threading.RLock(); self.dernier = 0; self.champs = collections.deque(maxlen=900); self.avant = None; self.recommencer()

    def recommencer(self):
        """Nouvelle pièce, ou nouveau tour."""
        with self.verrou: self.pistes, self.chemin, self.vitesse, self.saut = [], np.zeros(2), 0.0, 0.0  # saut : le plus grand pas entre deux images, en part de la largeur

    def image(self, i, n, t, uv=False):
        """Lit une image. Renvoie False si elle n'a rien à voir avec la précédente : c'est une autre pièce. uv : le fond est un gris uni, un petit écart compte déjà."""
        k = min(1, LARGE / i.shape[1]); g = cv2.resize(i, None, fx=k, fy=k, interpolation=cv2.INTER_AREA) if k < 1 else i
        g = g if g.ndim == 2 else cv2.cvtColor(g, cv2.COLOR_BGR2GRAY)
        with self.verrou:
            avant, self.avant = self.avant, (g, t)
            if avant is None or avant[0].shape != g.shape: self.champs.clear(); return False
            petit = [cv2.resize(x, (32, 32), interpolation=cv2.INTER_AREA).astype(np.int16) for x in (avant[0], g)]; change = float((np.abs(petit[1] - petit[0]) > (5 if uv else 12)).mean())
            ou, de, suivis = self._bouge(avant[0], g)
            if change > .15 and suivis < .4: self.champs.clear(); return False
            pas = np.median(de[np.hypot(*de.T) >= .5 * np.percentile(np.hypot(*de.T), 90)], 0) if len(de) else np.zeros(2)  # ce qui bouge le plus : la pièce, pas le décor
            taille = np.array(g.shape[::-1], float); self.champs.append((n, ou / taille, de / taille)); self.chemin = self.chemin + pas / taille; self.saut = max(self.saut, float(np.abs(pas / taille).max()))
            self.vitesse = .7 * self.vitesse + .3 * float(np.hypot(*pas)) / k / max(1e-3, t - avant[1])  # pixels de la caméra par seconde
            self._glisser(avant[0], g)
            for p in self.pistes:
                if p["reflet"] and p["propre"] is not None: p["x"] += p["propre"][0] / taille[0]; p["y"] += p["propre"][1] / taille[1]  # un reflet suit la lampe, pas la pièce : il reste reconnu
                else: self._avancer(p, [self.champs[-1]])
            self.pistes = [p for p in self.pistes if t - p["vu"] < (1 if p["reflet"] else MEMOIRE) and -.02 < p["x"] + p["l"] / 2 < 1.02 and -.02 < p["y"] + p["h"] / 2 < 1.02]
            return True

    def _glisser(self, a, b):
        """Un vrai défaut bouge avec la pièce. Un reflet glisse dessus : la lampe, elle, ne bouge pas. Mesuré sur chaque défaut pas encore confirmé.
        Les repères de la pièce sont pris au bord de la surface qui porte le défaut. S'ils ne sont pas d'accord entre eux, ce pas ne prouve rien."""
        H, W = a.shape; l = [p for p in self.pistes if not p["dit"]][:16]
        for p in l: p["propre"] = None
        if not l: return
        cadre = lambda p, m: (int(min(max(0, p["x"] * W - m), W - 1)), int(min(max(0, p["y"] * H - m), H - 1)), int(min(W, (p["x"] + p["l"]) * W + m + 1)), int(min(H, (p["y"] + p["h"]) * H + m + 1)))
        f = cv2.GaussianBlur(a, (5, 5), 0); plat = (cv2.convertScaleAbs(cv2.Sobel(f, cv2.CV_16S, 1, 0)) < 26) & (cv2.convertScaleAbs(cv2.Sobel(f, cv2.CV_16S, 0, 1)) < 26); _, zones = cv2.connectedComponents(plat.astype(np.uint8), connectivity=4)  # les surfaces unies, séparées par leurs bords
        libre = np.full(a.shape, 255, np.uint8)
        for p in self.pistes: x, y, x2, y2 = cadre(p, 3); libre[y:y2, x:x2] = 0  # un repère posé sur un défaut est peut-être un reflet
        par = {}
        for p in l:
            x, y, x2, y2 = cadre(p, 7); z = zones[y:y2, x:x2][libre[y:y2, x:x2] > 0]; z = z[z > 0]
            if len(z) and (n := np.bincount(z)).max() > .4 * len(z): par.setdefault(int(n.argmax()), []).append(p)
        lk = lambda i, j, p, q=None: cv2.calcOpticalFlowPyrLK(i, j, p, None if q is None else q.copy(), winSize=(15, 15), maxLevel=3 if q is None else 2, flags=0 if q is None else cv2.OPTFLOW_USE_INITIAL_FLOW)[:2]; suivre = []
        for z, portes in list(par.items())[:4]:
            s = (zones == z).astype(np.uint8)
            if s.sum() < .01 * W * H: continue
            r = cv2.goodFeaturesToTrack(a, 80, .02, 6, mask=cv2.dilate(s, np.ones((9, 9), np.uint8)) * libre)
            if r is None or len(r) < 8: continue
            q, ok = lk(a, b, r); v, ok2 = lk(b, a, q); bon = (ok.ravel() > 0) & (ok2.ravel() > 0) & (np.hypot(*(v - r).reshape(-1, 2).T) < .5); r, q = r.reshape(-1, 2)[bon], q.reshape(-1, 2)[bon]
            if len(r) < 8: continue
            m = self._piece(s, r, q)
            if m is None: continue
            for p in portes:
                x, y, x2, y2 = cadre(p, 2); k = cv2.goodFeaturesToTrack(a[y:y2, x:x2], 5, .2, 3) if min(x2 - x, y2 - y) > 4 else None
                if k is not None: k = k.reshape(-1, 2) + (x, y); suivre.append((p, k, k @ m[:, :2].T + m[:, 2]))
        if not suivre: return
        de, vers = (np.concatenate([s[k] for s in suivre]).astype(np.float32)[:, None] for k in (1, 2)); q, ok = lk(a, b, de, vers); v, ok2 = lk(b, a, q, de); bon = (ok.ravel() > 0) & (ok2.ravel() > 0) & (np.hypot(*(v - de).reshape(-1, 2).T) < .5); n = 0
        for p, r, v in suivre:
            i = np.s_[n:n + len(r)]; n += len(r)
            if not bon[i].any(): continue
            pas = float(np.median(np.hypot(*(v - r).T))); garde = np.exp(-pas / OUBLI); p["propre"] = np.median((q[i] - de[i]).reshape(-1, 2)[bon[i]], 0); p["chemin"] += pas; p["route"] = p["route"] * garde + pas; p["sage"] += pas
            p["glisse"] = p["glisse"] * garde + np.median((q[i] - vers[i]).reshape(-1, 2)[bon[i]], 0)
            if np.hypot(*p["glisse"]) > GLISSE + PART * p["route"]: p["reflet"], p["sage"] = True, 0.
            elif p["sage"] > OUBLI: p["reflet"] = False

    @staticmethod
    def _piece(s, r, q):
        """Le mouvement de la pièce, d'après les repères r suivis jusqu'en q, sur la surface s et à son bord. None : pas de preuve.
        Autour d'une pièce tenue à la main, le décor bouge autrement. Le bon groupe a des repères au milieu de la surface et sur son contour : un miroir, lui, montre la pièce d'en face, qui ne suit pas le contour."""
        c = max(cv2.findContours(s, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)[0], key=cv2.contourArea); dans = np.array([cv2.pointPolygonTest(c, (float(x), float(y)), True) > 6 for x, y in r]); reste = np.ones(len(r), bool); groupes = []
        for _ in range(3):
            i = np.flatnonzero(reste)
            if len(i) < 8: break
            m, d = cv2.estimateAffinePartial2D(r[i], q[i], method=cv2.RANSAC, ransacReprojThreshold=1., maxIters=300)  # la pièce avance, tourne, ou s'approche
            if m is None or d.sum() < 8: break
            j = i[d.ravel() > 0]; reste[j] = False; groupes.append((m, j, float(np.median(np.hypot(*(q[j] - r[j]).T)))))
        if not groupes: return None
        unis = [g for g in groupes if len(g[1]) >= ACCORD * len(r)]; bord = max(1, int((~dans).sum()))
        g = max(groupes, key=lambda g: dans[g[1]].sum())
        if dans[g[1]].sum() < max(6, ACCORD * dans.sum()): g = unis[0] if unis and dans.sum() < 6 else None  # tôle unie : tout le contour bouge ensemble
        if g is None or (~dans[g[1]]).sum() < min(bord, max(4, .2 * bord)): return None
        if g[2] < .3 and any(h[2] > 1 and len(h[1]) >= .2 * len(r) for h in groupes): return None  # le milieu ne bouge pas, mais le contour bouge : c'est peut-être un miroir
        return g[0] if abs(np.hypot(*g[0][:, 0]) - 1) < .06 else None

    @staticmethod
    def _bouge(a, b):
        """Points suivis de l'image a à l'image b : où, de combien, et la part des points retrouvés."""
        vide = np.zeros((0, 2)); p = cv2.goodFeaturesToTrack(a, 200, .01, 10)
        if p is not None:
            f = dict(winSize=(21, 21), maxLevel=4); q, ok, _ = cv2.calcOpticalFlowPyrLK(a, b, p, None, **f); r, ok2, _ = cv2.calcOpticalFlowPyrLK(b, a, q, None, **f)
            bon = (ok.ravel() > 0) & (ok2.ravel() > 0) & (np.hypot(*(r - p).reshape(-1, 2).T) < .8)
            if bon.sum() >= 6: return p.reshape(-1, 2)[bon].astype(float), (q - p).reshape(-1, 2)[bon].astype(float), float(bon.mean())
        (dx, dy), sur = cv2.phaseCorrelate(a.astype(np.float32), b.astype(np.float32), cv2.createHanningWindow(a.shape[::-1], cv2.CV_32F))  # tôle lisse, sans repère
        return (np.array([[a.shape[1] / 2, a.shape[0] / 2]]), np.array([[dx, dy]]), 1.0) if sur > .15 else (vide, vide, 0.0)

    @staticmethod
    def _avancer(p, champs):
        """Déplace un carré avec les points suivis les plus proches de lui."""
        for _, ou, de in champs:
            if not len(ou): continue
            c = np.array([p["x"] + p["l"] / 2, p["y"] + p["h"] / 2]); d = np.median(de[np.argsort(np.hypot(*(ou - c).T))[:9]], 0); p["x"] += float(d[0]); p["y"] += float(d[1])

    def ajouter(self, n, vus, t, zone=(0, 1), partiel=False):
        """Défauts vus sur l'image n : les ramener à maintenant, puis les réunir avec ceux déjà connus. Renvoie ceux confirmés, une seule fois.
        partiel : la recherche sur cette image n'est pas finie. Un défaut absent n'est pas encore un défaut raté, et rien n'est confirmé."""
        with self.verrou:
            apres = [c for c in self.champs if c[0] > n]; libres = list(self.pistes); milieu = lambda p: np.array([p["x"] + p["l"] / 2, p["y"] + p["h"] / 2])
            for p in self.pistes if not partiel else (): p["rate"] += zone[0] <= milieu(p)[0] <= zone[1]
            faites = []
            for v in sorted(vus, key=lambda v: -v["l"] * v["h"]):  # les grands d'abord : un morceau de rayure n'est pas une deuxième rayure
                v = dict(v); self._avancer(v, apres)
                if any(p["type"] == v["type"] and self._dedans(v, p) > .7 for p in faites): continue
                m = milieu(v); loin = [max(abs(milieu(p) - m) - [max(p["l"], v["l"]) / 2, max(p["h"], v["h"]) / 2]) for p in libres]
                k = int(np.argmin(loin)) if loin else -1
                if k >= 0 and loin[k] < PROCHE / 3: p = libres.pop(k); garde = {} if v["ia"] >= p["ia"] else dict(type=p["type"], ia=p["ia"]); garde["taille_mm"] = max(v["taille_mm"] or 0, p["taille_mm"] or 0) or None; p.update(v | garde); p["vues"] += p["image"] != n; p.update(rate=0, vu=t, image=n); faites.append(p)
                else: self.dernier += 1; self.pistes.append(v | dict(piste=self.dernier, vues=1, rate=0, vu=t, image=n, dit=False, debut=t, glisse=np.zeros(2), chemin=0., route=0., sage=0., propre=None, reflet=False)); faites.append(self.pistes[-1])
            sure = lambda p: not p["reflet"] and (p["chemin"] < .4 or p["chemin"] > PREUVE or t - p["debut"] > ATTENTE)  # la pièce bouge un peu : attendre de voir si ce défaut la suit
            o = [p for p in self.pistes if p["vues"] >= 2 and not p["dit"] and not partiel and p["image"] == n and sure(p)]
            for p in o: p["dit"] = True
            return o

    @staticmethod
    def _dedans(a, b):
        """Part du cadre a couverte par le cadre b."""
        return max(0, min(a["x"] + a["l"], b["x"] + b["l"]) - max(a["x"], b["x"])) * max(0, min(a["y"] + a["h"], b["y"] + b["h"]) - max(a["y"], b["y"])) / max(1e-9, a["l"] * a["h"])

    def visibles(self):
        """piste : le numéro du défaut, le même d'une image à l'autre. pris : vu deux fois, donc confirmé et photographié."""
        with self.verrou: return [{k: p[k] for k in ("type", "ia", "taille_mm", "x", "y", "l", "h", "piste")} | dict(pris=p["dit"]) for p in self.pistes if p["rate"] < CACHE and not p["reflet"]]
