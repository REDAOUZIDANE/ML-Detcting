"""Ce que toutes les caméras industrielles ont en commun. Leur norme (GenICam) décrit chaque fonction : nom, aide, limites, choix.
La station les lit toutes, les montre, garde celles que l'admin change, et les remet à chaque ouverture."""
import os, re, sys, threading, time
import xml.etree.ElementTree as ET
from pathlib import Path
import numpy as np

SORTES = {2: "entier", 3: "oui", 4: "ordre", 5: "nombre", 6: "texte", 9: "choix"}  # numéros de la norme
VIVA = dict(Integer="entier", Float="nombre", Boolean="oui", Command="ordre", String="texte", Enumeration="choix")
JAMAIS = re.compile(r"AcquisitionSt(art|op)|AcquisitionAbort|TLParamsLocked|DeviceReset|DeviceRegisters|DeviceFeaturePersistence|GevCCP|Gev.*(IP|Gateway|SubnetMask)|GevMCP|GevSCP(H|D)|GevHeartbeat|DeviceIndicator|Firmware|FileAccess|FileOp|EventNotification|ParameterSelector|RemoveParameterLimit|Password|Authentic", re.I)  # elles coupent la caméra ou son adresse : la station s'en occupe seule
LARGE = {"Mono16": 16, "Mono14": 14, "Mono12": 12, "Mono12p": 12, "Mono12Packed": 12, "Mono10": 10, "Mono10p": 10, "Mono10Packed": 10}

class Fonction(dict):
    """Une fonction de la caméra : nom, titre, aide, groupe, sorte, valeur, min, max, pas, choix, unite, ecrire, niveau, selon."""

def _v(o, *noms):
    for n in noms:
        try: x = getattr(o, n); return x() if callable(x) else x
        except Exception: pass

class Carte:
    """Les fonctions lues par la bibliothèque officielle de la norme : pypylon (Basler) et les pilotes GenTL des autres marques."""
    def __init__(self, noeuds): self.m = noeuds
    def noeud(self, nom):
        for f in ("GetNode", "get_node"):
            if hasattr(self.m, f):
                try: x = getattr(self.m, f)(nom); return x if x is not None and self.sorte(x) else None
                except Exception: return None
    @staticmethod
    def _n(x): return _v(x, "GetNode") or _v(x, "node")
    def sorte(self, x):
        n = self._n(x); return SORTES.get(int(_v(n, "GetPrincipalInterfaceType", "principal_interface_type") or 0)) if n is not None else None
    def acces(self, x): return int(_v(x, "GetAccessMode", "get_access_mode") or 0)  # 2 écrire, 3 lire, 4 les deux
    def lire(self, x): return x.GetValue() if hasattr(x, "GetValue") else x.value
    def bornes(self, x): return tuple(_v(x, a, b) for a, b in (("GetMin", "min"), ("GetMax", "max"), ("GetInc", "inc")))
    def choix(self, x):
        o = []
        for e in _v(x, "GetEntries") or _v(x, "entries") or ():
            if self.acces(e) >= 2: n = self._n(e); o.append([str(_v(e, "GetSymbolic") or _v(e, "symbolic") or _v(n, "GetName", "name").rsplit("_", 1)[-1]), str(_v(n, "GetDisplayName", "display_name") or "")])
        return o or [[str(s), str(s)] for s in _v(x, "GetSymbolics") or _v(x, "symbolics") or ()]
    def ecrire(self, x, v):
        if self.sorte(x) == "ordre": return x.Execute() if hasattr(x, "Execute") else x.execute()
        if hasattr(x, "SetValue"): x.SetValue(v)
        else: x.value = v
    def selon(self, x): return [_v(self._n(s), "GetName", "name") for s in _v(self._n(x), "GetSelectingFeatures") or _v(self._n(x), "selecting_features") or ()]
    def groupes(self):
        """[(groupe, titre, [fonctions])], un groupe dans un groupe compte à part."""
        r = getattr(self.m, "GetNode", None) or self.m.get_node; o, vus = [], set()
        def descendre(c):
            n = self._n(c); l = []
            for f in _v(c, "GetFeatures") or _v(c, "features") or ():
                k = self._n(f); nom = _v(k, "GetName", "name")
                if nom in vus: continue
                vus.add(nom)
                if int(_v(k, "GetPrincipalInterfaceType", "principal_interface_type") or 0) == 8: descendre(f)
                elif self.sorte(f): l.append((nom, f))
            if l: o.append((_v(n, "GetName", "name"), _v(n, "GetDisplayName", "display_name"), l))
        descendre(r("Root")); return o
    def decrire(self, nom, x, groupe):
        n, s, a = self._n(x), self.sorte(x), self.acces(x)
        if a < 2 or s is None: return None  # cette caméra n'a pas cette fonction, ou pas en ce moment
        f = Fonction(nom=nom, titre=str(_v(n, "GetDisplayName", "display_name") or nom), aide=str(_v(n, "GetToolTip", "tooltip") or _v(n, "GetDescription", "description") or "")[:400], groupe=groupe, sorte=s, ecrire=a in (2, 4), niveau=min(2, int(_v(n, "GetVisibility", "visibility") or 0)), selon=self.selon(x))
        if s != "ordre":
            try: v = self.lire(x)
            except Exception: return None
            f["valeur"] = v if s in ("entier", "nombre", "oui") else str(v)
        if s in ("entier", "nombre"): a, b, p = self.bornes(x); f.update(min=a, max=b, pas=p if s == "entier" else None, unite=str(_v(x, "GetUnit", "unit") or ""))
        if s == "choix": f["choix"] = self.choix(x)
        return f

class CarteViva:
    """Les mêmes, lues par viva-genicam : caméras réseau et USB3 sans le logiciel du fabricant."""
    def __init__(self, cam):
        self.cam, self._selon = cam, {}
        try:  # qui dépend de qui : écrit dans la description de la caméra
            for e in ET.fromstring(cam.xml() if callable(cam.xml) else cam.xml).iter():
                for s in e:
                    if s.tag.rsplit("}", 1)[-1] == "pSelected" and s.text: self._selon.setdefault(s.text.strip(), []).append(e.get("Name"))
        except Exception: pass
    def noeud(self, nom):
        try: s = self.cam.feature_state(nom); return (nom, s) if s.is_implemented and VIVA.get(s.kind) else None
        except Exception: return None
    def sorte(self, x): return VIVA.get(x[1].kind)
    def acces(self, x): return 0 if not x[1].is_available else {"RW": 4, "RO": 3, "WO": 2}.get(x[1].access, 1)
    def lire(self, x): return x[1].value
    def bornes(self, x): r = x[1].range; f = int if self.sorte(x) == "entier" else float; return (f(r.min), f(r.max), r.inc and f(r.inc)) if r else (None, None, None)
    def choix(self, x): return [[e, e] for e in x[1].enum_entries or ()]
    def ecrire(self, x, v):
        n, s = x[0], self.sorte(x); c = self.cam
        {"entier": c.set_integer, "nombre": c.set_float, "oui": c.set_bool, "choix": c.set_enum, "texte": c.set_string, "ordre": lambda n, v: c.execute(n)}[s](n, v)
    def selon(self, x): return self._selon.get(x[0], [])
    def groupes(self):
        o, vus = [], set()
        for g, noms in self.cam.categories().items():
            l = [(n, x) for n in noms if n not in vus and not vus.add(n) and (x := self.noeud(n))]
            if l: o.append((g, re.sub(r"(?<=[a-z])(?=[A-Z])", " ", g), l))
        return o
    def decrire(self, nom, x, groupe):
        s, a = self.sorte(x), self.acces(x)
        if a < 2 or s != "ordre" and x[1].value is None: return None
        try: i = self.cam.node_info(nom)
        except Exception: i = None
        f = Fonction(nom=nom, titre=(i and i.display_name) or re.sub(r"(?<=[a-z])(?=[A-Z])", " ", nom), aide=str((i and (i.tooltip or i.description)) or "")[:400], groupe=groupe, sorte=s, ecrire=a in (2, 4), niveau={"Beginner": 0, "Expert": 1}.get(i and i.visibility, 2 if i and i.visibility else 0), selon=self.selon(x))
        if s != "ordre": f["valeur"] = x[1].value
        if s in ("entier", "nombre"): a, b, p = self.bornes(x); f.update(min=a, max=b, pas=p if s == "entier" else None, unite=x[1].unit or "")
        if s == "choix": f["choix"] = self.choix(x)
        return f

def _tons(bits, courbe=1 / 1.8, _garde={}):
    """10, 12 ou 16 bits vers 8 : la courbe garde les détails dans le sombre et dans les reflets, comme sur une photo."""
    if bits not in _garde: n = 1 << bits; _garde[bits] = np.round(255 * (np.arange(n) / (n - 1)) ** courbe).astype(np.uint8)
    return _garde[bits]

def en_huit(a, bits):
    """Une image de plus de 8 bits, rendue en 8 bits."""
    return a if a.dtype == np.uint8 else _tons(bits)[np.minimum(a, (1 << bits) - 1)]

def sans_reflet(i):
    """Capteur polarisé : quatre pixels voisins regardent sous quatre angles. Un reflet brille sous un angle et s'éteint sous un autre : garder le plus sombre des quatre l'enlève."""
    i = i if i.ndim == 2 else i[..., 1]; h, l = i.shape[0] // 2 * 2, i.shape[1] // 2 * 2; return np.minimum(np.minimum(i[:h:2, :l:2], i[:h:2, 1:l:2]), np.minimum(i[1:h:2, :l:2], i[1:h:2, 1:l:2]))

class Industrielle:
    """À compléter par chaque famille : self.carte, _pause() qui arrête l'acquisition, et NOEUDS, les noms de ses réglages simples."""
    micro, carte = True, None  # pose en microsecondes, gain en décibels
    REPOS = (("AcquisitionMode", "Continuous"), ("TriggerMode", "Off"), ("ExposureAuto", "Off"), ("GainAuto", "Off"), ("BalanceWhiteAuto", "Off"), ("BlackLevelAuto", "Off"))  # réglages fixes : toutes les photos se ressemblent

    def _pause(self): pass
    def _essayer(self, nom, v):
        try:
            if (x := self.carte.noeud(nom)) is None or self.carte.acces(x) not in (2, 4): return False
            self.carte.ecrire(x, v); return True
        except Exception: return False

    def capteur_entier(self):
        """Une autre personne a pu réduire l'image dans la caméra : reprendre tout le capteur, à pleine finesse."""
        for n in ("OffsetX", "OffsetY"): self._essayer(n, 0)
        for n in ("BinningHorizontal", "BinningVertical", "DecimationHorizontal", "DecimationVertical"): self._essayer(n, 1)
        for n in ("Width", "Height"):
            if x := self.carte.noeud(n):
                try: a, b, p = self.carte.bornes(x); b = int(b) - (int(b) - int(a or 0)) % int(p or 1); int(self.carte.lire(x)) == b or self.carte.ecrire(x, b)
                except Exception: pass

    def format_image(self, haute, gris=("Mono8",)):
        """Noir et blanc, 8 bits pour la vitesse, ou la plus grande profondeur. Sinon les couleurs de la caméra."""
        x = self.carte.noeud("PixelFormat")
        if x is None: return
        l = [c[0] for c in self.carte.choix(x)]; voulu = ([f for f in LARGE if f in l and "acked" not in f and not f.endswith("p")] if haute else []) + [f for f in gris if f in l] + [f for f in l if re.fullmatch(r"Bayer\w\w8|RGB8(Packed)?|BGR8(Packed)?", f)]
        try: deja = str(self.carte.lire(x))
        except Exception: deja = ""
        if voulu and deja != voulu[0]: self._essayer("PixelFormat", voulu[0])

    def preparer(self, r):
        """À l'ouverture : tout le capteur, réglages fixes, puis ce que l'admin a choisi."""
        for n, v in self.REPOS: self._essayer(n, v)
        self.capteur_entier(); self.format_image(r.get("profondeur")); self._pose = r.get("fonctions") or {}
        for k, v in self._pose.items():
            try: self._poser(k, v)
            except Exception: pass  # cette caméra ne la connaît plus : le reste continue

    def _poser(self, cle, v):
        """cle : « LineSelector=Line2|LineMode ». Le sélecteur d'abord, puis la fonction."""
        *avant, nom = cle.split("|"); avant = [a.split("=", 1) for a in avant]
        def ecrire():
            for n, x in avant: self.carte.ecrire(self.carte.noeud(n), x)
            x = self.carte.noeud(nom)
            if x is None: raise KeyError(nom)
            s = self.carte.sorte(x); a, b, p = self.carte.bornes(x) if s in ("entier", "nombre") else (None, None, None)
            if s in ("entier", "nombre"): q = float(v); q = min(max(q, a), b) if a is not None else q; q = int(a or 0) + round((q - (a or 0)) / (p or 1)) * int(p or 1) if s == "entier" else q
            else: q = bool(v) if s == "oui" else str(v)
            if self.carte.acces(x) not in (2, 4): raise PermissionError(nom)
            self.carte.ecrire(x, q)
        try: ecrire()
        except Exception: self._pause(); ecrire()  # verrouillée pendant la prise d'images : arrêter, changer, repartir

    def origine(self):
        """Reprend les réglages d'usine de la caméra, puis ceux de la station."""
        self._pause(); self._essayer("UserSetSelector", "Default"); self._essayer("UserSetLoad", None); self.preparer({})

    # ---------- pour la page ----------
    def fonctions(self):
        """Tout ce que cette caméra sait faire, rangé comme le fabricant l'a voulu."""
        o = []
        for _, titre, l in self.carte.groupes():
            for nom, x in l:
                if JAMAIS.search(nom): continue
                try: f = self.carte.decrire(nom, x, titre)
                except Exception: f = None
                if f and (f["ecrire"] or f["sorte"] != "ordre"): f["cle"] = self._cle(f); f["choisie"] = f["cle"] in getattr(self, "_pose", {}); o.append(f)
        return o

    def _cle(self, f):
        o = []
        for s in f["selon"]:
            try: x = self.carte.noeud(s); v = self.carte.lire(x) if x is not None and self.carte.sorte(x) in ("choix", "entier") else None
            except Exception: v = None
            if v is not None: o.append(f"{s}={v}")
        return "|".join([*o, f["nom"]])

    def fonction(self, nom, v):
        """Change une fonction. Rend (sa clé pour la garder, ou None si elle ne se garde pas ; ce que la caméra a vraiment pris)."""
        x = self.carte.noeud(nom) if not JAMAIS.search(nom) else None
        if x is None: raise ValueError("Cette caméra n'a pas cette fonction")
        s = self.carte.sorte(x)
        if s == "ordre": self.carte.ecrire(x, None); return None, None
        cle = self._cle(dict(nom=nom, selon=self.carte.selon(x))); self._poser(cle, v); x = self.carte.noeud(nom); pris = self.carte.lire(x); pris = pris if s in ("entier", "nombre", "oui") else str(pris)
        if nom.endswith("Selector"): return None, pris  # un sélecteur choisit seulement ce qu'on regarde
        self._pose = {**getattr(self, "_pose", {}), cle: pris}; return cle, pris

    def resume(self):
        """Ce que cette caméra sait faire, en quelques mots : [(nom, réponse)]."""
        c, o = self.carte, []; lit = lambda n: (x := c.noeud(n)) is not None and c.acces(x) in (3, 4) and c.lire(x)
        def bornes(n): x = c.noeud(n); return c.bornes(x) if x is not None and c.acces(x) >= 3 else (None, None, None)
        vrai = lambda x: x if float(x or 0) else 1 / 0  # une caméra qui répond zéro ne sait pas répondre
        for f in (lambda: ("Capteur", f"{int(bornes('Width')[1])} × {int(bornes('Height')[1])}"), lambda: ("Couleurs", "oui" if any(re.match("Bayer|RGB|BGR|YUV|YCbCr", e[0]) for e in c.choix(c.noeud("PixelFormat"))) else "noir et blanc"),
                  lambda: ("Profondeur", f"{max([LARGE.get(e[0], 8) for e in c.choix(c.noeud('PixelFormat'))])} bits"), lambda: ("Vitesse", f"{float(vrai(bornes('AcquisitionFrameRate')[1] or lit('ResultingFrameRate'))):.0f} images par seconde au maximum"),
                  lambda: ("Pose", f"{float(bornes('ExposureTime')[0]):.0f} µs à {float(bornes('ExposureTime')[1]) / 1000:.0f} ms"), lambda: ("Déclenchement", ", ".join(dict.fromkeys(e[1] or e[0] for e in c.choix(c.noeud("TriggerSource"))))[:80]), lambda: ("Température", f"{float(vrai(lit('DeviceTemperature'))):.0f} °C")):
            try: x = f(); x[1] and o.append(x)
            except Exception: pass
        return o

# ---------- pilotes GenTL des fabricants ----------
def fichiers_gentl():
    """Les pilotes (.cti) installés par les logiciels des fabricants : Hikrobot, IDS, Allied Vision, FLIR, Daheng, Baumer, cartes d'acquisition... Relus dans Windows : un logiciel installé à l'instant compte déjà."""
    l = [os.environ.get("GENICAM_GENTL64_PATH", "")]
    if sys.platform == "win32":
        import winreg
        for r, k in ((winreg.HKEY_LOCAL_MACHINE, r"SYSTEM\CurrentControlSet\Control\Session Manager\Environment"), (winreg.HKEY_CURRENT_USER, "Environment")):
            try:
                with winreg.OpenKey(r, k) as h: l.append(os.path.expandvars(winreg.QueryValueEx(h, "GENICAM_GENTL64_PATH")[0]))
            except OSError: pass
    o = []
    for d in dict.fromkeys(x.strip().strip('"') for v in l for x in v.split(os.pathsep) if x.strip()):
        try: o += sorted(Path(d).glob("*.cti"))
        except OSError: pass
    vus = {}; [vus.setdefault(os.path.normcase(str(f)), f) for f in o]; return list(vus.values())
