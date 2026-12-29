# VisioCaisse, la station de contrôle de la caisse

Par Reda OUZIDANE.

La station montre toutes les caméras branchées en direct, entoure les défauts sur l'image, enregistre tout en vidéo et fait les rapports. Elle cherche les bosses, les rayures, les éclats, les fissures, les coulures et les taches, sans internet et sans carte graphique.

**Le programme a été essayé en simulation seulement. Cela ne prouve pas qu'il marche sur une vraie voiture.** Avant de l'utiliser en production, comparer ses résultats à ceux d'un inspecteur sur de vraies voitures, bonnes et abîmées.

## Installer et démarrer

**Windows** : double-cliquer sur `DEMARRER.bat`. La première fois, il télécharge et installe tout, puis il pose une icône **VisioCaisse** sur le bureau. Ensuite, cliquer sur l'icône. Internet est nécessaire seulement la première fois.

**Ubuntu** : dans ce dossier, clic droit, « Ouvrir dans un terminal », puis `bash installer.sh`. La station démarre ensuite toute seule avec l'ordinateur.

La page s'ouvre sur <http://localhost:8080>. La première fois, elle demande de créer le compte admin.

## Les pages

| Page | Contenu |
|---|---|
| **Direct** | Les caméras en direct, les défauts entourés, le contrôle d'une voiture. **START** filme et cherche les défauts, **STOP** arrête |
| **Enregistrements** | Les vidéos, les défauts vus en direct et les voitures contrôlées, jour par jour |
| **Réglages** | Caméras (zoom, rotation, exposition...), apprentissage, entraînement de l'IA, programme, schéma technique |
| **Rapports** | Chiffres, graphiques et liste des voitures, en Excel ou en PDF |
| **Utilisateurs** | Les comptes. Page visible par l'admin seulement |

Le direct entoure chaque défaut d'un **carré rouge**, avec son nom. Le carré suit la pièce quand elle bouge, et chaque défaut est compté une seule fois. Les mêmes carrés sont dans les vidéos enregistrées. Le direct regarde une seule photo : il montre les défauts, mais ne dit jamais OK. La décision OK, À VÉRIFIER ou NON OK vient du contrôle de la voiture.

## Essayer sans matériel

Sans caméra, la station fonctionne en **SIMULATION**, écrit en violet sur toutes les pages. Pour l'essayer avec une caméra branchée : Réglages, Programme, type « Simulation ».

1. Réglages, Apprentissage : écrire un numéro, puis **Photographier**. Recommencer avec 20 numéros différents (10 au minimum).
2. Cliquer sur **Apprendre**.
3. Direct : cliquer sur **START**. Pour un contrôle, écrire un numéro, puis **Contrôler**.

## Brancher le vrai matériel

1. **Caméra** : la brancher. La station la reconnaît et la choisit toute seule. Une Basler passe avant une caméra USB, puis la caméra du portable.
   - Une caméra déjà branchée au démarrage est seulement proposée : cliquer sur « L'utiliser pour les contrôles ».
   - Si la caméra est débranchée, la station le dit et attend son retour. Elle ne passe jamais toute seule en simulation.
   - Pour choisir à la main, ou pour un téléphone : Réglages, Programme.
   - Basler : la caméra et l'ordinateur doivent être sur le même réseau. Régler l'adresse avec « pylon IP Configurator », puis fermer pylon Viewer.
   - Téléphone : installer IP Webcam, démarrer le serveur, écrire l'adresse qui finit par `/photo.jpg`.
2. **Lumière**, avec l'écran LG : ouvrir <http://localhost:8080/lumiere>, déplacer la page sur l'écran LG, puis F11. Couper la mise en veille de l'écran et ses réglages automatiques d'image.
3. **Image** : dans Réglages, Caméras, régler le zoom, la rotation et l'exposition en regardant l'image. Tourner la bague de l'objectif jusqu'à une image nette. Chaque caméra montre seulement les réglages qu'elle accepte.
4. **Taille d'un pixel** : photographier une règle posée sur le panneau, puis diviser la longueur en mm par la longueur en pixels.
5. Photographier 20 voitures bonnes différentes, puis Apprendre. Le faire pour chaque modèle, couleur et zone.

Si la caméra, l'objectif, la lumière ou une distance change, écrire le changement dans Réglages : la station demande alors un nouvel apprentissage. **Elle ne peut pas deviner un changement qui n'est pas écrit.**

## Deux montages possibles

| | Lampes LED (schéma technique) | Écran LG |
|---|---|---|
| Photos par voiture | 1 | 2 |
| Rayures, éclats, fissures, taches | oui | oui |
| Bosses | **non** | oui |

Choisir dans Réglages, « Éclairage ». Réglages, **Schéma technique**, montre les deux montages et s'imprime en PDF. Avec les lampes, une bosse ne se voit pas sur une seule photo : la station l'écrit sur chaque résultat.

## Pièce ou voiture qui tourne

Dans Réglages, Programme, « Pièce qui tourne », écrire la **durée d'un tour** en secondes et la distance entre le centre et le point le plus loin. Écrire 0 pour une pièce immobile.

Ensuite, dans Direct : écrire le numéro, puis **Contrôler**. La station regarde un tour complet et donne une seule décision, avec un rapport. Il n'y a pas d'apprentissage à faire : c'est l'IA des photos qui cherche, sur n'importe quelle pièce.

- **NON OK** : au moins un défaut de 2,5 mm ou plus, vu deux fois.
- **À VÉRIFIER** : point plus petit ou vu une seule fois, photo sombre, trop claire ou floue, rotation trop rapide, ou pièce qui n'a pas tourné.
- **OK** : tout le tour a été bien vu, sans défaut, **et** l'IA a été entraînée avec vos photos et a trouvé au moins 95 % des défauts à son examen. Avant cela, la station ne dit jamais OK en rotation.

La lumière compte beaucoup. Pour une image sans flou, le temps de pose doit être court : 1,35 ms au maximum pour une voiture qui fait un tour en 60 s (2,4 m du centre au bord, 0,34 mm par pixel). La station calcule cette valeur et limite la caméra Basler toute seule. Il faut donc des lampes fortes. L'écran LG à bandes ne sert pas en rotation : les bosses peu profondes ne sont pas contrôlées.

## Caméra Basler a2A5328-4gcBAS

| | Valeur donnée par Basler |
|---|---|
| Image | 5328 × 4608 pixels, 24,4 Mpx |
| Vitesse | 4,2 images par seconde, 4,8 avec le réseau réglé pour cela |
| Temps de pose | de 16 µs à 10 s |
| Réseau | Gigabit Ethernet, alimentation PoE (802.3af) |

La version PRO a le même capteur et les mêmes limites. La station passe la caméra en noir et blanc (Mono 8), choisit la meilleure taille de paquets réseau et la vitesse maximum. Pour 4,8 images par seconde, activer les « Jumbo Frames » sur la carte réseau et sur le switch. Source : [documentation Basler](https://docs.baslerweb.com/a2a5328-4gcbas). La station a été essayée avec la caméra **émulée** de Basler, pas avec la vraie.

## Entraîner l'IA avec ses propres photos

1. Réglages, **Entraîner l'IA** : cliquer sur **Prendre la photo** avec la caméra de la station, ou glisser des photos. Mettre des défauts, et aussi des pièces sans défaut.
2. Sur chaque photo, choisir le type, puis tirer un cadre serré autour du défaut. Sans défaut : « Aucun défaut sur cette photo ».
3. Cliquer sur **Entraîner l'IA**. Il faut 20 photos au minimum ; 300 ou plus sont conseillées, avec 50 défauts de chaque type.
4. Refaire l'apprentissage de chaque zone.

Une photo sur cinq n'est pas apprise : elle sert d'examen. La page montre le résultat de cet examen. Un nouveau modèle moins bon que l'ancien n'est pas mis en service. Les photos restent sur l'ordinateur.

Prendre les photos avec la caméra et la lumière de la station. Des photos de téléphone aident moins.

## Comment l'IA décide

1. Le programme apprend la caisse parfaite avec les voitures bonnes. Pour chaque point, il calcule l'écart : z = |x − μ| / σ.
2. Des seuils entourent les grands écarts.
3. Un réseau de neurones lit les cartes d'écart. Il trouve des défauts trop faibles pour les seuils, donne le type et sa confiance en %.

L'IA peut ajouter un défaut, jamais en effacer un. Si elle ne confirme pas un défaut, il reste affiché avec « Non confirmé par l'IA ». Si elle tombe en panne, le résultat est À VÉRIFIER, jamais OK.

Pendant l'apprentissage, l'IA regarde aussi les voitures bonnes. Si l'une d'elles semble avoir un défaut, le journal le dit : aller la regarder.

Une deuxième IA regarde directement la photo. Sur une caméra sans apprentissage, c'est elle qui cherche les défauts :

- **IA de départ** : fournie avec le programme, elle marche dès le premier START, en direct seulement. Elle ne connaît pas vos pièces.
- **IA des photos** : elle remplace l'IA de départ après l'entraînement avec vos photos. Elle sert aussi aux contrôles.

Aucune IA ne trouve tout : garder un inspecteur.

## Résultats

| Résultat | Quand |
|---|---|
| **OK** | Toutes les photos sont correctes et il n'y a aucun défaut |
| **À VÉRIFIER** | Points de moins de 2,5 mm, photo absente, floue ou trop claire, voiture mal placée, erreur ou arrêt |
| **NON OK** | Au moins un défaut de 2,5 mm ou plus |

L'inspecteur confirme ou corrige ensuite. Les deux décisions sont gardées.

La station affiche la part de la zone où les bosses sont vraiment contrôlées. Près d'une poignée, d'un joint ou d'un plastique mat, il n'y a pas de reflet : une bosse n'y est pas visible.

## Comptes

| Rôle | Peut faire |
|---|---|
| Utilisateur | Regarder le direct, les enregistrements, les réglages et les rapports |
| Admin | Tout : contrôler, régler, entraîner, gérer les comptes |

Le compte s'ouvre avec un email ou un nom. Après 5 erreurs, il faut attendre une minute.

Mot de passe oublié : `env/bin/python comptes.py motdepasse NOM` (Windows : `env\Scripts\python.exe`).

La page s'ouvre seulement sur l'ordinateur de la station. Pour l'ouvrir au réseau, il faut changer `adresse_ecoute` dans `config.json`. Les mots de passe circuleraient alors sans chiffrement : le faire seulement sur un réseau isolé.

## Vidéos

START enregistre toutes les caméras allumées, par morceaux de 3 minutes. Quand 50 Go sont pleins, ou après 90 jours, les plus anciennes sont effacées. Les deux limites se changent dans Réglages, Programme. Les caméras peuvent filmer des personnes : les prévenir, et suivre les règles de l'entreprise.

## Sauvegarder et restaurer

- Sauvegarder : Réglages, Programme, ou `env/bin/python base.py sauver /media/moi/MA-CLE`
- Restaurer :
  1. `sudo systemctl stop station-caisse`
  2. `env/bin/python base.py restaurer /media/moi/MA-CLE/station-caisse-....tar.gz`
  3. `sudo systemctl start station-caisse`

L'archive est vérifiée avant de remplacer quoi que ce soit. Les données remplacées restent dans un dossier `donnees-avant-...`, à effacer à la main. L'archive contient les photos et les comptes, sans chiffrement : ranger la clé en lieu sûr. Les vidéos ne sont pas dans l'archive.

## Chiffres mesurés, en simulation

Mesures du 26 décembre 2026 sur des panneaux simulés de 2 Mpx, photographiés avec l'écran LG simulé. Les voitures jugées n'ont servi ni à apprendre, ni à régler le programme. Chaque essai compte 24 voitures bonnes et 24 voitures abîmées.

| | Objectif | Essai normal | Autre forme de panneau | Défauts très pâles | Lampes LED |
|---|---|---|---|---|---|
| Rayures trouvées | 95 % | 24 sur 24 | 24 sur 24 | **21 sur 24** | 36 sur 36 |
| Éclats trouvés | 95 % | 24 sur 24 | 24 sur 24 | 24 sur 24 | 24 sur 24 |
| Bosses trouvées | 90 % | 24 sur 24 | 24 sur 24 | 24 sur 24 | pas contrôlées |
| Fissures trouvées | | 24 sur 24 | 24 sur 24 | 24 sur 24 | 24 sur 24 |
| Coulures trouvées | | 24 sur 24 | 24 sur 24 | 24 sur 24 | 36 sur 36 |
| Taches trouvées | | 24 sur 24 | 24 sur 24 | 24 sur 24 | 24 sur 24 |
| Voitures bonnes jugées NON OK | 5 % au maximum | 0 sur 24 | **2 sur 24** | 0 sur 24 | 0 sur 24 |
| Voitures bonnes jugées À VÉRIFIER | | 2 sur 24 | **19 sur 24** | 2 sur 24 | 3 sur 24 |
| Temps d'analyse le plus long | 60 s | 4,9 s | 5,0 s | 4,7 s | 3,8 s |

Défauts de l'essai normal : rayure de 10 mm sur 0,5 mm, éclat de 2 mm, bosse de 20 mm et 0,1 mm de profondeur, fissure de 30 mm, coulure de 30 mm, tache de 15 mm.

À savoir :

- Deux objectifs sont manqués : les rayures très pâles, et les fausses alarmes sur l'autre forme de panneau (8,3 %). Sur cette forme, la poussière donne aussi beaucoup de « À VÉRIFIER ».
- Avec 24 voitures par essai, un résultat parfait ne prouve pas 100 %.
- Le nom du défaut est parfois faux : 20 rayures sur 24 ont le bon nom dans l'essai normal, 25 sur 36 avec les lampes.
- En 24 Mpx, la mesure date d'avant l'IA : 40 rayures, éclats et bosses trouvés sur 40, 0 fausse alarme sur 20, 32,7 s au plus. Elle n'a pas été refaite avec l'IA.
- La simulation est plus facile que la réalité : pas de reflets de l'atelier, pas de saleté.
- Les bosses près de la poignée et du joint n'ont pas été essayées : cette zone n'est pas contrôlée.
- L'ordinateur d'essai était sous Windows, avec un Intel i7-13650HX et 16 Go de mémoire.

Essayé aussi : la caméra d'un PC portable, un faux téléphone et la caméra **émulée** de Basler. Pas essayé : une vraie caméra Basler, l'écran LG, une vraie voiture, l'installation sur Ubuntu.

## Vérifier le programme

- Pannes et règles : `env/bin/python -m unittest tests.test_station tests.test_ia tests.test_serveur tests.test_tour tests.test_basler`
- Détection : `env/bin/python tests/mesures.py --essais 60`, avec `--24mpx` pour la taille de la vraie caméra

## Les fichiers

| Fichier | Rôle |
|---|---|
| `main.py` | démarre tout |
| `serveur.py` | pages web, droits et commandes |
| `travail.py` | un travail à la fois : voiture bonne, apprendre, contrôler |
| `detection.py` | alignement, apprentissage, seuils, décision |
| `direct.py` | caméras en direct, vidéos et défauts vus en direct |
| `suivi.py` | déplace les carrés rouges avec la pièce |
| `tour.py` | contrôle d'une pièce qui tourne |
| `ia.py`, `modele/` | réseau de neurones et sa fiche |
| `photos.py` | photos de l'admin et IA des photos |
| `entrainement/` | programmes d'entraînement des deux IA |
| `materiel.py` | reconnaît les caméras, écrans et clés USB branchés |
| `camera.py`, `lumiere.py` | caméra et écran de lumière |
| `base.py` | réglages, base de données, photos, sauvegarde |
| `comptes.py` | comptes et mots de passe |
| `simulation.py` | panneaux fabriqués |
| `interface/`, `static/` | pages en React, et les mêmes pages prêtes à servir |
| `donnees/` | créé au démarrage : photos, vidéos, références et résultats |
