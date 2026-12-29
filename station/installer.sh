#!/bin/bash
# Installation de Station Caisse sur Ubuntu - par Reda OUZIDANE
# Taper : bash installer.sh     (internet est nécessaire seulement pendant l'installation)
# On peut relancer ce script sans risque : il garde les photos, les comptes et les réglages.
ICI="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"; STATION="$HOME/station-caisse"; JOURNAL="$HOME/installation-station-caisse.txt"
stop() { echo "ARRÊT : $1. Détails : $JOURNAL"; exit 1; }
faire() { "$@" >>"$JOURNAL" 2>&1; }
date >"$JOURNAL"
[ "$(id -u)" = 0 ] && stop "ne pas mettre sudo devant, taper seulement : bash installer.sh"
[ -f "$ICI/main.py" ] || stop "les programmes ne sont pas à côté du script"

echo "1/5  Outils de base (Ubuntu demande votre mot de passe)"
sudo -v || stop "mot de passe refusé"
faire sudo apt-get update || stop "pas d'accès à internet"
faire sudo apt-get install -y python3-venv libgl1 libglib2.0-0 || stop "outils de base non installés"

echo "2/5  Copie dans $STATION"
mkdir -p "$STATION"
if [ "$ICI" != "$STATION" ]; then
  cp "$ICI"/*.py "$ICI"/*.txt "$ICI"/*.sh "$ICI"/*.md "$ICI"/*.service "$STATION"/ && cp -r "$ICI"/templates "$ICI"/static "$ICI"/tests "$ICI"/modele "$ICI"/entrainement "$ICI"/interface "$ICI"/essai "$STATION"/ || stop "copie impossible"
  [ -f "$STATION/config.json" ] || cp "$ICI/config.json" "$STATION"/ || stop "copie impossible"
fi
cd "$STATION" || stop "dossier introuvable"

echo "3/5  Bibliothèques Python (quelques minutes)"
[ -x env/bin/python ] || faire python3 -m venv env || stop "environnement Python impossible"
faire env/bin/pip install -r requirements.txt || stop "téléchargement impossible"
faire env/bin/pip install -r requirements-ia.txt --index-url https://download.pytorch.org/whl/cpu || echo "     Outils d'entraînement de l'IA non installés : relancer ce script plus tard"
faire sudo usermod -aG video "$(id -un)"   # droit d'utiliser une caméra USB

echo "4/5  Démarrage automatique"
sed "s#DOSSIER#$STATION#g; s#UTILISATEUR#$(id -un)#g" station.service | sudo tee /etc/systemd/system/station-caisse.service >/dev/null
faire sudo systemctl daemon-reload; faire sudo systemctl enable station-caisse
faire sudo systemctl restart station-caisse || stop "le service ne démarre pas"

echo "5/5  Essai"
PORT=$(env/bin/python -c "import json; print(json.load(open('config.json'))['port'])")
for i in $(seq 30); do sleep 1; env/bin/python -c "import urllib.request as u; u.urlopen('http://localhost:$PORT/api/ecran', timeout=2)" 2>/dev/null && OK=1 && break; done
[ -n "$OK" ] || stop "la station ne répond pas. Taper : journalctl -u station-caisse -n 30"
echo "INSTALLATION RÉUSSIE. Ouvrir : http://localhost:$PORT"
