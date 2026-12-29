"""Contrôle d'une pièce qui tourne devant la caméra : un tour complet, beaucoup de photos, une seule décision.
La station ne compare pas à une voiture parfaite (la vue change tout le temps) : c'est l'IA des photos qui cherche."""
import time
import cv2, numpy as np
import camera as C, detection as D, photos as PH
from base import CONFIG, Refus, maintenant
from direct import cadre, entourer

EXAMEN, EXAMEN_MINI = .95, 20  # pour dire OK, l'IA doit avoir trouvé 95 % des défauts à son examen, sur 20 défauts au moins
FLOU = 2.0     # pixels de flou au maximum
SAUT = .3      # part de la largeur : au-delà, deux images de suite ne se ressemblent plus assez pour suivre la pièce
BOUGE = .5     # un tour fait avancer l'image d'au moins la moitié de sa largeur

def ia_sure():
    """Pourquoi cette IA ne peut pas encore dire OK. Vide = elle le peut."""
    f = PH.fiche()
    if not f.get("version"): return "L'IA de départ ne connaît pas encore cette pièce : l'entraîner avec des photos pour pouvoir dire OK"
    if f["total"] < EXAMEN_MINI or f["trouves"] < EXAMEN * f["total"]: return f"À son examen, l'IA a trouvé {f['trouves']} défauts sur {f['total']} : il en faut 95 %, sur {EXAMEN_MINI} au moins, pour pouvoir dire OK"
    return ""

def decider(defauts, doutes):
    """NON OK : un défaut de 2,5 mm ou plus. OK : tout a été vu, bien vu, et sans défaut. Le reste : à vérifier."""
    graves = [x for x in defauts if x["taille_mm"] >= D.PETIT]; petits = len(defauts) - len(graves); p = lambda n: "s" * (n > 1)
    r = [f"{len(graves)} défaut{p(len(graves))} de 2,5 mm ou plus"] * bool(graves) + [f"{petits} petit{p(petits)} point{p(petits)} de moins de 2,5 mm : poussière possible"] * bool(petits) + list(doutes)
    return (D.NON_OK if graves else D.A_VERIFIER if r else D.OK), r

def attendre_camera(f, verifier, secondes=15):
    fin = time.time() + secondes
    while f.etat != "direct" or f.vue is None:
        verifier()
        if time.time() > fin: raise C.ErreurCamera(f.message or "La caméra n'envoie pas d'image")
        time.sleep(.05)

def photo_correcte(g, flou):
    """Défaut de la photo, ou rien."""
    p = g[::8, ::8]
    if p.mean() < 12 or np.percentile(p, 99) < 40: return "trop sombre"
    if (p >= 254).mean() > .2: return "trop claire"
    if flou is not None and flou > FLOU: return "floue"

def faire(f, avancer):
    """Regarde un tour complet de la caméra f. Renvoie (défauts, doutes, vues, chiffres)."""
    f._oublier(); seuil = PH.seuil(); s, scene, duree, t0 = f.suivi, f.scene, CONFIG["tour_s"], time.time(); mm = CONFIG["mm_par_pixel"]
    dernier, photos, trous, mauvaises, trouves, ecarts, vues, flous = -1, 0, 0, {}, [], [], {}, []; place = np.zeros(2); sans_pose = False
    while (t := time.time() - t0) < 1.04 * duree:
        avancer(.05 + .9 * t / (1.04 * duree))
        if f.etat != "direct": raise C.ErreurCamera(f.message or "La caméra s'est arrêtée pendant le tour")
        if f.scene != scene: raise Refus("L'image a changé d'un coup pendant le tour : recommencer")
        i, n, _ = f.vue
        if n == dernier: time.sleep(.01); continue
        dernier, t1 = n, time.time(); chemin = s.chemin.copy(); g = i if i.ndim == 2 else cv2.cvtColor(i, cv2.COLOR_BGR2GRAY); h, l = g.shape; zone = PH.zone_milieu(l)
        pas = float(np.abs(chemin - place).max()) if photos else 0; place = chemin; trous += pas > (zone[1] - zone[0]) / 2; ecarts.append(pas)  # chaque point doit être regardé deux fois
        pose = f.pilote.pose_s; sans_pose |= pose is None; flou = None if pose is None else s.vitesse * pose; flous.append(flou or 0)
        if pb := photo_correcte(g, flou): mauvaises[pb] = mauvaises.get(pb, 0) + 1
        l_ = PH.chercher(g, seuil, True); photos += 1
        d = [dict(type=v["type"], ia=v["ia"], taille_mm=round(v["cote"] * mm, 1), x=v["boite"][0] / l, y=v["boite"][1] / h, l=v["boite"][2] / l, h=v["boite"][3] / h, force=round(v["ia"] / .5, 1), photo=v["ia"], par="photo",
                  u=v["boite"][0] / l + v["boite"][2] / l / 2 - chemin[0], v=v["boite"][1] / h + v["boite"][3] / h / 2 - chemin[1], cle=(n, k)) for k, v in enumerate(l_)]
        for v, x in zip(l_, d):  # gros plan de chaque défaut, gardé seulement s'il est confirmé
            a, b, c, e = v["boite"]; r = min(max(110, int(max(c, e) * .8)), min(h, l) // 2); cx, cy = min(max(a + c // 2, r), l - r), min(max(b + e // 2, r), h - r); x["gros"] = cv2.resize(g[cy - r:cy + r, cx - r:cx + r], (420, 420), interpolation=cv2.INTER_AREA)
            x["ici"] = dict(x=a + c // 2, y=b + e // 2, boite=v["boite"])
        if d: vues[n] = cv2.imencode(".jpg", entourer(cadre(g, 1800), d), [cv2.IMWRITE_JPEG_QUALITY, 88])[1]
        neufs = s.ajouter(n, d, time.time(), zone); trouves += neufs; f.total = len(trouves)
        f.resultat = dict(etat="rien", texte="Contrôle en cours : un tour complet", heure=maintenant(), duree=round(time.time() - t1, 1))
        gardees = {p["cle"][0] for p in trouves} | {p["cle"][0] for p in s.pistes}; vues = {k: v for k, v in vues.items() if k in gardees}
        if len(vues) > 40: vues.pop(next(k for k in vues if k not in {p["cle"][0] for p in trouves[:30]}), None)
    tour = float(np.abs(s.chemin).max()) / 1.04; uniques = []
    for p in sorted(trouves, key=lambda p: -p["ia"]):  # revenu au départ : le défaut du début est vu une deuxième fois
        k = int(np.abs(s.chemin).argmax()); proche = lambda a, b: min(abs(a - b) % max(tour, 1e-6), tour - abs(a - b) % max(tour, 1e-6)) if tour > BOUGE else abs(a - b)
        if not any(proche(p["uv"[k]], q["uv"[k]]) < .06 and abs(p["uv"[1 - k]] - q["uv"[1 - k]]) < .04 for q in uniques): uniques.append(p)
    seuls = sum(p["vues"] == 1 and p["rate"] >= 2 for p in s.pistes); u = lambda k: "s" * (k > 1)
    doutes = [x for x in (ia_sure(), tour < BOUGE and "La pièce n'a pas tourné pendant le contrôle", (trous or s.saut > SAUT) and "Rotation trop rapide pour cet ordinateur : une partie de la pièce a été regardée une seule fois, ou pas du tout",
                          *(f"{k} photo{u(k)} {nom}{u(k) * nom.endswith('e')} sur {photos}" for nom, k in mauvaises.items()), sans_pose and "Flou de mouvement non mesuré : cette caméra ne donne pas son temps de pose",
                          seuls and f"{seuls} point{u(seuls)} vu{u(seuls)} une seule fois : à regarder") if x]
    o = sorted(uniques, key=lambda p: -p["taille_mm"]); images = dict(gros=[p["gros"] for p in o], preuve=cv2.imdecode(vues[o[0]["cle"][0]], 1) if o and o[0]["cle"][0] in vues else cadre(g, 1800))
    o = [dict(type=p["type"], ia=p["ia"], photo=p["ia"], par="photo", force=p["force"], taille_mm=p["taille_mm"], **p["ici"]) for p in o]
    return o, doutes, images, dict(photos_tour=photos, flou_px=round(max(flous, default=0), 1), ecart=round(max(ecarts, default=0), 2), saut=round(s.saut, 2), avance=round(tour, 2))
