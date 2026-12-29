"""Station d'essai dans un dossier temporaire : jamais les vraies données, ni les réglages choisis sur cette station."""
import json, os, shutil, sys, tempfile, time
from pathlib import Path
RACINE = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(RACINE))
TEMP = Path(tempfile.mkdtemp(prefix="station-essai-"))
os.environ["STATION_DOSSIER"] = str(TEMP); os.environ["STATION_SANS_CAMERA"] = "1"  # et jamais la vraie caméra de cet ordinateur
CHOIX = ("Modele 1", "Blanc", "Porte avant")
(TEMP / "config.json").write_text(json.dumps(json.loads((RACINE / "config.json").read_text(encoding="utf-8")) | dict(
    camera="simulation", camera_auto=False, cameras={}, choix=[], tour_s=0, eclairage="ecran", usine_url="", usine_dossier="", usine_jeton="", usine_cle="", simulation_24mpx=False, attente_lumiere_s=.2, disque_minimum_go=1, disque_alerte_go=1)), encoding="utf-8")

def attendre(t, delai=120):
    fin = time.time() + delai
    while not t.libre:
        if time.time() > fin: raise TimeoutError(t.nom)
        time.sleep(.02)

def apprendre(t, n=12):
    """n voitures bonnes simulées, puis une référence."""
    for k in range(n):
        t.lancer("bonne", t.bonne, f"BONNE-{k + 1:02d}", *CHOIX, "essai"); attendre(t)
    t.lancer("apprendre", t.apprendre, *CHOIX, "essai"); attendre(t)

def nettoyer():
    shutil.rmtree(TEMP, ignore_errors=True)
