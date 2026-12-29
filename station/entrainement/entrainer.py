"""Fabrique les exemples, entraîne l'IA, puis écrit modele/defauts.onnx. La station n'a pas besoin de ce programme pour marcher.

Il faut en plus : pip install torch onnx onnxscript
1. python entrainement/entrainer.py fabriquer DOSSIER        (panneaux simulés, 40 formes différentes)
2. python entrainement/entrainer.py entrainer DOSSIER        (ajoute les défauts confirmés par les inspecteurs, s'il y en a)
L'ancien modèle est gardé à côté. Un nouveau modèle demande de cliquer de nouveau sur « Apprendre » pour chaque zone."""
import json, sys, tempfile, time
from datetime import date
from pathlib import Path
RACINE = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(RACINE))
import cv2, numpy as np
import detection as D, ia as IA
from base import DONNEES
from simulation import TYPES, forme, panneau, places

FORMES, ESSAI = 40, 6      # les 6 dernières formes ne servent qu'à vérifier
PANNEAUX = 20              # par forme, dont 4 sans défaut

# ---------- 1. exemples ----------
def defauts(r, F, n=10):
    lu = lambda a, b: float(np.exp(r.uniform(np.log(a), np.log(b)))); s = lambda: 1 if r.random() < .6 else -1; o = []
    for (x, y), t in zip(places(r, n, ecart=55, forme=F), r.permutation([*range(1, 7)] * 2)[:n]):
        t = TYPES[t]; g = lu(8, 45)
        o.append(dict(bosse=(t, x, y, g, g * lu(.0015, .012)), rayure=(t, x, y, lu(4, 120), lu(.25, 1.2), s() * lu(.05, .35)), eclat=(t, x, y, lu(1.2, 9), 0, s() * lu(.08, .4)),
                      fissure=(t, x, y, lu(10, 60), lu(.25, .8)), coulure=(t, x, y, lu(8, 60), lu(.015, .12)), tache=(t, x, y, lu(4, 35), s() * lu(.025, .2)))[t])
    return o

def cartes(m, blanc, raye, vrai=None):
    """Les mêmes cartes que pendant un vrai contrôle, avec les vrais défauts en face."""
    M, c = D.recaler(m["ref"], blanc); r = D.controler({k: v for k, v in m.items() if k != "ia_seuil"}, blanc, raye); x = r.get("vue_ia")
    if x is None: return None
    v = cv2.warpAffine(vrai, M, vrai.shape[::-1], flags=cv2.INTER_NEAREST | cv2.WARP_INVERSE_MAP)
    v[(v == TYPES.index("bosse")) & (x[..., 2] > 0)] = 255; v[(v > 0) & (x == (128, 128, 255)).all(2)] = 255  # non mesurable : ni juste, ni faux
    h, l = v.shape; return x, v[:h // 2 * 2, :l // 2 * 2].reshape(h // 2, 2, l // 2, 2).max((1, 3))

def fabriquer(d, i):
    f = Path(d) / f"{i:03d}.npz"
    if f.exists(): return
    r = np.random.default_rng(90000 + i); F = forme(r); t0 = time.time(); X, Y = [], []
    with tempfile.TemporaryDirectory(dir=d) as t:
        v = []
        for k in range(int(r.integers(12, 19))):
            n = [Path(t) / f"{k}{z}.png" for z in "br"]
            for a, b in zip(n, panneau(r, forme=F)): cv2.imwrite(str(a), b, [cv2.IMWRITE_PNG_COMPRESSION, 1])
            v.append((f"B{k}", *n))
        m = D.apprendre(v, .34, lambda x: None, travail=t, avec_ia=False)
    for k in range(PANNEAUX):
        c = cartes(m, *panneau(r, defauts(r, F) if k % 5 else (), forme=F, verite=True))
        if c: X.append(c[0]); Y.append(c[1])
    np.savez(f.with_suffix(".tmp.npz"), x=np.array(X), y=np.array(Y)); f.with_suffix(".tmp.npz").replace(f)
    print(f"forme {i} : {len(X)} panneaux en {time.time() - t0:.0f} s", flush=True)

# ---------- 2. réseau ----------
def reseau():
    import torch, torch.nn as nn
    def bloc(a, b): return nn.Sequential(*(c for i, o in ((a, b), (b, b)) for c in (nn.Conv2d(i, o, 3, padding=1, bias=False), nn.BatchNorm2d(o), nn.ReLU(inplace=True))))
    class U(nn.Module):
        """Réseau en U : il voit le détail d'une rayure et la forme d'une grande bosse."""
        def __init__(s, l=(20, 36, 64, 96)):
            super().__init__(); s.bas = nn.ModuleList(bloc(a, b) for a, b in zip((12, *l), l)); s.haut = nn.ModuleList(bloc(a + b, a) for a, b in zip(l, l[1:])); s.fin = nn.Conv2d(l[0], len(TYPES), 1)
        def forward(s, x):
            v = []
            for k, b in enumerate(s.bas): x = b(nn.functional.max_pool2d(x, 2) if k else x); v.append(x)
            for k in (2, 1, 0): x = s.haut[k](torch.cat([v[k], nn.functional.interpolate(x, scale_factor=2.0, mode="nearest")], 1))
            return s.fin(x)
    return U()

def lot(r, X, Y, ou, n, c=224):
    """n morceaux : deux sur trois sur un défaut (tous les types aussi souvent), les autres au hasard."""
    x, y = np.empty((n, 12, c, c), np.float32), np.empty((n, c, c), np.int64)
    for i in range(n):
        if i % 3:
            l = ou[int(r.integers(1, len(TYPES)))]; f, k, a, b = l[r.integers(len(l))]; a, b = a + r.integers(-c // 2, c // 2), b + r.integers(-c // 2, c // 2)
        else: f = int(r.integers(len(X))); k = int(r.integers(len(X[f]))); a, b = r.integers(0, 10**6, 2)
        h, l_ = Y[f][k].shape; a, b = (int(np.clip(a - c // 2, 0, h - c)), int(np.clip(b - c // 2, 0, l_ - c))) if i % 3 else (int(a % (h - c + 1)), int(b % (l_ - c + 1)))
        q, v = np.array(X[f][k][2 * a:2 * (a + c), 2 * b:2 * (b + c)]), np.array(Y[f][k][a:a + c, b:b + c])
        if r.random() < .5: q, v = q[:, ::-1], v[:, ::-1]
        if r.random() < .5: q, v = q[::-1], v[::-1]
        q = q.astype(np.float32) - 128
        if r.random() < .25: q[..., 1], q[..., 2] = 0, 127; v = np.where((v == 1) | (v == 255), 0, v)  # montage avec lampes : une seule photo
        q[..., :2] = q[..., :2] * r.uniform(.8, 1.25, 2) + r.normal(0, r.uniform(0, 5), (*q.shape[:2], 2))
        x[i], y[i] = IA.replier(q) / 64, v
    return x, y

def charger(d):
    X, Y = [], []
    for f in sorted(Path(d).glob("???.npz")):
        for n, l in (("x", X), ("y", Y)):
            p = f.with_name(f"{f.stem}_{n}.npy")
            if not p.exists():
                with np.load(f) as z: np.save(p, z[n])
            l.append(np.load(p, mmap_mode="r"))
    return X, Y

def positions(Y, n=60):
    ou = {k: [] for k in range(1, len(TYPES))}; r = np.random.default_rng(0)
    for f, y in enumerate(Y):
        for k in range(len(y)):
            v = np.asarray(y[k])
            for t in ou:
                p = np.argwhere(v == t)
                if len(p): ou[t] += [(f, k, *p[j]) for j in r.integers(0, len(p), n)]
    return ou

def exemples():
    """Défauts confirmés ou refusés par les inspecteurs, sur de vraies photos."""
    X, Y = [], []
    for f in sorted((DONNEES / "exemples").glob("*.npz")):
        with np.load(f) as z: X.append(z["x"][None]); Y.append(z["y"][None])
    return X, Y

def entrainer(d, tours=2600, n=12):
    import torch, torch.nn.functional as TF
    torch.manual_seed(1); r = np.random.default_rng(1); X, Y = charger(d); Xa, Ya, Xe, Ye = X[:-ESSAI], Y[:-ESSAI], X[-ESSAI:], Y[-ESSAI:]; ou = positions(Ya); vx, vy = exemples(); vo = positions(vy) if vx else None
    if vx: vo = {k: v or [(f, 0, *(s // 2 for s in y.shape[1:])) for f, y in enumerate(vy)] for k, v in vo.items()}
    print(f"{sum(map(len, Xa))} panneaux simulés, {len(vx)} exemples réels, {sum(map(len, Xe))} panneaux de vérification", flush=True)
    m = reseau().to(memory_format=torch.channels_last); print(f"{sum(p.numel() for p in m.parameters())} paramètres", flush=True)
    o = torch.optim.AdamW(m.parameters(), 3e-3, weight_decay=1e-3); s = torch.optim.lr_scheduler.OneCycleLR(o, 3e-3, tours, pct_start=.15); poids = torch.tensor([1.] + [2.5] * 6); t = time.time(); moy = 0
    for k in range(tours):
        x, y = lot(r, Xa, Ya, ou, n) if not vx or k % 4 else lot(r, vx, vy, vo, n, c=min(224, *(min(v.shape[1:]) for v in vy)))
        x, y = torch.from_numpy(x).to(memory_format=torch.channels_last), torch.from_numpy(y); p = m(x); connu = (y != 255).float()
        q = TF.softmax(p, 1); e = TF.cross_entropy(p, y, poids, ignore_index=255, reduction="none"); pt = q.gather(1, torch.where(y == 255, 0, y)[:, None])[:, 0]
        a, b = (1 - q[:, 0]) * connu, ((y > 0) & (y != 255)).float()
        perte = (e * (1 - pt)**1.5).sum() / connu.sum() * 20 + 1 - (2 * (a * b).sum() + 1) / (a.sum() + b.sum() + 1)
        o.zero_grad(); perte.backward(); torch.nn.utils.clip_grad_norm_(m.parameters(), 1.); o.step(); s.step(); moy += perte.item()
        if k % 100 == 99: print(f"{k + 1}/{tours}  perte {moy / 100:.3f}  {time.time() - t:.0f} s", flush=True); moy = 0
        if k % 500 == 499: torch.save(m.state_dict(), Path(d) / "poids.pt")
    ecrire(m, d, dict(simules=sum(map(len, Xa)), reels=len(vx), formes=len(Xa)))
    print(json.dumps(verifier(Xe, Ye), ensure_ascii=False, indent=1))

def ecrire(m, d, chiffres):
    import torch
    m.eval(); f = Path(d) / "defauts.onnx"
    torch.onnx.export(torch.nn.Sequential(m, torch.nn.Softmax(1)), torch.zeros(1, 12, IA.CARREAU, IA.CARREAU), str(f), dynamo=False, opset_version=13, input_names=["cartes"], output_names=["types"])
    IA.DOSSIER.mkdir(exist_ok=True)
    if IA.MODELE.exists(): IA.MODELE.replace(IA.MODELE.with_name("defauts-avant.onnx"))
    IA.MODELE.write_bytes(f.read_bytes()); IA.FICHE.write_text(json.dumps(dict(date=str(date.today()), **chiffres), ensure_ascii=False), encoding="utf-8")

# ---------- 3. vérification sur des formes jamais vues ----------
def verifier(X, Y, seuil=IA.SEUIL):
    vus, total, noms, faux, propres = np.zeros(7, int), np.zeros(7, int), np.zeros(7, int), 0, [0, 0]
    for x, y in zip(X, Y):
        for a, v in zip(x, y):
            v = np.asarray(v); z = IA.zones(*IA.chercher(np.asarray(a)), np.full(v.shape, seuil, np.float32), .34); touche = set()
            for t in range(1, 7):
                n, lab = cv2.connectedComponents(cv2.dilate((v == t).astype(np.uint8), np.ones((5, 5))))
                for j in range(1, n):
                    total[t] += 1; k = [i for i, q in enumerate(z) if ((lab[q["masque"][0]] == j) & q["masque"][1]).any()]; touche |= set(k)
                    if k: vus[t] += 1; noms[t] += TYPES[t] in [z[i]["type"] for i in k]
            connu = lambda q: (v[q["masque"][0]] == 255).any()
            trop = sum(i not in touche and not connu(q) for i, q in enumerate(z)); faux += trop
            if not v.any(): propres[0] += 1; propres[1] += trop > 0
    return dict(trouves={TYPES[t]: f"{vus[t]}/{total[t]}" for t in range(1, 7)}, bon_nom={TYPES[t]: f"{noms[t]}/{vus[t]}" for t in range(1, 7)}, zones_en_trop=faux, panneaux_sans_defaut=propres[0], dont_faux=propres[1])

if __name__ == "__main__":
    if len(sys.argv) < 3 or sys.argv[1] not in ("fabriquer", "entrainer"): sys.exit(__doc__)
    if sys.argv[1] == "fabriquer":
        Path(sys.argv[2]).mkdir(parents=True, exist_ok=True); a, b = (int(v) for v in (sys.argv[3:5] or (0, FORMES)))
        for i in range(a, b): fabriquer(sys.argv[2], i)
    else: entrainer(sys.argv[2], *(int(v) for v in sys.argv[3:4]))
