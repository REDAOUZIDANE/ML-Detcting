"""Réglage automatique d'une caméra, avec un seul bouton : taille d'image, lumière, mise au point et bruit.
La pièce doit être en place, immobile, avec ses lampes allumées. Rien n'est deviné : chaque réglage est essayé, puis mesuré sur l'image."""
import math, time
import cv2, numpy as np
import camera as C, uv as UV

GAIN = 24  # décibels : au-delà, le bruit cache les petits défauts

def coeur(i):
    """Le milieu de l'image, en gris : là où est la pièce."""
    g = UV.gris(i); h, l = g.shape; return g[h // 6:h - h // 6, l // 6:l - l // 6]

def mesurer(p, attendre=3):
    """(points clairs, détails, bruit), sur des images prises après le dernier réglage."""
    for _ in range(attendre): p.image()
    a, b = coeur(p.image()), coeur(p.image()); d = (a.astype(np.int16) - b)[::2, ::2]; g = cv2.GaussianBlur(a, (0, 0), 1.2)
    return float(np.percentile(a[::3, ::3], 99.5)), float(np.percentile(cv2.magnitude(cv2.Sobel(g, cv2.CV_32F, 1, 0), cv2.Sobel(g, cv2.CV_32F, 0, 1))[::2, ::2], 99.5)), float(np.median(np.abs(d - np.median(d))) * 1.4826 / math.sqrt(2))

def lumiere(p, uv, dire):
    """La pose d'abord, le gain ensuite : le gain ajoute du bruit. Sous une lampe UV, la pièce est sombre : pose plus longue."""
    c = p.controles(); e, g = c.get("exposition"), c.get("gain"); cible = 130 if uv else 200; o = {}
    if not e: return o
    if getattr(p, "micro", False):  # caméra industrielle : pose en microsecondes, gain en décibels
        maxi = min(200_000 if uv else 30_000, e["max"], C.pose_maxi()); bas, haut = (g["min"], min(g["max"], GAIN)) if g else (0, 0); pose, gain = min(max(e["valeur"], e["min"]), maxi), bas
        for k in range(9):
            o = dict(exposition=round(pose, 1)) | (dict(gain=round(gain, 2)) if g else {}); p.appliquer(o); clair = mesurer(p)[0]; dire(f"Lumière : pose {pose / 1000:.1f} ms, gain {gain:.0f} dB".replace(".", ","))
            if abs(clair - cible) < .08 * cible: break
            total = pose * 10**(gain / 20) * (.35 if clair > 250 else min(8, cible / max(clair, 2))); pose = min(max(total / 10**(bas / 20), e["min"]), maxi); gain = min(max(20 * math.log10(total / pose), bas), haut)
    elif uv:  # caméra USB dans le noir : l'exposition automatique se trompe, on cherche la plus courte qui suffit
        for v in range(-8, 0) if C.WINDOWS else (50, 100, 200, 400, 800, 1600, 2500):
            if not e["min"] <= v <= e["max"]: continue
            p.appliquer(o | dict(exposition=v)); clair = mesurer(p, 4)[0]; dire(f"Lumière : essai {v}")
            if clair > 250 and o: break
            o = dict(exposition=v)
            if clair >= cible: break
    else: o = dict(exposition=None, gain=None)  # en lumière blanche, l'automatique d'une caméra USB marche bien
    return o

def mise_au_point(p, reste, dire):
    """Caméra avec mise au point électrique : l'automatique contre un balayage complet, et le plus net gagne."""
    c = p.controles().get("focus")
    if not c or c["max"] <= c["min"]: return {}
    p.appliquer(reste | dict(focus=None)); time.sleep(1.2); mieux, choix = mesurer(p)[1] * 1.08, None; a, b = c["min"], c["max"]
    for tour in range(2):
        pas = (b - a) / 8
        for v in [round(a + k * pas) for k in range(9)]:
            p.appliquer(reste | dict(focus=v)); dire(f"Mise au point : essai {v}"); n = mesurer(p, 5)[1]
            if n > mieux: mieux, choix = n, v
        if choix is None: break
        a, b = max(c["min"], choix - pas), min(c["max"], choix + pas)
    return dict(focus=choix)

def automatique(p, uv, dire):
    """Tout le réglage. Renvoie (réglages à garder, compte rendu)."""
    o = {}
    if hasattr(p, "meilleure_taille"): o |= p.meilleure_taille(dire)
    dire("Lumière"); o |= lumiere(p, uv, dire); o |= mise_au_point(p, {k: v for k, v in o.items() if v is not None}, dire); p.appliquer({k: v for k, v in o.items() if v is not None})
    dire("Bruit"); clair, _, bruit = mesurer(p, 4); n = 1 if bruit < 1.1 else min(16, 2**math.ceil(math.log2((bruit / .8)**2))); o["moyenne"] = max(n, 4 if uv else 1)
    i = p.image(); h, l = i.shape[:2]; from direct import nettete; net = nettete(UV.voir(i) if uv else i); fr = lambda x, d=1: f"{x:.{d}f}".replace(".", ",")
    texte = [f"Image {l} × {h}"] + ([f"pose {fr(o['exposition'] / 1000)} ms"] if getattr(p, "micro", False) and o.get("exposition") else []) + ([f"gain {fr(o['gain'], 0)} dB"] if o.get("gain") else []) + ([f"moyenne de {o['moyenne']} images quand la pièce est immobile"] if o["moyenne"] > 1 else [])
    aide = "Encore trop sombre : approcher la lampe, ou ouvrir l'objectif." if clair < (60 if uv else 110) else "Image floue : tourner la bague de l'objectif jusqu'à la meilleure netteté." if net and net < 1.4 else ""
    return o, dict(texte=", ".join(texte) + ".", aide=aide, bon=not aide)
