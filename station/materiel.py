"""Détection automatique du matériel : caméras, écrans et clés USB branchés à l'ordinateur.
Au démarrage et ensuite, une caméra branchée est choisie toute seule. Si elle disparaît, la station attend son retour :
elle ne passe JAMAIS toute seule en simulation."""
import collections, os, string, sys, threading, time
from pathlib import Path
import base as B
from base import CONFIG
from camera import Basler, GenICam, GenTL, USB
import reseau  # ajoute les caméras du réseau et les téléphones

INTEGREE = ("integrated", "intégrée", "integree", "built-in", "facetime")

def cameras():
    """Tout ce qui est branché, par câble ou par le réseau. Une caméra vue par deux pilotes compte une fois : Basler, puis le pilote de son fabricant, puis la norme."""
    l = [dict(type="basler", id=c["id"], nom="Basler " + c["nom"].removeprefix("Basler").strip()) for c in Basler.lister()]
    for t, p in (("gentl", GenTL), ("genicam", GenICam)): l += [dict(type=t, id=c["id"], nom=c["nom"]) for c in p.lister() if c["id"] not in {x["id"] for x in l}]
    return l + [dict(type="usb", id=c["id"], nom=c["nom"]) for c in USB.lister()] + [dict(type="reseau", id=c["id"], nom=c["nom"]) for c in CONFIG["cameras_reseau"]]

def rang(c):
    """Une caméra industrielle passe avant une caméra USB ou réseau, puis la caméra du portable."""
    return 3 if c["type"] in ("basler", "gentl", "genicam") else 1 if any(x in c.get("nom", "").lower() for x in INTEGREE) else 2

def ecrans():
    """Nombre d'écrans branchés (0 = inconnu)."""
    try:
        if sys.platform == "win32":
            import ctypes
            return ctypes.windll.user32.GetSystemMetrics(80)
        return sum(f.read_text().strip() == "connected" for f in Path("/sys/class/drm").glob("card*-*/status"))
    except (OSError, AttributeError):
        return 0

def cles_usb():
    try:
        if sys.platform == "win32":
            import ctypes
            return [f"{x}:\\" for x in string.ascii_uppercase if ctypes.windll.kernel32.GetDriveTypeW(f"{x}:\\") == 2 and os.path.isdir(f"{x}:\\")]
        return [str(d) for racine in ("/media", "/run/media") for d in Path(racine).glob("*/*") if d.is_dir()]
    except (OSError, AttributeError):
        return []

def interdite():
    """Windows interdit la caméra aux programmes : réglage de confidentialité."""
    if sys.platform != "win32": return False
    import winreg; c = r"Software\Microsoft\Windows\CurrentVersion\CapabilityAccessManager\ConsentStore\webcam"
    for r, k in ((winreg.HKEY_LOCAL_MACHINE, c), (winreg.HKEY_CURRENT_USER, c), (winreg.HKEY_CURRENT_USER, c + r"\NonPackaged")):
        try:
            with winreg.OpenKey(r, k) as h:
                if winreg.QueryValueEx(h, "Value")[0] == "Deny": return True
        except OSError: pass  # ce Windows n'a pas ce réglage
    return False

def perdues():
    """Les caméras que Windows connaît mais ne voit plus : {nom: désactivée à la main ?}. Un portable coupe la sienne avec un interrupteur ou une touche."""
    if sys.platform != "win32": return {}
    import ctypes, winreg; w = ctypes.windll.cfgmgr32; o = {}; nombre = ctypes.c_ulong
    for classe in ("{ca3e7ab9-b4c3-4ae6-8251-579ef933890f}", "{6bdd1fc6-810f-11d0-bec7-08002be2092f}"):  # caméras, puis appareils photo et scanners
        n = nombre()
        if w.CM_Get_Device_ID_List_SizeW(ctypes.byref(n), classe, 0x200) or not n.value: continue
        t = ctypes.create_unicode_buffer(n.value)
        if w.CM_Get_Device_ID_ListW(classe, t, n, 0x200): continue
        for x in filter(None, t[:].split("\0")):
            d, e, p = nombre(), nombre(), nombre(); absente = w.CM_Locate_DevNodeW(ctypes.byref(d), x, 0) != 0
            if not absente and (w.CM_Get_DevNode_Status(ctypes.byref(e), ctypes.byref(p), d, 0) or not p.value): continue  # elle marche
            try:
                with winreg.OpenKey(winreg.HKEY_LOCAL_MACHINE, "SYSTEM\\CurrentControlSet\\Enum\\" + x) as h: nom = winreg.QueryValueEx(h, "FriendlyName")[0]
            except OSError: continue
            if any(k in nom.lower() for k in ("cam", "video", "vidéo")): o[nom] = not absente and p.value == 22  # un scanner ou une imprimante n'est pas une caméra
    return o

def pourquoi():
    """Aucune caméra : dire pourquoi, et quoi faire."""
    if interdite(): return "Windows interdit la caméra aux programmes : Paramètres, Confidentialité et sécurité, Caméra, puis tout autoriser."
    l = perdues(); portable = [n for n in l if any(x in n.lower() for x in INTEGREE)]
    if not l: return ""
    nom = (portable or list(l))[0]
    if l[nom]: return f"{nom} est désactivée dans Windows : Gestionnaire de périphériques, Caméras, clic droit, Activer."
    return f"La caméra du portable ({nom}) est coupée : la rallumer avec son petit interrupteur, sur le côté, ou sa touche du clavier. Si elle ne revient pas, redémarrer l'ordinateur." if portable else f"{nom} ne répond plus : la débrancher, puis la rebrancher."

class Materiel:
    def __init__(self, travail, periode=3):
        self.t, self.cameras, self.ecrans, self.cles, self.absente = travail, None, 0, [], ""
        self.evenements, self.n = collections.deque(maxlen=20), 0
        if periode:
            threading.Thread(target=self._veiller, args=(periode,), daemon=True).start()

    def _veiller(self, periode):
        while True:
            try:
                self.regarder()
            except Exception as e:
                self.t.dire(f"Détection du matériel impossible : {type(e).__name__}")
                time.sleep(30)
            time.sleep(periode)

    def dire(self, texte, type="info"):
        self.n += 1; self.evenements.append(dict(n=self.n, texte=texte, type=type)); self.t.dire(texte)

    @staticmethod
    def utilisee(c):
        return c["type"] == CONFIG["camera"] and CONFIG["camera_id"] in ("", c["id"])

    def regarder(self):
        """Compare avec le dernier passage : ce qui vient d'arriver, ce qui est parti."""
        if not self.t.libre:
            return  # ne rien déranger pendant un contrôle
        l, e, k = cameras(), ecrans(), cles_usb(); avant = self.cameras; self.absente = "" if l else pourquoi()
        if avant is None:  # premier passage : on cherche une vraie caméra
            self.cameras, self.ecrans, self.cles = l, e, k
            if l and CONFIG["camera"] == "simulation" and CONFIG["camera_auto"]:
                c = max(l, key=rang)
                if self.choisir(c): self.dire(f"{c['nom']} trouvée et choisie automatiquement", "bon")
            return
        cle = lambda c: (c["type"], c["id"])
        parties = [c for c in avant if cle(c) not in map(cle, l)]; arrivees = [c for c in l if cle(c) not in map(cle, avant)]
        self.cameras = l
        for c in parties:
            if self.utilisee(c):
                self.t.camera.fermer(); self.t.camera.etat, self.t.camera.message = "absente", f"{c['nom']} débranchée : vérifier le câble"
            self.dire(f"{c['nom']} débranchée", "alerte" if self.utilisee(c) else "info")
        for c in sorted(arrivees, key=rang, reverse=True):
            if self.utilisee(c):
                self.t.camera.etat, self.t.camera.message = "repos", ""; self.dire(f"{c['nom']} rebranchée, prête", "bon")
            elif CONFIG["camera_auto"] and self._meilleure(c) and self.choisir(c):
                self.dire(f"{c['nom']} détectée et choisie automatiquement", "bon")
            else:
                self.dire(f"{c['nom']} détectée")
        if e != self.ecrans:
            self.dire(f"{e} écran{'s' * (e > 1)} branché{'s' * (e > 1)}"); self.ecrans = e
        for x in set(k) - set(self.cles): self.dire(f"Clé USB détectée : {x}")
        self.cles = k

    def _meilleure(self, c):
        if CONFIG["camera"] == "simulation": return True
        if CONFIG["camera"] in ("telephone", "reseau"): return False  # choix fait à la main
        actuelle = next((x for x in self.cameras if self.utilisee(x)), None)
        r = rang(actuelle) if actuelle else 3 if CONFIG["camera"] in ("basler", "gentl", "genicam") else 1
        return rang(c) > r or (actuelle is None and rang(c) == r)

    def choisir(self, c):
        """Change de caméra seulement si aucun travail n'est en cours."""
        with self.t._verrou:
            if self.t.nom: return False
            B.regler(dict(camera=c["type"], camera_id=c["id"])); self.t.camera.fermer()
            self.t.camera.etat, self.t.camera.message, self.t.ecran = "repos", "", dict(phase="attente")
        return True

    def etat(self):
        l = [c | dict(utilisee=self.utilisee(c)) for c in self.cameras or []]
        proposer = None
        if CONFIG["camera"] != "telephone" and not any(c["utilisee"] for c in l) and l:
            proposer = max(l, key=rang)
        nom = next((c["nom"] for c in l if c["utilisee"]), None)
        return dict(pret=self.cameras is not None, cameras=l, nom=nom, proposer=proposer, ecrans=self.ecrans, cles=self.cles, evenements=list(self.evenements)[-5:])
