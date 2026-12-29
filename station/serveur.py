"""Serveur web : pages, comptes et commandes. Par défaut il écoute seulement cet ordinateur."""
import csv, html, io, json, re, socket, string, threading, time
from datetime import date, datetime, timedelta
from pathlib import Path
from fastapi.concurrency import run_in_threadpool
from fastapi import Depends, FastAPI, HTTPException, Request, Response
from fastapi.responses import FileResponse, HTMLResponse, JSONResponse, RedirectResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel
import cv2, numpy as np
import base as B
from base import CONFIG, Refus
from camera import reglages, Basler, ErreurCamera, ESSAI, GenICam, GenTL, Simulation, USB
from comptes import ROLES, Comptes
from detection import CONSEILLE, MINIMUM
from direct import Direct, loupe, nettete
from materiel import Materiel
import ia as IA, photos as PH, reseau, usine
from travail import NOMS, Travail, changements, changes, reglages_photo

ICI = Path(__file__).resolve().parent
base = B.Base(); base.reparer()
comptes, T = Comptes(base), Travail(base)
materiel = Materiel(T); direct = Direct(T, materiel)
app = FastAPI(docs_url=None, redoc_url=None, openapi_url=None)
app.mount("/static", StaticFiles(directory=ICI / "static"))
HOTES = {"localhost", "127.0.0.1", "::1", CONFIG["adresse_ecoute"]}
def ici(_garde=[0., frozenset()]):
    """Les adresses de cet ordinateur sur le réseau, relues toutes les 5 secondes : le Wi-Fi peut changer."""
    if time.time() > _garde[0]: _garde[:] = time.time() + 5, frozenset(reseau.adresses())
    return _garde[1]
def noms(): return ici() | {(n := socket.gethostname().lower()), n + ".local"} if CONFIG["reseau_ouvert"] else frozenset()
joli = lambda d: (d or "").replace("A VERIFIER", "À VÉRIFIER")

@app.middleware("http")
async def protection(r: Request, suite):
    if CONFIG["adresse_ecoute"] in ("127.0.0.1", "::1", "localhost") and r.url.hostname not in HOTES and (r.url.hostname or "").lower() not in noms():
        return JSONResponse({"detail": "Adresse refusée"}, 403)
    if r.method not in ("GET", "HEAD") and r.headers.get("x-station") != "1" and not r.url.path.startswith("/usine/"):  # /usine/ demande sa propre clé
        return JSONResponse({"detail": "Demande refusée"}, 403)  # un autre site web ne peut rien commander
    x = await suite(r)
    x.headers.update({"X-Content-Type-Options": "nosniff", "X-Frame-Options": "DENY", "Referrer-Policy": "no-referrer",
                      "Content-Security-Policy": "default-src 'self'; img-src 'self' blob: data:; style-src 'self' 'unsafe-inline'"})
    x.headers["Cache-Control"] = "no-cache" if r.url.path.startswith("/static") else "no-store"  # après une mise à jour, jamais une ancienne page
    return x

@app.exception_handler(Refus)
@app.exception_handler(ErreurCamera)
async def refus(r, e):
    return JSONResponse({"detail": str(e)}, 409)

@app.exception_handler(OSError)
async def disque(r, e):
    return JSONResponse({"detail": "Lecture ou écriture impossible : vérifier le disque"}, 507)

def qui(r: Request):
    return comptes.qui(r.cookies.get("station"))

def role(minimum):
    def f(r: Request):
        u = qui(r)
        if not u: raise HTTPException(401, "Se connecter d'abord")
        if ROLES[u["role"]] < ROLES[minimum]: raise HTTPException(403, "Réservé à l'admin")
        return u
    return Depends(f)

LECTURE, ADMIN = role("utilisateur"), role("admin")  # regarder / commander et modifier

SUR_PLACE = ("127.0.0.1", "::1")
def devant(r: Request):
    """Le grand écran de cet ordinateur, ou une personne connectée : ils voient la caméra et les photos du véhicule en cours. Un autre ordinateur sans compte reçoit seulement des chiffres."""
    return bool(qui(r) or sur_place(r) and (r.url.hostname in ("localhost", *SUR_PLACE) or r.url.hostname in ici()))

def sur_place(r: Request):
    """Cette demande vient de cet ordinateur même, y compris par sa propre adresse du réseau."""
    return bool(r.client and (r.client.host in SUR_PLACE or r.client.host in ici()) and "x-forwarded-for" not in r.headers)

def voir(r: Request):
    if not devant(r): raise HTTPException(401, "Se connecter d'abord")
VOIR = Depends(voir)

# ---------- comptes ----------
class Acces(BaseModel):
    nom: str = ""
    motdepasse: str = ""
    role: str | None = None
    actif: bool | None = None

def ouvrir_session(a, rep):
    rep.set_cookie("station", comptes.entrer(a.nom, a.motdepasse), max_age=12 * 3600, httponly=True, samesite="strict"); return {}

@app.post("/api/connexion")
def connexion(a: Acces, rep: Response): return ouvrir_session(a, rep)

@app.post("/api/premier")
def premier(a: Acces, r: Request, rep: Response):
    """Premier démarrage : la personne devant l'ordinateur crée le compte admin."""
    if not sur_place(r): raise HTTPException(403, "Créer le premier compte sur l'ordinateur de la station")
    comptes.creer(a.nom, "admin", a.motdepasse, premier=True); return ouvrir_session(a, rep)

@app.post("/api/deconnexion")
def deconnexion(r: Request, rep: Response):
    comptes.sortir(r.cookies.get("station")); rep.delete_cookie("station"); return {}

@app.get("/api/comptes")
def liste_comptes(u=ADMIN): return comptes.liste()

@app.post("/api/comptes")
def creer_compte(a: Acces, u=ADMIN): comptes.creer(a.nom, a.role or "utilisateur", a.motdepasse); return comptes.liste()

@app.post("/api/comptes/modifier")
def modifier_compte(a: Acces, u=ADMIN): comptes.modifier(a.nom, a.role, a.motdepasse or None, a.actif); return comptes.liste()

# ---------- commandes ----------
def choix(o):
    """Le choix modèle, couleur, zone est gardé : le direct contrôle avec la même référence."""
    B.cle(o.modele, o.couleur, o.zone, "x"); n = [o.modele, o.couleur, o.zone]
    if n != CONFIG["choix"]: B.ecrire_config(choix=n)

class Ordre(BaseModel):
    numero: str = ""
    modele: str = ""
    couleur: str = ""
    zone: str = ""
    simulation: str = "hasard"

@app.post("/api/bonne")
def bonne(o: Ordre, u=ADMIN):
    n = B.numero(o.numero); choix(o)
    T.lancer(f"Voiture bonne {n}", T.bonne, n, o.modele, o.couleur, o.zone, u["nom"]); return {}

@app.post("/api/apprendre")
def apprendre(o: Ordre, u=ADMIN):
    choix(o); T.lancer("Apprendre", T.apprendre, o.modele, o.couleur, o.zone, u["nom"]); return {}

@app.post("/api/controler")
def controler(o: Ordre, u=ADMIN):
    if o.simulation not in Simulation.ETATS: raise Refus("Voiture simulée inconnue")
    n = B.numero(o.numero); choix(o); T.controler(n, o.modele, o.couleur, o.zone, u["nom"], o.simulation); return {}

@app.post("/api/arreter")
def arreter(u=ADMIN): T._stop = True; return {}

@app.post("/api/revenir")
def revenir(o: Ordre, u=ADMIN): return {"version": T.revenir(o.modele, o.couleur, o.zone)}

@app.post("/api/lumiere/{mode}")
def changer_lumiere(mode: str, u=ADMIN):
    if mode not in ("blanc", "bandes", "noir"): raise HTTPException(400, "Lumière inconnue")
    if not T.libre: raise Refus(f"Attendre la fin : {T.nom}")
    T.lumiere.demander(mode); return {}

# ---------- direct ----------
@app.get("/api/direct/{cle}.jpg")
def image_directe(cle: str, l: int = 960, nu: bool = False, u=VOIR):
    direct.vu = time.time(); f = direct.flux.get(cle); o = f and f.jpg(min(max(l, 160), 1920), nu)
    if not o: return Response(status_code=204)
    d = [[x["piste"], x["type"], round(x["ia"], 2), x["taille_mm"] or 0, int(x["pris"]), *(round(x[k], 4) for k in "xylh")] for x in o[1][:60]] if nu else []
    return Response(o[0], media_type="image/jpeg", headers={"X-Image": str(f.n), "X-Alarmes": f"{direct.depart} {direct.alarmes}", "X-Defauts": json.dumps(d)})

@app.get("/api/direct/{cle}/loupe.jpg")
def loupe_directe(cle: str, piste: int, u=VOIR):
    """Un défaut suivi, de près, à la pleine finesse de la caméra."""
    f = direct.flux.get(cle); v = f and f.vue; d = v and next((x for x in v[2] if x["piste"] == piste), None)
    if not d: return Response(status_code=204)
    i, k = loupe(v[0], d); return Response(cv2.imencode(".jpg", i, [cv2.IMWRITE_JPEG_QUALITY, 90])[1].tobytes(), media_type="image/jpeg", headers={"X-Fois": f"{k:.1f}"})

@app.post("/api/direct/start")
def start(u=ADMIN): direct.demarrer(u["nom"]); return {}

@app.post("/api/direct/stop")
def stop(u=ADMIN): direct.arreter(u["nom"]); return {}

class Vehicule(BaseModel):
    numero: str = ""

@app.post("/api/direct/vehicule")
def vehicule(v: Vehicule, u=ADMIN):
    """Le numéro écrit à la main, quand le badge ne se lit pas. Vide : plus de véhicule en cours."""
    direct.changer_vehicule(B.numero(v.numero) if v.numero.strip() else "", f"écrit par {u['nom']}" if v.numero.strip() else u["nom"]); return {}

@app.post("/api/direct/photo")
def photo_directe(u=ADMIN): direct.photographier(u["nom"]); return {}

@app.get("/api/cameras/{cle}")
def lire_camera(cle: str, u=LECTURE):
    """Ce que cette caméra sait régler, et ce qui est choisi."""
    direct.vu = time.time(); f = direct.flux.get(cle); i = f and f.image; n = None if i is None else nettete(i[tuple(slice(max(0, k // 2 - 700), k // 2 + 700) for k in i.shape[:2])])
    return dict(choisi=reglages(cle), controles=f.controles if f else {}, nettete=n and round(n, 2), bilan=f.bilan if f else None, tailles=[[t["largeur"], t["hauteur"], t["ips"]] for t in f.sait.get("tailles", [])] if f else [], resume=f.sait.get("resume", []) if f else [], fonctions=bool(f and f.sait.get("fonctions")), reglage=f.message if f and f.etat == "reglage" else "Ouverture de la caméra" if f and f.demande else "")

@app.post("/api/cameras/{cle}/regler")
def regler_seule(cle: str, u=ADMIN):
    """Réglage automatique : taille d'image, lumière, mise au point et bruit. La page suit l'avancement."""
    if not T.libre: raise Refus(f"Attendre la fin : {T.nom}")
    if not (f := direct.flux.get(cle)): raise Refus("Cette caméra n'est pas branchée")
    direct.vu = time.time(); f.bilan, f.demande = None, True; return {}

@app.post("/api/cameras/{cle}")
def regler_camera(cle: str, c: dict, u=ADMIN):
    if not T.libre: raise Refus(f"Attendre la fin : {T.nom}")
    return B.regler_camera(cle, c)

@app.post("/api/cameras/{cle}/effacer")
def camera_origine(cle: str, u=ADMIN):
    """Remet les réglages d'origine, aussi dans la caméra quand elle sait le faire."""
    if not T.libre: raise Refus(f"Attendre la fin : {T.nom}")
    B.ecrire_config(cameras={k: v for k, v in CONFIG["cameras"].items() if k != cle}); f = direct.flux.get(cle)
    if f and f.etat == "direct" and hasattr(f.pilote, "origine"): f.faire(lambda p: p.origine())
    return {}

def allumee(cle):
    f = direct.flux.get(cle)
    if not f: raise Refus("Cette caméra n'est pas branchée")
    return f

@app.get("/api/cameras/{cle}/fonctions")
def fonctions_camera(cle: str, u=ADMIN):
    """Tout ce que cette caméra sait faire, lu dans la caméra elle-même."""
    return allumee(cle).faire(lambda p: p.fonctions() if hasattr(p, "fonctions") else [])

class Fonction(BaseModel):
    nom: str
    valeur: bool | int | float | str | None = None

@app.post("/api/cameras/{cle}/fonction")
def fonction_camera(cle: str, o: Fonction, u=ADMIN):
    """Change une fonction dans la caméra, et la garde pour la prochaine ouverture."""
    if not T.libre: raise Refus(f"Attendre la fin : {T.nom}")
    if not re.fullmatch(r"[\w./-]{1,120}", o.nom) or len(str(o.valeur)) > 200: raise Refus("Fonction incorrecte")
    f = allumee(cle)
    try: garde, pris = f.faire(lambda p: p.fonction(o.nom, o.valeur))
    except (ValueError, PermissionError, KeyError) as e: raise e if isinstance(e, Refus) else Refus("La caméra refuse cette valeur")
    simple = next((k for k, n in getattr(f.pilote, "NOEUDS", {}).items() if o.nom in n), None)  # un réglage déjà connu de la page se garde à un seul endroit
    if garde: B.regler_camera(cle, {simple: pris} if simple else dict(fonctions=(reglages(cle).get("fonctions") or {}) | {garde: pris}))
    T.dire(f"{f.nom} : {o.nom}" + (f" = {pris}" if pris is not None else "") + f", par {u['nom']}"); return dict(valeur=pris)

# ---------- caméras du réseau et téléphones ----------
class CameraReseau(BaseModel):
    adresse: str
    nom: str = ""
    utilisateur: str = ""
    motdepasse: str = ""
    id: str = ""

@app.get("/api/reseau")
def etat_reseau(u=ADMIN):
    a = sorted(ici()); return dict(recherche=reseau.RECHERCHE.etat(), cameras=reseau.publiques(), etape=ETAPE["texte"], ouvert=CONFIG["reseau_ouvert"], adresses=[f"http://{x}:{CONFIG['port']}" for x in a], bloque=OUVERTURE.panne)
ETAPE = dict(texte="")

class Tout(BaseModel): tout: bool = False
@app.post("/api/reseau/chercher")
def chercher_reseau(o: Tout, u=ADMIN):
    """Appelle les caméras du réseau. « tout » interroge aussi chaque appareil proche, un par un."""
    reseau.RECHERCHE.lancer(o.tout); T.dire(f"Recherche des caméras du réseau par {u['nom']}"); return {}

@app.post("/api/reseau/ajouter")
def ajouter_reseau(c: CameraReseau, u=ADMIN):
    """Essaie l'adresse, trouve comment parler à la caméra, puis la garde."""
    if ETAPE["texte"]: raise Refus("Une adresse est déjà à l'essai : attendre sa fin")
    if c.id and not any(x["id"] == c.id for x in CONFIG["cameras_reseau"]): raise Refus("Cette caméra n'est plus dans la liste")
    ETAPE["texte"] = "Ouverture de l'adresse"
    try: f, i = reseau.ajouter(c.adresse, c.nom, c.utilisateur.strip(), c.motdepasse, c.id, lambda t: ETAPE.update(texte=t))
    finally: ETAPE["texte"] = ""
    if x := direct.flux.get(f"reseau-{f['id']}"): x.appliques = dict(adresse="changée")  # elle se rouvre avec sa nouvelle adresse
    materiel.regarder(); T.dire(f"{f['nom']} ajoutée par {u['nom']}"); return dict(id=f["id"], nom=f["nom"], marque=f["marque"], taille=[i.shape[1], i.shape[0]])

@app.post("/api/reseau/{id}/retirer")
def retirer_reseau(id: str, u=ADMIN):
    if not T.libre: raise Refus(f"Attendre la fin : {T.nom}")
    if CONFIG["camera"] == "reseau" and CONFIG["camera_id"] == id: B.regler(dict(camera="simulation", camera_id="", camera_auto=True))
    reseau.retirer(id); materiel.regarder(); T.dire(f"Caméra du réseau retirée par {u['nom']}"); return {}

# ---------- la station vue par les autres appareils ----------
class Ouverture(threading.Thread):
    """Quand l'admin le permet, la station répond aussi sur les adresses réseau de cet ordinateur. Sinon, elle n'existe que pour lui."""
    def __init__(self): super().__init__(daemon=True); self.l, self.panne, self.actif = {}, "", False
    def lancer(self): self.actif = True; self.start()
    def regler(self):
        import uvicorn
        voulu = ici() if CONFIG["reseau_ouvert"] and CONFIG["adresse_ecoute"] in ("127.0.0.1", "localhost") else frozenset()
        for a in [a for a, (s, f) in self.l.items() if a not in voulu or not f.is_alive()]: self.l.pop(a)[0].should_exit = True
        for a in voulu - set(self.l):
            s = uvicorn.Server(uvicorn.Config(app, host=a, port=CONFIG["port"], log_level="critical", lifespan="off", access_log=False))
            def tourner(s=s):
                try: s.run()
                except (SystemExit, OSError): pass  # port déjà pris sur cette adresse
            f = threading.Thread(target=tourner, daemon=True); f.start(); self.l[a] = s, f
        self.panne = ""
    def run(self):
        while True:
            try: self.regler()
            except Exception as e: self.panne = type(e).__name__
            time.sleep(2)
OUVERTURE = Ouverture()

def fermer():
    """Avant de quitter : les vidéos en cours sont terminées, les caméras rendues."""
    l = list(direct.flux.values()); direct.voulues = dict
    for f in l: f.fini = True
    for f in l: f.join(2.5)

@app.post("/api/reseau/ouvrir")
def ouvrir_reseau(o: dict, u=ADMIN):
    B.ecrire_config(reseau_ouvert=o.get("oui") is True); T.dire(f"Station {'ouverte aux' if CONFIG['reseau_ouvert'] else 'fermée aux'} autres appareils par {u['nom']}"); return {}

@app.get("/api/reseau/qr.svg")
def qr_reseau(n: int = 0, u=ADMIN):
    """L'adresse de la station en QR code, pour l'ouvrir avec un téléphone."""
    a = sorted(ici())
    try: import segno
    except ImportError: raise HTTPException(404, "QR code indisponible")
    if not 0 <= n < len(a): raise HTTPException(404, "Aucun réseau")
    o = io.BytesIO(); segno.make(f"http://{a[n]}:{CONFIG['port']}", error="m").save(o, kind="svg", scale=6, border=2, dark="#0f1a35", light="#ffffff"); return Response(o.getvalue(), media_type="image/svg+xml")

@app.post("/api/choix")
def choisir(o: Ordre, u=ADMIN): choix(o); return {}

@app.get("/api/enregistrements")
def enregistrements(jour: str = "", u=LECTURE):
    try: j = str(date.fromisoformat(jour)) if jour else str(date.today())
    except ValueError: raise Refus("Date incorrecte")
    return dict(jours=[x["j"] for x in base.lire("SELECT DISTINCT date(debut) j FROM videos ORDER BY j DESC LIMIT 400")], videos=[{k: v[k] for k in ("id", "camera", "nom", "debut", "fin", "octets", "simulation")} for v in base.lire("SELECT * FROM videos WHERE date(debut)=? ORDER BY id DESC", j)],
                alertes=[{k: a[k] for k in ("id", "video", "camera", "nom", "heure", "instant", "simulation", "vehicule", "gros")} | dict(defauts=json.loads(a["defauts"])) for a in base.lire("SELECT * FROM alertes WHERE date(heure)=? AND image<>'' ORDER BY id DESC LIMIT 500", j)],
                place=round(base.un("SELECT coalesce(sum(octets), 0) n FROM videos")["n"] / 1e9, 2), maximum=CONFIG["video_go"])

@app.post("/api/enregistrements/{id}/effacer")
def effacer_video(id: int, u=ADMIN):
    if not (v := base.un("SELECT * FROM videos WHERE id=?", id)): raise Refus("Vidéo inconnue")
    if not v["fin"]: raise Refus("Cette vidéo s'enregistre encore : cliquer d'abord sur STOP")
    try: (B.VIDEOS / v["fichier"]).unlink(missing_ok=True)
    except OSError: raise Refus("Cette vidéo est ouverte dans une page : la fermer, puis recommencer")
    base.ecrire(("DELETE FROM videos WHERE id=?", (id,))); T.dire(f"Vidéo du {v['debut']} effacée par {u['nom']}"); return {}

@app.get("/videos/{id}")
def video(id: int, u=LECTURE):
    v = base.un("SELECT * FROM videos WHERE id=? AND fin IS NOT NULL", id)
    if not v or not (f := B.VIDEOS / v["fichier"]).is_file(): raise HTTPException(404, "Vidéo absente, effacée ou pas encore finie")
    return FileResponse(f, media_type="video/" + f.suffix[1:])

@app.get("/alertes/{id}.jpg")
def image_alerte(id: int, r: Request): return image_defaut(id, 0, r)

@app.get("/alertes/{id}/{n}.jpg")
def image_defaut(id: int, n: int, r: Request):
    """0 : la photo entière avec ses carrés rouges. 1, 2, 3 : le gros plan de chaque défaut. Sans compte, le grand écran voit seulement le véhicule en cours."""
    if not qui(r) and not (devant(r) and any(x["id"] == id for x in list(direct.photos))): raise HTTPException(401, "Se connecter d'abord")
    a = base.un("SELECT image, gros FROM alertes WHERE id=? AND image<>''", id)
    if not a or not 0 <= n <= a["gros"] or not (f := B.photos_defaut(a)[n]).is_file(): raise HTTPException(404, "Image absente ou effacée")
    return FileResponse(f)

# ---------- photos des défauts, rangées par véhicule ----------
SANS = "-"  # photos prises sans badge

@app.get("/api/defauts")
def defauts(vehicule: str = "", type: str = "", u=LECTURE):
    """Tous les véhicules photographiés, et les photos de celui qui est choisi."""
    if type and type not in NOMS: raise Refus("Type de défaut inconnu")
    v = {}
    for a in base.lire("SELECT vehicule, sum(max(gros, 1)) photos, sum(gros) defauts, max(heure) heure, max(id) id FROM alertes WHERE image<>'' GROUP BY vehicule ORDER BY max(id) DESC LIMIT 500"): v[a["vehicule"] or SANS] = a | dict(vehicule=a["vehicule"] or SANS)
    l = base.lire("SELECT * FROM alertes WHERE image<>'' AND (?='' OR vehicule=?) ORDER BY id DESC LIMIT 1000", vehicule, "" if vehicule == SANS else vehicule.strip().upper()[:20])
    l = [{k: a[k] for k in ("id", "nom", "heure", "simulation", "vehicule", "gros")} | dict(defauts=d) for a in l if (d := json.loads(a["defauts"])) or not type if not type or any(x["type"] == type for x in d)]
    return dict(vehicules=list(v.values()), photos=l[:200], total=len(l))

@app.post("/api/defauts/{id}/vehicule")
def ranger(id: int, v: Vehicule, u=ADMIN):
    """Une photo prise sans badge, ou sous le mauvais numéro."""
    if not base.un("SELECT 1 x FROM alertes WHERE id=?", id): raise Refus("Photo inconnue")
    base.ecrire(("UPDATE alertes SET vehicule=? WHERE id=?", (B.numero(v.numero) if v.numero.strip() else "", id))); return {}

@app.post("/api/defauts/{id}/effacer")
def effacer_defaut(id: int, u=ADMIN):
    """Une fausse alarme : la photo part, avec sa ligne."""
    if not (a := base.un("SELECT id, image, gros FROM alertes WHERE id=?", id)): raise Refus("Photo inconnue")
    if a["image"]: base.effacer_photos(a)
    base.ecrire(("DELETE FROM alertes WHERE id=?", (id,))); direct.ligne.corriger(id); direct.photos = type(direct.photos)((x for x in direct.photos if x["id"] != id), direct.photos.maxlen); return {}

# ---------- historique : la place prise, et l'effacement demandé par l'admin ----------
GARDES = dict(defauts=("photo de défaut", "photos de défauts"), videos=("vidéo", "vidéos"), controles=("contrôle", "contrôles"), production=("passage", "passages"))
class Effacement(BaseModel): quoi: list[str] = []; avant: str = ""; vehicule: str | None = None

def jour_limite(x):
    try: return str(date.fromisoformat(x)) if x else ""
    except ValueError: raise Refus("Date incorrecte")

@app.get("/api/historique/garde")
def garde(avant: str = "", u=ADMIN): return dict(types=base.historique(jour_limite(avant)), libre_go=round(B.libre_go(), 1), jours=CONFIG["conservation_jours"], attente=base.un("SELECT count(*) n FROM passages WHERE envoi=1")["n"])

@app.post("/api/historique/effacer")
def effacer_historique(o: Effacement, u=ADMIN):
    """La page montre ce qui va partir et demande une confirmation. Le nom de l'admin reste dans le journal."""
    if not o.quoi or set(o.quoi) - set(GARDES): raise Refus("Choisir ce qu'il faut effacer")
    avant = jour_limite(o.avant); v = None if o.vehicule is None else "" if o.vehicule in ("", SANS) else o.vehicule.strip().upper()[:20]
    if not T.libre: raise Refus(f"Attendre la fin : {T.nom}")
    n, restes = base.effacer_historique([k for k in GARDES if k in o.quoi], avant, v); la = {x["id"] for x in base.lire("SELECT id FROM alertes")}
    direct.photos = type(direct.photos)((x for x in direct.photos if x["id"] in la), direct.photos.maxlen); direct.ligne.relire()
    if T.ecran.get("phase") == "resultat" and not base.controle(T.ecran["id"]): T.ecran = dict(phase="attente")  # le grand écran ne garde pas un contrôle effacé
    texte = ", ".join(f"{x} {GARDES[k][x > 1]}" for k, x in n.items() if x) or "rien à effacer"
    T.dire(f"Historique effacé par {u['nom']}" + (f", avant le {avant}" if avant else "") + (f", véhicule {v or 'sans badge'}" if v is not None else "") + f" : {texte}")
    return dict(efface=n, texte=texte, restes=restes)

@app.get("/api/etat")
def etat(u=LECTURE):
    g = B.libre_go(); a = ""
    if g < CONFIG["disque_minimum_go"]: a = f"Disque plein : {g:.1f} Go libres. Les contrôles sont bloqués."
    elif g < CONFIG["disque_alerte_go"]: a = f"Disque presque plein : {g:.0f} Go libres."
    return dict(utilisateur=u, travail=T.nom, progres=T.progres, journal=list(T.journal), ecran=ecran_public(), simulation=T.camera.simulation, essai=essai_video(),
                camera=dict(etat=T.camera.etat, message=T.camera.message, type=CONFIG["camera"]), eclairage=CONFIG["eclairage"], badge=CONFIG["badge"], tour_s=CONFIG["tour_s"], choix=CONFIG["choix"], direct=direct.etat(), materiel=materiel.etat(), lumiere=dict(ouverte=T.lumiere.ouverte, mode=T.lumiere.mode), disque=a)

@app.get("/api/reference")
def etat_reference(modele: str, couleur: str, zone: str, u=LECTURE):
    """Ce qui est prêt pour ce modèle, cette couleur et cette zone."""
    if not T.libre: return dict(occupe=True)
    try: id = T.camera.identite()
    except ErreurCamera as e: return dict(camera=str(e), bonnes=[], conseille=CONSEILLE, minimum=MINIMUM)
    k = B.cle(modele, couleur, zone, id); e = reglages_photo(id); a = base.reference(k)
    l = [dict(id=b["id"], numero=b["numero"], heure=b["heure"], actuelle=not changements(json.loads(b["empreinte"]), e)) for b in T.bonnes(k)]
    return dict(bonnes=l, conseille=CONSEILLE, minimum=MINIMUM, active=a and {x: a[x] for x in ("version", "voitures", "couverture", "heure", "par")},
                change=changes(a, id) if a else [], versions=len(base.lire("SELECT 1 FROM refs WHERE cle=?", k)))

@app.post("/api/bonnes/{id}/retirer")
def retirer(id: int, u=ADMIN): base.ecrire(("UPDATE bonnes SET actif=0 WHERE id=?", (id,))); return {}

RESULTATS = {usine.DEFAUT: "Défaut vu", usine.RIEN: "Aucun défaut vu", usine.INCOMPLET: "Pas assez regardé"}

# ---------- grand écran et lumière (sans compte : ils n'affichent que la voiture en cours, et la caméra sur cet ordinateur seulement) ----------
def fiche(c):
    return {k: c[k] for k in ("id", "numero", "modele", "couleur", "zone", "version", "simulation", "decision", "raisons", "defauts", "mesures", "operateur", "debut", "fin", "avis", "inspecteur", "remarque", "avis_heure", "photos")}

def ecran_public():
    e = dict(T.ecran)
    if e["phase"] == "resultat":
        e |= fiche(base.controle(e["id"]))
    return e | dict(simulation=bool(T.camera.simulation or e.get("simulation")))  # un résultat simulé reste marqué SIMULATION

_jour = dict(t=0., v={})
def ligne_publique(tout=False):
    """Le tableau de l'atelier : véhicule en cours et chiffres du jour. Les numéros des véhicules d'avant, seulement si « tout »."""
    if time.time() - _jour["t"] > 3: b = usine.bilan(base); _jour.update(t=time.time(), v={k: b[k] for k in ("vehicules", "avec", "sans", "incomplets", "duree", "types", "heures")} | dict(derniers=b["derniers"][:12]))
    return direct.ligne.etat() | dict(marche=direct.marche, jour={k: v for k, v in _jour["v"].items() if tout or k != "derniers"}, panne="")

@app.get("/api/ecran")
def ecran(r: Request):
    v = devant(r); return ecran_public() | dict(ligne=ligne_publique(v), direct=direct.etat() if v else None, travail=T.nom, badge=CONFIG["badge"], tour_s=CONFIG["tour_s"], essai=essai_video())

@app.get("/api/ecran/{nom}")
def ecran_photo(nom: str):
    e = dict(T.ecran)
    if e["phase"] != "resultat": raise HTTPException(404, "Pas de photo")
    return photo(e["id"], nom)

@app.get("/api/lumiere")
def suivre_lumiere(affiche: str = ""):
    return dict(mode=T.lumiere.signaler(affiche), pas=CONFIG["pas_bandes_px"])

@app.get("/photos/{id}/{nom}")
def photos(id: int, nom: str, u=LECTURE): return photo(id, nom)

def photo(id, nom):
    c = base.controle(id)
    if not c or not re.fullmatch(r"(blanc|raye|preuve_blanc|preuve_raye|defaut_\d{1,2})\.jpg", nom) or not (f := B.dossier_controle(c) / nom).is_file():
        raise HTTPException(404, "Photo absente ou effacée")
    return FileResponse(f)

# ---------- avis de l'inspecteur, historique ----------
class Avis(BaseModel):
    id: int
    avis: str
    remarque: str = ""

@app.post("/api/avis")
def avis(a: Avis, u=ADMIN):
    """La décision de la station ne change jamais : l'avis de l'inspecteur est gardé à côté."""
    if a.avis not in B.DECISIONS: raise Refus("Avis inconnu")
    c = base.controle(a.id)
    if not c or c["etat"] != "fini": raise Refus("Contrôle inconnu ou pas encore fini")
    if a.avis != c["decision"] and len(a.remarque.strip()) < 3: raise Refus("Écrire pourquoi le résultat est corrigé")
    base.ecrire(("UPDATE controles SET avis=?, inspecteur=?, remarque=?, avis_heure=? WHERE id=?", (a.avis, u["nom"], a.remarque.strip()[:300], B.maintenant(), a.id)))
    return fiche(base.controle(a.id))

class AvisDefaut(BaseModel):
    id: int
    n: int
    type: str

@app.post("/api/avis/defaut")
def avis_defaut(a: AvisDefaut, u=ADMIN):
    """Confirmer, renommer ou refuser un défaut. Sur une vraie voiture, l'exemple servira à entraîner l'IA."""
    if a.type not in (*NOMS, "fausse"): raise Refus("Type de défaut inconnu")
    with base.verrou:
        c = base.controle(a.id)
        if not c or c["etat"] != "fini" or not 1 <= a.n <= len(c["defauts"]): raise Refus("Défaut inconnu")
        c["defauts"][a.n - 1] |= dict(avis=a.type, avis_par=u["nom"]); base.ecrire(("UPDATE controles SET defauts=? WHERE id=?", (json.dumps(c["defauts"]), a.id)))
        f = B.dossier_controle(c) / f"ia_{a.n}.npz"
        if not c["simulation"] and f.is_file(): IA.etiqueter(f, B.DONNEES / "exemples" / f"{a.id}_{a.n}.npz", a.type)
    return fiche(c)

def chercher(numero, du, au, decision, limite):
    w, v = ["etat='fini'"], []
    if numero: w.append("instr(numero, ?)"); v.append(numero.strip().upper()[:20])
    for x, op in ((du, ">="), (au, "<=")):
        if x:
            try: date.fromisoformat(x)
            except ValueError: raise Refus("Date incorrecte")
            w.append(f"date(debut) {op} ?"); v.append(x)
    if decision:
        if decision not in B.DECISIONS: raise Refus("Décision inconnue")
        w.append("coalesce(avis, decision)=?"); v.append(decision)
    return [B.ouvrir(c) for c in base.lire(f"SELECT * FROM controles WHERE {' AND '.join(w)} ORDER BY id DESC LIMIT ?", *v, limite)]

@app.get("/api/historique")
def historique(numero: str = "", du: str = "", au: str = "", decision: str = "", u=LECTURE):
    return [fiche(c) for c in chercher(numero, du, au, decision, 300)]

@app.get("/historique.csv")
def historique_csv(numero: str = "", du: str = "", au: str = "", decision: str = "", u=LECTURE):
    f = io.StringIO(); w = csv.writer(f, delimiter=";")
    propre = lambda x: "'" + str(x) if str(x).startswith(("=", "+", "-", "@", "\t")) else x  # jamais une formule Excel
    w.writerow(["Numero", "Date", "Modele", "Couleur", "Zone", "Simulation", "Decision station", "Avis inspecteur", "Inspecteur", "Remarque", "Operateur", "Version", "Raisons", "Defaut", "Taille mm", "X mm", "Y mm", "Force", "Confiance IA", "Avis defaut"])
    for c in chercher(numero, du, au, decision, 100000):
        for d in c["defauts"] or [{}]:
            mm = c["mesures"].get("mm", 0); n = lambda x: str(x).replace(".", ",")
            w.writerow([propre(x) for x in (c["numero"], c["debut"], c["modele"], c["couleur"], c["zone"], "oui" if c["simulation"] else "non", joli(c["decision"]), joli(c["avis"]), c["inspecteur"] or "", c["remarque"] or "", c["operateur"], c["version"], " | ".join(c["raisons"]),
                        d.get("type", ""), n(d.get("taille_mm", "")), n(round(d["x"] * mm)) if d else "", n(round(d["y"] * mm)) if d else "", n(d.get("force", "")), n(d.get("ia", "")), d.get("avis", ""))])
    return Response("\ufeff" + f.getvalue(), media_type="text/csv; charset=utf-8", headers={"Content-Disposition": 'attachment; filename="historique.csv"'})

@app.get("/api/rapport")
def periode(du: str = "", au: str = "", numero: str = "", decision: str = "", u=LECTURE):
    """Chiffres et liste pour la page Rapports."""
    l = chercher(numero, du, au, decision, 5000); types, jours = {}, {}
    for c in l:
        jours.setdefault(c["debut"][:10], dict.fromkeys(B.DECISIONS, 0))[c["avis"] or c["decision"]] += 1
        for d in c["defauts"]: types[d["type"]] = types.get(d["type"], 0) + 1
    return dict(controles=[fiche(c) for c in l], types=sorted(types.items(), key=lambda x: -x[1]), jours=[dict(jour=k, **v) for k, v in sorted(jours.items())], **{k: sum(v[d] for v in jours.values()) for k, d in (("ok", "OK"), ("verifier", "A VERIFIER"), ("nonok", "NON OK"))})

@app.get("/rapport.xlsx")
def rapport_excel(du: str = "", au: str = "", numero: str = "", decision: str = "", u=LECTURE):
    from openpyxl import Workbook
    from openpyxl.styles import Alignment, Font, PatternFill
    p = periode(du, au, numero, decision, u); w = Workbook(); bleu = PatternFill("solid", fgColor="243782"); couleurs = {"OK": "C6E7CE", "A VERIFIER": "FFE3B0", "NON OK": "F6C1C1"}
    def feuille(nom, titres, lignes, larges, col=None):
        f = w.create_sheet(nom); f.append(titres); f.freeze_panes = "A2"
        for x in f[1]: x.font, x.fill, x.alignment = Font(bold=True, color="FFFFFF"), bleu, Alignment(vertical="center")
        for l in lignes:
            f.append(["'" + x if isinstance(x, str) and x.startswith(("=", "+", "-", "@")) else x for x in l])  # jamais une formule
            for i in col or []:
                if c := next((v for k, v in couleurs.items() if joli(k) == l[i]), None): f.cell(f.max_row, i + 1).fill = PatternFill("solid", fgColor=c)
        for i, n in enumerate(larges): f.column_dimensions[chr(65 + i)].width = n
        if lignes: f.auto_filter.ref = f.dimensions
    l, simu = p["controles"], lambda x: "oui" if x["simulation"] else "non"
    feuille("Résumé", ["Rapport", CONFIG["nom"]], [["Du", du or "début"], ["Au", au or str(date.today())], ["Voitures contrôlées", len(l)], ["OK", p["ok"]], ["À vérifier", p["verifier"]], ["Non OK", p["nonok"]], ["Dont essais en simulation", sum(bool(c["simulation"]) for c in l)], *[[NOMS[t].replace("Ec", "Éc"), n] for t, n in p["types"]]], (30, 24))
    feuille("Contrôles", ["Véhicule", "Date", "Modèle", "Couleur", "Zone", "Station", "Inspecteur", "Avis par", "Remarque", "Défauts", "Raisons", "Opérateur", "Simulation"], [[c["numero"], c["debut"], c["modele"], c["couleur"], c["zone"], joli(c["decision"]), joli(c["avis"]), c["inspecteur"] or "", c["remarque"] or "", len(c["defauts"]), " | ".join(c["raisons"]), c["operateur"], simu(c)] for c in l], (16, 20, 14, 12, 16, 14, 14, 14, 30, 10, 60, 14, 12), (5, 6))
    feuille("Défauts", ["Véhicule", "Date", "Type", "Taille mm", "X mm", "Y mm", "Confiance IA", "Avis", "Simulation"], [[c["numero"], c["debut"], NOMS[d["type"]].replace("Ec", "Éc"), d["taille_mm"], round(d["x"] * c["mesures"].get("mm", 0)), round(d["y"] * c["mesures"].get("mm", 0)), max(d.get("ia") or 0, d.get("photo") or 0) or None, d.get("avis", ""), simu(c)] for c in l for d in c["defauts"]], (16, 20, 14, 12, 10, 10, 14, 16, 12))
    a = base.lire("SELECT * FROM alertes WHERE (?='' OR date(heure)>=?) AND (?='' OR date(heure)<=?) ORDER BY id DESC LIMIT 20000", du, du, au, au)
    feuille("Alertes du direct", ["Véhicule", "Heure", "Caméra", "Défauts", "Simulation"], [[x["vehicule"] or "sans badge", x["heure"], x["nom"], ", ".join(NOMS[d["type"]].replace("Ec", "Éc") for d in json.loads(x["defauts"])), simu(x)] for x in a], (22, 20, 26, 50, 12))
    a = base.lire("SELECT * FROM passages WHERE fin IS NOT NULL AND (?='' OR jour>=?) AND (?='' OR jour<=?) AND vehicule LIKE ? ORDER BY id DESC LIMIT 50000", du, du, au, au, "%" + numero.strip().upper() + "%")
    feuille("Production", ["Véhicule", "Jour", "Équipe", "Arrivée", "Durée s", "Résultat du direct", "Défauts", "Types", "Simulation"], [[x["vehicule"], x["jour"], x["equipe"], x["debut"], x["duree"], RESULTATS[x["resultat"]], len(d := json.loads(x["defauts"])), ", ".join(sorted({NOMS[y["type"]].replace("Ec", "Éc") for y in d})), simu(x)] for x in a], (22, 12, 16, 20, 10, 22, 10, 40, 12))
    w.remove(w["Sheet"]); f = io.BytesIO(); w.save(f)
    return Response(f.getvalue(), media_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet", headers={"Content-Disposition": f'attachment; filename="rapport-{date.today()}.xlsx"'})

# ---------- réglages ----------
@app.get("/api/listes")
def listes(u=LECTURE): return {k: CONFIG[k] for k in ("modeles", "couleurs", "zones")}

@app.get("/api/reglages")
def lire_reglages(u=LECTURE):
    c = sans_secret() | dict(libre_go=round(B.libre_go())); return c if u["role"] == "admin" else c | dict(telephone_url="", usine_url="", usine_dossier="")  # l'adresse peut contenir un mot de passe

def sans_secret():
    """Une clé se pose ou se change, mais ne se relit jamais."""
    return CONFIG | dict(usine_cle=bool(CONFIG["usine_cle"]), usine_jeton=bool(CONFIG["usine_jeton"]), cameras_reseau=reseau.publiques())

@app.post("/api/reglages")
def ecrire_reglages(c: dict, u=ADMIN):
    if not T.libre: raise Refus(f"Attendre la fin : {T.nom}")
    if c.get("camera") == "simulation" != CONFIG["camera"]: c["camera_auto"] = False  # choix fait à la main : ne pas repartir sur une caméra
    if "camera" in c: c.setdefault("simulation_video", False)
    B.regler(c); T.camera.fermer(); T.ecran = dict(phase="attente"); T.camera.etat = "repos"; T.camera.message = ""; return sans_secret()

class Essai(BaseModel):
    oui: bool

@app.post("/api/essai")
def essai(e: Essai, u=ADMIN):
    """La vidéo d'essai prend la place de la caméra, puis la caméra revient comme avant. Tout ce qui est vu pendant l'essai est marqué SIMULATION."""
    if not T.libre: raise Refus(f"Attendre la fin : {T.nom}")
    if e.oui == essai_video(): return {}
    if e.oui and not ESSAI.is_file(): raise Refus("Vidéo d'essai absente : essai/video-essai.mp4")
    direct.arreter(u["nom"]); r = CONFIG["essai_retour"]
    if e.oui: B.ecrire_config(essai_retour=[CONFIG[k] for k in ("camera", "camera_id", "camera_auto")], camera="simulation", camera_id="", camera_auto=False, simulation_video=True)
    else: B.ecrire_config(**(dict(zip(("camera", "camera_id", "camera_auto"), r)) if len(r) == 3 else {}), essai_retour=[], simulation_video=False)
    T.camera.fermer(); T.camera.etat = "repos"; T.camera.message = ""; T.dire(f"Vidéo d'essai {'lancée' if e.oui else 'arrêtée'} par {u['nom']}"); return {}

def essai_video(): return CONFIG["camera"] == "simulation" and CONFIG["simulation_video"]

# ---------- production et logiciel de l'usine ----------
@app.get("/api/production")
def production(jour: str = "", u=LECTURE):
    try: j = str(date.fromisoformat(jour)) if jour else ""
    except ValueError: raise Refus("Date incorrecte")
    return usine.bilan(base, j) | dict(direct.ligne.etat(), marche=direct.marche)

class Usine(BaseModel):
    usine_cadence_s: float | None = None
    usine_alerte: int | None = None
    usine_equipes: list[str] | None = None
    usine_url: str | None = None
    usine_dossier: str | None = None
    usine_jeton: str | None = None

@app.post("/api/usine")
def regler_usine(c: Usine, u=ADMIN):
    """À part des autres réglages : rien à réapprendre, la caméra ne s'arrête pas."""
    B.regler({k: v.strip() if isinstance(v, str) else v for k, v in c.model_dump(exclude_none=True).items()}); direct.ligne.repete = direct.ligne._repete(); direct.ligne.signal.set(); return sans_secret()

@app.post("/api/usine/cle")
def cle_usine(u=ADMIN): T.dire(f"Nouvelle clé pour les machines de l'usine, par {u['nom']}"); return dict(cle=usine.nouvelle_cle())

@app.post("/api/usine/cle/effacer")
def effacer_cle(u=ADMIN): B.ecrire_config(usine_cle=""); T.dire(f"Clé des machines effacée par {u['nom']}"); return {}

@app.post("/api/usine/essai")
def essai_usine(u=ADMIN):
    if not usine.branchee(): raise Refus("Écrire d'abord une adresse ou un dossier, puis enregistrer")
    usine.envoyer(dict(version=1, station=CONFIG["nom"], essai=True, heure=B.maintenant())); return {}

def machine(r: Request):
    """Automate ou logiciel de l'usine : une clé dans l'en-tête X-Cle-Usine."""
    if not usine.cle_juste(r.headers.get("x-cle-usine")): raise HTTPException(401, "Clé absente ou fausse")
MACHINE = Depends(machine)

@app.get("/usine/etat")
def usine_etat(m=MACHINE): return dict(marche=direct.marche, vehicule=direct.vehicule, cameras=sum(f.etat == "direct" for f in list(direct.flux.values())), **{k: v for k, v in direct.ligne.etat().items() if k != "panne"})

@app.post("/usine/start")
def usine_start(m=MACHINE): direct.demarrer("l'usine"); return {}

@app.post("/usine/stop")
def usine_stop(m=MACHINE): direct.arreter("l'usine"); return {}

@app.post("/usine/vehicule")
def usine_vehicule(v: Vehicule, m=MACHINE):
    """Un véhicule arrive devant la caméra."""
    direct.changer_vehicule(B.numero(v.numero), "donné par l'usine"); return {}

@app.post("/usine/fin")
def usine_fin(m=MACHINE):
    """Le véhicule repart : la réponse est son résultat."""
    if not (p := direct.finir("l'usine")): raise Refus("Aucun véhicule en cours")
    return usine.fiche(p)

@app.get("/usine/resultat/{numero}")
def usine_resultat(numero: str, m=MACHINE):
    p = base.un("SELECT * FROM passages WHERE vehicule=? AND fin IS NOT NULL ORDER BY id DESC LIMIT 1", B.numero(numero))
    if not p: raise HTTPException(404, "Véhicule inconnu")
    return usine.fiche(p)

@app.get("/api/cameras")
def cameras(u=LECTURE): return dict(basler=Basler.lister(), usb=USB.lister(), reseau=reseau.Reseau.lister(), **{t: [{k: c[k] for k in ("id", "nom")} for c in p.lister()] for t, p in (("genicam", GenICam), ("gentl", GenTL))})

class Appareil(BaseModel):
    type: str
    id: str

@app.post("/api/materiel/utiliser")
def utiliser(a: Appareil, u=ADMIN):
    c = next((x for x in materiel.cameras or [] if (x["type"], x["id"]) == (a.type, a.id)), None)
    if not c: raise Refus("Cette caméra n'est plus branchée")
    if not materiel.choisir(c): raise Refus(f"Attendre la fin : {T.nom}")
    T.dire(f"{c['nom']} choisie par {u['nom']}"); return {}

@app.get("/api/ia")
def etat_ia(u=LECTURE): return dict(ecarts=IA.fiche(), photos=PH.fiche(), exemples=sum(1 for _ in (B.DONNEES / "exemples").glob("*.npz")))

class Dossier(BaseModel):
    dossier: str

@app.post("/api/sauvegarde")
def sauvegarde(d: Dossier, u=ADMIN):
    if not d.dossier.strip(): raise Refus("Écrire le dossier de la clé USB")
    T.lancer("Sauvegarde", B.sauver, d.dossier.strip(), T.dire); return {}

# ---------- photos pour entraîner l'IA ----------
class Cadres(BaseModel):
    cadres: list[dict] = []
    sans_defaut: bool = False

@app.get("/api/photos")
def liste_photos(u=ADMIN):
    return dict(photos=[PH.ouvrir(p) for p in base.lire("SELECT * FROM photos_ia ORDER BY id")], modele=PH.fiche(), active=PH.active(), depart=PH.fiche_depart() if PH.active() == "depart" else {}, pret=bool(PH.pret()), carte=PH._carte, minimum=PH.MINIMUM, conseille=PH.CONSEILLE)

@app.post("/api/photos")
async def ajouter_photo(r: Request, nom: str = "photo", u=ADMIN):
    o = bytearray()
    async for x in r.stream():
        o += x
        if len(o) > PH.TROP: raise Refus("Photo trop lourde : 60 Mo au maximum")
    return {"id": await run_in_threadpool(PH.ajouter, base, bytes(o), nom, u["nom"])}

class Prise(BaseModel):
    camera: str = ""

@app.post("/api/photos/prendre")
def prendre_photo(p: Prise, u=ADMIN):
    """Garde l'image du direct, à pleine taille, pour l'entraînement."""
    f = direct.flux.get(p.camera); i = f and f.image
    if i is None or f.etat != "direct": raise Refus("Cette caméra n'est pas en direct")
    return {"id": PH.ajouter(base, cv2.imencode(".png", i, [cv2.IMWRITE_PNG_COMPRESSION, 1])[1].tobytes(), f"{f.nom} {datetime.now():%d-%m %H-%M-%S}", u["nom"])}

@app.post("/api/photos/entrainer")
def entrainer_photos(u=ADMIN): T.lancer("Entraîner l'IA", T.entrainer, u["nom"]); return {}

@app.post("/api/photos/{id}/cadres")
def encadrer_photo(id: int, c: Cadres, u=ADMIN):
    try: PH.encadrer(base, id, c.cadres, c.sans_defaut)
    except (KeyError, TypeError, ValueError) as e: raise e if isinstance(e, Refus) else Refus("Cadre incorrect")
    return {}

@app.post("/api/photos/{id}/effacer")
def effacer_photo(id: int, u=ADMIN): PH.effacer(base, id); return {}

@app.post("/api/photos/{id}/chercher")
def chercher_photo(id: int, u=ADMIN):
    """Montre tout de suite ce que l'IA voit sur cette photo."""
    if not PH.active(): raise Refus("Entraîner d'abord l'IA avec des photos")
    if not T.libre: raise Refus(f"Attendre la fin : {T.nom}")
    i = cv2.imdecode(np.fromfile(PH.fichier(base, id), np.uint8), cv2.IMREAD_GRAYSCALE); h, l = i.shape
    return [dict(type=v["type"], ia=v["ia"], x=max(0, v["boite"][0] / l), y=max(0, v["boite"][1] / h), l=v["boite"][2] / l, h=v["boite"][3] / h) for v in PH.chercher(i, PH.seuil())]

@app.get("/photos-ia/{id}")
def voir_photo(id: int, u=ADMIN): return FileResponse(PH.fichier(base, id), media_type="image/jpeg")

@app.post("/api/materiel/chercher")
def chercher_materiel(u=ADMIN): materiel.regarder(); return materiel.etat()

# ---------- pages ----------
def servir(nom, **k):
    t = (ICI / "templates" / f"{nom}.html").read_text(encoding="utf-8"); n = html.escape(CONFIG["nom"]); t = t.replace("@NOM@", n.replace("$", "$$") if k else n)
    return HTMLResponse(string.Template(t).substitute(k) if k else t)

@app.get("/api/session")
def session(r: Request): return dict(nom=CONFIG["nom"], premier=comptes.vide(), utilisateur=qui(r))

def application(): return servir("application")  # l'interface React choisit la page d'après l'adresse
for p in ("/", "/direct", "/defauts", "/production", "/enregistrements", "/reglages", "/rapports", "/utilisateurs", "/ecran"): app.get(p)(application)

@app.get("/lumiere")
def page_lumiere(): return servir("lumiere")

@app.get("/rapport/{numero}")
def rapport(numero: str, r: Request, id: int = 0):
    if not qui(r): return RedirectResponse("/", 303)
    e, nb = lambda x: html.escape(str(x)), lambda x: str(x).replace(".", ",")
    l = [B.ouvrir(c) for c in base.lire("SELECT * FROM controles WHERE numero=? AND etat='fini' ORDER BY id DESC", B.numero(numero))]
    c = next((x for x in l if not id or x["id"] == id), None)
    if not c: raise HTTPException(404, "Aucun contrôle pour cette voiture")
    m, d = c["mesures"], B.dossier_controle(c); classe = {"OK": "ok", "A VERIFIER": "av", "NON OK": "no"}
    faits = [("Véhicule", c["numero"]), ("Date", c["debut"]), ("Opérateur", c["operateur"]), ("Modèle", c["modele"]), ("Couleur", c["couleur"]), ("Zone", c["zone"]), ("Caméra", c["camera"]),
             ("Référence", f"version {c['version']}"), ("Taille d'un pixel", f"{nb(m.get('mm', '?'))} mm"), ("Bosses", "Non contrôlées (lampes)" if m.get("eclairage") == "lampes" else f"contrôlées sur {nb(m.get('couverture', 0))} % de la zone"),
             ("Alignement", f"{m.get('correlation', 0) * 100:.0f} %"), ("Durée", f"{nb(m.get('duree_s', '?'))} s")]
    if m.get("tour_s"):  # la pièce tournait
        faits[7], faits[9:11] = ("IA des photos", m["ia_photos"]), [("Bosses", "Non contrôlées en rotation"), ("Photos regardées", f"{m['photos_tour']} en un tour de {nb(m['tour_s'])} s"), ("Flou de mouvement", f"{nb(m['flou_px'])} pixel au plus")]
    confiance = lambda x: (f"{x['ia'] * 100:.0f} %" if x.get('ia') else 'Non confirmé' if 'ia' in x else '') + (f"<br>Inspecteur : {e('fausse alarme' if x['avis'] == 'fausse' else NOMS[x['avis']].replace('Ec', 'Éc').lower())}" if x.get('avis') else '')
    lignes = "".join(f"<tr><td>{n}</td><td>{e(NOMS[x['type']].replace('Ec', 'Éc'))}</td><td class=n>{nb(x['taille_mm'])} mm</td><td class=n>{round(x['x'] * m['mm'])} / {round(x['y'] * m['mm'])} mm</td><td class=n>× {nb(x['force'])}</td><td>{confiance(x)}</td></tr>" for n, x in enumerate(c["defauts"], 1))
    plans = "".join(f'<figure><img src="/photos/{c["id"]}/defaut_{n}.jpg" alt=""><figcaption><b>{n}. {e(NOMS[x["type"]].replace("Ec", "Éc"))}</b>{nb(x["taille_mm"])} mm</figcaption></figure>' for n, x in enumerate(c["defauts"], 1) if (d / f"defaut_{n}.jpg").is_file())
    preuves = "".join(f'<img class="preuve" src="/photos/{c["id"]}/preuve_{t}.jpg" alt="{a}">' for t, a in (("blanc", "Photo blanche"), ("raye", "Photo à bandes")) if (d / f"preuve_{t}.jpg").is_file())
    avis_ = f'<p><b class="mot {classe[c["avis"]]}">{e(joli(c["avis"]))}</b> par {e(c["inspecteur"])}, le {e(c["avis_heure"])}</p><p>{e(c["remarque"] or "")}</p>' if c["avis"] else "<p>Pas encore donné</p>"
    return servir("rapport", numero=e(c["numero"]), classe=classe[c["decision"]], decision=e(joli(c["decision"])), simulation='<p class="simu">SIMULATION : ce n’est pas une vraie voiture</p>' if c["simulation"] else "",
                  faits="".join(f"<div><dt>{e(a)}</dt><dd>{e(b)}</dd></div>" for a, b in faits), raisons="".join(f"<li>{e(x)}</li>" for x in c["raisons"]) or "<li>Photos correctes, aucun défaut trouvé</li>",
                  lignes=lignes or f'<tr><td colspan=6>{"Aucun défaut trouvé" if c["decision"] == "OK" else "Aucun défaut mesuré"}</td></tr>', plans=f'<div class="plans">{plans}</div>' if plans else "",
                  photos=preuves or ("<p>Photos effacées après la durée de conservation</p>" if d.parent.exists() and not c["photos"] and m.get("correlation") else "<p>Pas de photo pour ce contrôle</p>"), avis=avis_,
                  autres="".join(f'<li><a href="/rapport/{e(x["numero"])}?id={x["id"]}">{e(x["debut"])}</a>, {e(x["zone"])} : {e(joli(x["avis"] or x["decision"]))}</li>' for x in l if x["id"] != c["id"]) or "<li>Aucun</li>")

def entretien():
    while True:
        try:
            if n := base.purger(): T.dire(f"Photos de {n} anciens contrôles effacées")
        except Exception as e: T.dire(f"Nettoyage impossible : {type(e).__name__}")
        time.sleep(900)
threading.Thread(target=entretien, daemon=True).start()
if CONFIG["demarrage_auto"]: threading.Timer(5, direct.demarrer, ("la station",)).start()
