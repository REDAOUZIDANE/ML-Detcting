"""Entraîne l'IA des photos avec les défauts entourés par l'admin. Lancé par la station (page « Entraîner l'IA »).
Le point de départ est l'IA de départ (photos_depart.py), qui connaît déjà des défauts d'autres voitures : il faut moins de photos."""
import hashlib, json, sys, time
from datetime import date
from pathlib import Path
RACINE = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(RACINE))
import cv2, numpy as np, torch
from torchvision.models.detection import fasterrcnn_mobilenet_v3_large_fpn, fasterrcnn_resnet50_fpn_v2
from simulation import TYPES
from photos_depart import vue

DEPART, FORTE = RACINE / "modele" / "depart-photos.pt", RACINE / "modele" / "forte-photos.pt"
dire = lambda x: print("DIRE", x, flush=True)

def figer(m):
    """Normalisation fixe : avec deux photos à la fois, elle ne peut pas être apprise."""
    for c in m.modules():
        if isinstance(c, torch.nn.BatchNorm2d): c.eps = 1e-5; c.eval(); [p.requires_grad_(False) for p in c.parameters()]
    return m

def vide(forte=False):
    """Deux réseaux : « forte » demande une carte graphique NVIDIA ; l'autre marche sur tous les ordinateurs."""
    return (fasterrcnn_resnet50_fpn_v2 if forte else fasterrcnn_mobilenet_v3_large_fpn)(weights=None, weights_backbone=None, box_score_thresh=.05, box_nms_thresh=.4, rpn_post_nms_top_n_test=300, num_classes=len(TYPES))

def est_forte(poids): return any(k.startswith("backbone.body.layer1.") for k in poids)

def relire(f, m=None):
    p = torch.load(f, weights_only=True, map_location="cpu"); m = m or vide(est_forte(p)); m.load_state_dict({k: v.float() if v.is_floating_point() else v for k, v in p.items()}); return figer(m.eval())

def garder(m, f): torch.save({k: v.half() if v.is_floating_point() else v for k, v in m.state_dict().items()}, f)

def preparer(m):
    """Prêt à apprendre : le début du réseau, déjà bon, ne change pas."""
    for n, p in m.named_parameters(): p.requires_grad_(not n.startswith((*(f"backbone.body.{k}." for k in range(4)), "backbone.body.conv1.", "backbone.body.layer1.")))
    m.roi_heads.fg_bg_sampler.batch_size_per_image = 96; return figer(m.train())  # deux fois plus rapide sans carte graphique

def lire(p):
    i = cv2.imdecode(np.fromfile(p["fichier"], np.uint8), cv2.IMREAD_GRAYSCALE); h, l = i.shape  # gris : la caméra de la station est en noir et blanc
    return i, np.array([[c["x"] * l, c["y"] * h, (c["x"] + c["l"]) * l, (c["y"] + c["h"]) * h] for c in p["cadres"]], np.float32).reshape(-1, 4), np.array([TYPES.index(c["type"]) for c in p["cadres"]], np.int64)

def exemple(r, p):
    v, b, t = vue(r, *lire(p)); return torch.from_numpy(v)[None].expand(3, -1, -1), dict(boxes=torch.from_numpy(b), labels=torch.from_numpy(t))

def juger(m, l, seuil=.5):
    """Sur des photos jamais vues : défauts trouvés, et cadres en trop."""
    m.eval(); ou = next(m.parameters()).device.type; vus = total = noms = trop = propres = faux = 0
    with torch.inference_mode():
        for p in l:
            i, b, t = lire(p); e = min(1, 1333 / max(i.shape)); i = cv2.resize(i, None, fx=e, fy=e, interpolation=cv2.INTER_AREA)
            with torch.autocast("cuda", enabled=ou == "cuda"): r = m([torch.from_numpy(i.astype(np.float32) / 255).to(ou)[None].expand(3, -1, -1)])[0]
            r = {k: v.float().cpu() if v.is_floating_point() else v.cpu() for k, v in r.items()}; k = r["scores"] >= seuil; q, n = (r["boxes"][k] / e).numpy(), r["labels"][k].numpy(); pris = np.zeros(len(q), bool)
            for c, y in zip(b, t):
                total += 1; w = np.minimum(q[:, 2:], c[2:]) - np.maximum(q[:, :2], c[:2]) if len(q) else np.zeros((0, 2)); s = w.clip(0).prod(1); u = np.minimum((q[:, 2:] - q[:, :2]).prod(1), (c[2:] - c[:2]).prod()) if len(q) else np.ones(0)
                a = s / np.maximum(u, 1) > .3; pris |= a; vus += a.any(); noms += (n[a] == y).any()
            trop += int((~pris).sum())
            if not len(b): propres += 1; faux += len(q) > 0
    return dict(total=int(total), trouves=int(vus), bon_nom=int(noms), en_trop=trop, photos_essai=len(l), sans_defaut=propres, sans_defaut_faux=int(faux))

def note(j):
    """Entre 0 et 1 : trouver les défauts compte, les fausses alarmes aussi."""
    return 2 * j["trouves"] / max(1, j["total"] + j["trouves"] + j["en_trop"])

def carte(place):
    """Vrai si une carte graphique NVIDIA marche et a cette place, en octets."""
    try: return torch.cuda.is_available() and torch.cuda.mem_get_info()[0] > place and float(torch.ones(2, device="cuda").sum()) == 2
    except Exception: return False

def main(dossier, ancien):
    d = Path(dossier); l = json.loads((d / "photos.json").read_text(encoding="utf-8")); torch.manual_seed(1); r = np.random.default_rng(1)
    essai = [p for p in l if int(hashlib.sha256(Path(p["fichier"]).stem.encode()).hexdigest(), 16) % 5 == 0]  # toujours les mêmes, jamais apprises
    if not any(p["cadres"] for p in essai): essai = [p for p in l if p["cadres"]][::5]
    pris = {p["id"] for p in essai}; a = [p for p in l if p["id"] not in pris]; avec, sans = [p for p in a if p["cadres"]], [p for p in a if not p["cadres"]]
    forte = FORTE.is_file() and carte(4.5e9); vite = forte or carte(2.5e9); ou = "cuda" if vite else "cpu"; tours = int(np.clip((10 if vite else 5) * len(a), 200, 6000 if vite else 2500)); dire(f"{len(a)} photos pour apprendre, {len(essai)} gardées pour l'essai, {tours} étapes, sur {'la carte graphique' if vite else 'le processeur'}")
    m = preparer(relire(FORTE if forte else DEPART)).to(ou); echelle = torch.amp.GradScaler("cuda", enabled=vite)
    o = torch.optim.AdamW([p for p in m.parameters() if p.requires_grad], 2e-4, weight_decay=1e-3); s = torch.optim.lr_scheduler.OneCycleLR(o, 2e-4, tours, pct_start=.1); t = time.time()
    for k in range(tours):
        choix = [sans if sans and r.random() < min(.25, len(sans) / len(a)) else avec for _ in range(2)]
        x, y = zip(*(exemple(r, q[int(r.integers(len(q)))]) for q in choix))
        with torch.autocast("cuda", enabled=vite): p = sum(m([v.to(ou) for v in x], [{n: v.to(ou) for n, v in c.items()} for c in y]).values())
        if not torch.isfinite(p): continue
        o.zero_grad(); echelle.scale(p).backward(); echelle.unscale_(o); torch.nn.utils.clip_grad_norm_(m.parameters(), 5.); echelle.step(o); echelle.update(); s.step()
        if k % 5 == 0: print("AVANCE", round(.95 * k / tours, 3), flush=True)
        if k == 20 or k % 100 == 99: dire(f"Étape {k + 1} sur {tours}, encore {max(1, round((time.time() - t) / (k + 1) * (tours - k - 1) / 60))} min environ")
    j = juger(m, essai); garde = True
    if Path(ancien).is_file():
        v = juger(relire(ancien).to(ou), essai); garde = note(j) >= note(v) - .02; dire(f"Ancien modèle : {v['trouves']} défauts trouvés sur {v['total']}, {v['en_trop']} en trop")
    dire(f"Nouveau modèle : {j['trouves']} défauts trouvés sur {j['total']}, {j['en_trop']} en trop, sur {j['photos_essai']} photos jamais vues")
    garder(m, d / "photos.pt")
    (d / "fiche.json").write_text(json.dumps(dict(version=hashlib.sha256((d / "photos.pt").read_bytes()).hexdigest()[:8], date=str(date.today()), photos=len(a), garde=garde, **j)), encoding="utf-8"); print("AVANCE 1", flush=True)

if __name__ == "__main__":
    main(*sys.argv[1:3])
