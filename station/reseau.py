"""Les caméras sans câble USB : caméras du réseau de l'usine, d'internet, et téléphones.
Une adresse suffit. La station essaie elle-même les façons de parler à l'appareil : ONVIF (la norme des caméras réseau), RTSP, RTMP, HLS, film MJPEG, photo JPG,
et les applications de téléphone IP Webcam et DroidCam. Elle ne devine jamais un mot de passe : au premier refus, elle s'arrête et le demande."""
import base64, hashlib, http.client, ipaddress, os, re, secrets, selectors, socket, ssl, sys, threading, time, uuid
from datetime import datetime, timezone
from urllib.parse import quote, unquote, urljoin, urlsplit, urlunsplit
from xml.etree import ElementTree
from xml.sax.saxutils import escape
import cv2, numpy as np
import base as B, camera as C
from base import CONFIG
from camera import ErreurCamera

os.environ.setdefault("OPENCV_FFMPEG_CAPTURE_OPTIONS", "rtsp_transport;tcp")  # une image RTSP perdue en route devient grise : TCP ne perd rien
FLUX, WEB = ("rtsp", "rtsps", "rtmp", "rtmps", "udp", "rtp"), ("http", "https")
PLACE = 60_000_000  # une image plus grosse n'est pas une image

class MotDePasse(ErreurCamera):
    """La caméra demande un nom et un mot de passe, ou refuse ceux donnés."""

# ---------- adresses ----------
def lire_adresse(x, nom="", secret=""):
    """Une adresse écrite par l'admin → dict(adresse sans mot de passe, schema, hote, port, chemin, nom, secret). « 192.168.1.20 » tout court est accepté."""
    x = str(x).strip(); seule = "://" not in x
    if not x or len(x) > 500 or re.search(r"[\s\x00-\x1f\x7f]", x): raise B.Refus("Adresse de la caméra : écrire par exemple 192.168.1.20, ou rtsp://192.168.1.20/stream1")
    try: u = urlsplit("http://" + x if seule else x); port, hote = u.port, u.hostname or ""
    except ValueError: raise B.Refus("Adresse de la caméra incorrecte") from None
    if u.scheme not in FLUX + WEB: raise B.Refus("Cette adresse doit commencer par rtsp://, rtmp://, udp://, http:// ou https://")
    if not re.fullmatch(r"[A-Za-z0-9._-]{1,253}|[0-9a-fA-F:.]{2,45}", hote) and not (u.scheme in ("udp", "rtp") and port): raise B.Refus("Adresse de la caméra incorrecte")
    chemin = (u.path if u.path != "/" else "") + ("?" + u.query if u.query else "")
    return dict(adresse=f"{u.scheme}://{_hote(hote)}{f':{port}' if port else ''}{chemin}", schema=u.scheme, hote=hote, port=port, chemin=chemin, nom=nom or unquote(u.username or ""), secret=secret or unquote(u.password or ""), nue=not chemin)

def _hote(h): return f"[{h}]" if ":" in h else h

def avec_secret(adresse, nom, secret):
    """L'adresse complète, seulement pour ouvrir le film : jamais affichée, jamais écrite dans un journal."""
    if not nom: return adresse
    u = urlsplit(adresse); return urlunsplit((u.scheme, f"{quote(nom, safe='')}:{quote(secret, safe='')}@{u.netloc}", u.path, u.query, ""))

def prive(hote):
    try: a = ipaddress.ip_address(hote); return a.is_private or a.is_link_local or a.is_loopback
    except ValueError: return hote.endswith(".local") or "." not in hote

# ---------- mot de passe : les deux façons de la norme ----------
def _defis(valeurs):
    o = []
    for v in valeurs:
        for m in re.finditer(r'(Digest|Basic)\s+((?:[\w-]+\s*=\s*(?:"[^"]*"|[^\s,"]+)\s*,?\s*)*)', v, re.I): o.append((m[1].lower(), {a.lower(): b.strip('"') for a, b in re.findall(r'([\w-]+)\s*=\s*("[^"]*"|[^\s,"]+)', m[2])}))
    return sorted(o, key=lambda x: (x[0] != "digest", "256" not in x[1].get("algorithm", "")))  # le plus sûr d'abord

def autorisation(valeurs, methode, uri, nom, secret):
    for s, d in _defis(valeurs):
        if s == "basic": return "Basic " + base64.b64encode(f"{nom}:{secret}".encode()).decode()
        a = d.get("algorithm", "MD5").upper(); f = {"MD5": hashlib.md5, "MD5-SESS": hashlib.md5, "SHA-256": hashlib.sha256, "SHA-256-SESS": hashlib.sha256}.get(a)
        if not f: continue
        H = lambda x: f(x.encode(), usedforsecurity=False).hexdigest(); n, cn = d.get("nonce", ""), secrets.token_hex(8); a1, a2 = H(f"{nom}:{d.get('realm', '')}:{secret}"), H(f"{methode}:{uri}"); a1 = H(f"{a1}:{n}:{cn}") if a.endswith("SESS") else a1
        qop = "auth" in [q.strip() for q in d.get("qop", "").split(",")]; r = H(f"{a1}:{n}:00000001:{cn}:auth:{a2}") if qop else H(f"{a1}:{n}:{a2}")
        return f'Digest username="{nom}", realm="{d.get("realm", "")}", nonce="{n}", uri="{uri}", response="{r}"' + (f', algorithm={a}' if "algorithm" in d else "") + (f', qop=auth, nc=00000001, cnonce="{cn}"' if qop else "") + (f', opaque="{d["opaque"]}"' if "opaque" in d else "")
    raise MotDePasse("Cette caméra demande un mot de passe d'une façon inconnue")

DEMANDE, REFUSE = "Cette caméra demande un nom et un mot de passe", "Nom ou mot de passe refusé par la caméra"

# ---------- web ----------
def demander(url, nom="", secret="", methode="GET", corps=None, entetes=None, attente=6):
    """Une demande web, sans passer par le proxy de l'usine. Rend la réponse ouverte ; la fermer avec .fermer()."""
    auth = ""
    for _ in range(5):
        u = urlsplit(url); chemin = (u.path or "/") + ("?" + u.query if u.query else ""); s = u.scheme == "https"
        ctx = ssl._create_unverified_context() if s and prive(u.hostname) else None  # une caméra du réseau signe elle-même son certificat ; sur internet il doit être vrai
        c = http.client.HTTPSConnection(u.hostname, u.port or 443, timeout=attente, context=ctx) if s else http.client.HTTPConnection(u.hostname, u.port or 80, timeout=attente)
        try: c.request(methode, chemin, corps, {"User-Agent": "Mozilla/5.0", "Accept": "*/*"} | (entetes or {}) | ({"Authorization": auth} if auth else {})); r = c.getresponse()
        except (OSError, http.client.HTTPException, ValueError): c.close(); raise ErreurCamera("Cette adresse ne répond pas : vérifier que la caméra est allumée et sur le même réseau") from None
        r.fermer = c.close
        if r.status == 401:
            v = r.headers.get_all("WWW-Authenticate") or []; c.close()
            if not nom or auth: raise MotDePasse(REFUSE if auth else DEMANDE)
            auth = autorisation(v, methode, chemin, nom, secret); continue
        if r.status in (301, 302, 303, 307, 308):
            v = urljoin(url, r.headers.get("Location") or ""); c.close(); w = urlsplit(v)
            if w.hostname != u.hostname or w.scheme not in WEB: raise ErreurCamera("Cette adresse renvoie vers un autre appareil : écrire directement la bonne adresse")
            url, auth = v, ""; continue
        return r
    raise ErreurCamera("Cette adresse tourne en rond")

def lire(url, nom="", secret="", limite=PLACE, attente=6, **k):
    """(code, type, octets) d'une demande simple."""
    r = demander(url, nom, secret, attente=attente, **k)
    try: return r.status, (r.headers.get("Content-Type") or "").lower(), r.read(limite)
    except (OSError, http.client.HTTPException): raise ErreurCamera("La caméra a coupé pendant sa réponse") from None
    finally: r.fermer()

def decoder(o):
    i = cv2.imdecode(np.frombuffer(o, np.uint8), cv2.IMREAD_COLOR) if len(o) > 100 else None
    if i is None: raise ErreurCamera("La caméra n'a pas envoyé une image")
    return i

class FilmJpeg:
    """Un film fait de photos JPG qui se suivent (MJPEG) : le format des téléphones et de beaucoup de caméras."""
    def __init__(self, r):
        self.r, self.t = r, bytearray(); m = re.search(r'boundary="?([^";]+)', r.headers.get("Content-Type") or ""); self.borne = (b"--" + m[1].strip().lstrip("-").encode()) if m else None

    def _plus(self):
        try: m = self.r.read1(1 << 16)
        except (OSError, http.client.HTTPException, ValueError, AttributeError): m = b""
        if not m: raise ErreurCamera("La caméra a arrêté son film")
        self.t += m
        if len(self.t) > PLACE: raise ErreurCamera("La caméra n'envoie pas un film lisible")

    def suivante(self):
        while (a := self.t.find(b"\xff\xd8\xff")) < 0:
            if len(self.t) > 1 << 20: del self.t[:-3]
            self._plus()
        l = re.findall(rb"content-length:\s*(\d+)", bytes(self.t[max(0, a - 600):a]), re.I); n = int(l[-1]) if l else 0  # la taille annoncée va plus vite que chercher la fin
        if 100 < n < PLACE:
            while len(self.t) < a + n: self._plus()
            b = a + n
        else:
            fin, de = self.borne or b"\xff\xd9", a + 3
            while (b := self.t.find(fin, de)) < 0: de = max(a + 3, len(self.t) - len(fin)); self._plus()
            b = b if self.borne else b + 2
        o = bytes(self.t[a:b]); del self.t[:b]; return o

    def fermer(self): self.r.fermer()

# ---------- RTSP : demander si un chemin existe, avant d'ouvrir le film ----------
CHEMINS = ("", "/Streaming/Channels/101", "/cam/realmonitor?channel=1&subtype=0", "/h264Preview_01_main", "/Preview_01_main", "/stream1", "/axis-media/media.amp", "/profile1/media.smp", "/live", "/live/ch00_0", "/live/main", "/live.sdp", "/11", "/videoMain", "/media/video1", "/onvif1",
           "/h264_ulaw.sdp", "/h264_pcm.sdp", "/h264_opus.sdp", "/unicast/c1/s0/live", "/unicast", "/1/h264major", "/ch0_0.h264", "/ch01.264", "/MediaInput/h264", "/video1", "/stream0", "/stream", "/0", "/1", "/h264", "/cam1/mpeg4")

def _rtsp(hote, port, chemin, nom, secret, attente=4, ordre="DESCRIBE"):
    """Le code de réponse : 200 si ce film existe, 401 si un mot de passe manque, 404 s'il n'existe pas."""
    uri, auth, code = f"rtsp://{_hote(hote)}:{port}{chemin}", "", 0; s = socket.create_connection((hote, port), attente)
    try:
        for n in (1, 2):
            m = f"{ordre} {uri} RTSP/1.0\r\nCSeq: {n}\r\nUser-Agent: LibVLC\r\nAccept: application/sdp\r\n{auth}\r\n".encode()
            try: t = _reponse(s, m, attente)
            except OSError:
                if n == 1: raise
                s.close(); s = socket.create_connection((hote, port), attente); t = _reponse(s, m, attente)  # certaines camÃ©ras coupent aprÃ¨s leur question
            code = int(re.sub(r"\D", "", t.split()[1]) or 0)
            if code != 401 or not nom or auth: break
            auth = "Authorization: " + autorisation(re.findall(r"(?im)^WWW-Authenticate:\s*(.+?)\r?$", t), ordre, uri, nom, secret) + "\r\n"  # sur la mÃªme connexion : la question n'est valable que lÃ 
        return code
    finally: s.close()

def _reponse(s, m, attente):
    s.settimeout(attente); s.sendall(m); t = b""
    while b"\r\n\r\n" not in t and len(t) < 65536 and (x := s.recv(4096)): t += x
    d, _, reste = t.partition(b"\r\n\r\n"); d = d.decode("latin-1")
    if not d.startswith("RTSP/1.") or not d.split()[1:2]: raise OSError("pas une rÃ©ponse RTSP")
    n = int(l[1]) if (l := re.search(r"(?i)content-length:\s*(\d+)", d)) else 0
    while len(reste) < min(n, 1 << 20) and (x := s.recv(4096)): reste += x
    return d

def chemin_rtsp(hote, port, nom, secret, dire=lambda t: None):
    """Le premier film que cette caméra accepte de donner. Au premier refus de mot de passe, arrêter : trop d'essais bloquent une caméra."""
    for k, c in enumerate(CHEMINS):
        dire(f"Film de la caméra, essai {k + 1} sur {len(CHEMINS)}")
        try: code = _rtsp(hote, port, c, nom, secret)
        except (OSError, ValueError): return None
        if code == 401: raise MotDePasse(REFUSE if nom else DEMANDE)
        if code == 200: return c
    return None

# ---------- ONVIF : la norme des caméras réseau ----------
S, D, M, T, P, I = "http://www.w3.org/2003/05/soap-envelope", *(f"http://www.onvif.org/ver{v}" for v in ("10/device/wsdl", "10/media/wsdl", "10/schema", "20/ptz/wsdl", "20/imaging/wsdl"))

def xml(o):
    """Le texte d'une caméra n'est pas de confiance : petit, et sans définition cachée."""
    if len(o) > 2_000_000 or b"<!DOCTYPE" in o or b"<!ENTITY" in o: raise ErreurCamera("Réponse incorrecte de la caméra")
    try: r = ElementTree.fromstring(o)
    except ElementTree.ParseError: raise ErreurCamera("Réponse incorrecte de la caméra") from None
    for e in r.iter(): e.tag = str(e.tag).rsplit("}", 1)[-1]
    return r

class Onvif:
    def __init__(self, hote, port=80, nom="", secret="", chemin="/onvif/device_service", schema="http"):
        self.hote, self.nom, self.secret, self.base = hote, nom, secret, f"{schema}://{_hote(hote)}:{port}{chemin}"; self.decalage, self.services = 0., {}

    def _ici(self, u):
        """Une caméra derrière une box donne parfois une adresse intérieure : garder l'hôte qui a répondu."""
        v = urlsplit(u.strip()); port = f":{v.port}" if v.port else ""; return urlunsplit((v.scheme, _hote(self.hote) + port, v.path, v.query, ""))

    def demander(self, corps, service="", attente=6, libre=False):
        tete = ""
        if self.nom and not libre:
            n, t = secrets.token_bytes(16), datetime.fromtimestamp(time.time() + self.decalage, timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"); d = base64.b64encode(hashlib.sha1(n + t.encode() + self.secret.encode(), usedforsecurity=False).digest()).decode(); w = "http://docs.oasis-open.org/wss/2004/01/oasis-200401-wss-"
            tete = f'<s:Header><Security s:mustUnderstand="1" xmlns="{w}wssecurity-secext-1.0.xsd"><UsernameToken><Username>{escape(self.nom)}</Username><Password Type="{w}username-token-profile-1.0#PasswordDigest">{d}</Password><Nonce EncodingType="{w}soap-message-security-1.0#Base64Binary">{base64.b64encode(n).decode()}</Nonce><Created xmlns="{w}wssecurity-utility-1.0.xsd">{t}</Created></UsernameToken></Security></s:Header>'
        m = f'<?xml version="1.0" encoding="utf-8"?><s:Envelope xmlns:s="{S}">{tete}<s:Body>{corps}</s:Body></s:Envelope>'.encode()
        code, _, o = lire(self.services.get(service, self.base), self.nom, self.secret, 2_000_001, attente, methode="POST", corps=m, entetes={"Content-Type": 'application/soap+xml; charset=utf-8'})
        r = xml(o); f = next((e for e in r.iter("Fault")), None)
        if f is not None:
            t = " ".join(x.strip() for x in f.itertext() if x.strip())
            if re.search(r"NotAuthorized|FailedAuthentication|not authorized|authority failure", t, re.I): raise MotDePasse(REFUSE if self.nom else DEMANDE)
            raise ErreurCamera(f"La caméra a refusé : {t[:140]}")
        if code >= 400: raise ErreurCamera(f"La caméra a répondu {code}")
        return r

    def ouvrir(self):
        """Prend l'heure de la caméra (le mot de passe en dépend) et ses services. Une réponse suffit : c'est bien une caméra ONVIF."""
        r = self.demander(f'<GetSystemDateAndTime xmlns="{D}"/>', attente=3, libre=True)
        if (u := r.find(".//UTCDateTime")) is not None:
            try: g = lambda k: int(u.find(".//" + k).text); self.decalage = datetime(g("Year"), g("Month"), g("Day"), g("Hour"), g("Minute"), g("Second"), tzinfo=timezone.utc).timestamp() - time.time()
            except (AttributeError, TypeError, ValueError): pass
        r = self.demander(f'<GetCapabilities xmlns="{D}"><Category>All</Category></GetCapabilities>')
        for k in ("Media", "PTZ", "Imaging"):
            if (e := r.find(f".//Capabilities/{k}/XAddr")) is not None and e.text: self.services[k] = self._ici(e.text)
        return self

    def infos(self):
        try: r = self.demander(f'<GetDeviceInformation xmlns="{D}"/>'); return " ".join(dict.fromkeys(x for k in ("Manufacturer", "Model") if (x := (r.findtext(".//" + k) or "").strip())))[:60]
        except ErreurCamera: return ""

    def profils(self):
        """Les films que la caméra propose, du plus fin au plus petit."""
        o = []
        for e in self.demander(f'<GetProfiles xmlns="{M}"/>', "Media").iter("Profiles"):
            n = lambda c: int(float(e.findtext(c) or 0)); s = e.find(".//VideoSourceConfiguration/SourceToken")
            o.append(dict(id=e.get("token") or "", nom=(e.findtext("Name") or "").strip()[:40], taille=[n(".//VideoEncoderConfiguration/Resolution/Width"), n(".//VideoEncoderConfiguration/Resolution/Height")], code=(e.findtext(".//VideoEncoderConfiguration/Encoding") or "").strip(), source=s.text if s is not None else "", bouge=e.find("PTZConfiguration") is not None))
        return sorted(o, key=lambda p: -p["taille"][0] * p["taille"][1])

    def film(self, profil):
        return self._ici(self.demander(f'<GetStreamUri xmlns="{M}"><StreamSetup><Stream xmlns="{T}">RTP-Unicast</Stream><Transport xmlns="{T}"><Protocol>RTSP</Protocol></Transport></StreamSetup><ProfileToken>{escape(profil)}</ProfileToken></GetStreamUri>', "Media").findtext(".//Uri") or "")

    # ---------- image et mouvement ----------
    REGLAGES = {"Brightness": "Luminosité", "ColorSaturation": "Saturation", "Contrast": "Contraste", "Sharpness": "Netteté", "Exposure/Mode": "Exposition", "Exposure/ExposureTime": "Temps de pose (µs)", "Exposure/Gain": "Gain (dB)", "Exposure/Iris": "Ouverture", "Focus/AutoFocusMode": "Mise au point", "WhiteBalance/Mode": "Balance des blancs", "IrCutFilter": "Filtre infrarouge", "BacklightCompensation/Mode": "Contre-jour", "WideDynamicRange/Mode": "Grande dynamique", "WideDynamicRange/Level": "Force de la grande dynamique"}
    BORNES = {"Focus/AutoFocusMode": "Focus/AutoFocusModes", "IrCutFilter": "IrCutFilterModes"}
    def image(self, source):
        """Les réglages d'image de la caméra, avec leurs limites."""
        jeton = f"<VideoSourceToken>{escape(source)}</VideoSourceToken>"; v = self.demander(f'<GetImagingSettings xmlns="{I}">{jeton}</GetImagingSettings>', "Imaging").find(".//ImagingSettings"); b = self.demander(f'<GetOptions xmlns="{I}">{jeton}</GetOptions>', "Imaging").find(".//ImagingOptions"); o = []
        if v is None or b is None: return o
        for k, titre in self.REGLAGES.items():
            x, l = (v.findtext(k) or "").strip(), b.findall(self.BORNES.get(k, k)); f = dict(nom=k, cle=k, titre=titre, aide="", groupe="Image", ecrire=True, niveau=0, selon=[], valeur=x)
            if not l: continue
            if l[0].find("Min") is not None:
                try: f |= dict(sorte="nombre", valeur=float(x), min=float(l[0].findtext("Min")), max=float(l[0].findtext("Max")), pas=None, unite="")
                except (TypeError, ValueError): continue
            elif x: f |= dict(sorte="choix", choix=[[e.text.strip(), {"AUTO": "Automatique", "MANUAL": "À la main", "ON": "Oui", "OFF": "Non"}.get(e.text.strip(), e.text.strip())] for e in l if e.text and e.text.strip()])
            else: continue
            if f["sorte"] == "nombre" or len(f["choix"]) > 1: o.append(f)
        return o

    def regler(self, source, nom, v):
        if nom not in self.REGLAGES: raise B.Refus("Cette caméra n'a pas ce réglage")
        c = escape(f"{v:g}" if isinstance(v, float) else str(v)); l = nom.split("/")
        for k, n in enumerate(reversed(l)): c = f'<{n}{f" xmlns={chr(34)}{T}{chr(34)}" if k == len(l) - 1 else ""}>{c}</{n}>'
        self.demander(f'<SetImagingSettings xmlns="{I}"><VideoSourceToken>{escape(source)}</VideoSourceToken><ImagingSettings>{c}</ImagingSettings><ForcePersistence>true</ForcePersistence></SetImagingSettings>', "Imaging")

    def bouger(self, profil, x=0., y=0., z=0., duree=.45):
        """Un petit mouvement, puis l'arrêt : la caméra ne part jamais toute seule."""
        j = f"<ProfileToken>{escape(profil)}</ProfileToken>"; self.demander(f'<ContinuousMove xmlns="{P}">{j}<Velocity>' + (f'<PanTilt xmlns="{T}" x="{x:g}" y="{y:g}"/>' if x or y else "") + (f'<Zoom xmlns="{T}" x="{z:g}"/>' if z else "") + "</Velocity></ContinuousMove>", "PTZ")
        try: time.sleep(duree)
        finally: self.demander(f'<Stop xmlns="{P}">{j}<PanTilt>true</PanTilt><Zoom>true</Zoom></Stop>', "PTZ")

    def positions(self, profil): return [[e.get("token") or "", (e.findtext("Name") or e.get("token") or "")[:40]] for e in self.demander(f'<GetPresets xmlns="{P}"><ProfileToken>{escape(profil)}</ProfileToken></GetPresets>', "PTZ").iter("Preset")]
    def aller(self, profil, position): self.demander(f'<GotoPreset xmlns="{P}"><ProfileToken>{escape(profil)}</ProfileToken><PresetToken>{escape(position)}</PresetToken></GotoPreset>', "PTZ")

# ---------- téléphone : l'application IP Webcam ----------
TEL = dict(torch="Lampe du téléphone", ffc="Caméra avant", video_size="Taille du film", photo_size="Taille des photos", quality="Qualité", focusmode="Mise au point", focus_distance="Distance de mise au point", zoom="Zoom", exposure="Exposition", exposure_lock="Bloquer l'exposition", iso="Sensibilité", manual_sensor="Capteur à la main", exposure_ns="Temps de pose (ns)", whitebalance="Balance des blancs", whitebalance_lock="Bloquer les blancs", antibanding="Contre le scintillement des lampes", scenemode="Scène", coloreffect="Couleurs",
           night_vision="Vision de nuit", night_vision_gain="Gain de nuit", night_vision_average="Images ajoutées la nuit", orientation="Sens", mirror_flip="Miroir", flashmode="Flash")
MOUVEMENTS = dict(gauche=("Gauche", -.5, 0, 0), droite=("Droite", .5, 0, 0), haut=("Haut", 0, .5, 0), bas=("Bas", 0, -.5, 0), plus=("Zoom avant", 0, 0, .5), moins=("Zoom arrière", 0, 0, -.5))

class Reseau(C.Fil):
    """Une caméra réseau ou un téléphone, gardé dans la liste de l'admin."""
    pose_s, bouge, PANNE = None, False, "La caméra ne donne plus d'image : vérifier qu'elle est allumée et sur le même réseau"
    def __init__(self, voulu=""): super().__init__(voulu); self.cap = self.film = self.onvif = None; self.ligne = threading.Lock()

    @staticmethod
    def lister(): return [dict(id=c["id"], nom=c["nom"]) for c in CONFIG["cameras_reseau"]]

    def ouvrir(self):
        f = next((c for c in CONFIG["cameras_reseau"] if self.voulu in ("", c["id"])), None)
        if not f: raise ErreurCamera("Cette caméra n'est plus dans la liste")
        self.id = f"reseau-{f['id']}"; self.preparer(f)
        for k, v in (C.reglages(self.id).get("fonctions") or {}).items():
            try: self.fonction(k, v)
            except Exception: pass  # la caméra ne la connaît plus : le reste continue

    def preparer(self, f): self.cam = f; self.u, self.nom_, self.secret = f["adresse"], f.get("nom_utilisateur", ""), f.get("secret", ""); self._demarrer()

    # ---------- les images ----------
    def _lancer(self):
        s = self.cam["sorte"]
        if s == "flux":
            self.cap = cv2.VideoCapture(avec_secret(self.u, self.nom_, self.secret), cv2.CAP_FFMPEG, [cv2.CAP_PROP_OPEN_TIMEOUT_MSEC, 8000, cv2.CAP_PROP_READ_TIMEOUT_MSEC, 8000])
            if not self.cap.isOpened(): self.cap = None; raise ErreurCamera("Le film de la caméra ne s'ouvre pas : vérifier l'adresse, le nom et le mot de passe")
        elif s == "mjpeg":
            r = demander(self.u, self.nom_, self.secret, attente=8)
            if r.status != 200: r.fermer(); raise ErreurCamera(f"La caméra a répondu {r.status}" + (" : une autre personne la regarde déjà" if r.status in (403, 503) else ""))
            self.film = FilmJpeg(r)

    def _suivante(self):
        c, f = self.cap, self.film
        if c is not None:
            if not c.grab(): raise ErreurCamera(self.PANNE)
            return c.retrieve()[1] if self.attendue else None  # lire sans décoder : le direct reste à l'heure
        if f is not None: o = f.suivante(); return decoder(o) if self.attendue else None
        if not self.attendue: time.sleep(.015); return None
        t = time.time(); code, _, o = lire(self.u, self.nom_, self.secret, attente=10)
        if code != 200: raise ErreurCamera(f"La caméra a répondu {code}")
        i = decoder(o); time.sleep(max(0., .05 - (time.time() - t))); return i

    def _pause(self):
        """Fermer un film pendant qu'un fil le lit ferait tomber le programme : le dernier sorti ferme."""
        self.lit = False; f, self.fil, c, self.cap, m, self.film = self.fil, None, self.cap, None, self.film, None
        if m is not None: m.fermer()
        if f: f.join(1.5)
        if c is not None:
            if f and f.is_alive(): threading.Thread(target=lambda: (f.join(), c.release()), daemon=True).start()
            else: c.release()

    def _couper(self): pass
    def _rendre(self): self.onvif = None

    # ---------- ce que l'appareil sait faire ----------
    def appliquer(self, r): pass
    def controles(self): return {}
    def _racine(self): u = urlsplit(self.u); return f"{u.scheme}://{u.netloc}"
    def _norme(self):
        if self.onvif is None:
            o = self.cam.get("onvif")
            if not o: return None
            u = urlsplit(o); self.onvif = Onvif(u.hostname, u.port or 80, self.nom_, self.secret, u.path, u.scheme).ouvrir()
        return self.onvif

    def fonctions(self):
        with self.ligne:
            if self.cam.get("appli") == "ipwebcam": return self._telephone()
            if (n := self._norme()) is None: return []
            l = n.profils(); p = next((x for x in l if x["id"] == self.cam.get("profil")), l[0] if l else None); o = []
            if not p: return o
            if len(l) > 1: o.append(dict(nom="profil", cle="profil", titre="Film de la caméra", aide="Le plus grand montre les plus petits défauts", groupe="Film", sorte="choix", ecrire=True, niveau=0, selon=[], valeur=p["id"], choix=[[x["id"], f"{x['nom']} {x['taille'][0]} × {x['taille'][1]} {x['code']}"] for x in l]))
            if p["source"] and "Imaging" in n.services:
                try: o += n.image(p["source"])
                except ErreurCamera: pass
            if p["bouge"] and "PTZ" in n.services:
                self.bouge = True; o += [dict(nom="aller-" + k, cle="", titre=v[0], aide="", groupe="Mouvement", sorte="ordre", ecrire=True, niveau=0, selon=[]) for k, v in MOUVEMENTS.items()]
                try: q = n.positions(p["id"])
                except ErreurCamera: q = []
                if q: o.append(dict(nom="position", cle="position", titre="Position enregistrée", aide="", groupe="Mouvement", sorte="choix", ecrire=True, niveau=0, selon=[], valeur="", choix=[["", "Choisir"], *q]))
            return o

    def fonction(self, nom, v):
        with self.ligne:
            if self.cam.get("appli") == "ipwebcam": return nom, self._telephone_regler(nom, v)
            if (n := self._norme()) is None: raise B.Refus("Cette caméra n'a pas cette fonction")
            p = self.cam.get("profil") or n.profils()[0]["id"]
            if nom.startswith("aller-") and nom[6:] in MOUVEMENTS: _, x, y, z = MOUVEMENTS[nom[6:]]; n.bouger(p, x, y, z); return None, None
            if nom == "position": v and n.aller(p, str(v)); return "position", v
            if nom == "profil":
                if v not in [x["id"] for x in n.profils()]: raise B.Refus("La caméra n'a pas ce film")
                if v != self.cam.get("profil"): garder(self.cam | dict(profil=v, adresse=n.film(v))); self._pause(); self.preparer(next(c for c in CONFIG["cameras_reseau"] if c["id"] == self.cam["id"]))
                return None, v
            s = next((x["source"] for x in n.profils() if x["id"] == p), ""); n.regler(s, nom, v); return nom, v

    def _telephone(self):
        import json
        code, _, o = lire(self._racine() + "/status.json?show_avail=1", self.nom_, self.secret, 2_000_000)
        try: j = json.loads(o); v, a = j.get("curvals") or {}, j.get("avail") or {}
        except (ValueError, AttributeError): raise ErreurCamera("Le téléphone ne dit pas ce qu'il sait faire") from None
        l = []
        for k in [*TEL, *sorted(set(v) - set(TEL))]:
            if k not in v or re.search("password|login|pass$|port|cloud|ivideon|dropbox|tasker", k): continue
            x, q, c = str(v[k]), [str(y) for y in a.get(k) or []], k in TEL; f = dict(nom=k, cle=k, titre=TEL.get(k, k.replace("_", " ").capitalize()), aide="", groupe="Téléphone" if c else "Autres fonctions", ecrire=True, niveau=0 if c else 1, selon=[])
            if x in ("on", "off"): f |= dict(sorte="oui", valeur=x == "on")
            elif len(q) > 1 and len(q) < 200: f |= dict(sorte="choix", valeur=x, choix=[[y, y] for y in q])
            elif re.fullmatch(r"-?\d+(\.\d+)?", x) and k in ("quality", "zoom", "night_vision_gain", "night_vision_average"): f |= dict(sorte="entier", valeur=int(float(x)), min=0, max=100, pas=1, unite="")
            elif c: f |= dict(sorte="texte", valeur=x)
            else: continue
            l.append(f)
        return l

    def _telephone_regler(self, k, v):
        if not re.fullmatch(r"\w{1,40}", k): raise B.Refus("Le téléphone n'a pas cette fonction")
        x = ("on" if v else "off") if isinstance(v, bool) else str(v)
        u = ("/enabletorch" if x == "on" else "/disabletorch") if k == "torch" else f"/ptz?zoom={quote(x)}" if k == "zoom" else f"/settings/{k}?set={quote(x)}"; code, _, o = lire(self._racine() + u, self.nom_, self.secret, 10_000)
        if code != 200 or b"fail" in o[:200].lower(): raise B.Refus("Le téléphone a refusé ce réglage")
        return v

    def resume(self):
        c, o = self.cam, [("Marque", self.cam.get("marque") or "")]; o.append(("Liaison", {"flux": urlsplit(self.u).scheme.upper(), "mjpeg": "film MJPEG", "photo": "photo à chaque demande"}[c["sorte"]] + (", norme ONVIF" if c.get("onvif") else "")))
        if self.derniere is not None: h, l = self.derniere.shape[:2]; o.append(("Image", f"{l} × {h}"))
        return [x for x in o if x[1]]

C.PILOTES["reseau"] = Reseau

# ---------- la liste de l'admin ----------
def garder(f):
    """Ajoute ou remplace une caméra de la liste."""
    with B.VERROU_CONFIG:
        l = [c for c in CONFIG["cameras_reseau"] if c["id"] != f["id"]]
        if len(l) >= 32: raise B.Refus("32 caméras réseau au maximum")
        B.ecrire_config(cameras_reseau=[*l, f])

def retirer(id):
    with B.VERROU_CONFIG: B.ecrire_config(cameras_reseau=[c for c in CONFIG["cameras_reseau"] if c["id"] != id], cameras={k: v for k, v in CONFIG["cameras"].items() if k != f"reseau-{id}"})

def publiques():
    """La liste pour la page : jamais le mot de passe."""
    return [{k: c.get(k) for k in ("id", "nom", "adresse", "sorte", "marque", "nom_utilisateur")} | dict(secret=bool(c.get("secret"))) for c in CONFIG["cameras_reseau"]]

# ---------- essayer une adresse ----------
FILMS = ("/video", "/mjpg/video.mjpg", "/axis-cgi/mjpg/video.cgi", "/video.mjpg", "/mjpeg", "/stream.mjpg", "/videostream.cgi", "/cgi-bin/mjpg/video.cgi", "/?action=stream", "/stream", "/shot.jpg", "/photo.jpg", "/snapshot.jpg", "/image.jpg", "/jpg/image.jpg", "/cgi-bin/snapshot.cgi")

def ouvertes(cibles, attente=.8, lot=400, dire=lambda p: None):
    """Parmi ces (hôte, port), ceux qui acceptent une connexion."""
    o, cibles = [], list(cibles)
    for d in range(0, len(cibles), lot):
        s = selectors.DefaultSelector(); reste = {}
        for c in cibles[d:d + lot]:
            q = socket.socket(socket.AF_INET6 if ":" in c[0] else socket.AF_INET, socket.SOCK_STREAM); q.setblocking(False); q.connect_ex(c); reste[q] = c; s.register(q, selectors.EVENT_WRITE)
        fin = time.time() + attente
        while reste and (t := fin - time.time()) > 0:
            for k, _ in s.select(t):
                q = k.fileobj; s.unregister(q); c = reste.pop(q)
                if q.getsockopt(socket.SOL_SOCKET, socket.SO_ERROR) == 0: o.append(c)
                q.close()
        for q in reste: s.unregister(q); q.close()
        s.close(); dire(min(1, (d + lot) / max(1, len(cibles))))
    return o

def _nature(url, nom, secret, attente=5):
    """Ce que donne une adresse web : film MJPEG, photo, film à lire, ou rien d'utile."""
    r = demander(url, nom, secret, attente=attente)
    try:
        t = (r.headers.get("Content-Type") or "").lower()
        if r.status != 200: return None
        if "multipart" in t: return "mjpeg"
        d = r.read1(64)
        if t.startswith("image/") and "svg" not in t or d[:3] == b"\xff\xd8\xff": return "photo"
        return "flux" if "mpegurl" in t or t.startswith("video/") or d.startswith(b"#EXTM3U") else None
    except (OSError, http.client.HTTPException): return None
    finally: r.fermer()

def essayer(texte, nom="", secret="", dire=lambda t: None):
    """Trouve comment parler à cette adresse. Rend (fiche sans identifiant, première image)."""
    a = lire_adresse(texte, nom, secret); nom, secret = a["nom"], a["secret"]; h, port = a["hote"], a["port"]; manque = None; web = a["schema"] in WEB
    def ok(adresse, sorte, **k):
        dire("La caméra a répondu : lecture d'une image"); f = dict(adresse=adresse, sorte=sorte, nom_utilisateur=nom, secret=secret, marque="") | k; p = Reseau(); p.id = "essai"; p.ATTENTE = 12
        try: p.preparer(f); return f, p.photo()
        finally: p.fermer()
    if not web:
        if a["nue"] and a["schema"] == "rtsp" and (c := chemin_rtsp(h, port or 554, nom, secret, dire)) is not None: return ok(a["adresse"] + c, "flux")
        if a["schema"] == "rtsp":
            try:
                if _rtsp(h, port or 554, a["chemin"] or "/", nom, secret) == 401: raise MotDePasse(REFUSE if nom else DEMANDE)
            except (OSError, ValueError): raise ErreurCamera("Cette adresse ne répond pas : vérifier que la caméra est allumée et sur le même réseau") from None
        return ok(a["adresse"], "flux")
    if not a["nue"]:
        dire("Ouverture de l'adresse")
        if s := _nature(a["adresse"], nom, secret, 8): return ok(a["adresse"], s, **(dict(appli="ipwebcam", marque="Téléphone, IP Webcam") if a["chemin"] in ("/video", "/shot.jpg", "/photo.jpg") and _ipwebcam(f"{a['schema']}://{_hote(h)}:{port or 80}", nom, secret) else {}))
    dire("Recherche des portes ouvertes de l'appareil"); try_ = [port] if port else []; l = {p for _, p in ouvertes([(x, p) for x in _numeros(h) for p in dict.fromkeys([*try_, 80, 8080, 8081, 4747, 554, 8554, 2020, 8000, 8899, 5000, 443])], 1.5)}
    if not l: raise ErreurCamera("Cet appareil ne répond pas : vérifier son adresse, et qu'il est sur le même réseau que cet ordinateur")
    lien = lambda p: f"{'https' if p == 443 else 'http'}://{_hote(h)}:{p}"
    for lot in ([p for p in try_ if p in l], [p for p in (8080, 8081, 4747, 80, 2020, 8000, 8899, 5000, 443, 554, 8554) if p in l and p not in try_]):  # la porte écrite d'abord, les autres ensuite
        sites = [p for p in lot if p not in (554, 8554)]
        for p in sites:  # un téléphone
            b = lien(p)
            try:
                if p != 4747 and _ipwebcam(b, nom, secret): return ok(b + "/video", "mjpeg", appli="ipwebcam", marque="Téléphone, IP Webcam")
                if p == 4747: dire("Téléphone avec DroidCam"); return ok(b + "/video/force/1920x1080" if _nature(b + "/video/force/1920x1080", nom, secret) else b + "/video", "mjpeg", marque="Téléphone, DroidCam")
            except MotDePasse as e: manque = e
            except ErreurCamera: pass
        if manque: raise manque
        for p in sites:  # la norme des caméras réseau
            if p == 4747: continue
            try: dire("Caméra réseau : lecture de ses réglages"); n = Onvif(h, p, nom, secret, schema="https" if p == 443 else "http").ouvrir(); q = n.profils()
            except MotDePasse: raise
            except ErreurCamera: continue
            for x in q:
                if (f := n.film(x["id"])): return ok(f, "flux", onvif=n.base, profil=x["id"], marque=n.infos())
        for p in lot:
            if (p in try_ or p in (554, 8554)) and (c := chemin_rtsp(h, p, nom, secret, dire)) is not None: return ok(f"rtsp://{_hote(h)}:{p}{c}", "flux")
        for p in sites:
            for c in FILMS:
                dire(f"Film de la caméra, port {p}")
                try: s = _nature(lien(p) + c, nom, secret, 3)
                except MotDePasse: raise
                except ErreurCamera: break
                if s: return ok(lien(p) + c, s)
    raise ErreurCamera("Cet appareil répond, mais ne donne pas d'image : chercher l'adresse du film (RTSP) dans la notice de la caméra")

def _numeros(h):
    try: return list(dict.fromkeys(x[4][0] for x in socket.getaddrinfo(h, None, type=socket.SOCK_STREAM)))[:2]
    except OSError: raise ErreurCamera("Ce nom d'appareil n'existe pas sur le réseau") from None

def _ipwebcam(b, nom, secret):
    try: code, _, o = lire(b + "/status.json", nom, secret, 200_000, 2.5); return code == 200 and b"curvals" in o
    except MotDePasse: raise
    except ErreurCamera: return False

def ajouter(texte, titre="", nom="", secret="", id="", dire=lambda t: None):
    """Essaie l'adresse, puis garde la caméra. Rend (sa fiche, sa première image)."""
    vieille = next((c for c in CONFIG["cameras_reseau"] if c["id"] == id), {}); secret = secret or (vieille.get("secret", "") if nom == vieille.get("nom_utilisateur") else "")
    f, i = essayer(texte, nom, secret, dire); f["nom"] = (titre.strip() or vieille.get("nom") or f["marque"] or f"Caméra {urlsplit(f['adresse']).hostname}")[:40]
    f["id"] = id or next((c["id"] for c in CONFIG["cameras_reseau"] if c["adresse"] == f["adresse"]), "") or uuid.uuid4().hex[:8]; garder(f); return f, i

# ---------- chercher les caméras du réseau ----------
def adresses():
    """Les adresses de cet ordinateur sur ses réseaux."""
    l = set()
    try: l |= {x[4][0] for x in socket.getaddrinfo(socket.gethostname(), None, socket.AF_INET)}
    except OSError: pass
    if sys.platform != "win32":
        import fcntl, struct
        for _, n in socket.if_nameindex():
            with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as s:
                try: l.add(socket.inet_ntoa(fcntl.ioctl(s.fileno(), 0x8915, struct.pack("256s", n[:15].encode()))[20:24]))
                except OSError: pass
    return sorted(a for a in l if not a.startswith("127."))

def appel(attente=3., ou=None):
    """Appelle tout le réseau proche ; les caméras ONVIF et UPnP répondent. Une seule question, sans entrer nulle part : [dict(hote, port, nom, marque)]."""
    m = f'<?xml version="1.0" encoding="utf-8"?><e:Envelope xmlns:e="{S}" xmlns:w="http://schemas.xmlsoap.org/ws/2004/08/addressing" xmlns:d="http://schemas.xmlsoap.org/ws/2005/04/discovery" xmlns:dn="http://www.onvif.org/ver10/network/wsdl"><e:Header><w:MessageID>uuid:{uuid.uuid4()}</w:MessageID><w:To>urn:schemas-xmlsoap-org:ws:2005:04:discovery</w:To><w:Action>http://schemas.xmlsoap.org/ws/2005/04/discovery/Probe</w:Action></e:Header><e:Body><d:Probe><d:Types>dn:NetworkVideoTransmitter</d:Types></d:Probe></e:Body></e:Envelope>'.encode()
    s = selectors.DefaultSelector(); l = []; o = {}
    for a in ou or adresses():
        try: q = socket.socket(socket.AF_INET, socket.SOCK_DGRAM); q.bind((a, 0)); q.setsockopt(socket.IPPROTO_IP, socket.IP_MULTICAST_IF, socket.inet_aton(a)); q.setsockopt(socket.IPPROTO_IP, socket.IP_MULTICAST_TTL, 2); q.setblocking(False); s.register(q, selectors.EVENT_READ); l.append(q)
        except OSError: continue
    fin, prochain = time.time() + attente, 0
    while l and (reste := fin - time.time()) > 0:
        if time.time() > prochain:
            prochain = time.time() + 1.2
            for q in l:
                try: q.sendto(m, ("239.255.255.250", 3702))
                except OSError: pass
        for k, _ in s.select(min(reste, .3)):
            try: d, (h, _) = k.fileobj.recvfrom(65536); r = xml(d)
            except (OSError, ErreurCamera): continue
            u = next((x for x in (r.findtext(".//XAddrs") or "").split() if urlsplit(x).hostname == h), (r.findtext(".//XAddrs") or "").split()[:1]); u = u if isinstance(u, str) else (u or [""])[0]
            t = {a: unquote(b).replace("_", " ") for a, b in re.findall(r"onvif://www\.onvif\.org/(name|hardware)/(\S+)", r.findtext(".//Scopes") or "")}
            try: o[h] = dict(hote=h, port=urlsplit(u).port or 80, nom=(t.get("name") or t.get("hardware") or "Caméra réseau")[:40], marque=(t.get("hardware") or "")[:40])
            except ValueError: continue
    for q in l: q.close()
    s.close(); return list(o.values())

PORTES = (554, 8554, 8080, 8081, 4747, 2020, 8899, 80)
INDICES = re.compile(rb"ip ?cam|webcam|netcam|network camera|hikvision|dahua|axis|reolink|tapo|amcrest|foscam|vivotek|hanwha|uniview|mobotix|basler|droidcam|mjpg|onvif|surveillance|camera|cam\xe9ra|cam\xc3\xa9ra", re.I)

def _reconnaitre(h, p):
    """Est-ce une caméra ? Une seule question polie, sans mot de passe. Rend son nom, ou rien."""
    if p in (554, 8554):
        try: return "Caméra réseau" if _rtsp(h, p, "/", "", "", 2, "OPTIONS") else None
        except (OSError, ValueError): return None
    b = f"http://{h}:{p}"
    try:
        if p == 4747: return "Téléphone, DroidCam" if b"droidcam" in lire(b + "/", limite=20000, attente=2)[2].lower() else None
        if p in (8080, 8081) and _ipwebcam(b, "", ""): return "Téléphone, IP Webcam"
        if p in (2020, 8899): Onvif(h, p).demander(f'<GetSystemDateAndTime xmlns="{D}"/>', attente=2, libre=True); return "Caméra réseau"
        r = demander(b + "/", attente=2)
        try: t = " ".join(str(x) for x in r.headers.values()).encode() + r.read1(20000)
        finally: r.fermer()
        return "Caméra réseau" if INDICES.search(t) else None
    except MotDePasse: return "Téléphone, IP Webcam" if p == 8080 else "Appareil avec mot de passe"
    except (ErreurCamera, OSError, http.client.HTTPException): return None

class Recherche:
    """La recherche demandée par l'admin. La page suit son avancement."""
    def __init__(self): self.encours, self.texte, self.avance, self.trouvees, self.panne = False, "", 0., [], ""; self.verrou = threading.Lock()

    def lancer(self, tout=False, ou=None):
        with self.verrou:
            if self.encours: return
            self.encours, self.texte, self.avance, self.trouvees, self.panne = True, "Appel aux caméras du réseau", .02, [], ""
        threading.Thread(target=self._chercher, args=(tout, ou), daemon=True).start()

    def _voir(self, h, p, nom, **k):
        if not any(x["hote"] == h for x in self.trouvees): self.trouvees = [*self.trouvees, dict(hote=h, port=p, nom=nom, adresse=f"{_hote(h)}:{p}" if p not in (80, 554) else h, deja=any(urlsplit(c["adresse"]).hostname == h for c in CONFIG["cameras_reseau"])) | k]

    def _chercher(self, tout, ou):
        try:
            for c in appel(3, ou): self._voir(c["hote"], c["port"], c["nom"], marque=c["marque"])
            self.avance = .2 if tout else 1.
            if tout:
                moi = set(ou or adresses()); h = [str(x) for r in {ipaddress.ip_network(a + "/24", False) for a in moi if prive(a)} for x in r.hosts() if str(x) not in moi]
                self.texte = "Recherche des téléphones et des autres caméras"; l = ouvertes([(x, p) for x in h for p in PORTES], dire=lambda p: setattr(self, "avance", .2 + .5 * p)); l.sort(key=lambda c: PORTES.index(c[1]))
                from concurrent.futures import ThreadPoolExecutor
                with ThreadPoolExecutor(16) as e:
                    for k, ((x, p), n) in enumerate(zip(l, e.map(lambda c: _reconnaitre(*c), l))): self.avance = .7 + .3 * (k + 1) / len(l); n and self._voir(x, p, n)
        except Exception as e: self.panne = f"Recherche arrêtée : {type(e).__name__}"
        self.encours, self.texte, self.avance = False, "", 1.

    def etat(self): return dict(encours=self.encours, texte=self.texte, avance=round(self.avance, 2), trouvees=self.trouvees, panne=self.panne)

RECHERCHE = Recherche()
