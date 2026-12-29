"""Bosses, rayures et éclats : chaque voiture est comparée à des voitures sans défaut.
Deux avis : des seuils appris sur les voitures bonnes, puis un réseau de neurones (ia.py). Aucune carte graphique."""
import os, shutil, tempfile
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
import cv2, numpy as np
import ia as IA, photos as PH
from base import Refus

PETIT = 2.5         # mm : en dessous, une poussière est possible
BOUGE = .3          # pixel : précision de l'alignement près des bords nets
CORRELATION = .80   # en dessous, la voiture est mal placée
MINIMUM, CONSEILLE = 10, 20  # voitures bonnes
OK, A_VERIFIER, NON_OK = "OK", "A VERIFIER", "NON OK"

def flou(a, s):
    if s < 16:
        return cv2.GaussianBlur(a, (0, 0), s)
    p = cv2.resize(a, None, fx=.25, fy=.25, interpolation=cv2.INTER_AREA)  # grand flou : calcul en petit
    return cv2.resize(cv2.GaussianBlur(p, (0, 0), s / 4), a.shape[1::-1], interpolation=cv2.INTER_LINEAR)

def lire(f):
    i = cv2.imdecode(np.fromfile(str(f), np.uint8), cv2.IMREAD_GRAYSCALE) if Path(f).is_file() else None
    if i is None:
        raise Refus(f"Photo absente ou illisible : {Path(f).parent.name}/{Path(f).name}")
    return i

# ---------- 1. alignement ----------
def recaler(ref, blanc):
    """ECC du plus grossier au plus fin. Renvoie (matrice, corrélation) ; corrélation 0 = échec."""
    fin = 4 if ref.size > 8e6 else 2
    M, r = np.eye(2, 3, dtype=np.float32), 0
    for k in (fin * 4, fin * 2, fin):
        p = [cv2.resize(i, None, fx=1 / k, fy=1 / k, interpolation=cv2.INTER_AREA) for i in (ref, blanc)]
        m = M.copy(); m[:, 2] /= k
        try:
            r, m = cv2.findTransformECC(*p, m, cv2.MOTION_EUCLIDEAN, (3, 60, 1e-6), None, 5)
        except cv2.error:
            return M, 0.0
        M = m; M[:, 2] *= k
    return M, float(r)

def placer(img, M):
    return cv2.warpAffine(img, M, img.shape[1::-1], flags=cv2.INTER_LINEAR | cv2.WARP_INVERSE_MAP, borderMode=cv2.BORDER_REPLICATE).astype(np.float32)

# ---------- 2. photo blanche ----------
def signal_blanc(i):
    """Petits détails clairs ou sombres, sans l'éclairage général."""
    return (flou(i, 1) - flou(i, 9)) / (flou(i, 25) + 1) * 100

# ---------- 3. photo à bandes ----------
def trouver_pas(i):
    s = np.abs(np.fft.rfft(i - i.mean(1, keepdims=True), axis=1)).mean(0); s[:4] = 0
    return i.shape[1] / int(s.argmax())

def onde(i, pas):
    """Bandes lumineuses -> onde complexe : sa phase suit la pente de la tôle."""
    x = cv2.dft(i - flou(i, pas), flags=cv2.DFT_ROWS | cv2.DFT_COMPLEX_OUTPUT)
    f = np.fft.fftfreq(i.shape[1]) * pas
    x *= np.where(f > 0, np.exp(-((f - 1) / .55)**2), 0).astype(np.float32)[None, :, None]
    x = cv2.idft(x, flags=cv2.DFT_ROWS | cv2.DFT_SCALE)
    force = cv2.magnitude(x[..., 0], x[..., 1])
    x /= (force + 1)[..., None]
    return x[..., 0] + 1j * x[..., 1], force

def lisse(z, s):
    return flou(np.ascontiguousarray(z.real), s) + 1j * flou(np.ascontiguousarray(z.imag), s)

def signal_raye(i, ref, pas):
    """Changement local de phase par rapport à la référence : 0 = tôle correcte."""
    q = lisse(onde(i, pas)[0] * np.conj(ref), 4)
    return np.angle(q * np.conj(lisse(q, 45))).astype(np.float32)

# ---------- qualité des photos ----------
def mesurer(blanc, raye, pas):
    """Netteté, lumière et présence des bandes : on compare ces chiffres aux voitures bonnes."""
    m = {}
    for t, i in (("blanc", blanc), ("raye", raye)):
        if i is None: continue  # montage avec lampes : une seule photo
        g = cv2.GaussianBlur(i, (0, 0), 1)
        gx, gy = cv2.Sobel(g, cv2.CV_32F, 1, 0), cv2.Sobel(g, cv2.CV_32F, 0, 1)
        d = cv2.magnitude(gx, gy).ravel(); k = max(1, d.size // 2000)
        c = float(i.mean())
        m |= {t + "_nettete": float(np.partition(d, -k)[-k]) / (c + 1), t + "_clarte": c, t + "_brule": float((i >= 254).mean() * 100)}
        if not pas: continue
        n = min(512, i.shape[0]); y = (i.shape[0] - n) // 2
        m[t + "_bandes"] = float(np.median(onde(i[y:y + n].astype(np.float32), pas)[1])) / (c + 1)
    return m

def juger_photos(m, ref):
    """Liste des raisons de refuser les photos (vide = bonnes photos)."""
    o = []
    for t, nom in (("blanc", "Photo blanche"), ("raye", "Photo à bandes")):
        if t + "_clarte" not in ref: continue
        if m[t + "_clarte"] < .5 * ref[t + "_clarte"]:
            o.append(f"{nom} trop sombre")
        elif m[t + "_brule"] > ref[t + "_brule"] + 2 or m[t + "_clarte"] > 1.8 * ref[t + "_clarte"]:
            o.append(f"{nom} trop claire")
        elif m[t + "_nettete"] < .6 * ref[t + "_nettete"]:
            o.append(f"{nom} floue")
    if "raye_bandes" not in ref:
        return o
    if m["raye_bandes"] < .5 * ref["raye_bandes"]:
        o.append("Bandes lumineuses absentes sur la photo à bandes")
    if m["blanc_bandes"] > .5 * ref["raye_bandes"]:
        o.append("Bandes lumineuses présentes sur la photo blanche")
    return o

# ---------- écart avec les voitures bonnes ----------
def _traits(n=31):
    """Petites lignes dans 12 directions : elles font ressortir les rayures fines."""
    for a in np.arange(12) * np.pi / 12:
        k = np.zeros((n, n), np.float32); c = n // 2; v = np.array([np.cos(a), np.sin(a)]) * c
        cv2.line(k, tuple(int(round(c - x)) for x in v), tuple(int(round(c + x)) for x in v), 1)
        yield k / k.sum()
TRAITS = list(_traits())
PLANCHER = {"blanc": .6, "raye": .06}

def ecart(s, moy, ect, t):
    """z = (x - moyenne) / dispersion."""
    return (s - moy) / (ect + PLANCHER[t])

def carte_lignes(s, moy, ect):
    """Moyenne le long d'une ligne ; un point isolé compte peu."""
    e = np.clip((s - moy) / (cv2.dilate(ect, np.ones((31, 31))) + PLANCHER["blanc"]), -3, 3); o = None
    for k in TRAITS:
        x = np.abs(cv2.filter2D(e, -1, k)); o = x if o is None else np.maximum(o, x, out=o)
    return o * 3

def normal(S, choix, t):
    """Médiane et dispersion, bande par bande. S : [ligne, voiture, colonne] sur le disque."""
    h, _, l = S.shape; moy, ect = np.empty((h, l), np.float32), np.empty((h, l), np.float32)
    def bande(y):
        b = np.asarray(S[y:y + 96])[:, choix].astype(np.float32)
        m = np.median(b, 1); e = np.abs(b - m[:, None])
        e = np.minimum(e, 4 * np.median(e, 1)[:, None] + PLANCHER[t])
        moy[y:y + 96] = m; ect[y:y + 96] = np.sqrt((e**2).mean(1))
    with ThreadPoolExecutor(min(8, os.cpu_count() or 2)) as p:
        list(p.map(bande, range(0, h, 96)))
    if t == "blanc":  # bord net (joint, poignée, plastique) : un décalage de BOUGE pixel n'est pas un défaut
        g = cv2.magnitude(cv2.Sobel(moy, cv2.CV_32F, 1, 0, scale=1 / 8), cv2.Sobel(moy, cv2.CV_32F, 0, 1, scale=1 / 8))
        ect = np.hypot(ect, BOUGE * g)
    return moy, cv2.dilate(ect, np.ones((9, 9)))

def apprendre(voitures, mm, dire=print, avancer=lambda x: None, travail=None, avec_ia=None):
    """voitures : [(nom, photo blanche, photo à bandes)]. Renvoie la référence (dictionnaire).
    Photo à bandes = None partout : montage avec lampes, rayures et éclats seulement."""
    avec_ia = bool(IA.version()) if avec_ia is None else avec_ia
    n = len(voitures); seule = all(r is None for _, _, r in voitures); types = ("blanc",) if seule else ("blanc", "raye")
    if n < MINIMUM:
        raise Refus(f"{n} voitures bonnes : il en faut au moins {MINIMUM}, mieux {CONSEILLE}")
    manque = [f"{nom} ({t})" for nom, b, r in voitures for t, f in (("blanche", b), *(() if seule else (("à bandes", r),))) if f is None or not Path(f).is_file()]
    if manque:
        raise Refus("Photos absentes : " + ", ".join(manque[:6]))
    ref = lire(voitures[0][1]); h, l = ref.shape
    d = Path(tempfile.mkdtemp(prefix="apprendre-", dir=travail))
    try:
        S = {t: np.memmap(d / t, np.float16, "w+", shape=(h, n, l)) for t in types}
        pas = 0; force_mat = o = None; mesures = []
        for k, (nom, fb, fr) in enumerate(voitures):
            avancer(.6 * k / n); b, r = lire(fb), None if seule else lire(fr)
            if b.shape != ref.shape or (r is not None and r.shape != ref.shape):
                raise Refus(f"Photo de {nom} d'une autre taille : {b.shape[1]} x {b.shape[0]} au lieu de {l} x {h}")
            M, c = recaler(ref, b)
            if c < CORRELATION:
                raise Refus(f"Voiture bonne {nom} mal placée : la retirer ou la reprendre")
            if not seule:
                i = placer(r, M)
                if not pas:
                    pas = trouver_pas(i); o, force = onde(i, pas)
                    # poignée, joints, plastique : pas de reflet, donc pas de mesure de bosse
                    force_mat = cv2.dilate((flou(force, 4) < .5 * np.median(force)).astype(np.uint8), np.ones((31, 31)))
                S["raye"][:, k] = signal_raye(i, o, pas)
            mesures.append(mesurer(b, r, pas))
            S["blanc"][:, k] = signal_blanc(placer(b, M))
            dire(f"Voiture bonne {k + 1} sur {n} : {nom}")
        qualite = {k: float(np.median([m[k] for m in mesures])) for k in mesures[0]}
        for (nom, *_), m in zip(voitures, mesures):
            if pb := juger_photos(m, qualite):
                raise Refus(f"Voiture bonne {nom} : {pb[0].lower()}. La reprendre")
        ref_ = dict(ref=ref, pas=pas, mm=mm, voitures=n, **{"q_" + k: v for k, v in qualite.items()})
        ref_ |= dict(mat=np.ones((h, l), np.uint8)) if seule else dict(mat=force_mat, onde_re=o.real.astype(np.float16), onde_im=o.imag.astype(np.float16))
        # Seuils : chaque voiture est jugée par des moyennes calculées SANS elle, comme une vraie nouvelle voiture
        groupes = [np.arange(n)[g::5] for g in range(5)]; hauts = {t: [] for t in types}; ligne_max, ligne_haut = np.zeros((h, l), np.float32), []; ia_max = np.zeros((h // 2, l // 2), np.float32)
        for g, dehors in enumerate(groupes):
            avancer(.6 + .32 * g / 5); choix = np.setdiff1d(np.arange(n), dehors)
            N = {t: normal(S[t], choix, t) for t in types}
            if not seule: N["raye"][1][force_mat > 0] = 1e3
            for k in dehors:
                z = {t: ecart(np.asarray(S[t][:, k]).astype(np.float32), *N[t], t) for t in types}
                for t in types: hauts[t].append(float(np.partition(np.abs(z[t]).ravel(), -30)[-30]))
                c = carte_lignes(np.asarray(S["blanc"][:, k]).astype(np.float32), *N["blanc"]); np.maximum(ligne_max, c, out=ligne_max)
                ligne_haut.append(float(np.quantile(c[::4, ::4], .99999)))
                if avec_ia:
                    avancer(.6 + .32 * (g + .5) / 5); p, ty = IA.chercher(IA.entree(z["blanc"], z.get("raye"), np.ones((h, l)) if seule else force_mat)); np.maximum(ia_max, p, out=ia_max)
                    if (v := p[40:-40, 40:-40]).max() > .9:
                        y, x = np.unravel_index(v.argmax(), v.shape); dire(f"ATTENTION : {voitures[k][0]} a peut-être un défaut, à {(x + 40) * 2 * mm:.0f} mm de la gauche et {(y + 40) * 2 * mm:.0f} mm du haut. La regarder, et la retirer si c'est vrai")
        photo_seuil = None
        if avec_ia and PH.version():  # l'IA des photos ne doit rien voir sur les voitures bonnes
            hauts_photo = []
            for nom, fb, _ in voitures: avancer(.92); hauts_photo.append(max([v["ia"] for v in PH.chercher(lire(fb), .1)], default=0))
            photo_seuil = max(.5, max(hauts_photo) * 1.1)
            if photo_seuil >= 1: dire("ATTENTION : l'IA des photos voit des défauts sur les voitures bonnes. Elle ne sera pas utilisée pour cette zone")
        avancer(.93)
        for t in types:
            moy, ect = normal(S[t], np.arange(n), t)
            if t == "raye":
                ect[force_mat > 0] = 1e3
            ref_ |= {t + "_moy": moy.astype(np.float16), t + "_ect": ect.astype(np.float16), t + "_seuil": max(float(np.quantile(hauts[t], .9)) * 1.25, 4.5)}
        # près d'une poignée ou d'un joint, le seuil est plus haut
        ref_["ligne_seuil"] = np.maximum(max(np.quantile(ligne_haut, .9) * 1.15, 1), cv2.dilate(ligne_max, np.ones((41, 41))) * 1.2).astype(np.float16)
        return ref_ | (dict(ia_seuil=IA.seuils(ia_max)) if avec_ia else {}) | (dict(photo_seuil=photo_seuil) if photo_seuil else {})
    finally:
        S = None; shutil.rmtree(d, ignore_errors=True)

def garder(ref, f):
    """Écrit la référence complètement, ou pas du tout."""
    t = Path(f).with_suffix(".tmp"); t.parent.mkdir(parents=True, exist_ok=True)
    with open(t, "wb") as s:
        np.savez(s, **ref); s.flush(); os.fsync(s.fileno())
    os.replace(t, f)

def charger(f):
    with open(f, "rb") as s, np.load(s, allow_pickle=False) as z:
        return {k: z[k] if z[k].ndim else z[k].item() for k in z.files}

# ---------- contrôle ----------
def _defauts(t, s, m, dedans, mm):
    """Zones anormales d'une photo -> liste de défauts mesurés, et la carte d'écart pour l'IA."""
    moy, ect, seuil = m[t + "_moy"].astype(np.float32), m[t + "_ect"].astype(np.float32), m[t + "_seuil"]
    signe = ecart(s, moy, ect, t); c = direct = np.abs(signe)
    if t == "blanc":
        direct = c * dedans
        c = np.maximum(c, carte_lignes(s, moy, ect) * seuil / m["ligne_seuil"].astype(np.float32) * (c > 1))
    c = c * dedans; k = 7 if t == "blanc" else 25; o = []
    _, lab, st, _ = cv2.connectedComponentsWithStats(cv2.dilate((c > seuil * .5).astype(np.uint8), np.ones((k, k))))
    for j in range(1, len(st)):
        x, y, l, h, _ = st[j]; ici = lab[y:y + h, x:x + l] == j; z = ici * c[y:y + h, x:x + l]
        force, aire = float(z.max()) / seuil, int((z > seuil * .5).sum())
        if force < 1 or aire < (4 if t == "blanc" else 150):
            continue
        taille, rond = max(l, h) - k + 1, False
        if t == "raye":  # largeur à mi-force : plus proche de la vraie bosse
            yy, xx = np.nonzero(z > z.max() / 2); taille = max(np.ptp(xx), np.ptp(yy)) + 1
        else:  # bord pris à mi-hauteur, sans l'effet des lignes ni du halo du filtre
            w = direct[y:y + h, x:x + l] * ici; yy, xx = np.nonzero(w > max(seuil * .5, float(w.max()) * .5))
            if len(xx):
                cotes = cv2.minAreaRect(np.column_stack([xx, yy]).astype(np.float32))[1]
                rond = min(cotes) > .5 * max(cotes) and np.ptp(xx) * mm < 15
                if rond or taille * mm < 15:
                    taille = max(float(max(cotes)), float(max(np.ptp(xx), np.ptp(yy)))) + 1; aire = len(xx)
        nom = "bosse" if t == "raye" else "rayure" if not rond and taille > 12 and aire / taille**2 < .35 else "eclat"
        o.append(dict(type=nom, taille_mm=round(float(taille * mm), 1), x=int(x + l // 2), y=int(y + h // 2), force=round(force, 1), boite=[int(v) for v in (x, y, l, h)]))
    return o, signe

def une_photo(m):
    """La même référence, pour une seule photo sans bandes : c'est ce que voit le direct."""
    return {k: v for k, v in m.items() if not k.startswith(("raye_", "q_raye", "q_blanc_bandes", "onde_"))} | dict(pas=0, mat=np.ones_like(m["mat"]))

def controler(m, blanc, raye):
    """Compare une voiture à sa référence. Ne renvoie jamais OK si une photo est absente ou mauvaise."""
    r = dict(decision=A_VERIFIER, defauts=[], raisons=[], correlation=0.0, couverture=0.0, images={}); seule = not m["pas"]
    if seule: raye = None
    if blanc is None or (raye is None and not seule):
        r["raisons"] = [f"Photo {n} absente" for n, i in (("blanche", blanc), ("à bandes", raye)) if i is None and not (seule and n == "à bandes")]; return r
    if blanc.shape != m["ref"].shape or (not seule and raye.shape != blanc.shape):
        r["raisons"] = ["Photo d'une autre taille que l'apprentissage"]; return r
    r["raisons"] = juger_photos(mesurer(blanc, raye, m["pas"]), {k[2:]: v for k, v in m.items() if k.startswith("q_")})
    brutes = dict(blanc=blanc) if seule else dict(blanc=blanc, raye=raye)
    if r["raisons"]:
        r["images"] = brutes; return r
    M, r["correlation"] = recaler(m["ref"], blanc)
    if r["correlation"] < CORRELATION:
        r["raisons"] = [f"Voiture mal placée (correspondance {r['correlation'] * 100:.0f} %, il faut 80 %)"]; r["images"] = brutes; return r
    # le bord qui sort de la photo n'est pas contrôlé
    d = np.zeros_like(blanc); d[2:-2, 2:-2] = 1
    d = cv2.warpAffine(d, M, blanc.shape[::-1], flags=cv2.INTER_NEAREST | cv2.WARP_INVERSE_MAP)
    d = cv2.erode(d, np.ones((41, 41)), borderType=cv2.BORDER_CONSTANT, borderValue=0)
    ib, mm, bosses, zr = placer(blanc, M), m["mm"], [], None
    fins, zb = _defauts("blanc", signal_blanc(ib), m, d, mm)
    if not seule:
        ir = placer(raye, M); o = m["onde_re"].astype(np.float32) + 1j * m["onde_im"].astype(np.float32)
        bosses, zr = _defauts("raye", signal_raye(ir, o, m["pas"]), m, d, mm); del o
    # une rayure ou un éclat se voit aussi dans la photo à bandes : on ne le compte qu'une fois
    def double(b):
        return any(abs(b["x"] - f["x"]) < (b["boite"][2] + f["boite"][2]) / 2 and abs(b["y"] - f["y"]) < (b["boite"][3] + f["boite"][3]) / 2
                   and b["taille_mm"] < 1.5 * f["taille_mm"] + 8 for f in fins)
    seuils_ = fins + [b for b in bosses if not double(b)]
    x = IA.entree(zb, zr, m["mat"], d); del zb, zr
    if "ia_seuil" in m:
        p, types = IA.chercher(x); seuils_ = IA.reunir(seuils_, IA.zones(p, types, m["ia_seuil"].astype(np.float32), mm), PETIT)
    if m.get("photo_seuil", 1) < 1: seuils_ = PH.reunir(seuils_, PH.chercher(ib.astype(np.uint8), m["photo_seuil"]), m["photo_seuil"], mm, d)
    r["vue_ia"] = x
    r["defauts"] = sorted(seuils_, key=lambda x: -x["taille_mm"])
    if "ia_seuil" in m: r["morceaux"] = IA.morceaux(x, p, r["defauts"][:24])
    r["couverture"] = round(float(((m["mat"] == 0) & (d > 0)).mean() * 100), 1)
    r["images"] = dict(blanc=ib.astype(np.uint8)) | ({} if seule else dict(raye=ir.astype(np.uint8)))
    graves = [x for x in r["defauts"] if x["taille_mm"] >= PETIT]
    if graves:
        r["decision"] = NON_OK; r["raisons"] = [f"{len(graves)} défaut{'s' * (len(graves) > 1)} de {PETIT} mm ou plus".replace(".", ",")]
    elif r["defauts"]:
        r["raisons"] = [f"{len(r['defauts'])} petit{'s' * (len(r['defauts']) > 1)} point{'s' * (len(r['defauts']) > 1)} de moins de 2,5 mm : poussière possible"]
    else:
        r["decision"] = OK
    if "ia_seuil" not in m: r["raisons"].append("IA pas encore installée : contrôle par les seuils seulement")
    if n := sum(x.get("par") in ("ia", "photo") for x in r["defauts"]): r["raisons"].append(f"{n} défaut{'s' * (n > 1)} trouvé{'s' * (n > 1)} par l'IA seule")
    if seule: r["raisons"].append("Rayures et éclats seulement : les bosses ne sont pas contrôlées avec les lampes")
    return r
