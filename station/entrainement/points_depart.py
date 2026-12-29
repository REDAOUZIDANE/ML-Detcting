"""Fabrique le petit réseau des défauts minuscules (voir points.py), avec les photos déjà préparées par photos_depart.py.
Les exemples sont les points que la station repère elle-même : ceux qui tombent sur un vrai défaut, et les autres (reflets, vis, logos, saletés du sol).
Entraîner : python entrainement/points_depart.py PHOTOS.json SORTIE.pt [étapes]   (une carte graphique est conseillée : 15 minutes)"""
import json, sys, time
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path
sys.path[:0] = [str(Path(__file__).resolve().parent.parent), str(Path(__file__).resolve().parent)]
import cv2, numpy as np
import points as PT
MARGE = 8  # la vignette d'apprentissage est un peu plus grande : on la décale au hasard

def commun(a, b): return max(0, min(a[2], b[2]) - max(a[0], b[0])) * max(0, min(a[3], b[3]) - max(a[1], b[1])) / max(1, min((a[2] - a[0]) * (a[3] - a[1]), (b[2] - b[0]) * (b[3] - b[1])))

def abimer(g, r):
    """Un peu d'autre lumière, de flou, de bruit et de compression : comme une autre caméra."""
    f = g.astype(np.float32)
    if r.random() < .5: f = 255 * (f / 255) ** r.uniform(.7, 1.4)
    if r.random() < .5: f = (f - f.mean()) * r.uniform(.7, 1.3) + f.mean() + r.uniform(-20, 20)
    if r.random() < .3: f = cv2.GaussianBlur(f, (0, 0), r.uniform(.4, 1.1))
    if r.random() < .5: f += r.normal(0, r.uniform(.5, 4), f.shape).astype(np.float32)
    g = np.clip(f, 0, 255).astype(np.uint8); return cv2.imdecode(cv2.imencode(".jpg", g, [cv2.IMWRITE_JPEG_QUALITY, int(r.integers(60, 96))])[1], 0) if r.random() < .5 else g

def exemples(a):
    """Les points d'une photo, à trois tailles : (vignettes, types). Une photo réduite montre un grand défaut comme une caméra plus loin."""
    n, p = a; cv2.setNumThreads(1); r = np.random.default_rng(n); X, Y = [], []
    if "dessin" in p: import photos_depart as D; g0, b0, t0 = D.image(p["dessin"])
    else: g0, b0, t0 = cv2.imdecode(np.fromfile(p["fichier"], np.uint8), 0), p["cadres"], p["types"]
    b0 = np.asarray(b0, np.float32).reshape(-1, 4); vignette = lambda g, b: PT.vignette(g, b, PT.COTE + MARGE)
    for e in (1, r.uniform(.5, .8), r.uniform(.25, .45)):
        g = g0 if e == 1 else cv2.resize(g0, None, fx=e, fy=e, interpolation=cv2.INTER_AREA); b = b0 * e
        if min(g.shape) < 90: continue
        g = abimer(g, r); petits = [k for k, c in enumerate(b) if max(c[2] - c[0], c[3] - c[1]) <= 76]; pris, autres = set(), []
        for x, y, w, h in PT.trouver(g, 90, 8, 4.):
            c = (x, y, x + w, y + h); bons = [k for k in petits if commun(b[k], c) > .3 and w * h >= .12 * (b[k][2] - b[k][0]) * (b[k][3] - b[k][1])]
            if bons: k = max(bons, key=lambda k: commun(b[k], c)); pris.add(k); X.append(vignette(g, (x, y, w, h))); Y.append(int(t0[k]))
            elif not any(commun(q, (c[0] - 6, c[1] - 6, c[2] + 6, c[3] + 6)) > 0 for q in b): autres.append((x, y, w, h))  # un morceau d'un grand défaut n'est ni l'un ni l'autre
        for q in r.permutation(len(autres))[:14]: X.append(vignette(g, autres[q])); Y.append(0)
        for k in petits:  # vrais défauts que le calcul n'a pas repérés : bons exemples aussi
            if k not in pris and min(b[k][2:] - b[k][:2]) >= 3 and r.random() < .5: X.append(vignette(g, (*(b[k][:2] + r.uniform(-3, 3, 2)), *(b[k][2:] - b[k][:2])))); Y.append(int(t0[k]))
    return np.array(X, np.uint8).reshape(-1, 2, PT.COTE + MARGE, PT.COTE + MARGE), np.array(Y, np.int64)

def varier(torch, x):
    """Décale, tourne, change la lumière et ajoute du bruit, sur la carte graphique."""
    a, b = torch.randint(0, MARGE + 1, (2,)).tolist(); x = torch.rot90(x[:, :, a:a + PT.COTE, b:b + PT.COTE].float(), int(torch.randint(4, (1,))), (2, 3)); x = x.flip(3) if torch.rand(1) < .5 else x
    h = lambda: torch.rand(len(x), 1, 1, 1, device=x.device); u = x.mean((1, 2, 3), keepdim=True); x = torch.where(h() < .6, (x - u) * (1 + .35 * (2 * h() - 1)) + u + 35 * (2 * h() - 1), x); return torch.where(h() < .4, x + torch.randn_like(x) * 5 * h(), x).clamp(0, 255)

def entrainer(liste, sortie, etapes=3200, lot=256, programmes=6):
    import torch
    photos = [p for p in json.loads(Path(liste).read_text(encoding="utf-8")) if p["role"] == "apprendre"] + [dict(dessin=3 * 10**6 + k) for k in range(500)]; ou = "cuda" if torch.cuda.is_available() else "cpu"; torch.manual_seed(0); t = time.time()
    with ProcessPoolExecutor(programmes) as ex: X, Y = zip(*ex.map(exemples, enumerate(photos), chunksize=8))
    X, Y = torch.cat([torch.from_numpy(x) for x in X]).to(ou), torch.from_numpy(np.concatenate(Y)).to(ou); vrais, faux = torch.where(Y > 0)[0], torch.where(Y == 0)[0]; print(len(vrais), "défauts et", len(faux), "autres points,", round(time.time() - t), "s", flush=True)
    m = PT.reseau().to(ou, memory_format=torch.channels_last); o = torch.optim.AdamW(m.parameters(), 2e-3, weight_decay=.03); plan = torch.optim.lr_scheduler.OneCycleLR(o, 3e-3, total_steps=etapes); echelle = torch.amp.GradScaler(ou); n = lot * 2 // 5; tirer = lambda l, k: l[torch.randint(len(l), (k,), device=ou)]
    for k in range(etapes):
        i = torch.cat([tirer(vrais, n), tirer(faux, lot - n)])
        with torch.autocast(ou): perte = torch.nn.functional.cross_entropy(m(PT.preparer(varier(torch, X[i])).to(memory_format=torch.channels_last)), Y[i], label_smoothing=.05)
        o.zero_grad(set_to_none=True); echelle.scale(perte).backward(); echelle.unscale_(o); torch.nn.utils.clip_grad_norm_(m.parameters(), 2.); echelle.step(o); echelle.update(); plan.step()
        if (k + 1) % 200 == 0: print(f"{k + 1}/{etapes}  perte {float(perte.detach()):.3f}  {time.time() - t:.0f} s", flush=True)
    torch.save({k: v.half() if v.is_floating_point() else v for k, v in m.state_dict().items()}, sortie); print("FINI", flush=True)

if __name__ == "__main__": entrainer(sys.argv[1], sys.argv[2], *(int(x) for x in sys.argv[3:4]))
