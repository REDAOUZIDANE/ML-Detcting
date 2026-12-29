"""Toutes les caméras, un pilote par famille : Basler, industrielles des autres marques (réseau, USB3, pilote du fabricant), USB, réseau et téléphones, ou simulation.
Chacune s'ouvre toute seule quand on en a besoin et se libère après usage. Câble rebranché = elle repart."""
import json, os, re, sys, threading, time, urllib.request
from pathlib import Path
os.environ.setdefault("OPENCV_VIDEOIO_MSMF_ENABLE_HW_TRANSFORMS", "0")  # sinon Media Foundation met une demi-minute à ouvrir une webcam
os.environ.setdefault("OPENCV_FFMPEG_LOGLEVEL", "-8")  # l'adresse d'une caméra peut contenir un mot de passe : jamais dans un journal
import cv2, numpy as np
import capteur, industrie as I, uv as UV
from base import CONFIG, DONNEES

GEOMETRIE = dict(zoom=1, centre_x=.5, centre_y=.5, rotation=0, miroir=False)
# réglage -> (propriété OpenCV, minimum, maximum). La caméra garde seulement ce qu'elle sait faire.
USB_REGLAGES = dict(zoom_optique=("ZOOM", 0, 1000), focus=("FOCUS", 0, 1023), exposition=("EXPOSURE", -13, 5000), luminosite=("BRIGHTNESS", -255, 255), contraste=("CONTRAST", 0, 255), saturation=("SATURATION", 0, 255),
                    nettete=("SHARPNESS", 0, 255), gain=("GAIN", 0, 1023), gamma=("GAMMA", 0, 500), blancs=("WB_TEMPERATURE", 2000, 10000), panoramique=("PAN", -180, 180), inclinaison=("TILT", -180, 180))
AUTOS = dict(focus="AUTOFOCUS", exposition="AUTO_EXPOSURE", blancs="AUTO_WB")

def reglages(cle):
    """Réglages choisis pour cette caméra ; ce qui n'est pas choisi reste automatique."""
    return CONFIG["cameras"].get(cle, {})

def orienter(img, r):
    """Zoom numérique (on coupe, sans agrandir : la taille d'un pixel ne change pas), rotation et miroir."""
    z = r.get("zoom", 1)
    if z > 1:
        h, l = img.shape[:2]; a, b = round(h / z), round(l / z); y, x = (int(min(max(r.get(k, .5) * n - m / 2, 0), n - m)) for k, n, m in (("centre_y", h, a), ("centre_x", l, b))); img = img[y:y + a, x:x + b]
    if r.get("polarise"): img = I.sans_reflet(img)
    if r.get("rotation"): img = cv2.rotate(img, {90: cv2.ROTATE_90_CLOCKWISE, 180: cv2.ROTATE_180, 270: cv2.ROTATE_90_COUNTERCLOCKWISE}[r["rotation"]])
    return np.ascontiguousarray(cv2.flip(img, 1) if r.get("miroir") else img)

def rendre(i, r, moyenne=None):
    """L'image telle que la station la regarde : zoom et sens, puis moyenne des images si la pièce est immobile, puis lumière ultraviolette."""
    i = orienter(i, r); uv = r.get("lumiere") == "uv"; i = UV.gris(i) if uv else i; i = moyenne.ajouter(i) if moyenne else i; return UV.reveler(i) if uv else i

def pose_maxi():
    """Pièce qui tourne : temps de pose (en microsecondes) qui garde le flou sous un pixel. Sans rotation : pas de limite."""
    return CONFIG["mm_par_pixel"] / (2 * np.pi * CONFIG["rayon_m"] * 1000 / CONFIG["tour_s"]) * 1e6 if CONFIG["tour_s"] else float("inf")

REPOS = 6  # secondes sans demande avant de libérer la caméra
WINDOWS = sys.platform == "win32"

class ErreurCamera(Exception):
    pass

class Basler(I.Industrielle):
    def __init__(self, voulu=""):
        self.cam, self.voulu = None, voulu

    @staticmethod
    def lister():
        try:
            from pypylon import pylon
            return [dict(id=a.GetSerialNumber(), nom=a.GetModelName()) for a in pylon.TlFactory.GetInstance().EnumerateDevices()]
        except Exception:
            return []

    def ouvrir(self):
        try:
            from pypylon import pylon
        except ImportError:
            raise ErreurCamera("pypylon n'est pas installé")
        usine = pylon.TlFactory.GetInstance(); voulu = self.voulu
        l = [a for a in usine.EnumerateDevices() if voulu in ("", a.GetSerialNumber())]
        if not l:
            raise ErreurCamera("Caméra Basler absente : vérifier le câble réseau et l'alimentation PoE")
        cam = pylon.InstantCamera(usine.CreateDevice(l[0]))
        try:
            cam.Open()
        except Exception:
            raise ErreurCamera("Caméra occupée : fermer pylon Viewer, puis recommencer")
        self.cam, self.id = cam, "basler-" + l[0].GetSerialNumber()
        self.conv = pylon.ImageFormatConverter(); self.conv.OutputPixelFormat = pylon.PixelType_Mono8; self.large = pylon.ImageFormatConverter(); self.large.OutputPixelFormat = pylon.PixelType_Mono16; self.large.OutputBitAlignment = pylon.OutputBitAlignment_MsbAligned
        self.carte = I.Carte(cam.GetNodeMap()); r = reglages(self.id)
        for o, n, v in ((cam, "BandwidthReserveMode", "Performance"), (cam, "AcquisitionFrameRateEnable", False), (cam.StreamGrabber, "AutoPacketSize", True)):
            try: getattr(o, n).SetValue(v)  # à la vitesse maximum : 4 à 5 images par seconde en 24 Mpx
            except Exception: pass          # ce modèle n'a pas ce réglage
        self.preparer(r); self.appliquer(r)

    def _pause(self):
        if self.cam.IsGrabbing(): self.cam.StopGrabbing()

    NOEUDS = dict(exposition=("ExposureTime", "ExposureTimeAbs"), gain=("Gain", "GainRaw"), gamma=("Gamma",), luminosite=("BslBrightness",), contraste=("BslContrast",), nettete=("BslSharpnessEnhancement",))
    def _noeud(self, k):
        for n in self.NOEUDS[k]:
            try: x = getattr(self.cam, n); x.GetValue(); return x
            except Exception: pass

    def appliquer(self, r):
        voulu = dict(exposition=CONFIG["exposition_us"]) | {k: v for k, v in r.items() if v is not None}; voulu["exposition"] = min(voulu["exposition"], pose_maxi())
        for k, v in voulu.items():
            if k in self.NOEUDS and (x := self._noeud(k)) is not None:
                try: x.SetValue(type(x.GetValue())(min(max(v, x.GetMin()), x.GetMax())))
                except Exception: pass

    @property
    def pose_s(self):
        """Temps de pose réel, en secondes. None = inconnu : le flou de mouvement ne peut pas être calculé."""
        x = self._noeud("exposition"); return float(x.GetValue()) / 1e6 if x is not None else None

    def controles(self):
        return {k: dict(valeur=round(float(x.GetValue()), 3), min=float(x.GetMin()), max=float(x.GetMax()), auto=False) for k in self.NOEUDS if (x := self._noeud(k)) is not None}

    def image(self):
        """Image en direct : la plus récente."""
        from pypylon import pylon
        if not self.cam.IsGrabbing(): self.cam.StartGrabbing(pylon.GrabStrategy_LatestImageOnly)
        for _ in range(5):  # une image abîmée par le réseau se remplace par la suivante
            r = self.cam.RetrieveResult(5000, pylon.TimeoutHandling_ThrowException)
            try:
                if r.GrabSucceeded(): return self._gris(r)
            finally: r.Release()
        raise ErreurCamera("Images ratées : vérifier le câble réseau et la carte réseau")

    def _gris(self, r):
        from pypylon import pylon
        if r.GetPixelType() == pylon.PixelType_Mono8: return r.GetArray()
        return I.en_huit(self.large.Convert(r).GetArray(), 16) if reglages(self.id).get("profondeur") else self.conv.Convert(r).GetArray()

    def photo(self):
        r = self.cam.GrabOne(10000)
        if not r.GrabSucceeded():
            raise ErreurCamera("Photo ratée")
        return self._gris(r)

    def fermer(self):
        if self.cam is not None:
            try: self.cam.Close()
            finally: self.cam = None

class Fil:
    """Un fil lit sans arrêt et garde seulement l'image la plus récente : le direct n'est jamais en retard. Chaque famille donne _lancer(), _suivante(), _couper() et _rendre()."""
    carte, ATTENTE, PANNE = None, 5, "Plus d'image : vérifier le câble réseau, l'alimentation et le pare-feu"
    def __init__(self, voulu=""): self.cam, self.voulu, self.lit, self.fil, self.panne = None, voulu, False, None, None; self.neuve = threading.Condition(); self.derniere, self.n, self.vue, self.attendue = None, 0, 0, True

    def _demarrer(self):
        self.panne, self.vue, self.attendue = None, self.n, True  # après une pause, l'image d'avant ne compte plus
        try: self._lancer()
        except ErreurCamera: raise
        except Exception: raise ErreurCamera("La caméra ne démarre pas : vérifier le réseau et le pare-feu")
        self.lit = True; self.fil = threading.Thread(target=self._lire, daemon=True); self.fil.start()

    def _pause(self):
        self.lit = False
        if self.fil: self.fil.join(4); self.fil = None
        try: self._couper()
        except Exception: pass

    def _lire(self):
        while self.lit:
            try: i = self._suivante()
            except Exception as e:
                if self.lit: self.panne = e; self.lit = False
                break
            if i is not None:
                with self.neuve: self.derniere, self.n, self.attendue = i, self.n + 1, False; self.neuve.notify_all()

    def image(self):
        if self.fil is None: self._demarrer()
        with self.neuve:
            self.attendue = True
            if not self.neuve.wait_for(lambda: self.n > self.vue or not self.lit, self.ATTENTE) or not self.lit:
                if isinstance(self.panne, ErreurCamera): raise self.panne
                attend = self.carte.noeud("TriggerMode") if self.carte else None
                raise ErreurCamera("La caméra attend son signal de déclenchement (fonction TriggerMode)" if attend is not None and self.lit and str(self.carte.lire(attend)) == "On" else self.PANNE)
            self.vue = self.n; return self.derniere

    def photo(self):
        for _ in range(2): self.image()  # celle en route quand on a demandé la photo peut être ancienne
        return self.image()

    def fermer(self):
        if self.cam is not None or self.fil: self._pause()
        try: self._rendre()
        except Exception: pass
        self.cam = self.carte = None

class EnContinu(Fil, I.Industrielle):
    """Une caméra industrielle lue par un fil : ses réglages simples sont des fonctions de la norme."""
    NOEUDS = dict(exposition=("ExposureTime", "ExposureTimeAbs"), gain=("Gain", "GainRaw"), gamma=("Gamma",), luminosite=("BlackLevel", "Brightness"), contraste=("Contrast",), nettete=("Sharpness", "SharpnessEnhancement"))
    def _noeud(self, k):
        for n in self.NOEUDS[k]:
            try:
                x = self.carte.noeud(n)
                if x is not None and self.carte.acces(x) >= 3 and self.carte.bornes(x)[1] is not None: return n, x
            except Exception: pass

    def appliquer(self, r):
        voulu = dict(exposition=CONFIG["exposition_us"]) | {k: v for k, v in r.items() if v is not None}; voulu["exposition"] = min(voulu["exposition"], pose_maxi())
        for k, v in voulu.items():
            if k in self.NOEUDS and (x := self._noeud(k)):
                a, b, _ = self.carte.bornes(x[1]); v = min(max(v, a), b)
                try: self.carte.ecrire(x[1], int(v) if self.carte.sorte(x[1]) == "entier" else float(v))
                except Exception: pass

    @property
    def pose_s(self): x = self._noeud("exposition"); return float(self.carte.lire(x[1])) / 1e6 if x else None

    def controles(self):
        o = {}
        for k in self.NOEUDS:
            if x := self._noeud(k): a, b, _ = self.carte.bornes(x[1]); o[k] = dict(valeur=round(float(self.carte.lire(x[1])), 3), min=float(a), max=float(b), auto=False)
        return o

class GenICam(EnContinu):
    """Toute caméra industrielle aux normes GigE Vision (réseau) ou USB3 Vision, quelle que soit sa marque. Le logiciel du fabricant n'est pas nécessaire en réseau."""
    trouvees, quand, ici = [], 0., False  # ici : chercher aussi la caméra virtuelle de cet ordinateur, pour les essais

    @classmethod
    def lister(cls, age=12):
        """La question part sur tout le réseau : pas plus souvent que nécessaire."""
        if time.time() - cls.quand > age:
            try: import viva_genicam as vg
            except Exception: return []
            l = []
            for f in (lambda: vg.discover(400, all=cls.ici, allow_broadcast_ack=True), vg.discover_u3v):  # une caméra réglée pour un autre réseau répond aussi : la station pourra lui donner une adresse
                try: l += f()
                except Exception: pass  # pas de réseau, ou pas le droit d'ouvrir l'USB
            nom = lambda d: " ".join(dict.fromkeys(x for x in (d.manufacturer, d.model) if x)) or "Caméra industrielle"; numero = lambda d: re.sub(r"[^\w.-]", "-", str(d.serial or getattr(d, "mac", "") or getattr(d, "address", "")))[:40]
            cls.trouvees, cls.quand = [dict(id=numero(d), nom=nom(d), lien=d) for d in l if "basler" not in nom(d).lower()], time.time()  # les Basler ont leur propre pilote
        return cls.trouvees

    def ouvrir(self):
        l = [c for c in self.lister() if self.voulu in ("", c["id"])]
        if not l: raise ErreurCamera("Caméra industrielle absente : vérifier le câble réseau et l'alimentation PoE")
        import viva_genicam as vg
        try: self.cam = vg.Camera.open(l[0]["lien"])
        except Exception: raise ErreurCamera("Caméra occupée par un autre logiciel, ou réglée pour un autre réseau : Réglages, Caméras, Chercher partout")
        self.id = "genicam-" + l[0]["id"]; self.carte = I.CarteViva(self.cam); r = reglages(self.id); self.preparer(r); self._essayer("AcquisitionFrameRateEnable", False); self.appliquer(r); self._demarrer()

    def _lancer(self): self.flux = self.cam.stream(auto_packet_size=self.cam.transport == "gige" and not self.ici).__enter__()
    def _suivante(self): f = self.flux.next_frame(1000); return None if f is None else self._image(f)
    def _couper(self):
        self.flux.close()
        for f in (self.cam.acquisition_stop, lambda: self.cam.set_integer("TLParamsLocked", 0)):  # sinon la taille d'image reste verrouillée
            try: f()
            except Exception: pass
    def _rendre(self): self.cam.close()

    @staticmethod
    def _image(f):
        n = str(f.pixel_format)
        if not n.startswith("Mono"): return np.ascontiguousarray(f.to_rgb8()[..., ::-1])
        a = f.to_numpy(); return a if a.dtype == np.uint8 else I.en_huit(a, int(re.search(r"\d+", n)[0]))

BAYER = dict(RG=cv2.COLOR_BayerBG2BGR, GR=cv2.COLOR_BayerGB2BGR, GB=cv2.COLOR_BayerGR2BGR, BG=cv2.COLOR_BayerRG2BGR)  # la norme et OpenCV nomment ces mosaïques à l'envers
def image_brute(a, f, l, h):
    """L'image telle qu'une caméra industrielle l'envoie, rendue en gris ou en couleurs."""
    m = re.search(r"\d+", f.split("_")[0]); bits = int(m[0]) if m else 8; a = np.asarray(a)
    if bits > 8 and a.dtype == np.uint8:  # pixels serrés : 3 octets pour 2 pixels de 12 bits, 5 octets pour 4 pixels de 10 bits
        o = a.astype(np.uint16)
        if a.size == 2 * l * h: a = a.view("<u2")
        elif bits == 12: o = o[:o.size // 3 * 3].reshape(-1, 3); a = np.stack([o[:, 0] << 4 | o[:, 1] & 15, o[:, 2] << 4 | o[:, 1] >> 4] if "acked" in f else [o[:, 0] | (o[:, 1] & 15) << 8, o[:, 1] >> 4 | o[:, 2] << 4], 1)
        elif bits == 10 and "acked" not in f: o = o[:o.size // 5 * 5].reshape(-1, 5); a = np.stack([(o[:, k] >> 2 * k | o[:, k + 1] << 8 - 2 * k) & 1023 for k in range(4)], 1)
        else: raise ErreurCamera(f"Format d'image pas encore connu : {f}")
        a = a.ravel()[:l * h]
    if bits > 8: a = I.en_huit(a, bits)
    if f.startswith(("Mono", "Polarize")): return np.ascontiguousarray(a[:l * h].reshape(h, l))
    if f.startswith("Bayer"): return cv2.cvtColor(np.ascontiguousarray(a[:l * h].reshape(h, l)), BAYER[f[5:7]])
    if f.startswith(("RGBa", "BGRa")): i = a.reshape(h, l, 4)[..., :3]; return np.ascontiguousarray(i[..., ::-1] if f[0] == "R" else i)
    if f.startswith(("RGB", "BGR")): i = a.reshape(h, l, 3); return np.ascontiguousarray(i[..., ::-1] if f[0] == "R" else i)
    if f.startswith(("YUV422", "YCbCr422")): return cv2.cvtColor(np.ascontiguousarray(a.reshape(h, l, 2)), cv2.COLOR_YUV2BGR_UYVY if "UYVY" in f or f == "YUV422Packed" else cv2.COLOR_YUV2BGR_YUY2)
    raise ErreurCamera(f"Format d'image pas encore connu : {f}")

class GenTL(EnContinu):
    """Les caméras qui passent par le pilote de leur fabricant (fichier .cti) : Hikrobot, IDS, Allied Vision, FLIR, Daheng, Baumer, cartes d'acquisition CoaXPress et Camera Link..."""
    moisson, trouvees, quand, faits, verrou, ouvertes, garde = None, [], 0., [], threading.RLock(), 0, "pilotes-gentl.json"

    @classmethod
    def lister(cls, age=30):
        with cls.verrou:
            if time.time() - cls.quand > age and not cls.ouvertes:  # ne rien demander au pilote pendant qu'une de ses caméras filme
                cls.quand = time.time(); l = I.fichiers_gentl()
                if l != cls.faits: cls._charger(l)
                if cls.moisson is not None:
                    try: cls.moisson.update(); cls.trouvees = [x for d in cls.moisson.device_info_list if (x := cls._fiche(d))]
                    except Exception: cls.trouvees = []
            return cls.trouvees

    @classmethod
    def _charger(cls, l):
        """Le pilote d'un fabricant peut planter. Son nom est écrit avant l'essai : s'il a fait tomber la station, il n'est plus chargé la fois suivante."""
        cls.faits, f = l, DONNEES / cls.garde
        try: vus = json.loads(f.read_text(encoding="utf-8"))
        except (OSError, ValueError): vus = {}
        if not l and cls.moisson is None: return
        try: from harvesters.core import Harvester
        except Exception: return
        if cls.moisson is not None: cls.moisson.reset()
        cls.moisson = Harvester(); ecrire = lambda: f.write_text(json.dumps(vus, ensure_ascii=False, indent=1), encoding="utf-8")
        for x in map(str, l):
            if vus.get(x) in ("essai", "refuse"): vus[x] = "refuse"; ecrire(); continue
            if vus.get(x) != "bon": vus[x] = "essai"; ecrire()
            try: cls.moisson.add_file(x); cls.moisson.update(); vus[x] = "bon"
            except Exception: vus[x] = "vide"  # pas pour cet ordinateur : essayer encore la prochaine fois
            ecrire()

    @staticmethod
    def _fiche(d):
        def lire(k):
            try: return str(getattr(d, k) or "")
            except Exception: return ""
        nom = " ".join(dict.fromkeys(x for x in (lire("vendor"), lire("model")) if x)) or "Caméra industrielle"
        return None if "basler" in nom.lower() else dict(id=re.sub(r"[^\w.-]", "-", lire("serial_number") or lire("id_"))[:40], nom=nom, lien=d)

    def ouvrir(self):
        l = [c for c in self.lister() if self.voulu in ("", c["id"])]
        if not l: raise ErreurCamera("Caméra industrielle absente : vérifier son câble, son alimentation, et le logiciel de son fabricant")
        with self.verrou:
            try: self.cam = self.moisson.create(l[0]["lien"])
            except Exception: raise ErreurCamera("Caméra occupée : fermer le logiciel de son fabricant, puis recommencer")
            GenTL.ouvertes += 1; self.compte = True
        self.id = "gentl-" + l[0]["id"]; self.carte = I.Carte(self.cam.remote_device.node_map); r = reglages(self.id); self.preparer(r); self._essayer("AcquisitionFrameRateEnable", False); self.appliquer(r); self._demarrer()

    def _lancer(self): self.cam.start()
    def _couper(self): self.cam.stop()
    def _suivante(self):
        b = self.cam.try_fetch(timeout=1.)
        if b is None: return None
        while (c := self.cam.try_fetch(timeout=1e-4)) is not None: b.queue(); b = c  # la plus récente seulement
        try: x = b.payload.components[0]; return image_brute(x.data, x.data_format, x.width, x.height).copy()
        finally: b.queue()
    def _rendre(self):
        if self.cam is not None: self.cam.destroy()
        if getattr(self, "compte", False): self.compte = False; GenTL.ouvertes = max(0, GenTL.ouvertes - 1)

class USB:
    """Webcam, caméra UVC, boîtier d'acquisition HDMI, appareil photo ou téléphone vu comme une webcam."""
    pose_s = None
    TAILLES = ((8000, 6000), (4656, 3496), (4208, 3120), (4000, 3000), (3840, 2160), (3264, 2448), (2592, 1944), (2560, 1440), (2048, 1536), (1920, 1080), (1600, 1200), (1280, 960), (1280, 720), (640, 480))  # à essayer quand la caméra ne dit pas ce qu'elle sait faire
    def __init__(self, voulu=""): self.cap, self.voulu, self.c, self.sait, self.taille, self.mis, self.coupes = None, voulu, {}, [], None, set(), []

    @staticmethod
    def lister():
        if os.environ.get("STATION_SANS_CAMERA"): return []  # pendant les tests : jamais la vraie caméra de l'ordinateur
        import hashlib
        try:
            from cv2_enumerate_cameras import enumerate_cameras
            return [dict(id=hashlib.sha1((c.path or c.name).encode()).hexdigest()[:8], nom=c.name, index=c.index, chemin=c.path or "") for c in enumerate_cameras(cv2.CAP_DSHOW if WINDOWS else cv2.CAP_V4L2)]
        except Exception:
            return [dict(id=f.name, nom=f"Caméra {f.name}", index=int(f.name[5:]), chemin="") for f in sorted(Path("/dev").glob("video*")) if f.name[5:].isdigit() and capteur.filme(int(f.name[5:]))]

    def ouvrir(self):
        l = [c for c in self.lister() if self.voulu in ("", c["id"])]
        if not l: raise ErreurCamera("Caméra USB absente : vérifier le câble")
        self.c = l[0]; self.id = "usb-" + l[0]["id"]; r = reglages(self.id); self.sait = capteur.tailles(self.c); voulue = self.choisir(r); secours = dict(largeur=1920, hauteur=1080, ips=0, format="MJPG")
        for api, index in self._chemins():
            for t in ([voulue] if voulue == secours else [voulue, secours]):  # la caméra promet parfois une taille qu'elle ne donne pas
                self.cap = cv2.VideoCapture(index, api); ouverte = self.cap.isOpened()
                if ouverte:
                    self._taille(t)
                    try: i = self._lire(); self.taille = t; break
                    except ErreurCamera: pass
                self.cap.release(); self.cap = None
                if not ouverte: break  # occupée ou refusée : inutile d'essayer une autre taille
            if self.cap is not None: break
        if self.cap is None:
            from materiel import interdite
            raise ErreurCamera("Windows interdit la caméra aux programmes : Paramètres, Confidentialité et sécurité, Caméra" if interdite() else "Caméra USB occupée : fermer les autres logiciels qui l'utilisent")
        self.appliquer(r); avant, fin = -9, time.time() + 6
        while time.time() < fin:  # attendre que l'exposition automatique se stabilise
            for _ in range(10): img = self._lire()
            clarte = float(img[::8, ::8].mean())
            if abs(clarte - avant) < 1 + .01 * avant: break
            avant = clarte

    def _chemins(self):
        """Par où passer : DirectShow, puis Media Foundation pour les caméras récentes que DirectShow ne sait pas lire."""
        if not WINDOWS: return [(cv2.CAP_V4L2, self.c["index"])]
        o = [(cv2.CAP_DSHOW, self.c["index"])]; bout = lambda x: (x or "").lower().split("#{")[0]
        try:
            from cv2_enumerate_cameras import enumerate_cameras
            o += [(cv2.CAP_MSMF, x.index) for x in enumerate_cameras(cv2.CAP_MSMF) if bout(x.path) == bout(self.c["chemin"]) and self.c["chemin"] or not self.c["chemin"] and x.name == self.c["nom"]][:1]
        except Exception: pass
        return o

    def choisir(self, r):
        """La taille demandée, si cette caméra la connaît. Sinon la meilleure qu'elle sache faire."""
        l = [t for t in self.sait if t["largeur"] == r.get("largeur") and t["hauteur"] == (r.get("hauteur") or t["hauteur"])]
        if self.sait: return capteur.meilleure(l, 0) or capteur.meilleure(self.sait) or dict(largeur=1920, hauteur=1080, ips=0, format="MJPG")
        l = r.get("largeur") or 1920; return dict(largeur=l, hauteur=r.get("hauteur") or round(l * 9 / 16), ips=0, format="MJPG")

    def _taille(self, t):
        for k, v in ((cv2.CAP_PROP_FOURCC, cv2.VideoWriter_fourcc(*t["format"].ljust(4)[:4])), (cv2.CAP_PROP_FRAME_WIDTH, t["largeur"]), (cv2.CAP_PROP_FRAME_HEIGHT, t["hauteur"]), (cv2.CAP_PROP_BUFFERSIZE, 1)): self.cap.set(k, v)

    def meilleure_taille(self, dire):
        """La plus grande image que cette caméra envoie vraiment et sans traîner."""
        if self.sait:  # elle l'a dit : pas besoin d'essayer
            t = capteur.meilleure(self.sait)
            if t and (self.taille or {}).get("largeur", 0) * (self.taille or {}).get("hauteur", 0) != t["largeur"] * t["hauteur"]:
                dire(f"Taille d'image : {t['largeur']} × {t['hauteur']}"); self._taille(t); self.taille = t
            return dict(largeur=None, hauteur=None)
        for l, h in self.TAILLES:
            dire(f"Taille d'image : essai {l} × {h}"); self._taille(dict(largeur=l, hauteur=h, format="MJPG"))
            try: i = self._lire(); self._lire(); t = time.time(); [self._lire() for _ in range(5)]; vite = 5 / max(1e-3, time.time() - t)
            except ErreurCamera: continue
            if i.shape[:2] == (h, l) and vite >= 4: return dict(largeur=l, hauteur=h)
        return {}

    def appliquer(self, r):
        try:
            with capteur.ouvrir(self.c) as f:  # le pilote de la caméra : vraies limites, et rien de deviné
                l = f.lire(); self.coupes = self.coupes or f.naturel()
                if not l: raise OSError
                for k, x in l.items():
                    v = r.get(k)
                    if v is not None: f.ecrire(k, round(min(max(v, x["min"]), x["max"]))); self.mis.add(k)
                    elif x["auto"]: x["automatique"] or f.ecrire(k, None)
                    elif k == "scintillement": x["valeur"] == capteur.secteur() or f.ecrire(k, capteur.secteur())  # sinon les lampes font des bandes qui bougent dans l'image
                    elif k in self.mis: f.ecrire(k, x["defaut"]); self.mis.discard(k)
            return
        except (OSError, ValueError, AttributeError): pass
        for k, a in AUTOS.items():  # pilote muet : comme avant, à travers OpenCV. Automatique, sauf si une valeur est choisie
            self.cap.set(getattr(cv2, "CAP_PROP_" + a), (0 if r.get(k) is not None else 1) if WINDOWS or k != "exposition" else (1 if r.get(k) is not None else 3))
        for k, (n, *_) in USB_REGLAGES.items():
            if r.get(k) is not None: self.cap.set(getattr(cv2, "CAP_PROP_" + n), float(r[k]))

    def controles(self):
        """Ce que cette caméra sait régler, avec ses vraies limites et la valeur actuelle."""
        try:
            with capteur.ouvrir(self.c) as f:
                if l := f.lire(): return l
        except (OSError, ValueError, AttributeError): pass
        o = {}
        for k, (n, a, b) in USB_REGLAGES.items():
            v = self.cap.get(getattr(cv2, "CAP_PROP_" + n))
            if v == -1 and k in ("focus", "gain", "blancs"): continue  # pas disponible
            if k == "exposition": a, b = (-13, 0) if WINDOWS else (1, 5000)
            o[k] = dict(valeur=v, min=min(a, v), max=max(b, v), auto=k in AUTOS)
        return o

    def resume(self):
        t = self.taille or {}; m = capteur.meilleure(self.sait); o = [("Image", f"{t.get('largeur')} × {t.get('hauteur')}" + ("" if not t.get("ips") else f", {t['ips']:.0f} images par seconde") + (", sans compression" if t.get("format") in capteur.NETS else ", compressée"))] if t else []
        if m: o.append(("Au maximum", f"{m['largeur']} × {m['hauteur']}"))
        return o + ([("Retouches coupées", ", ".join(self.coupes))] if self.coupes else [])

    def image(self): return self._lire()

    def _lire(self):
        for _ in range(10):
            ok, img = self.cap.read()
            if ok and img is not None: return img
            time.sleep(.05)
        raise ErreurCamera("La caméra USB n'envoie plus d'image : vérifier le câble")

    def photo(self):
        for _ in range(5): self._lire()  # images restées dans la mémoire de la caméra
        return np.clip(np.mean([self._lire().astype(np.float32) for _ in range(4)], 0) + .5, 0, 255).astype(np.uint8)

    def fermer(self):
        if self.cap is not None: self.cap.release(); self.cap = None

class Telephone:
    """Application IP Webcam, ou toute caméra réseau qui donne une photo JPG à chaque demande."""
    pose_s = None
    def __init__(self, voulu=""): pass
    def appliquer(self, r): pass
    def controles(self): return {}
    def image(self): return self.photo()

    def ouvrir(self):
        self.id = "telephone"; self.photo()

    def photo(self):
        class SansDetour(urllib.request.HTTPRedirectHandler):
            def redirect_request(self, *a): return None
        try:
            with urllib.request.build_opener(urllib.request.ProxyHandler({}), SansDetour).open(CONFIG["telephone_url"], timeout=10) as r:
                o = r.read(60_000_001)
        except (OSError, ValueError):
            raise ErreurCamera("Téléphone absent : ouvrir IP Webcam, vérifier le Wi-Fi et l'adresse")
        img = cv2.imdecode(np.frombuffer(o, np.uint8), cv2.IMREAD_COLOR) if 0 < len(o) <= 60_000_000 else None
        if img is None:
            raise ErreurCamera("Le téléphone n'a pas envoyé une photo : l'adresse finit par /photo.jpg")
        return img

    def fermer(self):
        pass

ESSAI = Path(__file__).resolve().parent / "essai" / "video-essai.mp4"  # la remplacer par une autre vidéo du même nom marche aussi

class Simulation:
    """Panneaux fabriqués par l'ordinateur. La voiture change à chaque contrôle."""
    ETATS = ("hasard", "bonne", "abimee", "floue", "mal placee")
    def __init__(self, voulu=""): self.change = self.numero = 0; self.rond = self.film = None
    def appliquer(self, r): pass
    def controles(self): return {}
    def image(self):
        """Direct simulé : une autre voiture toutes les 12 secondes, ou une pièce qui tourne."""
        if CONFIG["simulation_video"]: return self._video()
        time.sleep(.1)
        if CONFIG["tour_s"]: return self._tourne()
        if time.time() > self.change: self.voiture("hasard"); self.change = time.time() + 12
        return self.paire[0]

    def _video(self):
        """La vidéo d'essai, à sa vraie vitesse, en boucle."""
        if self.film is None:
            self.film = cv2.VideoCapture(str(ESSAI)); self.depuis, self.vues = time.time(), 0
            if not self.film.isOpened(): self.film = None; raise ErreurCamera("Vidéo d'essai absente : essai/video-essai.mp4")
        ips = self.film.get(cv2.CAP_PROP_FPS) or 25; time.sleep(max(.01, self.vues / ips - (time.time() - self.depuis)))
        while self.vues < (time.time() - self.depuis) * ips:
            if not self.film.grab():
                if not self.vues: raise ErreurCamera("Vidéo d'essai illisible")
                self.film.release(); self.film = None; self.numero += 1; return self._video()  # fin : recommencer, comme une nouvelle pièce
            self.vues += 1
        ok, i = self.film.retrieve()
        if not ok: raise ErreurCamera("Vidéo d'essai illisible")
        return i

    def ouvrir(self):
        self.id = "simulation-24mpx" if CONFIG["simulation_24mpx"] else "simulation"
        if getattr(self, "paire", None) is None:
            self.voiture("bonne")

    def voiture(self, etat):
        from simulation import panneau, places
        r = np.random.default_rng(); t = dict(largeur=5328, hauteur=4608) if CONFIG["simulation_24mpx"] else {}
        d = []; self.numero += 1
        if etat == "abimee" or etat == "hasard" and r.random() < .5:
            choix = [("bosse", 20, .1), ("rayure", 10, .5), ("eclat", 4, 0), ("rayure", 40, .6), ("fissure", 30, .5), ("coulure", 30, .06), ("tache", 16, -.1)]
            d = [(c[0], x, y, *c[1:]) for (x, y), c in zip(places(r, 4, **t), (choix[k] for k in r.permutation(7)[:r.integers(1, 4)]))]
        self.paire = panneau(r, d, flou=3 if etat == "floue" else 0, decalage=4 if etat != "mal placee" else 0, **t)
        if etat == "mal placee":
            self.paire = [np.roll(i, i.shape[1] // 3, 1) for i in self.paire]

    pose_s = property(lambda self: min(CONFIG["exposition_us"], pose_maxi()) / 1e6)
    def _tourne(self):
        """Quatre panneaux qui défilent : un tour complet en tour_s secondes, avec le flou de mouvement."""
        if time.time() > self.change or self.rond is None: self.tourner("hasard")
        b, l = self.rond; W = b.shape[1] - l; v = W / CONFIG["tour_s"]; x = int((time.time() - self.depart) * v) % W; i = b[:, x:x + l]; f = round(v * self.pose_s)
        return cv2.blur(i, (f, 1)) if f > 1 else i.copy()

    def tourner(self, etat):
        p = []
        for k in range(4): self.voiture(etat if etat != "abimee" or k == 1 else "bonne"); p.append(self.paire[0])
        self.rond = (np.hstack([*p, p[0]]), p[0].shape[1]); self.depart = time.time(); self.change = self.depart + 3 * CONFIG["tour_s"]; self.numero += 1

    def photo(self):
        return self.paire[int(LUMIERE.mode == "bandes")]

    def fermer(self):
        if self.film is not None: self.film.release(); self.film = None

LUMIERE = None  # donnée par travail.py : la simulation regarde quelle lumière est allumée
PILOTES = dict(basler=Basler, gentl=GenTL, genicam=GenICam, usb=USB, telephone=Telephone, simulation=Simulation)  # et « reseau », ajouté par reseau.py
AVEC_CABLE = ("basler", "gentl", "genicam", "usb")

class Camera:
    def __init__(self):
        self.verrou, self.pilote, self.type = threading.RLock(), None, ""
        self.etat, self.message, self.dernier = "repos", "", 0.0
        self.simu = Simulation()
        threading.Thread(target=self._veiller, daemon=True).start()

    @property
    def simulation(self):
        return CONFIG["camera"] == "simulation"

    def _ouvrir(self):
        t = CONFIG["camera"]
        if self.pilote is not None and self.type != t:
            self.fermer()
        if self.pilote is None:
            p = self.simu if t == "simulation" else PILOTES[t](CONFIG["camera_id"])
            try:
                p.ouvrir()
            except Exception:
                p.fermer(); raise
            self.pilote, self.type = p, t
        return self.pilote

    def fermer(self):
        with self.verrou:
            if self.pilote is not None:
                try: self.pilote.fermer()
                except Exception: pass
                self.pilote = None

    def photo(self, essais=2):
        """Photo en niveaux de gris. Un deuxième essai rouvre la caméra après une coupure."""
        with self.verrou:
            for k in range(essais):
                try:
                    p = self._ouvrir(); img = rendre(p.photo(), reglages(p.id))
                    self.etat, self.message, self.dernier = "prete", "", time.time()
                    return img if img.ndim == 2 else cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)
                except Exception as e:
                    self.fermer(); self.etat = "absente"
                    self.message = str(e) if isinstance(e, ErreurCamera) else "La caméra ne répond plus : vérifier le câble"
                    if k + 1 < essais: time.sleep(1.5)
            raise ErreurCamera(self.message)

    def identite(self):
        """Nom unique de la caméra : une référence ne sert jamais à une autre caméra."""
        with self.verrou:
            t = CONFIG["camera"]
            if t == "reseau" and CONFIG["camera_id"]: return f"reseau-{CONFIG['camera_id']}"
            if self.pilote is None and t in AVEC_CABLE:  # sans allumer la caméra
                l = [c for c in PILOTES[t].lister() if CONFIG["camera_id"] in ("", c["id"])]
                if l: return f"{t}-{l[0]['id']}"
                self.etat, self.message = "absente", "Caméra absente : vérifier le câble"
                raise ErreurCamera(self.message)
            try:
                return self._ouvrir().id
            except ErreurCamera as e:
                self.etat, self.message = "absente", str(e); raise
            except Exception:
                self.fermer(); self.etat, self.message = "absente", "La caméra ne répond plus : vérifier le câble"
                raise ErreurCamera(self.message)

    def _veiller(self):
        while True:
            time.sleep(1)
            if self.pilote is not None and time.time() - self.dernier > REPOS and self.verrou.acquire(blocking=False):
                try:
                    if time.time() - self.dernier > REPOS:
                        self.fermer(); self.etat = "repos" if self.etat == "prete" else self.etat
                finally:
                    self.verrou.release()
