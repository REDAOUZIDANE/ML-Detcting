"""Le direct : toutes les caméras branchées, en même temps. START filme et cherche les défauts ; STOP arrête.
Une caméra s'allume seulement si quelqu'un regarde le direct ou si START est actif."""
import collections, json, threading, time
from datetime import datetime
import cv2, numpy as np
import badge, base as B, camera as C, detection as D, photos as PH, reglage, usine, uv as UV
from base import CONFIG
from materiel import INTEGREE
from suivi import Suivi

SEGMENT = 180      # secondes par fichier vidéo : une coupure de courant perd au plus le dernier
LARGEUR = 1280     # largeur des vidéos
CADRE = [.14, .1, .86, .96]  # caméra du portable : l'objet est montré à la main, au milieu. Le décor autour n'est pas regardé
FORMAT = cv2.VideoWriter_fourcc(*"VP80")  # webm VP8 : libre, lu par tous les navigateurs, environ 12 Mo par minute

def cadre(img, l):
    k = l / img.shape[1]
    return img if k >= 1 else cv2.resize(img, None, fx=k, fy=k, interpolation=cv2.INTER_AREA)

def entourer(g, defauts):
    """Carrés rouges autour des défauts, avec leur nom. Pour la vidéo et les images gardées."""
    g = cv2.cvtColor(g, cv2.COLOR_GRAY2BGR) if g.ndim == 2 else g.copy(); h, l = g.shape[:2]; e = max(2, round(l / 500)); rouge = (40, 30, 255)
    for d in defauts:
        x, y, x2, y2 = (int(v) for v in (d["x"] * l - 3 * e, d["y"] * h - 3 * e, (d["x"] + d["l"]) * l + 3 * e, (d["y"] + d["h"]) * h + 3 * e)); cv2.rectangle(g, (x, y), (x2, y2), rouge, e)
        t = d["type"].capitalize() + (f" {d['taille_mm']} mm".replace(".", ",") if d["taille_mm"] else ""); (tl, th), _ = cv2.getTextSize(t, 0, l / 2000, max(1, e // 2)); y = y if y > th + 3 * e else y2 + th + 3 * e
        cv2.rectangle(g, (x - e // 2, y - th - 3 * e), (x + tl + 3 * e, y), rouge, -1); cv2.putText(g, t, (x + e, y - int(1.5 * e)), 0, l / 2000, (255, 255, 255), max(1, e // 2), cv2.LINE_AA)
    return g

def gros_plan(i, d, taille=720):
    """Le défaut de près, sans dessin par-dessus, coupé dans l'image à pleine taille."""
    h, l = i.shape[:2]; c = int(min(max(160, 1.6 * max(d["l"] * l, d["h"] * h)), h, l)); x, y = (int(min(max(m - c / 2, 0), n - c)) for m, n in (((d["x"] + d["l"] / 2) * l, l), ((d["y"] + d["h"] / 2) * h, h)))
    k = min(3, taille / c); return cv2.resize(i[y:y + c, x:x + c], None, fx=k, fy=k, interpolation=cv2.INTER_AREA if k < 1 else cv2.INTER_CUBIC)

def milieu(i):
    """Le milieu de l'image, en gris : là où on montre la pièce."""
    h, l = i.shape[:2]; m = i[h // 6:h - h // 6, l // 6:l - l // 6]; return np.ascontiguousarray(m if m.ndim == 2 else m[..., 1])

def nettete(i):
    """Environ 2 pour une image nette, moins de 1,4 pour une image floue, rien si l'image est vide. Elle compare les bords à ceux de la même image floutée."""
    g = milieu(i); f = lambda s: np.percentile(sum(np.abs(cv2.Sobel(cv2.GaussianBlur(g, (0, 0), s), cv2.CV_32F, *d, ksize=3)) for d in ((1, 0), (0, 1))), 99.7); a, b = float(f(.8)), float(f(2.4)); return a / b if b > 25 else None

def conseil(i, vitesse, uv=None):
    """Ce qui empêche de bien voir, ou rien. vitesse : en largeurs d'image par seconde. uv : les points clairs avant le traitement ultraviolet."""
    p = i[::8, ::8] if i.ndim == 2 else i[::8, ::8, 1]
    if uv is not None and uv < 12: return "Trop sombre : approcher la lampe UV, ou lancer le réglage automatique"
    if uv is None and np.percentile(p, 95) < 55: return "Trop sombre : ajouter de la lumière"
    if (p > 250).mean() > .3: return "Trop de lumière : éloigner la lampe"
    if vitesse > .5: return "Trop rapide : bouger plus lentement"
    return "Image floue : reculer un peu, ou essuyer l'objectif" if (n := nettete(i)) and n < 1.3 else ""

def loupe(i, d, large=672, haut=380, mini=72):
    """Un défaut de près, avec les vrais pixels de la caméra : (image, combien de fois agrandie). La page cadre pareil : elle passe d'une image à l'autre sans saut."""
    h, l = i.shape[:2]; a = int(min(l, h * large / haut, max(mini, 2.4 * d["l"] * l, 2.4 * d["h"] * h * large / haut))); b = max(1, round(a * haut / large))
    milieu = [min(max((d[p] + d[t] / 2) * n, c / 2), n - c / 2) - .5 for p, t, n, c in (("x", "l", l, a), ("y", "h", h, b))]
    return cv2.resize(cv2.getRectSubPix(i, (a, b), milieu), (large, haut), interpolation=cv2.INTER_CUBIC if a < large else cv2.INTER_AREA), large / a

class Flux(threading.Thread):
    """Une caméra : lire, montrer, filmer."""
    def __init__(self, direct, c):
        super().__init__(daemon=True); self.d, self.type, self.id_, self.cle, self.base_nom = direct, c["type"], c["id"], c["cle"], c["nom"]
        self.etat, self.message, self.image, self.n, self.ips, self.controles = "repos", "", None, 0, 0.0, {}
        self.fini = self.pause = False; self.ferme = threading.Event(); self.ferme.set(); self.resultat, self.vid, self.appliques, self._jpg = None, None, None, (None, b"")
        self.avance, self.fine, self.mal = 0., 0., None  # part de la recherche déjà faite, durée de la dernière recherche complète, et depuis quand l'image est mauvaise
        self.brute, self.clair, self.jour, self.moyenne, self.demande, self.bilan, self.ordres, self.sait, self.uv, self._jours = None, 255., False, None, False, None, collections.deque(), {}, False, None  # image avant le traitement UV, ses points clairs, moyenne d'images, et réglage automatique : demandé, puis son compte rendu
        self.scene, self.numero, self.total, self.suivi, self.vue, self.pilote, self.film = 0, 0, 0, Suivi(), None, None, threading.Lock(); self.recentes = collections.deque(maxlen=6)  # vue : (image, numéro, défauts), toujours ensemble

    @property
    def nom(self): return C.reglages(self.cle).get("nom") or self.base_nom

    @property
    def zone(self):
        """Où chercher : [gauche, haut, droite, bas], de 0 à 1. Rien : dans toute l'image."""
        z = C.reglages(self.cle).get("zone") or (CADRE if self.type == "usb" and any(x in self.base_nom.lower() for x in INTEGREE) else None); return z if z and not CONFIG["tour_s"] and z != [0, 0, 1, 1] else None

    def run(self):
        p, t0, k = None, time.time(), 0; threading.Thread(target=self._camescope, daemon=True).start()
        while not self.fini:
            if self.pause or not (self.d.marche or self.d.regarde or self.d.tour):
                p = self._fermer(p); self.etat = "pause" if self.pause else "repos"; self._oublier(); time.sleep(.05); continue
            try:
                r = C.reglages(self.cle)
                if p is not None and any(r.get(k) != self.appliques.get(k) for k in ("largeur", "hauteur", "profondeur", "adresse")): p = self._fermer(p)
                if p is None:
                    self.ferme.clear(); self.etat = "ouverture"; p = self.pilote = C.PILOTES[self.type](self.id_); p.ouvrir(); self.controles, self.appliques, t0, k = p.controles(), dict(r), time.time(), 0; self._connaitre(p)
                elif r != self.appliques: p.appliquer(r); self.controles, self.appliques = p.controles(), dict(r)
                while self.ordres: self._obeir(p, self.ordres.popleft())
                if self.demande: self._regler(p, r); continue
                i = self._rendre(p.image(), r); self._scene(p, i); self.vue = (i, self.n + 1, self.suivi.visibles()); i.size > 8e6 and self.recentes.clear(); self.recentes.append(self.vue); self.image, self.n, self.etat, self.message = i, self.n + 1, "direct", ""; k += 1
                if time.time() - t0 > 2: self.ips, t0, k = round(k / (time.time() - t0), 1), time.time(), 0
            except Exception as e:
                p = self._fermer(p); self.etat, self.image, self.vue = "absente", None, None; self._oublier(); self.message = str(e) if isinstance(e, C.ErreurCamera) else "La caméra ne répond plus : vérifier le câble"
                for _ in range(30):
                    if self.fini or self.pause: break
                    time.sleep(.1)
        self._fermer(p)

    def _connaitre(self, p):
        """Ce que cette caméra sait faire, demandé une fois à l'ouverture."""
        lire = lambda n: getattr(p, n)() if hasattr(p, n) else []
        try: self.sait = dict(resume=lire("resume"), tailles=getattr(p, "sait", []), fonctions=hasattr(p, "fonctions"), bouge=bool(getattr(p, "bouge", False)))
        except Exception: self.sait = {}

    def faire(self, quoi, attente=20):
        """Un ordre à la caméra, exécuté entre deux images par le fil qui la lit. Rend sa réponse."""
        self.d.vu = time.time(); o = dict(quoi=quoi, fait=threading.Event(), r=None, e=None); self.ordres.append(o)
        if not o["fait"].wait(attente): o["quoi"] = None; raise B.Refus(self.message or "La caméra ne répond pas : attendre un peu, puis recommencer")
        if o["e"]: raise o["e"] if isinstance(o["e"], (B.Refus, C.ErreurCamera)) else B.Refus(f"La caméra a refusé : {str(o['e']).splitlines()[0][:160] if str(o['e']) else type(o['e']).__name__}")
        return o["r"]

    @staticmethod
    def _obeir(p, o):
        try: o["r"] = o["quoi"](p) if o["quoi"] else None  # trop tard : la page n'attend plus
        except Exception as e: o["e"] = e
        o["fait"].set()

    def _fermer(self, p):
        with self.film: self.etat = "repos"; self._finir_video()
        if p is not None:
            try: p.fermer()
            except Exception: pass
        self.ferme.set(); return None

    def _rendre(self, i, r):
        """L'image que la station regarde. En UV, l'image d'avant le traitement est gardée pour lire le badge. Mode UV sans lampe UV : la station le voit, et regarde en lumière normale."""
        uv = r.get("lumiere") == "uv"; self.brute = i = C.orienter(i, r)
        if not uv or self.type == "simulation": self.jour, self._jours = False, None
        else: j = UV.jour(i); self._jours = 20 * j if self._jours is None else min(20, max(0, self._jours + (1 if j else -1))); self.jour = self._jours > (4 if self.jour else 12)  # il faut plusieurs images d'accord : pas de va-et-vient
        i = UV.eclairer(i) if uv and self.type == "simulation" else i; uv = uv and not self.jour
        if uv != self.uv: self.uv = uv; self._oublier()
        n = 1 if CONFIG["tour_s"] else r.get("moyenne") or (4 if uv else 1); self.moyenne = None if n < 2 else self.moyenne if self.moyenne and self.moyenne.n == n else UV.Moyenne(n)
        self.clair = float(np.percentile(UV.gris(i[::8, ::8]), 99)); return C.rendre(i, dict(lumiere="uv" if uv else None), self.moyenne)

    def _regler(self, p, r):
        """Le réglage automatique, demandé dans la page. Le direct attend ; le compte rendu reste affiché."""
        uv = r.get("lumiere") == "uv"; self._oublier()
        def dire(t): self.etat, self.message = "reglage", t
        try: o, self.bilan = reglage.automatique(p, uv, dire); B.regler_camera(self.cle, o); self.d.t.dire(f"{self.nom}, réglage automatique : {self.bilan['texte']}")
        except Exception as e: self.bilan = dict(texte="Réglage impossible : " + (str(e) if isinstance(e, (C.ErreurCamera, B.Refus)) else type(e).__name__), aide="", bon=False)
        self.demande, self.appliques, self.message = False, {}, ""

    def _oublier(self): self.scene += 1; self.recentes.clear(); self.resultat = self.mal = None; self.suivi.recommencer()

    def plus_nette(self, depuis):
        """La plus nette des dernières images, celles d'après « depuis » : une pièce tenue à la main bouge, et une image floue cache une rayure."""
        l = [v for v in list(self.recentes) if v[1] > depuis]; return max(l, key=lambda v: cv2.Laplacian(milieu(v[0]), cv2.CV_16S).var()) if len(l) > 1 else self.vue

    def _scene(self, p, i):
        """La pièce bouge : les carrés la suivent. L'image n'a plus rien à voir : c'est une autre pièce, l'ancien résultat disparaît."""
        meme = self.suivi.image(i, self.n + 1, time.time(), self.uv); n = getattr(p, "numero", 0)
        if not meme or n != self.numero: self._oublier(); self.numero = n

    # ---------- vidéo ----------
    def _camescope(self):
        """La vidéo s'écrit à part : une vidéo lente ne ralentit jamais la caméra ni la recherche."""
        while not self.fini:
            t = time.time()
            try:
                with self.film:
                    if self.etat == "direct" and self.vue: self._filmer(*self.vue)
            except Exception as e:
                self.d.t.dire(f"Vidéo de {self.nom} impossible à enregistrer : {e if isinstance(e, B.Refus) else type(e).__name__}"); time.sleep(10)
            time.sleep(max(.01, .5 / CONFIG["video_images_s"] - (time.time() - t)))

    def _filmer(self, i, _, defauts):
        t = time.time(); v = self.vid; filme = self.d.marche or self.d.tour
        if not filme or v and (t - v["t0"] > SEGMENT or i.shape[:2] != v["forme"]): self._finir_video(); v = None
        if not filme or self.d.disque_plein: return
        if v is None: v = self.vid = self._ouvrir_video(i, t)
        g = cadre(i, LARGEUR)[:v["taille"][1], :v["taille"][0]]
        g = entourer(g, defauts) if defauts else cv2.cvtColor(g, cv2.COLOR_GRAY2BGR) if g.ndim == 2 else g
        while v["n"] <= (t - v["t0"]) * v["ips"]: v["w"].write(g); v["n"] += 1  # la vidéo garde la vraie durée

    def _ouvrir_video(self, i, t):
        j = datetime.now(); d = B.VIDEOS / f"{j:%Y-%m-%d}"; d.mkdir(parents=True, exist_ok=True); g = cadre(i, LARGEUR); taille = (g.shape[1] // 2 * 2, g.shape[0] // 2 * 2); ips = CONFIG["video_images_s"]
        f = d / f"{j:%H%M%S%f}-{self.cle}.webm"; w = cv2.VideoWriter(str(f), cv2.CAP_FFMPEG, FORMAT, ips, taille)
        if not w.isOpened(): raise OSError("Vidéo impossible à enregistrer")
        id = self.d.base.ecrire(("INSERT INTO videos (camera, nom, fichier, debut, simulation) VALUES (?,?,?,?,?)", (self.cle, self.nom, f.relative_to(B.VIDEOS).as_posix(), B.maintenant(), int(self.type == "simulation"))))
        return dict(w=w, id=id, f=f, t0=t, n=0, ips=ips, taille=taille, forme=i.shape[:2])

    def _finir_video(self):
        v, self.vid = self.vid, None
        if not v: return
        v["w"].release()
        if v["n"] and v["f"].is_file(): self.d.base.ecrire(("UPDATE videos SET fin=?, images=?, octets=? WHERE id=?", (B.maintenant(), v["n"], v["f"].stat().st_size, v["id"])))
        else: self.d.base.ecrire(("DELETE FROM videos WHERE id=?", (v["id"],)))

    # ---------- pour la page ----------
    def jpg(self, l=960, nu=False):
        """(image, défauts) : toujours de la même image, donc les carrés ne sont jamais en retard sur la pièce. nu : la page dessine les carrés elle-même."""
        if (v := self.vue) is None: return None
        i, n, d = v
        o = self._jpg
        if o[0] != (n, l, nu): g = cadre(i, l); o = self._jpg = ((n, l, nu), cv2.imencode(".jpg", entourer(g, d) if d and not nu else g, [cv2.IMWRITE_JPEG_QUALITY, 85])[1].tobytes())
        return o[1], d

    def _resultat(self):
        """La dernière recherche, avec les défauts visibles maintenant."""
        if (o := self.resultat) is None: return None
        d = self.suivi.visibles(); e = o["etat"]
        if d and e in ("rien", "place"): e = "defaut"
        return None if not d and e == "defaut" else o | dict(etat=e, defauts=d, total=self.total)  # le défaut est sorti de l'image : on cherche encore

    def public(self):
        i = self.image
        return dict(cle=self.cle, nom=self.nom, type=self.type, etat=self.etat, message=self.message, ips=self.ips, taille=[i.shape[1], i.shape[0]] if i is not None else None, filme=bool(self.vid), uv=C.reglages(self.cle).get("lumiere") == "uv", uv_absente=self.jour, petits=C.reglages(self.cle).get("petits", True), zone=self.zone, avance=round(self.avance, 2), principale=self.d.principale(self), resultat=self._resultat() if self.d.marche or self.d.tour else None)

class Direct:
    def __init__(self, travail, materiel):
        self.t, self.m, self.base = travail, materiel, travail.base; self.flux, self.marche, self.depuis, self.vu, self.disque_plein, self.tour, self.verrou = {}, False, "", 0.0, False, False, threading.RLock()
        self.depart, self.alarmes = int(time.time()), 0  # défauts confirmés depuis l'ouverture du programme : quand ce nombre monte, la page sonne
        self.vehicule, self.photos = "", collections.deque(maxlen=40)  # véhicule en cours, et ses dernières photos de défauts
        self.ligne = usine.Ligne(self.base, travail.dire); travail.direct = self
        for f in (self._veiller, self._analyser, self._badges): threading.Thread(target=f, daemon=True).start()

    @property
    def regarde(self): return time.time() - self.vu < 6

    def principale(self, f): return CONFIG["camera"] == f.type and CONFIG["camera_id"] in ("", f.id_)

    def voulues(self):
        """Toutes les caméras branchées, sauf celles que l'admin a éteintes."""
        if CONFIG["camera"] == "simulation" and CONFIG["simulation_video"]: return dict(essai=dict(cle="essai", type="simulation", id="", nom="Vidéo d'essai"))  # rien d'autre : une vraie caméra mélangerait ses défauts
        l = [dict(cle=f"{c['type']}-{c['id']}", type=c["type"], id=c["id"], nom=c["nom"]) for c in self.m.cameras or []]
        if CONFIG["camera"] == "telephone": l.append(dict(cle="telephone", type="telephone", id="", nom="Téléphone"))
        if CONFIG["camera"] == "simulation": l.append(dict(cle="simulation", type="simulation", id="", nom="Caméra simulée"))
        return {c["cle"]: c for c in l if C.reglages(c["cle"]).get("actif", True)}

    def _veiller(self):
        while True:
            try:
                with self.verrou:
                    v = self.voulues()
                    for k in [k for k in self.flux if k not in v]: self.flux.pop(k).fini = True
                    for k, c in v.items():
                        if k not in self.flux: self.flux[k] = Flux(self, c); self.flux[k].start()
                self.disque_plein = B.libre_go() < CONFIG["disque_minimum_go"]
            except Exception as e: self.t.dire(f"Direct : {type(e).__name__}")
            time.sleep(1)

    def demarrer(self, par):
        B.verifier_place()
        for f in list(self.flux.values()): f.total = 0
        self.photos.clear()
        if not self.marche:
            self.marche, self.depuis = True, B.maintenant()
            if self.vehicule: self.ligne.ouvrir(self.vehicule, CONFIG["camera"] == "simulation")
            self.t.dire(f"START par {par} : enregistrement et recherche des défauts")
        self._eclairer()

    def _eclairer(self):
        """L'écran de lumière : blanc, ou noir si une caméra regarde sous une lampe UV, car le blanc cacherait tout."""
        if CONFIG["eclairage"] == "ecran" and self.t.libre: self.t.lumiere.demander("noir" if any(C.reglages(k).get("lumiere") == "uv" for k in list(self.flux)) else "blanc")

    def arreter(self, par):
        if self.marche: self.marche = False; self.t.dire(f"STOP par {par}")
        self.ligne.fermer(); self.vehicule = ""  # le prochain véhicule doit montrer son badge : jamais une photo rangée sous l'ancien
        for f in list(self.flux.values()): f._oublier()
        if self.t.libre: self.t.lumiere.demander("noir")

    def laisser(self, oui):
        """Un contrôle a besoin de la caméra principale : le direct la libère, puis la reprend."""
        l = [f for f in list(self.flux.values()) if self.principale(f)]
        for f in l: f.pause = oui
        if oui: [f.ferme.wait(8) for f in l]
        elif self.marche: self._eclairer()

    # ---------- véhicule en cours ----------
    def changer_vehicule(self, numero, par):
        """Les photos de défauts suivantes sont rangées sous ce véhicule. Un défaut encore visible est photographié de nouveau, sous le bon numéro."""
        if numero == self.vehicule: return
        self.ligne.fermer(); self.vehicule = numero; self.photos.clear()
        for f in list(self.flux.values()): f.total = 0; f._oublier()
        if numero and self.marche: self.ligne.ouvrir(numero, CONFIG["camera"] == "simulation")
        self.t.dire(f"Véhicule {numero} : {par}" if numero else f"Plus de véhicule en cours : {par}")

    def finir(self, par):
        """Le véhicule repart : son passage est fini, et sa photo suivante demandera un nouveau badge."""
        with self.verrou: p = self.ligne.fermer(); self.changer_vehicule("", f"fin donnée par {par}"); return p

    def _badges(self):
        """Lit le badge à part, plusieurs fois par seconde : il suffit de le montrer un instant. Deux lectures identiques sont demandées."""
        lus, faits = {}, {}
        while True:
            time.sleep(.15)
            for f in list(self.flux.values()) if self.marche else ():
                i, n = f.brute if f.brute is not None else f.image, f.n
                if i is None or f.etat != "direct" or faits.get(f.cle) == n: continue
                faits[f.cle] = n
                try: code = badge.lire(i, True if f.cle == "essai" else None)  # la vidéo d'essai a ses propres badges
                except Exception: continue  # une image illisible n'arrête jamais la lecture
                if code and code == lus.get(f.cle) and code != self.vehicule: self.changer_vehicule(code, "badge lu par la caméra")
                lus[f.cle] = code or lus.get(f.cle)

    def photographier(self, par):
        """Une photo tout de suite, demandée par l'opérateur, même si l'IA ne voit rien."""
        l = [(f, v) for f in list(self.flux.values()) if f.etat == "direct" and (v := f.vue)]
        if not l: raise B.Refus("Aucune caméra en direct")
        B.verifier_place()
        for f, (i, _, d) in l: self._alerter(f, i, d, len(d))
        self.t.dire(f"Photo prise par {par}")

    # ---------- recherche des défauts ----------
    def _analyser(self):
        faits = {}
        while True:
            l = [f for f in list(self.flux.values()) if self.marche and f.image is not None and f.etat == "direct" and faits.get(f.cle) != f.n]
            if not l or not self.t.libre: time.sleep(.1); continue
            for f in l:
                avant, faits[f.cle] = faits.get(f.cle, 0), f.n
                try: self._regarder(f, avant)
                except Exception as e: f.resultat = dict(etat="erreur", texte="Analyse impossible : " + (str(e) if isinstance(e, B.Refus) else type(e).__name__), defauts=[], heure=B.maintenant())

    def _regarder(self, f, avant=0):
        tourne = CONFIG["tour_s"] > 0; scene, t, vehicule = f.scene, time.time(), self.vehicule; v = f.vue if tourne else f.plus_nette(avant)
        if v is None: return
        i, n, _ = v
        pourquoi = ""; g = i if i.ndim == 2 else cv2.cvtColor(i, cv2.COLOR_BGR2GRAY); h, l = g.shape; o = None; mm = 0
        placer = lambda q: [dict(n=k, type=x["type"], ia=max(x.get("ia") or 0, x.get("photo") or 0), taille_mm=x["taille_mm"], x=x["boite"][0] / l, y=x["boite"][1] / h, l=x["boite"][2] / l, h=x["boite"][3] / h) for k, x in enumerate(q)]
        if self.principale(f) and tourne: mm = CONFIG["mm_par_pixel"]
        if self.principale(f) and not tourne and len(CONFIG["choix"]) == 3:
            try: k, a, _ = self.t.reference(*CONFIG["choix"])
            except (B.Refus, C.ErreurCamera) as e: k, pourquoi = None, str(e)
            if k:
                mm = CONFIG["mm_par_pixel"]; r = D.controler(D.une_photo(self.t.charger_reference(k, a)), g, None)
                if r["correlation"] >= D.CORRELATION: o = dict(etat={D.OK: "rien", D.NON_OK: "defaut"}.get(r["decision"], r["decision"]), texte="Le direct ne voit pas les bosses : la décision se prend au contrôle" if r["decision"] == D.OK else r["raisons"][0], defauts=r["defauts"])  # une seule photo : jamais OK
                else: o = dict(etat="place", texte=r["raisons"][0], defauts=[])  # pas de voiture, ou pas encore en place
        if (o is None or o["etat"] == "place") and (ia := PH.active()):
            a, b, a2, b2 = [round(q * m) for q, m in zip(f.zone or (0, 0, 1, 1), (l, h, l, h))]; g = g if (a, b, a2, b2) == (0, 0, l, h) else np.ascontiguousarray(g[b:b2, a:a2])  # le cadre de recherche : le décor autour n'est pas regardé
            liste = lambda v: [dict(type=x["type"], ia=x["ia"], boite=[x["boite"][0] + a, x["boite"][1] + b, *x["boite"][2:]], taille_mm=round(x["cote"] * mm, 1) or None) for x in v]
            def dire(part, v):  # grande image, ou processeur lent : montrer tout de suite ce qui est déjà trouvé
                f.avance = part
                if self.marche and f.scene == scene: f.suivi.ajouter(n, placer(liste(v)), time.time(), partiel=True)
            fin = not tourne and C.reglages(f.cle).get("petits", True) and (f.fine < 1.5 or f.suivi.vitesse / l < .04); debut = time.time()  # processeur lent et pièce qui bouge : seulement le regard rapide, les petits défauts attendent qu'elle s'arrête
            uv = f.uv; brut = f.brute if uv and f.type != "simulation" else None; brut = None if brut is None or brut.shape[:2] != (h, l) else brut[b:b2, a:a2]
            try: v = PH.chercher(g, PH.seuil(), tourne, fin, dire, uv, brut)
            finally: f.avance = 0.
            f.fine = time.time() - debut if fin else f.fine; o = dict(etat="defaut" if v else "rien", texte="IA de départ : elle connaît encore peu vos pièces. L'entraîner dans Réglages" if ia == "depart" else "", defauts=liste(v))
        if o is None: o = dict(etat="pas_prete", texte=pourquoi or "Apprendre avec des voitures bonnes, ou entraîner l'IA avec des photos", defauts=[])
        d = placer(o["defauts"])
        if not self.marche or f.scene != scene: return  # la pièce a changé pendant la recherche : ce résultat n'est plus le bon
        nouveaux = f.suivi.ajouter(n, d, time.time(), PH.zone_milieu(l) if tourne else (0, 1)); aide = "" if tourne else conseil(i, f.suivi.vitesse / l, f.clair if f.uv else None)
        vu = time.time(); f.mal = (f.mal or vu) if aide else None; f.resultat = {k: x for k, x in o.items() if k != "defauts"} | dict(heure=B.maintenant(), duree=round(vu - t, 1), conseil=aide if aide and vu - f.mal > 1 else "")  # une pièce qui passe est floue un instant : le conseil attend que cela dure
        if o["etat"] == "defaut" or o["etat"] == "rien" and not aide: self.ligne.analyse(vehicule)  # une image floue ou sombre ne prouve pas qu'il n'y a rien
        if nouveaux: k = [p["n"] for p in nouveaux]; deja = {p["n"] for p in list(f.suivi.pistes) if p["dit"] and p["image"] == n}; f.total += len(k); self.alarmes += len(k); photo = self._alerter(f, i, [d[x] for x in k] + [x for x in d if x["n"] in deja and x["n"] not in k], len(k)); self.ligne.ajouter(vehicule, [d[x] for x in k], photo)

    def _alerter(self, f, i, d, gros):
        """Un défaut confirmé (vu deux fois) est photographié, une seule fois : l'image entière avec ses carrés rouges, et un gros plan net des « gros » premiers défauts."""
        t = time.time(); v, vehicule = f.vid, self.vehicule; g = entourer(cadre(i, LARGEUR), d); gros = min(gros, 12); d = [{k: x[k] for k in x if k not in ("n", "piste", "pris")} for x in d]; jpg = lambda x, q: cv2.imencode(".jpg", x, [cv2.IMWRITE_JPEG_QUALITY, q])[1].tobytes()
        j = datetime.now(); n = f"{j:%Y-%m-%d}/{j:%H%M%S%f}-{f.cle}.jpg"; (B.VIDEOS / n).parent.mkdir(parents=True, exist_ok=True); B.ecrire(B.VIDEOS / n, jpg(g, 88))
        for x, p in zip(d, B.photos_defaut(dict(image=n, gros=gros))[1:]): B.ecrire(p, jpg(gros_plan(i, x), 93))
        h = B.maintenant(); id = self.base.ecrire(("INSERT INTO alertes (video, camera, nom, heure, instant, defauts, image, simulation, vehicule, gros) VALUES (?,?,?,?,?,?,?,?,?,?)", (v and v["id"], f.cle, f.nom, h, round(t - v["t0"], 1) if v else 0, json.dumps(d), n, int(f.type == "simulation"), vehicule, gros)))
        if vehicule == self.vehicule: self.photos.append(dict(id=id, nom=f.nom, heure=h, vehicule=vehicule, gros=gros, cle=f.cle, defauts=[{k: round(x[k], 4) if k in "xylh" else x[k] for k in ("type", "ia", "x", "y", "l", "h")} for x in d]))
        return id

    def etat(self):
        return dict(marche=self.marche, depuis=self.depuis, disque_plein=self.disque_plein, absente="" if self.flux else self.m.absente, vehicule=self.vehicule, depart=self.depart, alarmes=self.alarmes, ligne=self.ligne.etat(), photos=list(self.photos)[::-1][:12], cameras=[f.public() for _, f in sorted(list(self.flux.items()), key=lambda x: (not self.principale(x[1]), x[0]))])
