"""Un seul travail à la fois : photographier une voiture bonne, apprendre, contrôler."""
import collections, json, os, shutil, threading, time, traceback
from datetime import datetime
import cv2, numpy as np
import base as B, camera, detection as D, ia as IA, photos as PH, tour as Tour
from base import CONFIG, Refus
from camera import Camera, ErreurCamera
from lumiere import ErreurLumiere, Lumiere

class Arret(Exception):
    pass

NOMS = {"bosse": "Bosse", "rayure": "Rayure", "eclat": "Eclat", "fissure": "Fissure", "coulure": "Coulure", "tache": "Tache"}
BANDES = ("bosse", "coulure")  # défauts en relief : plus visibles sur la photo à bandes
LIBELLES = dict(objectif="l'objectif", distance_m="la distance", mm_par_pixel="la taille du pixel", lumiere="l'écran de lumière", distance_lumiere_m="la distance de la lumière",
                pas_bandes_px="la largeur des bandes", exposition_us="l'exposition", eclairage="l'éclairage", reglages_camera="les réglages de la caméra", camera="la caméra")

def reglages_photo(id_camera):
    """Tout ce qui change l'aspect des photos. Si cela change, il faut apprendre de nouveau."""
    r = {k: v for k, v in sorted(camera.reglages(id_camera).items()) if k not in ("nom", "actif", "zone", "petits") and v != camera.GEOMETRIE.get(k)}
    return {k: CONFIG[k] for k in LIBELLES if k not in ("camera", "reglages_camera")} | {"camera": id_camera, "reglages_camera": json.dumps(r) if r else ""}

def seule(id_camera):
    """Une seule photo par contrôle : des lampes LED, ou une lampe UV. L'écran de lumière en fait deux."""
    return CONFIG["eclairage"] == "lampes" or camera.reglages(id_camera).get("lumiere") == "uv"

def changements(avant, apres):
    a = dict(eclairage="ecran", reglages_camera="") | avant  # références faites avant le choix de l'éclairage
    return [LIBELLES[k] for k in LIBELLES if a.get(k) != apres.get(k)]

def image(f, img, jpg=0):
    ok, o = cv2.imencode(".jpg" if jpg else ".png", img, [cv2.IMWRITE_JPEG_QUALITY, jpg] if jpg else [cv2.IMWRITE_PNG_COMPRESSION, 1])
    if not ok:
        raise OSError("Photo non enregistrée")
    B.ecrire(f, o.tobytes())

def changes(ref, id_camera):
    """Ce qui oblige à refaire l'apprentissage : un réglage de photo ou le modèle d'IA."""
    e = json.loads(ref["empreinte"]); return changements(e, reglages_photo(id_camera)) + (["le modèle d'IA"] if (e.get("ia"), e.get("photos", "")) != (IA.version(), PH.version()) else [])

class Travail:
    def __init__(self, base):
        self.base, self.lumiere, self.camera = base, Lumiere(), Camera()
        camera.LUMIERE = self.lumiere
        self.nom, self.progres, self.journal = "", None, collections.deque(maxlen=200)
        self.ecran = dict(phase="attente")  # le grand écran : jamais l'ancien résultat pendant un nouveau contrôle
        self.direct = None  # le direct laisse la caméra pendant une photo
        self._verrou, self._stop, self._ref = threading.Lock(), False, (None, None)

    @property
    def libre(self):
        return not self.nom

    def dire(self, x):
        self.journal.append(f"{datetime.now():%H:%M:%S}  {x}")

    def verifier(self):
        if self._stop:
            raise Arret("Arrêté par l'opérateur")

    def avancer(self, x):
        self.verifier(); self.progres = x

    def lancer(self, nom, f, *a, ecran=None):
        with self._verrou:  # un double clic trouve la place déjà prise
            if self.nom:
                raise Refus(f"Déjà en cours : {self.nom}")
            self.nom, self._stop, self.progres = nom, False, 0
            self.ecran = ecran or dict(phase="attente")
        self.dire(f"--- {nom}")
        threading.Thread(target=self._faire, args=(f, a), daemon=True).start()

    def _faire(self, f, a):
        try:
            f(*a)
        except (Refus, Arret, ErreurCamera, ErreurLumiere) as e:
            self.dire(f"ERREUR : {e}")
        except Exception as e:
            self.dire(f"ERREUR : {self._traduire(e)}")
        finally:
            self.lumiere.demander("noir"); self.camera.fermer()
            self.nom, self.progres = "", None

    def _traduire(self, e):
        try:
            with open(B.DONNEES / "erreurs.txt", "a", encoding="utf-8") as f:
                f.write(f"{datetime.now()}\n{traceback.format_exc()}\n")
        except OSError:
            pass
        if isinstance(e, MemoryError) or "Insufficient memory" in str(e):
            return "Mémoire insuffisante : fermer les autres logiciels"
        return "Écriture impossible : vérifier la place sur le disque" if isinstance(e, OSError) else f"Erreur du programme ({type(e).__name__}), détails dans donnees/erreurs.txt"

    def deux_photos(self):
        if self.direct: self.direct.laisser(True)
        try: return self._deux_photos()
        finally:
            self.camera.fermer()
            if self.direct: self.direct.laisser(False)

    def _deux_photos(self):
        """Deux photos avec l'écran de lumière ; une seule avec les lampes LED ou une lampe UV."""
        if seule(id := self.camera.identite()):
            uv = camera.reglages(id).get("lumiere") == "uv"; self.verifier(); self.dire("Photo : " + ("lampe UV" if uv else "lampes LED")); self.lumiere.demander("noir" if uv else "blanc"); b = self.camera.photo(); self.lumiere.demander("noir")
            return b, None
        o = {}
        for k, (nom, mode) in enumerate((("blanc", "blanc"), ("raye", "bandes"))):
            self.verifier(); self.dire(f"Photo {k + 1} : lumière {'blanche' if k == 0 else 'à bandes'}")
            if self.camera.simulation:
                self.lumiere.demander(mode); time.sleep(.1)
            else:
                self.lumiere.allumer(mode, CONFIG["attente_lumiere_s"], self.verifier)
            o[nom] = self.camera.photo()
        self.lumiere.demander("noir")
        return o["blanc"], o["raye"]

    # ---------- voiture bonne ----------
    def bonne(self, numero, modele, couleur, zone, par):
        B.verifier_place(); id = self.camera.identite(); k = B.cle(modele, couleur, zone, id)
        if self.camera.simulation:
            self.camera.simu.voiture("bonne")
        blanc, raye = self.deux_photos(); self.progres = .7
        d = B.BONNES / k / numero; t = d.with_name(f"{numero}.tmp")
        shutil.rmtree(t, ignore_errors=True); t.mkdir(parents=True)
        try:
            image(t / "blanc.png", blanc)
            if raye is not None: image(t / "raye.png", raye)
            self.verifier()
            if d.exists(): shutil.rmtree(d)  # la même voiture reprise remplace la précédente
            os.replace(t, d)
        finally:
            shutil.rmtree(t, ignore_errors=True)
        e = json.dumps(reglages_photo(id))
        self.base.ecrire(("DELETE FROM bonnes WHERE cle=? AND numero=?", (k, numero)),
                         ("INSERT INTO bonnes (cle, numero, empreinte, heure, par) VALUES (?,?,?,?,?)", (k, numero, e, B.maintenant(), par)))
        self.dire(f"Voiture bonne {numero} enregistrée : {len(self.bonnes(k, e))} sur {D.CONSEILLE}")

    def bonnes(self, k, empreinte=None):
        """Voitures bonnes actives, prises avec les réglages actuels si on les donne."""
        return [b for b in self.base.lire("SELECT * FROM bonnes WHERE cle=? AND actif=1 ORDER BY id", k) if empreinte is None or not changements(json.loads(b["empreinte"]), json.loads(empreinte))]

    # ---------- apprentissage ----------
    def apprendre(self, modele, couleur, zone, par):
        B.verifier_place(); id = self.camera.identite(); self.camera.fermer(); k = B.cle(modele, couleur, zone, id); e = json.dumps(reglages_photo(id))
        l, toutes = self.bonnes(k, e), self.bonnes(k)
        if len(l) < D.MINIMUM and len(toutes) > len(l):
            quoi = sorted({x for b in toutes for x in changements(json.loads(b["empreinte"]), json.loads(e))})
            raise Refus(f"{len(l)} voitures bonnes avec les réglages actuels, il en faut au moins {D.MINIMUM}. Ce qui a changé : {', '.join(quoi)}")
        self.dire("Apprentissage en cours...")
        d = B.BONNES / k
        r = D.apprendre([(b["numero"], d / b["numero"] / "blanc.png", None if seule(id) else d / b["numero"] / "raye.png") for b in l], CONFIG["mm_par_pixel"], self.dire, self.avancer, B.DONNEES)
        self.verifier()
        v = (self.base.un("SELECT max(version) v FROM refs WHERE cle=?", k)["v"] or 0) + 1
        D.garder(r, B.fichier_reference(k, v)); c = round(float((r["mat"] == 0).mean() * 100), 1)
        self.base.ecrire(("UPDATE refs SET active=0 WHERE cle=?", (k,)),
                         ("INSERT INTO refs (cle, version, empreinte, voitures, couverture, heure, par, active) VALUES (?,?,?,?,?,?,?,1)", (k, v, json.dumps(json.loads(e) | dict(ia=IA.version(), photos=PH.version())), len(l), c, B.maintenant(), par)))
        self.dire(f"Référence version {v} prête, apprise avec {len(l)} voitures. " + (f"Bosses contrôlées sur {c:.0f} % de la zone" if c else "Rayures et éclats seulement"))

    def entrainer(self, par):
        """Entraîne l'IA avec les photos encadrées, puis refait l'apprentissage de chaque zone déjà prête."""
        self.dire("Entraînement de l'IA. On peut arrêter : le modèle actuel reste en service")
        if not PH.entrainer(self.base, self.dire, lambda x: self.avancer(.9 * x)): return
        id = self.camera.identite() if self.camera.etat != "absente" else ""
        for m, c, z in ((m, c, z) for m in CONFIG["modeles"] for c in CONFIG["couleurs"] for z in CONFIG["zones"]):
            if self.base.reference(B.cle(m, c, z, id or "x")):
                try: self.dire(f"{m}, {c}, {z} : nouvel apprentissage"); self.apprendre(m, c, z, par)
                except Refus as e: self.dire(f"{m}, {c}, {z} : {e}")
        self.dire("Nouveau modèle en service")

    def revenir(self, modele, couleur, zone):
        """Remet en service la version précédente."""
        with self._verrou:
            if self.nom:
                raise Refus(f"Déjà en cours : {self.nom}")
            k = B.cle(modele, couleur, zone, self.camera.identite()); a = self.base.reference(k)
            p = a and self.base.un("SELECT * FROM refs WHERE cle=? AND version<? ORDER BY version DESC LIMIT 1", k, a["version"])
            if not p or not B.fichier_reference(k, p["version"]).is_file():
                raise Refus("Pas de version précédente")
            self.base.ecrire(("UPDATE refs SET active=0 WHERE cle=?", (k,)), ("UPDATE refs SET active=1 WHERE id=?", (p["id"],)))
        self.dire(f"Retour à la version {p['version']}")
        return p["version"]

    # ---------- contrôle ----------
    def reference(self, modele, couleur, zone):
        """Référence utilisable avec les réglages actuels, sinon un refus clair."""
        id = self.camera.identite(); k = B.cle(modele, couleur, zone, id); a = self.base.reference(k)
        if not a:
            raise Refus(f"Pas encore d'apprentissage pour {modele}, {couleur}, {zone} avec cette caméra")
        if quoi := changes(a, id):
            raise Refus(f"Nouvel apprentissage nécessaire : {', '.join(quoi)} a changé")
        return k, a, id

    def charger_reference(self, k, a):
        c = self._ref
        if c[0] != a["id"]: self._ref = (None, None); c = self._ref = (a["id"], D.charger(B.fichier_reference(k, a["version"])))
        return c[1]

    def controler(self, numero, modele, couleur, zone, par, etat_simu="hasard"):
        """Commence un contrôle. L'écran passe tout de suite à « contrôle en cours »."""
        if self.nom:
            raise Refus(f"Déjà en cours : {self.nom}")
        self.ecran = dict(phase="attente")  # même si le contrôle est refusé, l'ancien résultat disparaît
        B.verifier_place()
        if CONFIG["tour_s"]:  # la pièce tourne : pas de référence, l'IA des photos regarde tout le tour
            if not PH.active(): raise Refus("IA des photos absente : relancer DEMARRER.bat avec internet, ou l'entraîner dans Réglages")
            return self.lancer(f"Contrôler {numero}", self._controler, numero, modele, couleur, zone, par, "", dict(version=0), self.camera.identite(), etat_simu, ecran=dict(phase="en cours", numero=numero))
        k, a, id = self.reference(modele, couleur, zone)
        self.lancer(f"Contrôler {numero}", self._controler, numero, modele, couleur, zone, par, k, a, id, etat_simu, ecran=dict(phase="en cours", numero=numero))

    def _controler(self, numero, modele, couleur, zone, par, k, a, id_camera, etat_simu):
        debut, t0 = B.maintenant(), time.time()
        try:
            id = self.base.ecrire(("INSERT INTO controles (numero, modele, couleur, zone, camera, version, simulation, etat, operateur, debut) VALUES (?,?,?,?,?,?,?,'en cours',?,?)",
                                   (numero, modele, couleur, zone, id_camera, a["version"], int(self.camera.simulation), par, debut)))
        except Exception:
            self.ecran = dict(phase="erreur", numero=numero, raison="Résultat non enregistré : vérifier le disque"); raise
        r, photos, erreur = dict(decision=D.A_VERIFIER, defauts=[], raisons=[], correlation=0, couverture=0, images={}), 0, None
        try:
            if CONFIG["tour_s"]: r = self._tour(r, dict(id=id, debut=debut), etat_simu)
            else:
                ref = self.charger_reference(k, a)
                if self.camera.simulation:
                    self.camera.simu.voiture(etat_simu)
                self.progres = .15; blanc, raye = self.deux_photos(); self.camera.fermer()
                self.avancer(.4); self.dire("Analyse en cours...")
                r = D.controler(ref, blanc, raye); self.avancer(.85)
                self._enregistrer_photos(dict(id=id, debut=debut), blanc, raye, r)
            photos = 1
        except Exception as e:  # après une erreur : jamais OK
            erreur = str(e) if isinstance(e, (Refus, Arret, ErreurCamera, ErreurLumiere)) else self._traduire(e)
            if r["decision"] == D.OK: r["decision"] = D.A_VERIFIER
            r["raisons"] = [*r["raisons"], erreur]
        m = dict(duree_s=round(time.time() - t0, 1), correlation=round(r["correlation"], 3), couverture=r["couverture"], mm=CONFIG["mm_par_pixel"], eclairage="lampes" if seule(id_camera) else CONFIG["eclairage"], ia=IA.version(), **r.get("tour", {}))
        try:
            self.base.ecrire(("UPDATE controles SET etat='fini', decision=?, raisons=?, defauts=?, mesures=?, photos=?, fin=? WHERE id=?",
                              (r["decision"], json.dumps(r["raisons"], ensure_ascii=False), json.dumps(r["defauts"]), json.dumps(m), photos, B.maintenant(), id)))
        except Exception:
            self.ecran = dict(phase="erreur", numero=numero, raison="Résultat non enregistré : vérifier le disque"); raise
        self.ecran = dict(phase="resultat", id=id)
        if erreur: self.dire(f"ERREUR : {erreur}")
        self.dire(f"{numero} : {r['decision'].replace('A V', 'À V')} en {m['duree_s']:.0f} s")

    def _tour(self, r, c, etat_simu):
        """La pièce tourne : le direct continue de filmer pendant que l'IA regarde un tour complet."""
        d = self.direct; f = next((f for f in list(d.flux.values()) if d.principale(f)), None)
        if f is None: raise ErreurCamera("Caméra absente : vérifier le câble")
        d.tour = True
        try:
            if not seule(self.camera.identite()): self.lumiere.demander("blanc")
            Tour.attendre_camera(f, self.verifier)
            if self.camera.simulation:
                f.pilote.tourner(etat_simu)
                while f.numero != f.pilote.numero: self.verifier(); time.sleep(.05)
                n = f.n
                while f.n < n + 2: self.verifier(); time.sleep(.05)
            self.dire(f"Un tour complet : {CONFIG['tour_s']:g} s"); l, doutes, images, chiffres = Tour.faire(f, self.avancer)
        finally: d.tour = False; f._oublier()
        decision, raisons = Tour.decider(l, doutes)
        def remplir(t):
            image(t / "preuve_blanc.jpg", images["preuve"], 88)
            for n, x in enumerate(images["gros"][:24], 1): image(t / f"defaut_{n}.jpg", x, 90)
        self._dossier(c, remplir)
        return r | dict(decision=decision, defauts=l, raisons=[*raisons, "Pièce en rotation : les bosses peu profondes ne sont pas contrôlées"], tour=dict(tour_s=CONFIG["tour_s"], ia_photos=PH.version() or "de départ", **chiffres))

    def _dossier(self, c, remplir):
        """Le dossier de photos complet, ou rien."""
        d = B.dossier_controle(c); t = d.with_name(d.name + ".tmp"); shutil.rmtree(t, ignore_errors=True); t.mkdir(parents=True)
        try: remplir(t); os.replace(t, d)
        finally: shutil.rmtree(t, ignore_errors=True)

    def _enregistrer_photos(self, c, blanc, raye, r):
        """Photos originales, photos de preuve et gros plans : tout le dossier, ou rien."""
        d = B.dossier_controle(c); t = d.with_name(d.name + ".tmp")
        shutil.rmtree(t, ignore_errors=True); t.mkdir(parents=True)
        try:
            image(t / "blanc.jpg", blanc, 95)
            if raye is not None: image(t / "raye.jpg", raye, 95)
            v = {n: cv2.cvtColor(i, cv2.COLOR_GRAY2BGR) for n, i in r["images"].items()}; r["images"] = {}; vue = lambda x: "raye" if x["type"] in BANDES and "raye" in v else "blanc"
            for n, x in enumerate(r.get("morceaux", ()), 1):
                with open(t / f"ia_{n}.npz", "wb") as f: np.savez_compressed(f, **x)
            for n, x in enumerate(r["defauts"], 1):  # gros plans sans dessin, puis cadres rouges
                i = v[vue(x)]; h, l = i.shape[:2]; c = min(max(110, int(max(x["boite"][2:]) * .8)), min(h, l) // 2)
                a, b = min(max(x["x"], c), l - c), min(max(x["y"], c), h - c)
                if n <= 24: image(t / f"defaut_{n}.jpg", cv2.resize(i[b - c:b + c, a - c:a + c], (420, 420), interpolation=cv2.INTER_AREA), 90)
            for n, i in v.items():
                h, l = i.shape[:2]; e = max(1, l / 1800); p = cv2.resize(i, None, fx=1 / e, fy=1 / e, interpolation=cv2.INTER_AREA)
                for j, x in enumerate(r["defauts"], 1):
                    if vue(x) != n: continue
                    bx, by, bl, bh = (int(z / e) for z in x["boite"]); texte = f"{j}. {NOMS[x['type']]} {x['taille_mm']} mm".replace(".", ",").replace(",", ".", 1)
                    larg = cv2.getTextSize(texte, 0, 1.1, 2)[0][0]
                    cv2.rectangle(p, (bx - 6, by - 6), (bx + bl + 6, by + bh + 6), (0, 0, 255), 3)
                    cv2.putText(p, texte, (max(4, min(bx - 6, p.shape[1] - larg - 4)), by - 14 if by > 40 else by + bh + 40), 0, 1.1, (0, 0, 255), 2, cv2.LINE_AA)
                image(t / f"preuve_{n}.jpg", p, 88)
            os.replace(t, d)
        finally:
            shutil.rmtree(t, ignore_errors=True)
