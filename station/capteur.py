"""Ce que sait vraiment faire une caméra USB : ses tailles d'image et ses réglages, demandés à son pilote (DirectShow sous Windows, V4L2 sous Linux).
Rien n'est deviné, et aucune image n'est prise : le voyant de la caméra reste éteint. Si le pilote ne répond pas, tout est vide et la station se débrouille sans."""
import contextlib, ctypes, struct, sys, time, uuid

WINDOWS = sys.platform == "win32"
LISIBLES = ("MJPG", "YUY2", "YUYV", "UYVY", "NV12", "I420", "YU12", "YV12", "RGB3", "RGB4", "BGR3", "GREY", "Y800", "Y16")  # formats que la station sait lire ; H264 et HEVC effacent les petits détails
NETS = tuple(x for x in LISIBLES if x != "MJPG")  # sans compression
SCINTILLE = {0: "Aucun", 1: "50 Hz (Europe, Afrique)", 2: "60 Hz (Amérique)", 3: "Automatique"}
CHOIX = dict(scintillement=SCINTILLE, priorite={0: "Image fluide", 1: "Image claire"}, hdr={0: "Non", 1: "Oui", 2: "Automatique"}, stabilisation={0: "Non", 1: "Oui"}, torche={0: "Éteinte", 1: "Allumée"})

def secteur():
    """La lumière des lampes tremble avec le courant électrique : 60 fois par seconde en Amérique, 50 fois ailleurs."""
    return 2 if time.timezone >= 3 * 3600 else 1

def meilleure(l, mini=10):
    """La plus grande image qui reste fluide. À taille égale : sans compression si elle va assez vite, car la compression efface les défauts minuscules."""
    l = [t for t in l if t["format"] in LISIBLES]; bons = [t for t in l if t["ips"] >= mini] or l
    if not bons: return None
    aire = lambda t: t["largeur"] * t["hauteur"]; bons = [t for t in bons if aire(t) == max(map(aire, bons))]; return max([t for t in bons if t["format"] in NETS and t["ips"] >= 15] or [t for t in bons if t["format"] == "MJPG"] or bons, key=lambda t: (t["ips"], -LISIBLES.index(t["format"])))

def ranger(l):
    """Une ligne par taille et par format, la plus grande d'abord."""
    o = {}
    for t in l:
        k = (t["largeur"], t["hauteur"], t["format"])
        if t["largeur"] >= 160 and t["hauteur"] >= 120 and t["ips"] > (o[k]["ips"] if k in o else 0): o[k] = t | dict(ips=round(t["ips"], 1))
    return sorted(o.values(), key=lambda t: (-t["largeur"] * t["hauteur"], -t["ips"]))

# ---------- Windows ----------
if WINDOWS:
    _g = lambda s: (ctypes.c_byte * 16).from_buffer_copy(uuid.UUID(s).bytes_le)
    ENUMERATEUR, CATEGORIE, I_CREER = _g("62BE5D10-60EB-11d0-BD3B-00A0C911CE86"), _g("860BB310-5D01-11d0-BD3B-00A0C911CE86"), _g("29840822-5B84-11D0-BD3B-00A0C911CE86")
    I_SAC, I_FILTRE, I_FLUX = _g("55272A00-42CB-11CE-8135-00AA004BB851"), _g("56a86895-0ad4-11ce-b03a-0020af0ba770"), _g("C6E13340-30AC-11d0-A18C-00A0C9118956")
    I_IMAGE, I_CAMERA, I_KS, ETENDU = _g("C6E13360-30AC-11d0-A18C-00A0C9118956"), _g("C6E13370-30AC-11d0-A18C-00A0C9118956"), _g("28F54685-06FD-11D2-B27A-00A0C9223196"), _g("1CB79112-C0D2-4213-9CA6-CD4FDB927972")
    VUE_1, VUE_2 = uuid.UUID("05589f80-c356-11ce-bf01-00aa0055595a").bytes_le, uuid.UUID("f72a76A0-eb0a-11d0-ace4-0000c0cc16ba").bytes_le
    CODE = uuid.UUID("00000000-0000-0010-8000-00aa00389b71").bytes_le[4:]; RVB = {uuid.UUID(f"e436eb7{x}-524f-11ce-9f53-0020af0ba770").bytes_le: n for x, n in (("d", "RGB3"), ("e", "RGB4"))}
    _p, _l, _r = ctypes.c_void_p, ctypes.c_long, ctypes.byref

    class _Media(ctypes.Structure):
        _fields_ = [("genre", ctypes.c_ubyte * 16), ("sorte", ctypes.c_ubyte * 16), ("a", ctypes.c_int), ("b", ctypes.c_int), ("c", ctypes.c_ulong), ("forme", ctypes.c_ubyte * 16), ("objet", _p), ("n", ctypes.c_ulong), ("octets", _p)]

    def _appel(p, n, *a):
        """La fonction numéro n de l'objet Windows p. Rend son code : 0 ou plus quand elle a marché."""
        t = [_p if x is None or isinstance(x, (_p, ctypes.Array)) or type(x).__name__ == "CArgObject" else type(x) for x in a]
        return ctypes.WINFUNCTYPE(ctypes.c_long, *t)(n, "x")(p, *a)

    class _Filtre:
        """La caméra, vue par Windows. À utiliser avec « with » : tout est rendu à la sortie."""
        def __init__(self, c): self.c, self.objets, self.com = c, [], False
        def __enter__(self):
            self.com = ctypes.windll.ole32.CoInitializeEx(None, 0) in (0, 1)
            try:
                creer = self._neuf(lambda q: ctypes.windll.ole32.CoCreateInstance(ENUMERATEUR, None, 1, I_CREER, q)); liste = self._neuf(lambda q: _appel(creer, 3, CATEGORIE, q, ctypes.c_ulong(0))) if creer else None
                while liste is not None:
                    m = self._neuf(lambda q: 0 if _appel(liste, 3, ctypes.c_ulong(1), q, None) == 0 else -1)
                    if m is None: break
                    sac = self._neuf(lambda q: _appel(m, 9, None, None, I_SAC, q)); chemin, nom = (self._texte(sac, x) for x in ("DevicePath", "FriendlyName"))
                    if (chemin or "").lower() == (self.c.get("chemin") or "").lower() and (chemin or nom == self.c.get("nom")): self.filtre = self._neuf(lambda q: _appel(m, 8, None, None, I_FILTRE, q)); break
                if getattr(self, "filtre", None) is None: raise OSError("caméra introuvable")
                return self
            except BaseException: self.__exit__(); raise
        def __exit__(self, *_):
            for p in reversed(self.objets): _appel(p, 2)
            self.objets.clear()
            if self.com: ctypes.windll.ole32.CoUninitialize(); self.com = False

        def _neuf(self, f):
            p = _p()
            if f(_r(p)) < 0 or not p.value: return None
            self.objets.append(p); return p
        def _texte(self, sac, cle):
            if sac is None: return None
            v = (ctypes.c_ubyte * 24)()
            if _appel(sac, 3, ctypes.c_wchar_p(cle), _r(v), None) < 0: return None
            try: return ctypes.wstring_at(struct.unpack_from("<Q" if ctypes.sizeof(_p) == 8 else "<I", v, 8)[0]) if struct.unpack_from("<H", v)[0] == 8 else None
            finally: ctypes.windll.oleaut32.VariantClear(_r(v))
        def pour(self, i): return self._neuf(lambda q: _appel(self.filtre, 0, i, q))

        def tailles(self):
            o, sorties = [], self._neuf(lambda q: _appel(self.filtre, 10, q))
            while sorties is not None and not o:
                s = self._neuf(lambda q: 0 if _appel(sorties, 3, ctypes.c_ulong(1), q, None) == 0 else -1)
                if s is None: break
                sens = ctypes.c_int()
                if _appel(s, 9, _r(sens)) < 0 or sens.value != 1: continue
                f = self._neuf(lambda q: _appel(s, 0, I_FLUX, q)); n, t = ctypes.c_int(), ctypes.c_int()
                if f is None or _appel(f, 5, _r(n), _r(t)) < 0: continue
                for k in range(n.value):
                    m, caps = _p(), ctypes.create_string_buffer(max(128, t.value))
                    if _appel(f, 6, ctypes.c_int(k), _r(m), caps) < 0 or not m.value: continue
                    x = ctypes.cast(m, ctypes.POINTER(_Media)).contents; forme, sorte = bytes(x.forme), bytes(x.sorte); b = ctypes.string_at(x.octets, x.n) if x.octets else b""
                    d = 48 if forme == VUE_1 else 72 if forme == VUE_2 else 0
                    if d and len(b) >= d + 12:
                        l, h = struct.unpack_from("<ii", b, d + 4); pas = [v for v in (struct.unpack_from("<q", b, 40)[0], struct.unpack_from("<q", caps.raw, 104)[0] if t.value >= 128 else 0) if v > 0]
                        code = RVB.get(sorte) or (sorte[:4].decode("ascii", "replace") if sorte[4:] == CODE else ""); o.append(dict(largeur=l, hauteur=abs(h), ips=1e7 / min(pas) if pas else 0., format={"L8  ": "GREY", "Y8  ": "GREY", "Y16 ": "Y16"}.get(code, code)))
                    if x.objet: _appel(_p(x.objet), 2)
                    if x.octets: ctypes.windll.ole32.CoTaskMemFree(_p(x.octets))
                    ctypes.windll.ole32.CoTaskMemFree(m)
            return ranger(o)

        # réglage -> (famille, numéro)
        REGLAGES = dict(exposition=("c", 4), focus=("c", 6), zoom_optique=("c", 3), panoramique=("c", 0), inclinaison=("c", 1), roulis=("c", 2), iris=("c", 5), luminosite=("i", 0), contraste=("i", 1), teinte=("i", 2), saturation=("i", 3), nettete=("i", 4), gamma=("i", 5), blancs=("i", 7), contrejour=("i", 8), gain=("i", 9), scintillement=("ks", 13), priorite=("ks", 19), hdr=("e", 30), stabilisation=("e", 27), torche=("e", 8))
        EFFETS = {40: ("regard corrigé", 0), 41: ("arrière-plan flou", 0), 43: ("cadrage automatique", 0), 37: ("lissage du bruit", 2)}  # ils changent l'image : la valeur qui les coupe

        def _famille(self, f):
            if not hasattr(self, "_f"): self._f = {}
            if f not in self._f: self._f[f] = self.pour(dict(c=I_CAMERA, i=I_IMAGE).get(f, I_KS))
            return self._f[f]
        def _ks(self, n, quoi, valeur=0):
            """Réglage que Windows ne montre qu'à travers le pilote : fréquence du secteur (image), priorité à la vitesse (caméra)."""
            k = self._famille("ks"); b = ctypes.create_string_buffer(bytes(I_IMAGE if n == 13 else I_CAMERA) + struct.pack("<IIiII", n, quoi, valeur, 2, 0), 40); lus = ctypes.c_ulong()
            return struct.unpack_from("<i", b, 24)[0] if k is not None and _appel(k, 3, b, ctypes.c_ulong(40), b, ctypes.c_ulong(40), _r(lus)) >= 0 else None
        def _etendu(self, n, valeur=None):
            """Fonctions récentes de Windows : HDR, torche, effets. Rend (valeur, ce que la caméra sait faire), ou rien."""
            k = self._famille("ks"); p = ctypes.create_string_buffer(bytes(ETENDU) + struct.pack("<II", n, 1 if valeur is None else 2), 24); d = ctypes.create_string_buffer(struct.pack("<IIIIQQQ", 1, 0xFFFFFFFF, 40, 0, valeur or 0, 0, 0), 40); lus = ctypes.c_ulong()
            return struct.unpack_from("<QQ", d, 16) if k is not None and _appel(k, 3, p, ctypes.c_ulong(24), d, ctypes.c_ulong(40), _r(lus)) >= 0 else None

        def lire(self):
            """Les réglages que cette caméra a vraiment, avec leurs vraies limites."""
            o = {}
            for k, (f, n) in self.REGLAGES.items():
                p = self._famille(f)
                if p is None: continue
                if f in "ci":
                    a, b, pas, d, sait, v, etat = (_l() for _ in range(7))
                    if _appel(p, 3, _l(n), _r(a), _r(b), _r(pas), _r(d), _r(sait)) < 0 or a.value >= b.value: continue
                    if _appel(p, 5, _l(n), _r(v), _r(etat)) < 0: v.value, etat.value = d.value, 2
                    if not sait.value & 2 and not sait.value & 1: continue
                    o[k] = dict(valeur=v.value, min=a.value, max=b.value, pas=max(1, pas.value), defaut=d.value, auto=bool(sait.value & 1), automatique=bool(etat.value & 1))
                elif f == "ks":
                    if (v := self._ks(n, 1)) is not None: o[k] = dict(valeur=v, min=0, max=3 if n == 13 else 1, pas=1, defaut=v, auto=False, automatique=False)
                elif (v := self._etendu(n)) and v[1]: o[k] = dict(valeur=int(v[0] if k == "hdr" else bool(v[0] & 1)), min=0, max=2 if k == "hdr" else 1, pas=1, defaut=0, auto=False, automatique=False)
            return {k: v | (dict(choix={str(a): b for a, b in CHOIX[k].items() if a <= v["max"]}) if k in CHOIX else {}) for k, v in o.items()}

        def ecrire(self, k, v):
            """v : une valeur, ou None pour l'automatique."""
            f, n = self.REGLAGES[k]; p = self._famille(f)
            if p is None: return False
            if f in "ci": return _appel(p, 4, _l(n), _l(int(v or 0)), _l(1 if v is None else 2)) >= 0
            if f == "ks": return v is not None and self._ks(n, 2, int(v)) is not None
            return v is not None and self._etendu(n, int(v)) is not None

        def naturel(self):
            """Coupe les effets qui retouchent l'image (visage, arrière-plan, bruit) : ils effacent ou inventent des détails. Rend ceux qui étaient allumés."""
            o = []
            for n, (nom, coupe) in self.EFFETS.items():
                if (v := self._etendu(n)) and v[0] != coupe and (v[1] & coupe or not coupe) and self._etendu(n, coupe) is not None: o.append(nom)
            return o

# ---------- Linux ----------
class _Video:
    """La caméra, vue par Linux. À utiliser avec « with »."""
    CAPACITES, FORMATS, TAILLES, VITESSES, LIRE, ECRIRE, REGLAGE, MENU = 0x80685600, 0xC0405602, 0xC02C564A, 0xC034564B, 0xC008561B, 0xC008561C, 0xC0445624, 0xC02C5625
    I, K = 0x980900, 0x9A0900
    # réglage -> (numéro, numéro de son automatique, valeur « automatique », valeur « à la main »)
    REGLAGES = dict(exposition=(K + 2, K + 1, 3, 1), focus=(K + 10, K + 12, 1, 0), zoom_optique=(K + 13,), panoramique=(K + 8,), inclinaison=(K + 9,), iris=(K + 17,), luminosite=(I,), contraste=(I + 1,), teinte=(I + 3,), saturation=(I + 2,), nettete=(I + 27,), gamma=(I + 16,), blancs=(I + 26, I + 12, 1, 0), contrejour=(I + 28,), gain=(I + 19, I + 18, 1, 0), scintillement=(I + 24,), priorite=(K + 3,), hdr=(K + 21,), stabilisation=(K + 22,))
    def __init__(self, c): self.c, self.f = c, None
    def __enter__(self): import os; self.f = os.open(f"/dev/video{self.c['index']}", os.O_RDWR | os.O_NONBLOCK); return self
    def __exit__(self, *_):
        import os
        if self.f is not None: os.close(self.f); self.f = None

    def _io(self, code, b):
        import fcntl
        try: fcntl.ioctl(self.f, code, b, True); return b
        except OSError: return None

    def filme(self):
        """Vrai pour une caméra. Une webcam crée aussi une deuxième entrée, sans image."""
        b = self._io(self.CAPACITES, bytearray(104)); return bool(b and (struct.unpack_from("<I", b, 88)[0] or struct.unpack_from("<I", b, 84)[0]) & 0x1001)

    def tailles(self):
        o = []
        for k in range(64):
            f = bytearray(64); struct.pack_into("<II", f, 0, k, 1)
            if self._io(self.FORMATS, f) is None: break
            code = bytes(f[44:48]); nom = {"YUYV": "YUY2", "YU12": "I420", "Y16 ": "Y16"}.get(x := code.decode("ascii", "replace"), x)
            for j in range(256):
                t = bytearray(44); struct.pack_into("<I4s", t, 0, j, code)
                if self._io(self.TAILLES, t) is None: break
                sorte = struct.unpack_from("<I", t, 8)[0]
                if sorte == 1: choix = [struct.unpack_from("<II", t, 12)]
                else:  # la caméra accepte toutes les tailles entre deux limites
                    a, b, p, c, d, q = struct.unpack_from("<6I", t, 12); choix = [(l, h) for l, h in ((b, d), (3840, 2160), (2592, 1944), (1920, 1080), (1280, 720), (640, 480)) if a <= l <= b and c <= h <= d and (l - a) % max(1, p) == 0 and (h - c) % max(1, q) == 0]
                for l, h in dict.fromkeys(choix): o.append(dict(largeur=l, hauteur=h, ips=self._vitesse(code, l, h), format=nom))
                if sorte != 1: break
        return ranger(o)
    def _vitesse(self, code, l, h):
        v = [0.]
        for k in range(64):
            b = bytearray(52); struct.pack_into("<I4sII", b, 0, k, code, l, h)
            if self._io(self.VITESSES, b) is None: break
            n, d = struct.unpack_from("<II", b, 20); v.append(d / n if n else 0)
            if struct.unpack_from("<I", b, 16)[0] != 1: break
        return max(v) or 1.  # vitesse inconnue

    def _un(self, n):
        b = bytearray(68); struct.pack_into("<I", b, 0, n)
        if not n or self._io(self.REGLAGE, b) is None: return None
        a, c, pas, d, e = struct.unpack_from("<iiiiI", b, 40); return None if e & 1 or a >= c else dict(sorte=struct.unpack_from("<I", b, 4)[0], min=a, max=c, pas=max(1, pas), defaut=d, fige=bool(e & 4))
    def _valeur(self, n):
        b = bytearray(8); struct.pack_into("<I", b, 0, n); return struct.unpack_from("<i", b, 4)[0] if self._io(self.LIRE, b) is not None else None
    def _mettre(self, n, v): b = bytearray(8); struct.pack_into("<Ii", b, 0, n, int(v)); return self._io(self.ECRIRE, b) is not None
    def _menu(self, n, a, b):
        o = {}
        for k in range(a, min(b, a + 32) + 1):
            m = bytearray(44); struct.pack_into("<II", m, 0, n, k)
            if self._io(self.MENU, m) is not None: o[str(k)] = bytes(m[8:40]).split(b"\0")[0].decode("utf-8", "replace")
        return o

    def lire(self):
        o = {}
        for k, (n, *auto) in self.REGLAGES.items():
            r = self._un(n)
            if r is None or r["fige"]: continue
            sait = bool(auto and self._un(auto[0])); etat = self._valeur(auto[0]) if sait else None; v = self._valeur(n); o[k] = dict(valeur=r["defaut"] if v is None else v, min=r["min"], max=r["max"], pas=r["pas"], defaut=r["defaut"], auto=sait, automatique=sait and etat != auto[2])
            if r["sorte"] == 3 or k in CHOIX: o[k]["choix"] = {a: CHOIX.get(k, {}).get(int(a), b) for a, b in (self._menu(n, r["min"], r["max"]) if r["sorte"] == 3 else {str(a): b for a, b in CHOIX[k].items() if r["min"] <= a <= r["max"]}).items()}
        return o

    def ecrire(self, k, v):
        n, *auto = self.REGLAGES[k]
        if auto and (r := self._un(auto[0])):
            if v is None: return self._mettre(auto[0], auto[1] if r["min"] <= auto[1] <= r["max"] and (r["sorte"] != 3 or str(auto[1]) in self._menu(auto[0], r["min"], r["max"])) else 0)
            self._mettre(auto[0], auto[2])
        return v is not None and self._mettre(n, v)

    def naturel(self): return []

# ---------- pour la station ----------
def ouvrir(c): return (_Filtre if WINDOWS else _Video)(c)

def tailles(c):
    """Les tailles d'image de cette caméra, la plus grande d'abord : [{largeur, hauteur, ips, format}]. Vide : son pilote ne le dit pas."""
    with contextlib.suppress(OSError, ValueError, AttributeError):
        with ouvrir(c) as f: return f.tailles()
    return []

def filme(index):
    """Linux : cette entrée vidéo donne-t-elle des images ?"""
    try:
        with _Video(dict(index=index)) as f: return f.filme()
    except OSError: return True  # occupée, ou pas le droit : la garder dans la liste
