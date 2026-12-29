"""Mesure les vrais chiffres de la détection, en SIMULATION.
Usage : python tests/mesures.py [--24mpx] [--essais 40] [--graine 1000] [--forme 7] [--faibles] [--lampes]
Les voitures jugées ne servent jamais à apprendre, et la forme normale n'a pas servi à entraîner l'IA.
--forme : un panneau d'une autre forme. --faibles : défauts plus pâles. --lampes : une seule photo."""
import argparse, json, sys, tempfile, time
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
import cv2, numpy as np
import detection as D
from simulation import FORME, TYPES as NOMS, forme, panneau, places

p = argparse.ArgumentParser()
p.add_argument("--24mpx", dest="grand", action="store_true"); p.add_argument("--essais", type=int, default=40)
p.add_argument("--graine", type=int, default=1000); p.add_argument("--reference", default=""); p.add_argument("--forme", type=int); p.add_argument("--faibles", action="store_true"); p.add_argument("--lampes", action="store_true")
a = p.parse_args()
F = FORME if a.forme is None else forme(np.random.default_rng(500000 + a.forme))  # l'IA a été entraînée avec d'autres formes
taille = dict(largeur=5328, hauteur=4608, forme=F) if a.grand else dict(forme=F)
def dedans(d, x, y, t, vrai, marge=15):
    """Le cadre rouge touche le vrai défaut, à 5 mm près (la voiture bouge un peu)."""
    a, b, l, h = d["boite"]; n = int((TAILLE[t] / 2 + 12) / .34); u, v = int(x / .34), int(y / .34)
    c = np.s_[max(0, b - marge, v - n):max(0, min(b + h + marge, v + n)), max(0, a - marge, u - n):max(0, min(a + l + marge, u + n))]
    return bool((vrai[c] == NOMS.index(t)).any())

TYPES = {"rayure": (10, .5), "eclat": (2, 0), "bosse": (20, .1), "fissure": (30, .5), "coulure": (30, .06), "tache": (15, -.1)}
if a.faibles: TYPES = {"rayure": (15, .4, .1), "eclat": (2, 0, .12), "bosse": (20, .03), "fissure": (20, .3), "coulure": (20, .02), "tache": (12, -.04)}
if a.lampes: del TYPES["bosse"]
TAILLE = {t: v[0] for t, v in TYPES.items()}
ref = Path(a.reference) if a.reference else None
if ref and ref.exists():
    m = D.charger(ref)
else:
    with tempfile.TemporaryDirectory() as d:
        v = []
        for k in range(20):
            f = [Path(d) / f"{k}_{t}.png" for t in "br"]
            for x, i in zip(f, panneau(np.random.default_rng(a.graine * 7 + k), **taille)):
                cv2.imwrite(str(x), i, [cv2.IMWRITE_PNG_COMPRESSION, 1])
            v.append((f"BONNE-{k + 1:02d}", f[0], None if a.lampes else f[1]))
        t = time.time(); m = D.apprendre(v, .34, dire=lambda x: None, travail=d); print(f"apprentissage : {time.time() - t:.0f} s", flush=True)
    if ref:
        D.garder(m, ref)
print("seuils", {k: round(m[k], 2) for k in ("blanc_seuil", "raye_seuil", "pas") if k in m}, "couverture bosses", round(100 * float((m["mat"] == 0).mean()), 1), "%", flush=True)
vus, nommes, total, faux, bonnes, durees, tailles, parasites, forces = dict.fromkeys(TYPES, 0), dict.fromkeys(TYPES, 0), dict.fromkeys(TYPES, 0), 0, {}, [], {k: [] for k in TYPES}, 0, {k: [] for k in TYPES}
seuls = dict.fromkeys(TYPES, 0)  # trouvés par les seuils, sans l'aide de l'IA
for k in range(a.essais):
    r = np.random.default_rng(a.graine * 1000 + k); defauts = []
    if k % 2:  # une voiture sur deux est abîmée : 2 défauts de chaque type
        defauts = [(t, x, y, *TYPES[t]) for (x, y), t in zip(places(r, 6, **taille), ([*TYPES] * 2)[k // 2 % 2 * 3:])]
    b, s, vrai = panneau(r, defauts, verite=True, **taille); t = time.time(); c = D.controler(m, b, None if a.lampes else s); durees.append(time.time() - t)
    if not defauts:
        bonnes[c["decision"]] = bonnes.get(c["decision"], 0) + 1
        if c["decision"] != D.OK: print("  bonne", k, c["decision"], c["raisons"], [(x["type"], x["taille_mm"], x["force"], round(x["x"] * .34), round(x["y"] * .34)) for x in c["defauts"]], flush=True)
        continue
    reste = list(c["defauts"])
    for t, x, y, taille_, *_ in defauts:
        total[t] += 1
        pres = [d for d in c["defauts"] if dedans(d, x, y, t, vrai)]
        reste = [d for d in reste if d not in pres]
        if pres:
            vus[t] += 1; seuls[t] += any(d["par"] != "ia" for d in pres); d = max(pres, key=lambda d: (d["type"] == t, d["force"])); nommes[t] += d["type"] == t; tailles[t].append(d["taille_mm"]); forces[t].append(d["force"])
        else: print("  manqué", k, t, round(x), round(y), c["raisons"] if not c["defauts"] else "", flush=True)
    parasites += sum(d["taille_mm"] >= D.PETIT for d in reste)
nb = sum(bonnes.values())
print(json.dumps(dict(mpx=round(b.size / 1e6, 1), bonnes=bonnes, faux_non_ok_pct=round(100 * bonnes.get(D.NON_OK, 0) / nb, 1),
    trouves={t: f"{vus[t]}/{total[t]} = {100 * vus[t] / total[t]:.1f} %" for t in TYPES}, par_les_seuils_seuls={t: f"{seuls[t]}/{total[t]}" for t in TYPES}, bon_nom={t: f"{nommes[t]}/{vus[t]}" for t in TYPES},
    taille_mediane={t: float(np.median(v)) for t, v in tailles.items() if v}, force_mini={t: min(v) for t, v in forces.items() if v}, detections_en_trop=parasites, duree_max_s=round(max(durees), 1), duree_mediane_s=round(float(np.median(durees)), 1)), ensure_ascii=False, indent=1))
