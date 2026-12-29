<div align="center">

# VisioCaisse

**Une station qui voit les rayures, les éclats et les bosses d'une carrosserie, en direct, et les entoure en rouge.**

<img src="docs/voiture-3d.webp" alt="Une voiture en images de synthèse passe dans un tunnel de lumière. La caméra zoome sur une rayure, une bosse, puis des micro-rayures sous une lampe ultraviolette. Un carré rouge entoure chaque défaut." width="100%">

Par **Reda Ouzidane**

[Modèle 3D](#la-station-en-3d) · [Ce qu'elle fait](#ce-que-fait-la-station) · [La logique](#la-logique) · [Les maths](#les-maths) · [Résultats](#résultats-mesurés) · [Matériel](#matériel-conseillé) · [Installation](#installation)

**[Présentation en PDF](docs/VisioCaisse-presentation.pdf)** : l'essentiel en 14 diapositives

**[Dossier technique en PDF](docs/VisioCaisse-dossier-technique.pdf)** : le système, la machine, l'IA, les maths et les preuves, en 17 pages

</div>

> **In English.** VisioCaisse is a car-body inspection station. It finds scratches, chips, dents, cracks, paint runs and stains on live video and draws a red box around each one. It works with USB webcams, industrial cameras (Basler, GigE Vision, USB3 Vision, GenTL), network cameras (ONVIF, RTSP) and phones. It runs on a normal PC, without a graphics card, and nothing leaves the factory network. The backend is Python (FastAPI, PyTorch, OpenVINO, OpenCV) and the interface is React. The rest of this page is in French; the diagrams, formulas and numbers read the same in any language.

---

## La station en 3D

Ce modèle est interactif : **le faire tourner avec la souris**, zoomer avec la molette. On y voit la voiture, six caméras avec leur champ de vision, et deux arches de lumière.

```stl
solid visiocaisse
facet normal -0.95 -0.24 -0.2
outer loop
vertex -221.8 -52.8 38
vertex -217.3 -59.3 24
vertex -215 -74.8 32
endloop
endfacet
facet normal -0.95 -0.24 -0.2
outer loop
vertex -219.5 -68.3 46
vertex -221.8 -52.8 38
vertex -215 -74.8 32
endloop
endfacet
facet normal -0.98 -0.17 0.04
outer loop
vertex -223.6 -50.3 68
vertex -221.8 -52.8 38
vertex -219.5 -68.3 46
endloop
endfacet
facet normal -0.91 0.23 -0.35
outer loop
vertex -221.8 -65 54
vertex -223.6 -50.3 68
vertex -219.5 -68.3 46
endloop
endfacet
facet normal -0.98 -0.17 0.05
outer loop
vertex -221.8 -52.8 92
vertex -223.6 -50.3 68
vertex -221.8 -65 54
endloop
endfacet
facet normal -0.98 -0.17 0.05
outer loop
vertex -220.1 -67.5 78
vertex -221.8 -52.8 92
vertex -221.8 -65 54
endloop
endfacet
facet normal -0.73 -0.51 0.45
outer loop
vertex -216.1 -61 92
vertex -221.8 -52.8 92
vertex -220.1 -67.5 78
endloop
endfacet
facet normal -0.6 -0.65 0.47
outer loop
vertex -217.3 -71.5 76
vertex -216.1 -61 92
vertex -220.1 -67.5 78
endloop
endfacet
facet normal -0.82 -0.45 0.36
outer loop
vertex -208.1 -72.4 96
vertex -216.1 -61 92
vertex -217.3 -71.5 76
endloop
endfacet
facet normal -0.82 -0.45 0.36
outer loop
vertex -209.2 -83 80
vertex -208.1 -72.4 96
vertex -217.3 -71.5 76
endloop
endfacet
facet normal -0.75 -0.53 0.4
outer loop
vertex -139.2 -170.7 96
vertex -208.1 -72.4 96
vertex -209.2 -83 80
endloop
endfacet
facet normal -0.75 -0.53 0.4
outer loop
vertex -149.6 -168.2 80
vertex -139.2 -170.7 96
vertex -209.2 -83 80
endloop
endfacet
facet normal -0.7 -0.62 0.36
outer loop
vertex -131.2 -182.2 92
vertex -139.2 -170.7 96
vertex -149.6 -168.2 80
endloop
endfacet
facet normal -0.7 -0.62 0.36
outer loop
vertex -141.5 -179.7 76
vertex -131.2 -182.2 92
vertex -149.6 -168.2 80
endloop
endfacet
facet normal -0.75 -0.53 0.4
outer loop
vertex -125.5 -190.4 92
vertex -131.2 -182.2 92
vertex -141.5 -179.7 76
endloop
endfacet
facet normal -0.76 -0.24 0.6
outer loop
vertex -138.7 -183.8 78
vertex -125.5 -190.4 92
vertex -141.5 -179.7 76
endloop
endfacet
facet normal -0.49 -0.87 0.05
outer loop
vertex -123.8 -192.9 68
vertex -125.5 -190.4 92
vertex -138.7 -183.8 78
endloop
endfacet
facet normal -0.49 -0.87 0.05
outer loop
vertex -136.9 -186.2 54
vertex -123.8 -192.9 68
vertex -138.7 -183.8 78
endloop
endfacet
facet normal -0.4 -0.91 -0.05
outer loop
vertex -125.5 -190.4 38
vertex -123.8 -192.9 68
vertex -136.9 -186.2 54
endloop
endfacet
facet normal -0.55 -0.82 -0.18
outer loop
vertex -139.2 -183 46
vertex -125.5 -190.4 38
vertex -136.9 -186.2 54
endloop
endfacet
facet normal -0.55 -0.81 -0.2
outer loop
vertex -130.1 -183.9 24
vertex -125.5 -190.4 38
vertex -139.2 -183 46
endloop
endfacet
facet normal -0.55 -0.81 -0.2
outer loop
vertex -143.8 -176.4 32
vertex -130.1 -183.9 24
vertex -139.2 -183 46
endloop
endfacet
facet normal -0.62 -0.43 -0.66
outer loop
vertex -217.3 -59.3 24
vertex -130.1 -183.9 24
vertex -143.8 -176.4 32
endloop
endfacet
facet normal -0.62 -0.43 -0.66
outer loop
vertex -215 -74.8 32
vertex -217.3 -59.3 24
vertex -143.8 -176.4 32
endloop
endfacet
facet normal -0.61 0.62 -0.49
outer loop
vertex -190.9 -23.8 36
vertex -186.3 -30.3 22
vertex -217.3 -59.3 24
endloop
endfacet
facet normal -0.61 0.62 -0.49
outer loop
vertex -221.8 -52.8 38
vertex -190.9 -23.8 36
vertex -217.3 -59.3 24
endloop
endfacet
facet normal -0.68 0.73 -0.05
outer loop
vertex -192 -22.1 73
vertex -190.9 -23.8 36
vertex -221.8 -52.8 38
endloop
endfacet
facet normal -0.65 0.75 -0.1
outer loop
vertex -223.6 -50.3 68
vertex -192 -22.1 73
vertex -221.8 -52.8 38
endloop
endfacet
facet normal -0.67 0.73 0.12
outer loop
vertex -190.3 -24.6 97
vertex -192 -22.1 73
vertex -223.6 -50.3 68
endloop
endfacet
facet normal -0.67 0.73 0.12
outer loop
vertex -221.8 -52.8 92
vertex -190.3 -24.6 97
vertex -223.6 -50.3 68
endloop
endfacet
facet normal -0.27 0.13 0.95
outer loop
vertex -184 -33.6 100
vertex -190.3 -24.6 97
vertex -221.8 -52.8 92
endloop
endfacet
facet normal -0.15 -0.11 0.98
outer loop
vertex -216.1 -61 92
vertex -184 -33.6 100
vertex -221.8 -52.8 92
endloop
endfacet
facet normal -0.32 0.1 0.94
outer loop
vertex -176 -45.1 104
vertex -184 -33.6 100
vertex -216.1 -61 92
endloop
endfacet
facet normal -0.32 0.1 0.94
outer loop
vertex -208.1 -72.4 96
vertex -176 -45.1 104
vertex -216.1 -61 92
endloop
endfacet
facet normal -0.15 -0.11 0.98
outer loop
vertex -102.5 -149.9 104
vertex -176 -45.1 104
vertex -208.1 -72.4 96
endloop
endfacet
facet normal -0.15 -0.11 0.98
outer loop
vertex -139.2 -170.7 96
vertex -102.5 -149.9 104
vertex -208.1 -72.4 96
endloop
endfacet
facet normal 0.01 -0.34 0.94
outer loop
vertex -94.5 -161.4 100
vertex -102.5 -149.9 104
vertex -139.2 -170.7 96
endloop
endfacet
facet normal 0.01 -0.34 0.94
outer loop
vertex -131.2 -182.2 92
vertex -94.5 -161.4 100
vertex -139.2 -170.7 96
endloop
endfacet
facet normal 0.02 -0.33 0.94
outer loop
vertex -88.2 -170.4 97
vertex -94.5 -161.4 100
vertex -131.2 -182.2 92
endloop
endfacet
facet normal -0.1 -0.07 0.99
outer loop
vertex -125.5 -190.4 92
vertex -88.2 -170.4 97
vertex -131.2 -182.2 92
endloop
endfacet
facet normal 0.46 -0.88 0.12
outer loop
vertex -86.5 -172.9 73
vertex -88.2 -170.4 97
vertex -125.5 -190.4 92
endloop
endfacet
facet normal 0.46 -0.88 0.12
outer loop
vertex -123.8 -192.9 68
vertex -86.5 -172.9 73
vertex -125.5 -190.4 92
endloop
endfacet
facet normal 0.48 -0.88 -0.05
outer loop
vertex -87.6 -171.2 36
vertex -86.5 -172.9 73
vertex -123.8 -192.9 68
endloop
endfacet
facet normal 0.45 -0.89 -0.1
outer loop
vertex -125.5 -190.4 38
vertex -87.6 -171.2 36
vertex -123.8 -192.9 68
endloop
endfacet
facet normal 0.37 -0.79 -0.49
outer loop
vertex -92.2 -164.7 22
vertex -87.6 -171.2 36
vertex -125.5 -190.4 38
endloop
endfacet
facet normal 0.37 -0.79 -0.49
outer loop
vertex -130.1 -183.9 24
vertex -92.2 -164.7 22
vertex -125.5 -190.4 38
endloop
endfacet
facet normal 0.04 0.03 -1
outer loop
vertex -186.3 -30.3 22
vertex -92.2 -164.7 22
vertex -130.1 -183.9 24
endloop
endfacet
facet normal 0.04 0.03 -1
outer loop
vertex -217.3 -59.3 24
vertex -186.3 -30.3 22
vertex -130.1 -183.9 24
endloop
endfacet
facet normal -0.51 0.7 -0.5
outer loop
vertex -143.9 10.3 36
vertex -139.4 3.7 22
vertex -186.3 -30.3 22
endloop
endfacet
facet normal -0.51 0.7 -0.5
outer loop
vertex -190.9 -23.8 36
vertex -143.9 10.3 36
vertex -186.3 -30.3 22
endloop
endfacet
facet normal -0.59 0.81 0.05
outer loop
vertex -145.1 11.9 76
vertex -143.9 10.3 36
vertex -190.9 -23.8 36
endloop
endfacet
facet normal -0.58 0.81 -0.05
outer loop
vertex -192 -22.1 73
vertex -145.1 11.9 76
vertex -190.9 -23.8 36
endloop
endfacet
facet normal -0.59 0.8 0.12
outer loop
vertex -143.4 9.5 100
vertex -145.1 11.9 76
vertex -192 -22.1 73
endloop
endfacet
facet normal -0.59 0.8 0.12
outer loop
vertex -190.3 -24.6 97
vertex -143.4 9.5 100
vertex -192 -22.1 73
endloop
endfacet
facet normal -0.3 0.33 0.89
outer loop
vertex -137.6 1.3 105
vertex -143.4 9.5 100
vertex -190.3 -24.6 97
endloop
endfacet
facet normal -0.23 0.16 0.96
outer loop
vertex -184 -33.6 100
vertex -137.6 1.3 105
vertex -190.3 -24.6 97
endloop
endfacet
facet normal -0.23 0.17 0.96
outer loop
vertex -129.6 -10.2 109
vertex -137.6 1.3 105
vertex -184 -33.6 100
endloop
endfacet
facet normal -0.23 0.17 0.96
outer loop
vertex -176 -45.1 104
vertex -129.6 -10.2 109
vertex -184 -33.6 100
endloop
endfacet
facet normal -0.07 0.05 1
outer loop
vertex -53.9 -118.3 109
vertex -129.6 -10.2 109
vertex -176 -45.1 104
endloop
endfacet
facet normal -0.07 0.05 1
outer loop
vertex -102.5 -149.9 104
vertex -53.9 -118.3 109
vertex -176 -45.1 104
endloop
endfacet
facet normal 0.08 -0.28 0.96
outer loop
vertex -45.9 -129.8 105
vertex -53.9 -118.3 109
vertex -102.5 -149.9 104
endloop
endfacet
facet normal 0.08 -0.28 0.96
outer loop
vertex -94.5 -161.4 100
vertex -45.9 -129.8 105
vertex -102.5 -149.9 104
endloop
endfacet
facet normal 0.18 -0.42 0.89
outer loop
vertex -40.1 -138 100
vertex -45.9 -129.8 105
vertex -94.5 -161.4 100
endloop
endfacet
facet normal 0.11 -0.25 0.96
outer loop
vertex -88.2 -170.4 97
vertex -40.1 -138 100
vertex -94.5 -161.4 100
endloop
endfacet
facet normal 0.55 -0.83 0.12
outer loop
vertex -38.4 -140.4 76
vertex -40.1 -138 100
vertex -88.2 -170.4 97
endloop
endfacet
facet normal 0.55 -0.83 0.12
outer loop
vertex -86.5 -172.9 73
vertex -38.4 -140.4 76
vertex -88.2 -170.4 97
endloop
endfacet
facet normal 0.56 -0.83 0.05
outer loop
vertex -39.5 -138.8 36
vertex -38.4 -140.4 76
vertex -86.5 -172.9 73
endloop
endfacet
facet normal 0.56 -0.83 -0.05
outer loop
vertex -87.6 -171.2 36
vertex -39.5 -138.8 36
vertex -86.5 -172.9 73
endloop
endfacet
facet normal 0.49 -0.72 -0.5
outer loop
vertex -44.1 -132.2 22
vertex -39.5 -138.8 36
vertex -87.6 -171.2 36
endloop
endfacet
facet normal 0.49 -0.72 -0.5
outer loop
vertex -92.2 -164.7 22
vertex -44.1 -132.2 22
vertex -87.6 -171.2 36
endloop
endfacet
facet normal 0 0 -1
outer loop
vertex -139.4 3.7 22
vertex -44.1 -132.2 22
vertex -92.2 -164.7 22
endloop
endfacet
facet normal 0 0 -1
outer loop
vertex -186.3 -30.3 22
vertex -139.4 3.7 22
vertex -92.2 -164.7 22
endloop
endfacet
facet normal -0.5 0.71 -0.5
outer loop
vertex -132.5 18.3 36
vertex -127.9 11.8 22
vertex -139.4 3.7 22
endloop
endfacet
facet normal -0.5 0.71 -0.5
outer loop
vertex -143.9 10.3 36
vertex -132.5 18.3 36
vertex -139.4 3.7 22
endloop
endfacet
facet normal -0.57 0.82 0.05
outer loop
vertex -133.6 20 77
vertex -132.5 18.3 36
vertex -143.9 10.3 36
endloop
endfacet
facet normal -0.57 0.82 0.05
outer loop
vertex -145.1 11.9 76
vertex -133.6 20 77
vertex -143.9 10.3 36
endloop
endfacet
facet normal -0.58 0.81 0.12
outer loop
vertex -131.9 17.5 101
vertex -133.6 20 77
vertex -145.1 11.9 76
endloop
endfacet
facet normal -0.58 0.81 0.12
outer loop
vertex -143.4 9.5 100
vertex -131.9 17.5 101
vertex -145.1 11.9 76
endloop
endfacet
facet normal -0.36 0.4 0.84
outer loop
vertex -125.6 8.5 108
vertex -131.9 17.5 101
vertex -143.4 9.5 100
endloop
endfacet
facet normal -0.38 0.27 0.88
outer loop
vertex -137.6 1.3 105
vertex -125.6 8.5 108
vertex -143.4 9.5 100
endloop
endfacet
facet normal -0.31 0.12 0.95
outer loop
vertex -117.6 -3 112
vertex -125.6 8.5 108
vertex -137.6 1.3 105
endloop
endfacet
facet normal -0.31 0.12 0.95
outer loop
vertex -129.6 -10.2 109
vertex -117.6 -3 112
vertex -137.6 1.3 105
endloop
endfacet
facet normal -0.17 -0.12 0.98
outer loop
vertex -43 -109.5 112
vertex -117.6 -3 112
vertex -129.6 -10.2 109
endloop
endfacet
facet normal -0.17 -0.12 0.98
outer loop
vertex -53.9 -118.3 109
vertex -43 -109.5 112
vertex -129.6 -10.2 109
endloop
endfacet
facet normal 0 -0.33 0.95
outer loop
vertex -35 -120.9 108
vertex -43 -109.5 112
vertex -53.9 -118.3 109
endloop
endfacet
facet normal 0 -0.33 0.95
outer loop
vertex -45.9 -129.8 105
vertex -35 -120.9 108
vertex -53.9 -118.3 109
endloop
endfacet
facet normal 0.19 -0.52 0.84
outer loop
vertex -28.7 -129.9 101
vertex -35 -120.9 108
vertex -45.9 -129.8 105
endloop
endfacet
facet normal 0.2 -0.4 0.89
outer loop
vertex -40.1 -138 100
vertex -28.7 -129.9 101
vertex -45.9 -129.8 105
endloop
endfacet
facet normal 0.56 -0.82 0.12
outer loop
vertex -26.9 -132.4 77
vertex -28.7 -129.9 101
vertex -40.1 -138 100
endloop
endfacet
facet normal 0.56 -0.82 0.12
outer loop
vertex -38.4 -140.4 76
vertex -26.9 -132.4 77
vertex -40.1 -138 100
endloop
endfacet
facet normal 0.58 -0.82 0.05
outer loop
vertex -28.1 -130.8 36
vertex -26.9 -132.4 77
vertex -38.4 -140.4 76
endloop
endfacet
facet normal 0.57 -0.82 0.05
outer loop
vertex -39.5 -138.8 36
vertex -28.1 -130.8 36
vertex -38.4 -140.4 76
endloop
endfacet
facet normal 0.5 -0.71 -0.5
outer loop
vertex -32.7 -124.2 22
vertex -28.1 -130.8 36
vertex -39.5 -138.8 36
endloop
endfacet
facet normal 0.5 -0.71 -0.5
outer loop
vertex -44.1 -132.2 22
vertex -32.7 -124.2 22
vertex -39.5 -138.8 36
endloop
endfacet
facet normal 0 0 -1
outer loop
vertex -127.9 11.8 22
vertex -32.7 -124.2 22
vertex -44.1 -132.2 22
endloop
endfacet
facet normal 0 0 -1
outer loop
vertex -139.4 3.7 22
vertex -127.9 11.8 22
vertex -44.1 -132.2 22
endloop
endfacet
facet normal -0.5 0.71 -0.5
outer loop
vertex -85 51.6 36
vertex -80.4 45 22
vertex -127.9 11.8 22
endloop
endfacet
facet normal -0.5 0.71 -0.5
outer loop
vertex -132.5 18.3 36
vertex -85 51.6 36
vertex -127.9 11.8 22
endloop
endfacet
facet normal -0.57 0.82 0.05
outer loop
vertex -86.1 53.2 79
vertex -85 51.6 36
vertex -132.5 18.3 36
endloop
endfacet
facet normal -0.57 0.82 0.05
outer loop
vertex -133.6 20 77
vertex -86.1 53.2 79
vertex -132.5 18.3 36
endloop
endfacet
facet normal -0.57 0.81 0.12
outer loop
vertex -84.4 50.8 103
vertex -86.1 53.2 79
vertex -133.6 20 77
endloop
endfacet
facet normal -0.57 0.81 0.12
outer loop
vertex -131.9 17.5 101
vertex -84.4 50.8 103
vertex -133.6 20 77
endloop
endfacet
facet normal -0.52 0.71 0.48
outer loop
vertex -68.9 28.7 153
vertex -84.4 50.8 103
vertex -131.9 17.5 101
endloop
endfacet
facet normal -0.64 0.13 0.75
outer loop
vertex -125.6 8.5 108
vertex -68.9 28.7 153
vertex -131.9 17.5 101
endloop
endfacet
facet normal -0.59 -0.13 0.8
outer loop
vertex -60.9 17.2 157
vertex -68.9 28.7 153
vertex -125.6 8.5 108
endloop
endfacet
facet normal -0.59 -0.13 0.8
outer loop
vertex -117.6 -3 112
vertex -60.9 17.2 157
vertex -125.6 8.5 108
endloop
endfacet
facet normal -0.5 -0.35 0.79
outer loop
vertex -4.7 -63.1 157
vertex -60.9 17.2 157
vertex -117.6 -3 112
endloop
endfacet
facet normal -0.5 -0.35 0.79
outer loop
vertex -43 -109.5 112
vertex -4.7 -63.1 157
vertex -117.6 -3 112
endloop
endfacet
facet normal -0.33 -0.51 0.8
outer loop
vertex 3.4 -74.5 153
vertex -4.7 -63.1 157
vertex -43 -109.5 112
endloop
endfacet
facet normal -0.33 -0.51 0.8
outer loop
vertex -35 -120.9 108
vertex 3.4 -74.5 153
vertex -43 -109.5 112
endloop
endfacet
facet normal 0.4 -0.79 0.47
outer loop
vertex 18.9 -96.7 103
vertex 3.4 -74.5 153
vertex -35 -120.9 108
endloop
endfacet
facet normal 0.28 -0.46 0.84
outer loop
vertex -28.7 -129.9 101
vertex 18.9 -96.7 103
vertex -35 -120.9 108
endloop
endfacet
facet normal 0.57 -0.82 0.12
outer loop
vertex 20.6 -99.1 79
vertex 18.9 -96.7 103
vertex -28.7 -129.9 101
endloop
endfacet
facet normal 0.57 -0.82 0.12
outer loop
vertex -26.9 -132.4 77
vertex 20.6 -99.1 79
vertex -28.7 -129.9 101
endloop
endfacet
facet normal 0.57 -0.82 0.05
outer loop
vertex 19.4 -97.5 36
vertex 20.6 -99.1 79
vertex -26.9 -132.4 77
endloop
endfacet
facet normal 0.57 -0.82 0.05
outer loop
vertex -28.1 -130.8 36
vertex 19.4 -97.5 36
vertex -26.9 -132.4 77
endloop
endfacet
facet normal 0.5 -0.71 -0.5
outer loop
vertex 14.8 -90.9 22
vertex 19.4 -97.5 36
vertex -28.1 -130.8 36
endloop
endfacet
facet normal 0.5 -0.71 -0.5
outer loop
vertex -32.7 -124.2 22
vertex 14.8 -90.9 22
vertex -28.1 -130.8 36
endloop
endfacet
facet normal 0 0 -1
outer loop
vertex -80.4 45 22
vertex 14.8 -90.9 22
vertex -32.7 -124.2 22
endloop
endfacet
facet normal 0 0 -1
outer loop
vertex -127.9 11.8 22
vertex -80.4 45 22
vertex -32.7 -124.2 22
endloop
endfacet
facet normal -0.5 0.71 -0.5
outer loop
vertex -35.8 86 36
vertex -31.2 79.5 22
vertex -80.4 45 22
endloop
endfacet
facet normal -0.5 0.71 -0.5
outer loop
vertex -85 51.6 36
vertex -35.8 86 36
vertex -80.4 45 22
endloop
endfacet
facet normal -0.57 0.82 0.05
outer loop
vertex -37 87.7 80
vertex -35.8 86 36
vertex -85 51.6 36
endloop
endfacet
facet normal -0.57 0.82 0.05
outer loop
vertex -86.1 53.2 79
vertex -37 87.7 80
vertex -85 51.6 36
endloop
endfacet
facet normal -0.57 0.81 0.12
outer loop
vertex -35.2 85.2 104
vertex -37 87.7 80
vertex -86.1 53.2 79
endloop
endfacet
facet normal -0.57 0.81 0.12
outer loop
vertex -84.4 50.8 103
vertex -35.2 85.2 104
vertex -86.1 53.2 79
endloop
endfacet
facet normal -0.52 0.73 0.44
outer loop
vertex -20.3 63.9 157
vertex -35.2 85.2 104
vertex -84.4 50.8 103
endloop
endfacet
facet normal -0.54 0.69 0.47
outer loop
vertex -68.9 28.7 153
vertex -20.3 63.9 157
vertex -84.4 50.8 103
endloop
endfacet
facet normal -0.21 0.19 0.96
outer loop
vertex -12.3 52.4 161
vertex -20.3 63.9 157
vertex -68.9 28.7 153
endloop
endfacet
facet normal -0.21 0.19 0.96
outer loop
vertex -60.9 17.2 157
vertex -12.3 52.4 161
vertex -68.9 28.7 153
endloop
endfacet
facet normal -0.05 0.04 1
outer loop
vertex 45.1 -29.5 161
vertex -12.3 52.4 161
vertex -60.9 17.2 157
endloop
endfacet
facet normal -0.05 0.04 1
outer loop
vertex -4.7 -63.1 157
vertex 45.1 -29.5 161
vertex -60.9 17.2 157
endloop
endfacet
facet normal 0.1 -0.26 0.96
outer loop
vertex 53.1 -41 157
vertex 45.1 -29.5 161
vertex -4.7 -63.1 157
endloop
endfacet
facet normal 0.1 -0.26 0.96
outer loop
vertex 3.4 -74.5 153
vertex 53.1 -41 157
vertex -4.7 -63.1 157
endloop
endfacet
facet normal 0.48 -0.76 0.44
outer loop
vertex 68 -62.3 104
vertex 53.1 -41 157
vertex 3.4 -74.5 153
endloop
endfacet
facet normal 0.5 -0.73 0.48
outer loop
vertex 18.9 -96.7 103
vertex 68 -62.3 104
vertex 3.4 -74.5 153
endloop
endfacet
facet normal 0.57 -0.81 0.12
outer loop
vertex 69.7 -64.7 80
vertex 68 -62.3 104
vertex 18.9 -96.7 103
endloop
endfacet
facet normal 0.57 -0.81 0.12
outer loop
vertex 20.6 -99.1 79
vertex 69.7 -64.7 80
vertex 18.9 -96.7 103
endloop
endfacet
facet normal 0.57 -0.82 0.05
outer loop
vertex 68.6 -63.1 36
vertex 69.7 -64.7 80
vertex 20.6 -99.1 79
endloop
endfacet
facet normal 0.57 -0.82 0.05
outer loop
vertex 19.4 -97.5 36
vertex 68.6 -63.1 36
vertex 20.6 -99.1 79
endloop
endfacet
facet normal 0.5 -0.71 -0.5
outer loop
vertex 64 -56.5 22
vertex 68.6 -63.1 36
vertex 19.4 -97.5 36
endloop
endfacet
facet normal 0.5 -0.71 -0.5
outer loop
vertex 14.8 -90.9 22
vertex 64 -56.5 22
vertex 19.4 -97.5 36
endloop
endfacet
facet normal 0 0 -1
outer loop
vertex -31.2 79.5 22
vertex 64 -56.5 22
vertex 14.8 -90.9 22
endloop
endfacet
facet normal 0 0 -1
outer loop
vertex -80.4 45 22
vertex -31.2 79.5 22
vertex 14.8 -90.9 22
endloop
endfacet
facet normal -0.5 0.71 -0.5
outer loop
vertex 21.5 126.2 36
vertex 26.1 119.6 22
vertex -31.2 79.5 22
endloop
endfacet
facet normal -0.5 0.71 -0.5
outer loop
vertex -35.8 86 36
vertex 21.5 126.2 36
vertex -31.2 79.5 22
endloop
endfacet
facet normal -0.57 0.82 0.04
outer loop
vertex 20.4 127.8 81
vertex 21.5 126.2 36
vertex -35.8 86 36
endloop
endfacet
facet normal -0.57 0.82 0.05
outer loop
vertex -37 87.7 80
vertex 20.4 127.8 81
vertex -35.8 86 36
endloop
endfacet
facet normal -0.57 0.81 0.12
outer loop
vertex 22.1 125.3 105
vertex 20.4 127.8 81
vertex -37 87.7 80
endloop
endfacet
facet normal -0.57 0.81 0.12
outer loop
vertex -35.2 85.2 104
vertex 22.1 125.3 105
vertex -37 87.7 80
endloop
endfacet
facet normal -0.51 0.72 0.48
outer loop
vertex 37.6 103.2 155
vertex 22.1 125.3 105
vertex -35.2 85.2 104
endloop
endfacet
facet normal -0.49 0.75 0.44
outer loop
vertex -20.3 63.9 157
vertex 37.6 103.2 155
vertex -35.2 85.2 104
endloop
endfacet
facet normal -0.13 0.24 0.96
outer loop
vertex 45.6 91.8 159
vertex 37.6 103.2 155
vertex -20.3 63.9 157
endloop
endfacet
facet normal -0.13 0.24 0.96
outer loop
vertex -12.3 52.4 161
vertex 45.6 91.8 159
vertex -20.3 63.9 157
endloop
endfacet
facet normal 0.02 0.02 1
outer loop
vertex 101.8 11.5 159
vertex 45.6 91.8 159
vertex -12.3 52.4 161
endloop
endfacet
facet normal 0.02 0.02 1
outer loop
vertex 45.1 -29.5 161
vertex 101.8 11.5 159
vertex -12.3 52.4 161
endloop
endfacet
facet normal 0.18 -0.21 0.96
outer loop
vertex 109.9 0 155
vertex 101.8 11.5 159
vertex 45.1 -29.5 161
endloop
endfacet
facet normal 0.18 -0.21 0.96
outer loop
vertex 53.1 -41 157
vertex 109.9 0 155
vertex 45.1 -29.5 161
endloop
endfacet
facet normal 0.53 -0.71 0.47
outer loop
vertex 125.3 -22.1 105
vertex 109.9 0 155
vertex 53.1 -41 157
endloop
endfacet
facet normal 0.51 -0.74 0.44
outer loop
vertex 68 -62.3 104
vertex 125.3 -22.1 105
vertex 53.1 -41 157
endloop
endfacet
facet normal 0.57 -0.81 0.12
outer loop
vertex 127.1 -24.6 81
vertex 125.3 -22.1 105
vertex 68 -62.3 104
endloop
endfacet
facet normal 0.57 -0.81 0.12
outer loop
vertex 69.7 -64.7 80
vertex 127.1 -24.6 81
vertex 68 -62.3 104
endloop
endfacet
facet normal 0.57 -0.82 0.04
outer loop
vertex 125.9 -22.9 36
vertex 127.1 -24.6 81
vertex 69.7 -64.7 80
endloop
endfacet
facet normal 0.57 -0.82 0.05
outer loop
vertex 68.6 -63.1 36
vertex 125.9 -22.9 36
vertex 69.7 -64.7 80
endloop
endfacet
facet normal 0.5 -0.71 -0.5
outer loop
vertex 121.3 -16.4 22
vertex 125.9 -22.9 36
vertex 68.6 -63.1 36
endloop
endfacet
facet normal 0.5 -0.71 -0.5
outer loop
vertex 64 -56.5 22
vertex 121.3 -16.4 22
vertex 68.6 -63.1 36
endloop
endfacet
facet normal 0 0 -1
outer loop
vertex 26.1 119.6 22
vertex 121.3 -16.4 22
vertex 64 -56.5 22
endloop
endfacet
facet normal 0 0 -1
outer loop
vertex -31.2 79.5 22
vertex 26.1 119.6 22
vertex 64 -56.5 22
endloop
endfacet
facet normal -0.5 0.71 -0.5
outer loop
vertex 70.7 160.6 36
vertex 75.3 154 22
vertex 26.1 119.6 22
endloop
endfacet
facet normal -0.5 0.71 -0.5
outer loop
vertex 21.5 126.2 36
vertex 70.7 160.6 36
vertex 26.1 119.6 22
endloop
endfacet
facet normal -0.57 0.82 0.02
outer loop
vertex 70.1 161.4 82
vertex 70.7 160.6 36
vertex 21.5 126.2 36
endloop
endfacet
facet normal -0.56 0.83 0.04
outer loop
vertex 20.4 127.8 81
vertex 70.1 161.4 82
vertex 21.5 126.2 36
endloop
endfacet
facet normal -0.56 0.82 0.12
outer loop
vertex 71.8 158.9 106
vertex 70.1 161.4 82
vertex 20.4 127.8 81
endloop
endfacet
facet normal -0.56 0.82 0.12
outer loop
vertex 22.1 125.3 105
vertex 71.8 158.9 106
vertex 20.4 127.8 81
endloop
endfacet
facet normal -0.47 0.68 0.55
outer loop
vertex 87.9 136 148
vertex 71.8 158.9 106
vertex 22.1 125.3 105
endloop
endfacet
facet normal -0.43 0.77 0.47
outer loop
vertex 37.6 103.2 155
vertex 87.9 136 148
vertex 22.1 125.3 105
endloop
endfacet
facet normal -0.06 0.29 0.95
outer loop
vertex 95.9 124.5 152
vertex 87.9 136 148
vertex 37.6 103.2 155
endloop
endfacet
facet normal -0.06 0.29 0.95
outer loop
vertex 45.6 91.8 159
vertex 95.9 124.5 152
vertex 37.6 103.2 155
endloop
endfacet
facet normal 0.09 0.07 0.99
outer loop
vertex 149.8 47.5 152
vertex 95.9 124.5 152
vertex 45.6 91.8 159
endloop
endfacet
facet normal 0.09 0.07 0.99
outer loop
vertex 101.8 11.5 159
vertex 149.8 47.5 152
vertex 45.6 91.8 159
endloop
endfacet
facet normal 0.26 -0.15 0.95
outer loop
vertex 157.9 36.1 148
vertex 149.8 47.5 152
vertex 101.8 11.5 159
endloop
endfacet
facet normal 0.26 -0.15 0.95
outer loop
vertex 109.9 0 155
vertex 157.9 36.1 148
vertex 101.8 11.5 159
endloop
endfacet
facet normal 0.55 -0.63 0.55
outer loop
vertex 173.9 13.1 106
vertex 157.9 36.1 148
vertex 109.9 0 155
endloop
endfacet
facet normal 0.51 -0.72 0.48
outer loop
vertex 125.3 -22.1 105
vertex 173.9 13.1 106
vertex 109.9 0 155
endloop
endfacet
facet normal 0.58 -0.8 0.12
outer loop
vertex 175.6 10.7 82
vertex 173.9 13.1 106
vertex 125.3 -22.1 105
endloop
endfacet
facet normal 0.58 -0.8 0.12
outer loop
vertex 127.1 -24.6 81
vertex 175.6 10.7 82
vertex 125.3 -22.1 105
endloop
endfacet
facet normal 0.59 -0.81 0.02
outer loop
vertex 175.1 11.5 36
vertex 175.6 10.7 82
vertex 127.1 -24.6 81
endloop
endfacet
facet normal 0.57 -0.82 0.04
outer loop
vertex 125.9 -22.9 36
vertex 175.1 11.5 36
vertex 127.1 -24.6 81
endloop
endfacet
facet normal 0.5 -0.71 -0.5
outer loop
vertex 170.5 18 22
vertex 175.1 11.5 36
vertex 125.9 -22.9 36
endloop
endfacet
facet normal 0.5 -0.71 -0.5
outer loop
vertex 121.3 -16.4 22
vertex 170.5 18 22
vertex 125.9 -22.9 36
endloop
endfacet
facet normal 0 0 -1
outer loop
vertex 75.3 154 22
vertex 170.5 18 22
vertex 121.3 -16.4 22
endloop
endfacet
facet normal 0 0 -1
outer loop
vertex 26.1 119.6 22
vertex 75.3 154 22
vertex 121.3 -16.4 22
endloop
endfacet
facet normal -0.43 0.75 -0.49
outer loop
vertex 110.1 184.5 38
vertex 114.7 178 24
vertex 75.3 154 22
endloop
endfacet
facet normal -0.43 0.75 -0.49
outer loop
vertex 70.7 160.6 36
vertex 110.1 184.5 38
vertex 75.3 154 22
endloop
endfacet
facet normal -0.52 0.85 0.05
outer loop
vertex 108.9 186.1 82
vertex 110.1 184.5 38
vertex 70.7 160.6 36
endloop
endfacet
facet normal -0.54 0.84 0.02
outer loop
vertex 70.1 161.4 82
vertex 108.9 186.1 82
vertex 70.7 160.6 36
endloop
endfacet
facet normal -0.53 0.84 0.12
outer loop
vertex 110.7 183.7 106
vertex 108.9 186.1 82
vertex 70.1 161.4 82
endloop
endfacet
facet normal -0.53 0.84 0.12
outer loop
vertex 71.8 158.9 106
vertex 110.7 183.7 106
vertex 70.1 161.4 82
endloop
endfacet
facet normal -0.31 0.49 0.82
outer loop
vertex 120.4 169.8 118
vertex 110.7 183.7 106
vertex 71.8 158.9 106
endloop
endfacet
facet normal -0.31 0.78 0.54
outer loop
vertex 87.9 136 148
vertex 120.4 169.8 118
vertex 71.8 158.9 106
endloop
endfacet
facet normal 0.27 0.48 0.83
outer loop
vertex 128.4 158.3 122
vertex 120.4 169.8 118
vertex 87.9 136 148
endloop
endfacet
facet normal 0.27 0.48 0.83
outer loop
vertex 95.9 124.5 152
vertex 128.4 158.3 122
vertex 87.9 136 148
endloop
endfacet
facet normal 0.45 0.31 0.84
outer loop
vertex 192.7 66.5 122
vertex 128.4 158.3 122
vertex 95.9 124.5 152
endloop
endfacet
facet normal 0.45 0.31 0.84
outer loop
vertex 149.8 47.5 152
vertex 192.7 66.5 122
vertex 95.9 124.5 152
endloop
endfacet
facet normal 0.54 0.09 0.83
outer loop
vertex 200.7 55.1 118
vertex 192.7 66.5 122
vertex 149.8 47.5 152
endloop
endfacet
facet normal 0.54 0.09 0.83
outer loop
vertex 157.9 36.1 148
vertex 200.7 55.1 118
vertex 149.8 47.5 152
endloop
endfacet
facet normal 0.62 -0.21 0.75
outer loop
vertex 210.5 41.2 106
vertex 200.7 55.1 118
vertex 157.9 36.1 148
endloop
endfacet
facet normal 0.51 -0.66 0.55
outer loop
vertex 173.9 13.1 106
vertex 210.5 41.2 106
vertex 157.9 36.1 148
endloop
endfacet
facet normal 0.6 -0.79 0.12
outer loop
vertex 212.2 38.7 82
vertex 210.5 41.2 106
vertex 173.9 13.1 106
endloop
endfacet
facet normal 0.6 -0.79 0.12
outer loop
vertex 175.6 10.7 82
vertex 212.2 38.7 82
vertex 173.9 13.1 106
endloop
endfacet
facet normal 0.61 -0.79 0.05
outer loop
vertex 211 40.3 38
vertex 212.2 38.7 82
vertex 175.6 10.7 82
endloop
endfacet
facet normal 0.63 -0.78 0.02
outer loop
vertex 175.1 11.5 36
vertex 211 40.3 38
vertex 175.6 10.7 82
endloop
endfacet
facet normal 0.56 -0.66 -0.49
outer loop
vertex 206.4 46.9 24
vertex 211 40.3 38
vertex 175.1 11.5 36
endloop
endfacet
facet normal 0.56 -0.66 -0.49
outer loop
vertex 170.5 18 22
vertex 206.4 46.9 24
vertex 175.1 11.5 36
endloop
endfacet
facet normal 0.04 0.02 -1
outer loop
vertex 114.7 178 24
vertex 206.4 46.9 24
vertex 170.5 18 22
endloop
endfacet
facet normal 0.04 0.02 -1
outer loop
vertex 75.3 154 22
vertex 114.7 178 24
vertex 170.5 18 22
endloop
endfacet
facet normal -0.21 0.86 -0.47
outer loop
vertex 125.5 190.4 42
vertex 130.1 183.9 28
vertex 114.7 178 24
endloop
endfacet
facet normal -0.21 0.86 -0.47
outer loop
vertex 110.1 184.5 38
vertex 125.5 190.4 42
vertex 114.7 178 24
endloop
endfacet
facet normal -0.34 0.94 -0.08
outer loop
vertex 123.8 192.9 80
vertex 125.5 190.4 42
vertex 110.1 184.5 38
endloop
endfacet
facet normal -0.42 0.91 0.04
outer loop
vertex 108.9 186.1 82
vertex 123.8 192.9 80
vertex 110.1 184.5 38
endloop
endfacet
facet normal -0.4 0.91 0.12
outer loop
vertex 125.5 190.4 104
vertex 123.8 192.9 80
vertex 108.9 186.1 82
endloop
endfacet
facet normal -0.4 0.91 0.12
outer loop
vertex 110.7 183.7 106
vertex 125.5 190.4 104
vertex 108.9 186.1 82
endloop
endfacet
facet normal 0.1 0.07 0.99
outer loop
vertex 131.2 182.2 104
vertex 125.5 190.4 104
vertex 110.7 183.7 106
endloop
endfacet
facet normal 0.12 0.69 0.71
outer loop
vertex 120.4 169.8 118
vertex 131.2 182.2 104
vertex 110.7 183.7 106
endloop
endfacet
facet normal 0.38 0.53 0.76
outer loop
vertex 139.2 170.7 108
vertex 131.2 182.2 104
vertex 120.4 169.8 118
endloop
endfacet
facet normal 0.38 0.53 0.76
outer loop
vertex 128.4 158.3 122
vertex 139.2 170.7 108
vertex 120.4 169.8 118
endloop
endfacet
facet normal 0.54 0.38 0.75
outer loop
vertex 208.1 72.4 108
vertex 139.2 170.7 108
vertex 128.4 158.3 122
endloop
endfacet
facet normal 0.54 0.38 0.75
outer loop
vertex 192.7 66.5 122
vertex 208.1 72.4 108
vertex 128.4 158.3 122
endloop
endfacet
facet normal 0.63 0.17 0.76
outer loop
vertex 216.1 61 104
vertex 208.1 72.4 108
vertex 192.7 66.5 122
endloop
endfacet
facet normal 0.63 0.17 0.76
outer loop
vertex 200.7 55.1 118
vertex 216.1 61 104
vertex 192.7 66.5 122
endloop
endfacet
facet normal 0.54 0.38 0.75
outer loop
vertex 221.8 52.8 104
vertex 216.1 61 104
vertex 200.7 55.1 118
endloop
endfacet
facet normal 0.49 -0.34 0.8
outer loop
vertex 210.5 41.2 106
vertex 221.8 52.8 104
vertex 200.7 55.1 118
endloop
endfacet
facet normal 0.72 -0.68 0.12
outer loop
vertex 223.6 50.3 80
vertex 221.8 52.8 104
vertex 210.5 41.2 106
endloop
endfacet
facet normal 0.72 -0.68 0.12
outer loop
vertex 212.2 38.7 82
vertex 223.6 50.3 80
vertex 210.5 41.2 106
endloop
endfacet
facet normal 0.71 -0.7 -0.08
outer loop
vertex 221.8 52.8 42
vertex 223.6 50.3 80
vertex 212.2 38.7 82
endloop
endfacet
facet normal 0.76 -0.65 0.04
outer loop
vertex 211 40.3 38
vertex 221.8 52.8 42
vertex 212.2 38.7 82
endloop
endfacet
facet normal 0.74 -0.49 -0.47
outer loop
vertex 217.3 59.3 28
vertex 221.8 52.8 42
vertex 211 40.3 38
endloop
endfacet
facet normal 0.74 -0.49 -0.47
outer loop
vertex 206.4 46.9 24
vertex 217.3 59.3 28
vertex 211 40.3 38
endloop
endfacet
facet normal 0.2 0.14 -0.97
outer loop
vertex 130.1 183.9 28
vertex 217.3 59.3 28
vertex 206.4 46.9 24
endloop
endfacet
facet normal 0.2 0.14 -0.97
outer loop
vertex 114.7 178 24
vertex 130.1 183.9 28
vertex 206.4 46.9 24
endloop
endfacet
facet normal 0.58 0.79 -0.18
outer loop
vertex 135.3 185.1 50
vertex 139.9 178.5 36
vertex 130.1 183.9 28
endloop
endfacet
facet normal 0.58 0.79 -0.18
outer loop
vertex 125.5 190.4 42
vertex 135.3 185.1 50
vertex 130.1 183.9 28
endloop
endfacet
facet normal 0.52 0.85 -0.07
outer loop
vertex 133 188.4 74
vertex 135.3 185.1 50
vertex 125.5 190.4 42
endloop
endfacet
facet normal 0.42 0.91 0.04
outer loop
vertex 123.8 192.9 80
vertex 133 188.4 74
vertex 125.5 190.4 42
endloop
endfacet
facet normal 0.47 0.88 0.06
outer loop
vertex 134.7 185.9 98
vertex 133 188.4 74
vertex 123.8 192.9 80
endloop
endfacet
facet normal 0.47 0.88 0.06
outer loop
vertex 125.5 190.4 104
vertex 134.7 185.9 98
vertex 123.8 192.9 80
endloop
endfacet
facet normal 0.6 0.21 0.77
outer loop
vertex 139.9 178.5 96
vertex 134.7 185.9 98
vertex 125.5 190.4 104
endloop
endfacet
facet normal 0.69 0.49 0.53
outer loop
vertex 131.2 182.2 104
vertex 139.9 178.5 96
vertex 125.5 190.4 104
endloop
endfacet
facet normal 0.66 0.61 0.43
outer loop
vertex 147.9 167.1 100
vertex 139.9 178.5 96
vertex 131.2 182.2 104
endloop
endfacet
facet normal 0.66 0.61 0.43
outer loop
vertex 139.2 170.7 108
vertex 147.9 167.1 100
vertex 131.2 182.2 104
endloop
endfacet
facet normal 0.69 0.49 0.53
outer loop
vertex 207.6 81.9 100
vertex 147.9 167.1 100
vertex 139.2 170.7 108
endloop
endfacet
facet normal 0.69 0.49 0.53
outer loop
vertex 208.1 72.4 108
vertex 207.6 81.9 100
vertex 139.2 170.7 108
endloop
endfacet
facet normal 0.8 0.41 0.43
outer loop
vertex 215.6 70.4 96
vertex 207.6 81.9 100
vertex 208.1 72.4 108
endloop
endfacet
facet normal 0.8 0.41 0.43
outer loop
vertex 216.1 61 104
vertex 215.6 70.4 96
vertex 208.1 72.4 108
endloop
endfacet
facet normal 0.55 0.56 0.62
outer loop
vertex 220.8 63 98
vertex 215.6 70.4 96
vertex 216.1 61 104
endloop
endfacet
facet normal 0.63 0.44 0.64
outer loop
vertex 221.8 52.8 104
vertex 220.8 63 98
vertex 216.1 61 104
endloop
endfacet
facet normal 0.99 0.14 0.06
outer loop
vertex 222.5 60.6 74
vertex 220.8 63 98
vertex 221.8 52.8 104
endloop
endfacet
facet normal 0.99 0.14 0.06
outer loop
vertex 223.6 50.3 80
vertex 222.5 60.6 74
vertex 221.8 52.8 104
endloop
endfacet
facet normal 0.99 0.05 -0.09
outer loop
vertex 220.2 63.8 50
vertex 222.5 60.6 74
vertex 223.6 50.3 80
endloop
endfacet
facet normal 0.98 0.17 0.03
outer loop
vertex 221.8 52.8 42
vertex 220.2 63.8 50
vertex 223.6 50.3 80
endloop
endfacet
facet normal 0.94 0.27 -0.18
outer loop
vertex 215.6 70.4 36
vertex 220.2 63.8 50
vertex 221.8 52.8 42
endloop
endfacet
facet normal 0.94 0.27 -0.18
outer loop
vertex 217.3 59.3 28
vertex 215.6 70.4 36
vertex 221.8 52.8 42
endloop
endfacet
facet normal 0.69 0.49 -0.53
outer loop
vertex 139.9 178.5 36
vertex 215.6 70.4 36
vertex 217.3 59.3 28
endloop
endfacet
facet normal 0.69 0.49 -0.53
outer loop
vertex 130.1 183.9 28
vertex 139.9 178.5 36
vertex 217.3 59.3 28
endloop
endfacet
facet normal -0.82 -0.57 0
outer loop
vertex -219.5 -68.3 46
vertex -215 -74.8 32
vertex -179.4 -125.6 61
endloop
endfacet
facet normal -0.82 -0.57 0
outer loop
vertex -221.8 -65 54
vertex -219.5 -68.3 46
vertex -179.4 -125.6 61
endloop
endfacet
facet normal -0.82 -0.57 0
outer loop
vertex -220.1 -67.5 78
vertex -221.8 -65 54
vertex -179.4 -125.6 61
endloop
endfacet
facet normal 0.82 0.57 0
outer loop
vertex -217.3 -71.5 76
vertex -220.1 -67.5 78
vertex -179.4 -125.6 61
endloop
endfacet
facet normal -0.82 -0.57 0
outer loop
vertex -209.2 -83 80
vertex -217.3 -71.5 76
vertex -179.4 -125.6 61
endloop
endfacet
facet normal -0.82 -0.57 0
outer loop
vertex -149.6 -168.2 80
vertex -209.2 -83 80
vertex -179.4 -125.6 61
endloop
endfacet
facet normal -0.82 -0.57 0
outer loop
vertex -141.5 -179.7 76
vertex -149.6 -168.2 80
vertex -179.4 -125.6 61
endloop
endfacet
facet normal 0.82 0.57 0
outer loop
vertex -138.7 -183.8 78
vertex -141.5 -179.7 76
vertex -179.4 -125.6 61
endloop
endfacet
facet normal -0.82 -0.57 0
outer loop
vertex -136.9 -186.2 54
vertex -138.7 -183.8 78
vertex -179.4 -125.6 61
endloop
endfacet
facet normal -0.82 -0.57 0
outer loop
vertex -139.2 -183 46
vertex -136.9 -186.2 54
vertex -179.4 -125.6 61
endloop
endfacet
facet normal -0.82 -0.57 0
outer loop
vertex -143.8 -176.4 32
vertex -139.2 -183 46
vertex -179.4 -125.6 61
endloop
endfacet
facet normal -0.82 -0.57 0
outer loop
vertex -215 -74.8 32
vertex -143.8 -176.4 32
vertex -179.4 -125.6 61
endloop
endfacet
facet normal 0.82 0.57 0
outer loop
vertex 139.9 178.5 36
vertex 135.3 185.1 50
vertex 177.8 124.5 76
endloop
endfacet
facet normal 0.82 0.57 0
outer loop
vertex 135.3 185.1 50
vertex 133 188.4 74
vertex 177.8 124.5 76
endloop
endfacet
facet normal 0.82 0.57 0
outer loop
vertex 133 188.4 74
vertex 134.7 185.9 98
vertex 177.8 124.5 76
endloop
endfacet
facet normal 0.82 0.57 0
outer loop
vertex 134.7 185.9 98
vertex 139.9 178.5 96
vertex 177.8 124.5 76
endloop
endfacet
facet normal 0.82 0.57 0
outer loop
vertex 139.9 178.5 96
vertex 147.9 167.1 100
vertex 177.8 124.5 76
endloop
endfacet
facet normal 0.82 0.57 0
outer loop
vertex 147.9 167.1 100
vertex 207.6 81.9 100
vertex 177.8 124.5 76
endloop
endfacet
facet normal 0.82 0.57 0
outer loop
vertex 207.6 81.9 100
vertex 215.6 70.4 96
vertex 177.8 124.5 76
endloop
endfacet
facet normal 0.82 0.57 0
outer loop
vertex 215.6 70.4 96
vertex 220.8 63 98
vertex 177.8 124.5 76
endloop
endfacet
facet normal 0.82 0.57 0
outer loop
vertex 220.8 63 98
vertex 222.5 60.6 74
vertex 177.8 124.5 76
endloop
endfacet
facet normal 0.82 0.57 0
outer loop
vertex 222.5 60.6 74
vertex 220.2 63.8 50
vertex 177.8 124.5 76
endloop
endfacet
facet normal 0.82 0.57 0
outer loop
vertex 220.2 63.8 50
vertex 215.6 70.4 36
vertex 177.8 124.5 76
endloop
endfacet
facet normal 0.82 0.57 0
outer loop
vertex 215.6 70.4 36
vertex 139.9 178.5 36
vertex 177.8 124.5 76
endloop
endfacet
facet normal 0.79 0.55 0.28
outer loop
vertex -23.7 -138.7 35
vertex -37.5 -119 35
vertex -41.6 -121.9 52
endloop
endfacet
facet normal 0.79 0.55 0.28
outer loop
vertex -23.7 -138.7 35
vertex -41.6 -121.9 52
vertex -27.8 -141.6 52
endloop
endfacet
facet normal 0.4 -0.91 -0.06
outer loop
vertex -27.8 -141.6 52
vertex -56.4 -153 35
vertex -23.7 -138.7 35
endloop
endfacet
facet normal 0.6 0.42 0.68
outer loop
vertex -27.8 -141.6 52
vertex -41.6 -121.9 52
vertex -51.4 -128.8 65
endloop
endfacet
facet normal 0.6 0.42 0.68
outer loop
vertex -27.8 -141.6 52
vertex -51.4 -128.8 65
vertex -37.7 -148.5 65
endloop
endfacet
facet normal 0.44 -0.89 -0.14
outer loop
vertex -37.7 -148.5 65
vertex -56.4 -153 35
vertex -27.8 -141.6 52
endloop
endfacet
facet normal 0.22 0.15 0.96
outer loop
vertex -37.7 -148.5 65
vertex -51.4 -128.8 65
vertex -66.2 -139.1 70
endloop
endfacet
facet normal 0.22 0.15 0.96
outer loop
vertex -37.7 -148.5 65
vertex -66.2 -139.1 70
vertex -52.4 -158.8 70
endloop
endfacet
facet normal 0.52 -0.83 -0.2
outer loop
vertex -52.4 -158.8 70
vertex -56.4 -153 35
vertex -37.7 -148.5 65
endloop
endfacet
facet normal -0.22 -0.15 0.96
outer loop
vertex -52.4 -158.8 70
vertex -66.2 -139.1 70
vertex -80.9 -149.4 65
endloop
endfacet
facet normal -0.22 -0.15 0.96
outer loop
vertex -52.4 -158.8 70
vertex -80.9 -149.4 65
vertex -67.2 -169.1 65
endloop
endfacet
facet normal 0.61 -0.77 -0.2
outer loop
vertex -67.2 -169.1 65
vertex -56.4 -153 35
vertex -52.4 -158.8 70
endloop
endfacet
facet normal -0.58 -0.41 0.71
outer loop
vertex -67.2 -169.1 65
vertex -80.9 -149.4 65
vertex -90.7 -156.3 53
endloop
endfacet
facet normal -0.58 -0.41 0.71
outer loop
vertex -67.2 -169.1 65
vertex -90.7 -156.3 53
vertex -77 -176 53
endloop
endfacet
facet normal 0.68 -0.72 -0.14
outer loop
vertex -77 -176 53
vertex -56.4 -153 35
vertex -67.2 -169.1 65
endloop
endfacet
facet normal -0.79 -0.55 0.27
outer loop
vertex -77 -176 53
vertex -90.7 -156.3 53
vertex -94.8 -159.2 35
endloop
endfacet
facet normal -0.79 -0.55 0.27
outer loop
vertex -77 -176 53
vertex -94.8 -159.2 35
vertex -81.1 -178.8 35
endloop
endfacet
facet normal 0.72 -0.69 -0.05
outer loop
vertex -81.1 -178.8 35
vertex -56.4 -153 35
vertex -77 -176 53
endloop
endfacet
facet normal -0.79 -0.55 -0.28
outer loop
vertex -81.1 -178.8 35
vertex -94.8 -159.2 35
vertex -90.7 -156.3 18
endloop
endfacet
facet normal -0.79 -0.55 -0.28
outer loop
vertex -81.1 -178.8 35
vertex -90.7 -156.3 18
vertex -77 -176 18
endloop
endfacet
facet normal 0.72 -0.69 0.06
outer loop
vertex -77 -176 18
vertex -56.4 -153 35
vertex -81.1 -178.8 35
endloop
endfacet
facet normal -0.6 -0.42 -0.68
outer loop
vertex -77 -176 18
vertex -90.7 -156.3 18
vertex -80.9 -149.4 5
endloop
endfacet
facet normal -0.6 -0.42 -0.68
outer loop
vertex -77 -176 18
vertex -80.9 -149.4 5
vertex -67.2 -169.1 5
endloop
endfacet
facet normal 0.68 -0.72 0.14
outer loop
vertex -67.2 -169.1 5
vertex -56.4 -153 35
vertex -77 -176 18
endloop
endfacet
facet normal -0.22 -0.15 -0.96
outer loop
vertex -67.2 -169.1 5
vertex -80.9 -149.4 5
vertex -66.2 -139.1 0
endloop
endfacet
facet normal -0.22 -0.15 -0.96
outer loop
vertex -67.2 -169.1 5
vertex -66.2 -139.1 0
vertex -52.4 -158.8 0
endloop
endfacet
facet normal 0.61 -0.77 0.2
outer loop
vertex -52.4 -158.8 0
vertex -56.4 -153 35
vertex -67.2 -169.1 5
endloop
endfacet
facet normal 0.23 0.16 -0.96
outer loop
vertex -52.4 -158.8 0
vertex -66.2 -139.1 0
vertex -52.2 -129.4 5
endloop
endfacet
facet normal 0.23 0.16 -0.96
outer loop
vertex -52.4 -158.8 0
vertex -52.2 -129.4 5
vertex -38.5 -149 5
endloop
endfacet
facet normal 0.51 -0.83 0.2
outer loop
vertex -38.5 -149 5
vertex -56.4 -153 35
vertex -52.4 -158.8 0
endloop
endfacet
facet normal 0.56 0.39 -0.73
outer loop
vertex -38.5 -149 5
vertex -52.2 -129.4 5
vertex -41.6 -121.9 17
endloop
endfacet
facet normal 0.56 0.39 -0.73
outer loop
vertex -38.5 -149 5
vertex -41.6 -121.9 17
vertex -27.8 -141.6 17
endloop
endfacet
facet normal 0.45 -0.88 0.15
outer loop
vertex -27.8 -141.6 17
vertex -56.4 -153 35
vertex -38.5 -149 5
endloop
endfacet
facet normal 0.79 0.55 -0.27
outer loop
vertex -27.8 -141.6 17
vertex -41.6 -121.9 17
vertex -37.5 -119 35
endloop
endfacet
facet normal 0.79 0.55 -0.27
outer loop
vertex -27.8 -141.6 17
vertex -37.5 -119 35
vertex -23.7 -138.7 35
endloop
endfacet
facet normal 0.4 -0.91 0.05
outer loop
vertex -23.7 -138.7 35
vertex -56.4 -153 35
vertex -27.8 -141.6 17
endloop
endfacet
facet normal 0.79 0.55 0.28
outer loop
vertex -124.7 5.5 35
vertex -138.5 25.1 35
vertex -142.5 22.3 52
endloop
endfacet
facet normal 0.79 0.55 0.28
outer loop
vertex -124.7 5.5 35
vertex -142.5 22.3 52
vertex -128.8 2.6 52
endloop
endfacet
facet normal -0.72 0.69 -0.06
outer loop
vertex -138.5 25.1 35
vertex -163.1 -0.7 35
vertex -142.5 22.3 52
endloop
endfacet
facet normal 0.6 0.42 0.68
outer loop
vertex -128.8 2.6 52
vertex -142.5 22.3 52
vertex -152.4 15.4 65
endloop
endfacet
facet normal 0.6 0.42 0.68
outer loop
vertex -128.8 2.6 52
vertex -152.4 15.4 65
vertex -138.6 -4.3 65
endloop
endfacet
facet normal -0.68 0.72 -0.14
outer loop
vertex -142.5 22.3 52
vertex -163.1 -0.7 35
vertex -152.4 15.4 65
endloop
endfacet
facet normal 0.22 0.15 0.96
outer loop
vertex -138.6 -4.3 65
vertex -152.4 15.4 65
vertex -167.1 5.1 70
endloop
endfacet
facet normal 0.22 0.15 0.96
outer loop
vertex -138.6 -4.3 65
vertex -167.1 5.1 70
vertex -153.4 -14.6 70
endloop
endfacet
facet normal -0.61 0.77 -0.2
outer loop
vertex -152.4 15.4 65
vertex -163.1 -0.7 35
vertex -167.1 5.1 70
endloop
endfacet
facet normal -0.22 -0.15 0.96
outer loop
vertex -153.4 -14.6 70
vertex -167.1 5.1 70
vertex -181.9 -5.3 65
endloop
endfacet
facet normal -0.22 -0.15 0.96
outer loop
vertex -153.4 -14.6 70
vertex -181.9 -5.3 65
vertex -168.1 -24.9 65
endloop
endfacet
facet normal -0.52 0.83 -0.2
outer loop
vertex -167.1 5.1 70
vertex -163.1 -0.7 35
vertex -181.9 -5.3 65
endloop
endfacet
facet normal -0.58 -0.41 0.71
outer loop
vertex -168.1 -24.9 65
vertex -181.9 -5.3 65
vertex -191.7 -12.2 53
endloop
endfacet
facet normal -0.58 -0.41 0.71
outer loop
vertex -168.1 -24.9 65
vertex -191.7 -12.2 53
vertex -177.9 -31.8 53
endloop
endfacet
facet normal -0.44 0.88 -0.14
outer loop
vertex -181.9 -5.3 65
vertex -163.1 -0.7 35
vertex -191.7 -12.2 53
endloop
endfacet
facet normal -0.79 -0.55 0.27
outer loop
vertex -177.9 -31.8 53
vertex -191.7 -12.2 53
vertex -195.8 -15 35
endloop
endfacet
facet normal -0.79 -0.55 0.27
outer loop
vertex -177.9 -31.8 53
vertex -195.8 -15 35
vertex -182 -34.7 35
endloop
endfacet
facet normal -0.4 0.91 -0.05
outer loop
vertex -191.7 -12.2 53
vertex -163.1 -0.7 35
vertex -195.8 -15 35
endloop
endfacet
facet normal -0.79 -0.55 -0.28
outer loop
vertex -182 -34.7 35
vertex -195.8 -15 35
vertex -191.7 -12.2 18
endloop
endfacet
facet normal -0.79 -0.55 -0.28
outer loop
vertex -182 -34.7 35
vertex -191.7 -12.2 18
vertex -177.9 -31.8 18
endloop
endfacet
facet normal -0.4 0.91 0.06
outer loop
vertex -195.8 -15 35
vertex -163.1 -0.7 35
vertex -191.7 -12.2 18
endloop
endfacet
facet normal -0.6 -0.42 -0.68
outer loop
vertex -177.9 -31.8 18
vertex -191.7 -12.2 18
vertex -181.9 -5.3 5
endloop
endfacet
facet normal -0.6 -0.42 -0.68
outer loop
vertex -177.9 -31.8 18
vertex -181.9 -5.3 5
vertex -168.1 -24.9 5
endloop
endfacet
facet normal -0.44 0.89 0.14
outer loop
vertex -191.7 -12.2 18
vertex -163.1 -0.7 35
vertex -181.9 -5.3 5
endloop
endfacet
facet normal -0.22 -0.15 -0.96
outer loop
vertex -168.1 -24.9 5
vertex -181.9 -5.3 5
vertex -167.1 5.1 0
endloop
endfacet
facet normal -0.22 -0.15 -0.96
outer loop
vertex -168.1 -24.9 5
vertex -167.1 5.1 0
vertex -153.4 -14.6 0
endloop
endfacet
facet normal -0.52 0.83 0.2
outer loop
vertex -181.9 -5.3 5
vertex -163.1 -0.7 35
vertex -167.1 5.1 0
endloop
endfacet
facet normal 0.23 0.16 -0.96
outer loop
vertex -153.4 -14.6 0
vertex -167.1 5.1 0
vertex -153.2 14.8 5
endloop
endfacet
facet normal 0.23 0.16 -0.96
outer loop
vertex -153.4 -14.6 0
vertex -153.2 14.8 5
vertex -139.4 -4.9 5
endloop
endfacet
facet normal -0.61 0.77 0.2
outer loop
vertex -167.1 5.1 0
vertex -163.1 -0.7 35
vertex -153.2 14.8 5
endloop
endfacet
facet normal 0.56 0.39 -0.73
outer loop
vertex -139.4 -4.9 5
vertex -153.2 14.8 5
vertex -142.5 22.3 17
endloop
endfacet
facet normal 0.56 0.39 -0.73
outer loop
vertex -139.4 -4.9 5
vertex -142.5 22.3 17
vertex -128.8 2.6 17
endloop
endfacet
facet normal -0.67 0.72 0.15
outer loop
vertex -153.2 14.8 5
vertex -163.1 -0.7 35
vertex -142.5 22.3 17
endloop
endfacet
facet normal 0.79 0.55 -0.27
outer loop
vertex -128.8 2.6 17
vertex -142.5 22.3 17
vertex -138.5 25.1 35
endloop
endfacet
facet normal 0.79 0.55 -0.27
outer loop
vertex -128.8 2.6 17
vertex -138.5 25.1 35
vertex -124.7 5.5 35
endloop
endfacet
facet normal -0.72 0.69 0.05
outer loop
vertex -142.5 22.3 17
vertex -163.1 -0.7 35
vertex -138.5 25.1 35
endloop
endfacet
facet normal 0.79 0.55 0.28
outer loop
vertex 195 14.4 35
vertex 181.2 34.1 35
vertex 177.1 31.2 52
endloop
endfacet
facet normal 0.79 0.55 0.28
outer loop
vertex 195 14.4 35
vertex 177.1 31.2 52
vertex 190.9 11.6 52
endloop
endfacet
facet normal 0.4 -0.91 -0.06
outer loop
vertex 190.9 11.6 52
vertex 162.3 0.1 35
vertex 195 14.4 35
endloop
endfacet
facet normal 0.58 0.41 0.71
outer loop
vertex 190.9 11.6 52
vertex 177.1 31.2 52
vertex 166.5 23.8 65
endloop
endfacet
facet normal 0.58 0.41 0.71
outer loop
vertex 190.9 11.6 52
vertex 166.5 23.8 65
vertex 180.2 4.1 65
endloop
endfacet
facet normal 0.44 -0.89 -0.15
outer loop
vertex 180.2 4.1 65
vertex 162.3 0.1 35
vertex 190.9 11.6 52
endloop
endfacet
facet normal 0.23 0.16 0.96
outer loop
vertex 180.2 4.1 65
vertex 166.5 23.8 65
vertex 152.5 14 70
endloop
endfacet
facet normal 0.23 0.16 0.96
outer loop
vertex 180.2 4.1 65
vertex 152.5 14 70
vertex 166.3 -5.6 70
endloop
endfacet
facet normal 0.51 -0.83 -0.2
outer loop
vertex 166.3 -5.6 70
vertex 162.3 0.1 35
vertex 180.2 4.1 65
endloop
endfacet
facet normal -0.23 -0.16 0.96
outer loop
vertex 166.3 -5.6 70
vertex 152.5 14 70
vertex 138.6 4.3 65
endloop
endfacet
facet normal -0.23 -0.16 0.96
outer loop
vertex 166.3 -5.6 70
vertex 138.6 4.3 65
vertex 152.4 -15.4 65
endloop
endfacet
facet normal 0.61 -0.77 -0.2
outer loop
vertex 152.4 -15.4 65
vertex 162.3 0.1 35
vertex 166.3 -5.6 70
endloop
endfacet
facet normal -0.56 -0.39 0.73
outer loop
vertex 152.4 -15.4 65
vertex 138.6 4.3 65
vertex 128 -3.2 53
endloop
endfacet
facet normal -0.56 -0.39 0.73
outer loop
vertex 152.4 -15.4 65
vertex 128 -3.2 53
vertex 141.7 -22.8 53
endloop
endfacet
facet normal 0.67 -0.72 -0.15
outer loop
vertex 141.7 -22.8 53
vertex 162.3 0.1 35
vertex 152.4 -15.4 65
endloop
endfacet
facet normal -0.79 -0.55 0.27
outer loop
vertex 141.7 -22.8 53
vertex 128 -3.2 53
vertex 123.9 -6 35
endloop
endfacet
facet normal -0.79 -0.55 0.27
outer loop
vertex 141.7 -22.8 53
vertex 123.9 -6 35
vertex 137.6 -25.7 35
endloop
endfacet
facet normal 0.72 -0.69 -0.05
outer loop
vertex 137.6 -25.7 35
vertex 162.3 0.1 35
vertex 141.7 -22.8 53
endloop
endfacet
facet normal -0.79 -0.55 -0.28
outer loop
vertex 137.6 -25.7 35
vertex 123.9 -6 35
vertex 128 -3.2 18
endloop
endfacet
facet normal -0.79 -0.55 -0.28
outer loop
vertex 137.6 -25.7 35
vertex 128 -3.2 18
vertex 141.7 -22.8 18
endloop
endfacet
facet normal 0.72 -0.69 0.06
outer loop
vertex 141.7 -22.8 18
vertex 162.3 0.1 35
vertex 137.6 -25.7 35
endloop
endfacet
facet normal -0.6 -0.42 -0.68
outer loop
vertex 141.7 -22.8 18
vertex 128 -3.2 18
vertex 137.8 3.7 5
endloop
endfacet
facet normal -0.6 -0.42 -0.68
outer loop
vertex 141.7 -22.8 18
vertex 137.8 3.7 5
vertex 151.6 -16 5
endloop
endfacet
facet normal 0.68 -0.72 0.14
outer loop
vertex 151.6 -16 5
vertex 162.3 0.1 35
vertex 141.7 -22.8 18
endloop
endfacet
facet normal -0.22 -0.15 -0.96
outer loop
vertex 151.6 -16 5
vertex 137.8 3.7 5
vertex 152.5 14 0
endloop
endfacet
facet normal -0.22 -0.15 -0.96
outer loop
vertex 151.6 -16 5
vertex 152.5 14 0
vertex 166.3 -5.6 0
endloop
endfacet
facet normal 0.61 -0.77 0.2
outer loop
vertex 166.3 -5.6 0
vertex 162.3 0.1 35
vertex 151.6 -16 5
endloop
endfacet
facet normal 0.23 0.16 -0.96
outer loop
vertex 166.3 -5.6 0
vertex 152.5 14 0
vertex 166.5 23.8 5
endloop
endfacet
facet normal 0.23 0.16 -0.96
outer loop
vertex 166.3 -5.6 0
vertex 166.5 23.8 5
vertex 180.2 4.1 5
endloop
endfacet
facet normal 0.51 -0.83 0.2
outer loop
vertex 180.2 4.1 5
vertex 162.3 0.1 35
vertex 166.3 -5.6 0
endloop
endfacet
facet normal 0.56 0.39 -0.73
outer loop
vertex 180.2 4.1 5
vertex 166.5 23.8 5
vertex 177.1 31.2 17
endloop
endfacet
facet normal 0.56 0.39 -0.73
outer loop
vertex 180.2 4.1 5
vertex 177.1 31.2 17
vertex 190.9 11.6 17
endloop
endfacet
facet normal 0.45 -0.88 0.15
outer loop
vertex 190.9 11.6 17
vertex 162.3 0.1 35
vertex 180.2 4.1 5
endloop
endfacet
facet normal 0.79 0.55 -0.27
outer loop
vertex 190.9 11.6 17
vertex 177.1 31.2 17
vertex 181.2 34.1 35
endloop
endfacet
facet normal 0.79 0.55 -0.27
outer loop
vertex 190.9 11.6 17
vertex 181.2 34.1 35
vertex 195 14.4 35
endloop
endfacet
facet normal 0.4 -0.91 0.05
outer loop
vertex 195 14.4 35
vertex 162.3 0.1 35
vertex 190.9 11.6 17
endloop
endfacet
facet normal 0.79 0.55 0.28
outer loop
vertex 94 158.6 35
vertex 80.3 178.3 35
vertex 76.2 175.4 52
endloop
endfacet
facet normal 0.79 0.55 0.28
outer loop
vertex 94 158.6 35
vertex 76.2 175.4 52
vertex 89.9 155.7 52
endloop
endfacet
facet normal -0.72 0.69 -0.06
outer loop
vertex 80.3 178.3 35
vertex 55.6 152.5 35
vertex 76.2 175.4 52
endloop
endfacet
facet normal 0.58 0.41 0.71
outer loop
vertex 89.9 155.7 52
vertex 76.2 175.4 52
vertex 65.5 168 65
endloop
endfacet
facet normal 0.58 0.41 0.71
outer loop
vertex 89.9 155.7 52
vertex 65.5 168 65
vertex 79.3 148.3 65
endloop
endfacet
facet normal -0.68 0.72 -0.15
outer loop
vertex 76.2 175.4 52
vertex 55.6 152.5 35
vertex 65.5 168 65
endloop
endfacet
facet normal 0.23 0.16 0.96
outer loop
vertex 79.3 148.3 65
vertex 65.5 168 65
vertex 51.6 158.2 70
endloop
endfacet
facet normal 0.23 0.16 0.96
outer loop
vertex 79.3 148.3 65
vertex 51.6 158.2 70
vertex 65.4 138.5 70
endloop
endfacet
facet normal -0.61 0.77 -0.2
outer loop
vertex 65.5 168 65
vertex 55.6 152.5 35
vertex 51.6 158.2 70
endloop
endfacet
facet normal -0.23 -0.16 0.96
outer loop
vertex 65.4 138.5 70
vertex 51.6 158.2 70
vertex 37.7 148.5 65
endloop
endfacet
facet normal -0.23 -0.16 0.96
outer loop
vertex 65.4 138.5 70
vertex 37.7 148.5 65
vertex 51.4 128.8 65
endloop
endfacet
facet normal -0.51 0.83 -0.2
outer loop
vertex 51.6 158.2 70
vertex 55.6 152.5 35
vertex 37.7 148.5 65
endloop
endfacet
facet normal -0.56 -0.39 0.73
outer loop
vertex 51.4 128.8 65
vertex 37.7 148.5 65
vertex 27 141 53
endloop
endfacet
facet normal -0.56 -0.39 0.73
outer loop
vertex 51.4 128.8 65
vertex 27 141 53
vertex 40.8 121.3 53
endloop
endfacet
facet normal -0.45 0.88 -0.15
outer loop
vertex 37.7 148.5 65
vertex 55.6 152.5 35
vertex 27 141 53
endloop
endfacet
facet normal -0.79 -0.55 0.27
outer loop
vertex 40.8 121.3 53
vertex 27 141 53
vertex 22.9 138.1 35
endloop
endfacet
facet normal -0.79 -0.55 0.27
outer loop
vertex 40.8 121.3 53
vertex 22.9 138.1 35
vertex 36.7 118.5 35
endloop
endfacet
facet normal -0.4 0.91 -0.05
outer loop
vertex 27 141 53
vertex 55.6 152.5 35
vertex 22.9 138.1 35
endloop
endfacet
facet normal -0.79 -0.55 -0.28
outer loop
vertex 36.7 118.5 35
vertex 22.9 138.1 35
vertex 27 141 18
endloop
endfacet
facet normal -0.79 -0.55 -0.28
outer loop
vertex 36.7 118.5 35
vertex 27 141 18
vertex 40.8 121.3 18
endloop
endfacet
facet normal -0.4 0.91 0.06
outer loop
vertex 22.9 138.1 35
vertex 55.6 152.5 35
vertex 27 141 18
endloop
endfacet
facet normal -0.6 -0.42 -0.68
outer loop
vertex 40.8 121.3 18
vertex 27 141 18
vertex 36.8 147.9 5
endloop
endfacet
facet normal -0.6 -0.42 -0.68
outer loop
vertex 40.8 121.3 18
vertex 36.8 147.9 5
vertex 50.6 128.2 5
endloop
endfacet
facet normal -0.44 0.89 0.14
outer loop
vertex 27 141 18
vertex 55.6 152.5 35
vertex 36.8 147.9 5
endloop
endfacet
facet normal -0.22 -0.15 -0.96
outer loop
vertex 50.6 128.2 5
vertex 36.8 147.9 5
vertex 51.6 158.2 0
endloop
endfacet
facet normal -0.22 -0.15 -0.96
outer loop
vertex 50.6 128.2 5
vertex 51.6 158.2 0
vertex 65.4 138.5 0
endloop
endfacet
facet normal -0.52 0.83 0.2
outer loop
vertex 36.8 147.9 5
vertex 55.6 152.5 35
vertex 51.6 158.2 0
endloop
endfacet
facet normal 0.23 0.16 -0.96
outer loop
vertex 65.4 138.5 0
vertex 51.6 158.2 0
vertex 65.5 168 5
endloop
endfacet
facet normal 0.23 0.16 -0.96
outer loop
vertex 65.4 138.5 0
vertex 65.5 168 5
vertex 79.3 148.3 5
endloop
endfacet
facet normal -0.61 0.77 0.2
outer loop
vertex 51.6 158.2 0
vertex 55.6 152.5 35
vertex 65.5 168 5
endloop
endfacet
facet normal 0.56 0.39 -0.73
outer loop
vertex 79.3 148.3 5
vertex 65.5 168 5
vertex 76.2 175.4 17
endloop
endfacet
facet normal 0.56 0.39 -0.73
outer loop
vertex 79.3 148.3 5
vertex 76.2 175.4 17
vertex 89.9 155.7 17
endloop
endfacet
facet normal -0.67 0.72 0.15
outer loop
vertex 65.5 168 5
vertex 55.6 152.5 35
vertex 76.2 175.4 17
endloop
endfacet
facet normal 0.79 0.55 -0.27
outer loop
vertex 89.9 155.7 17
vertex 76.2 175.4 17
vertex 80.3 178.3 35
endloop
endfacet
facet normal 0.79 0.55 -0.27
outer loop
vertex 89.9 155.7 17
vertex 80.3 178.3 35
vertex 94 158.6 35
endloop
endfacet
facet normal -0.72 0.69 0.05
outer loop
vertex 76.2 175.4 17
vertex 55.6 152.5 35
vertex 80.3 178.3 35
endloop
endfacet
facet normal 0 0 -1
outer loop
vertex -10 -121.7 106
vertex -0.1 -114.9 106
vertex 11.3 -131.2 106
endloop
endfacet
facet normal 0 0 -1
outer loop
vertex -10 -121.7 106
vertex 11.3 -131.2 106
vertex 1.5 -138.1 106
endloop
endfacet
facet normal 0 0 1
outer loop
vertex 1.5 -138.1 118
vertex 11.3 -131.2 118
vertex -0.1 -114.9 118
endloop
endfacet
facet normal 0 0 1
outer loop
vertex 1.5 -138.1 118
vertex -0.1 -114.9 118
vertex -10 -121.7 118
endloop
endfacet
facet normal 0.57 -0.82 0
outer loop
vertex 1.5 -138.1 106
vertex 11.3 -131.2 106
vertex 11.3 -131.2 118
endloop
endfacet
facet normal 0.57 -0.82 0
outer loop
vertex 1.5 -138.1 106
vertex 11.3 -131.2 118
vertex 1.5 -138.1 118
endloop
endfacet
facet normal 0.82 0.57 0
outer loop
vertex 11.3 -131.2 106
vertex -0.1 -114.9 106
vertex -0.1 -114.9 118
endloop
endfacet
facet normal 0.82 0.57 0
outer loop
vertex 11.3 -131.2 106
vertex -0.1 -114.9 118
vertex 11.3 -131.2 118
endloop
endfacet
facet normal -0.57 0.82 0
outer loop
vertex -0.1 -114.9 106
vertex -10 -121.7 106
vertex -10 -121.7 118
endloop
endfacet
facet normal -0.57 0.82 0
outer loop
vertex -0.1 -114.9 106
vertex -10 -121.7 118
vertex -0.1 -114.9 118
endloop
endfacet
facet normal -0.82 -0.57 0
outer loop
vertex -10 -121.7 106
vertex 1.5 -138.1 106
vertex 1.5 -138.1 118
endloop
endfacet
facet normal -0.82 -0.57 0
outer loop
vertex -10 -121.7 106
vertex 1.5 -138.1 118
vertex -10 -121.7 118
endloop
endfacet
facet normal 0 0 -1
outer loop
vertex 2.4 -67.9 162
vertex 141.6 29.6 162
vertex 143.9 26.3 162
endloop
endfacet
facet normal 0 0 -1
outer loop
vertex 2.4 -67.9 162
vertex 143.9 26.3 162
vertex 4.7 -71.2 162
endloop
endfacet
facet normal 0 0 1
outer loop
vertex 4.7 -71.2 166
vertex 143.9 26.3 166
vertex 141.6 29.6 166
endloop
endfacet
facet normal 0 0 1
outer loop
vertex 4.7 -71.2 166
vertex 141.6 29.6 166
vertex 2.4 -67.9 166
endloop
endfacet
facet normal 0.57 -0.82 0
outer loop
vertex 4.7 -71.2 162
vertex 143.9 26.3 162
vertex 143.9 26.3 166
endloop
endfacet
facet normal 0.57 -0.82 0
outer loop
vertex 4.7 -71.2 162
vertex 143.9 26.3 166
vertex 4.7 -71.2 166
endloop
endfacet
facet normal 0.82 0.57 0
outer loop
vertex 143.9 26.3 162
vertex 141.6 29.6 162
vertex 141.6 29.6 166
endloop
endfacet
facet normal 0.82 0.57 0
outer loop
vertex 143.9 26.3 162
vertex 141.6 29.6 166
vertex 143.9 26.3 166
endloop
endfacet
facet normal -0.57 0.82 0
outer loop
vertex 141.6 29.6 162
vertex 2.4 -67.9 162
vertex 2.4 -67.9 166
endloop
endfacet
facet normal -0.57 0.82 0
outer loop
vertex 141.6 29.6 162
vertex 2.4 -67.9 166
vertex 141.6 29.6 166
endloop
endfacet
facet normal -0.82 -0.57 0
outer loop
vertex 2.4 -67.9 162
vertex 4.7 -71.2 162
vertex 4.7 -71.2 166
endloop
endfacet
facet normal -0.82 -0.57 0
outer loop
vertex 2.4 -67.9 162
vertex 4.7 -71.2 166
vertex 2.4 -67.9 166
endloop
endfacet
facet normal 0 0 -1
outer loop
vertex 30.2 -93.6 90
vertex 44.9 -83.3 90
vertex 46.1 -84.9 90
endloop
endfacet
facet normal 0 0 -1
outer loop
vertex 30.2 -93.6 90
vertex 46.1 -84.9 90
vertex 31.3 -95.3 90
endloop
endfacet
facet normal 0 0 1
outer loop
vertex 31.3 -95.3 94
vertex 46.1 -84.9 94
vertex 44.9 -83.3 94
endloop
endfacet
facet normal 0 0 1
outer loop
vertex 31.3 -95.3 94
vertex 44.9 -83.3 94
vertex 30.2 -93.6 94
endloop
endfacet
facet normal 0.57 -0.82 0
outer loop
vertex 31.3 -95.3 90
vertex 46.1 -84.9 90
vertex 46.1 -84.9 94
endloop
endfacet
facet normal 0.57 -0.82 0
outer loop
vertex 31.3 -95.3 90
vertex 46.1 -84.9 94
vertex 31.3 -95.3 94
endloop
endfacet
facet normal 0.82 0.57 0
outer loop
vertex 46.1 -84.9 90
vertex 44.9 -83.3 90
vertex 44.9 -83.3 94
endloop
endfacet
facet normal 0.82 0.57 0
outer loop
vertex 46.1 -84.9 90
vertex 44.9 -83.3 94
vertex 46.1 -84.9 94
endloop
endfacet
facet normal -0.57 0.82 0
outer loop
vertex 44.9 -83.3 90
vertex 30.2 -93.6 90
vertex 30.2 -93.6 94
endloop
endfacet
facet normal -0.57 0.82 0
outer loop
vertex 44.9 -83.3 90
vertex 30.2 -93.6 94
vertex 44.9 -83.3 94
endloop
endfacet
facet normal -0.82 -0.57 0
outer loop
vertex 30.2 -93.6 90
vertex 31.3 -95.3 90
vertex 31.3 -95.3 94
endloop
endfacet
facet normal -0.82 -0.57 0
outer loop
vertex 30.2 -93.6 90
vertex 31.3 -95.3 94
vertex 30.2 -93.6 94
endloop
endfacet
facet normal 0 0 -1
outer loop
vertex 105.5 -40.9 92
vertex 120.3 -30.5 92
vertex 121.4 -32.2 92
endloop
endfacet
facet normal 0 0 -1
outer loop
vertex 105.5 -40.9 92
vertex 121.4 -32.2 92
vertex 106.7 -42.5 92
endloop
endfacet
facet normal 0 0 1
outer loop
vertex 106.7 -42.5 96
vertex 121.4 -32.2 96
vertex 120.3 -30.5 96
endloop
endfacet
facet normal 0 0 1
outer loop
vertex 106.7 -42.5 96
vertex 120.3 -30.5 96
vertex 105.5 -40.9 96
endloop
endfacet
facet normal 0.57 -0.82 0
outer loop
vertex 106.7 -42.5 92
vertex 121.4 -32.2 92
vertex 121.4 -32.2 96
endloop
endfacet
facet normal 0.57 -0.82 0
outer loop
vertex 106.7 -42.5 92
vertex 121.4 -32.2 96
vertex 106.7 -42.5 96
endloop
endfacet
facet normal 0.82 0.57 0
outer loop
vertex 121.4 -32.2 92
vertex 120.3 -30.5 92
vertex 120.3 -30.5 96
endloop
endfacet
facet normal 0.82 0.57 0
outer loop
vertex 121.4 -32.2 92
vertex 120.3 -30.5 96
vertex 121.4 -32.2 96
endloop
endfacet
facet normal -0.57 0.82 0
outer loop
vertex 120.3 -30.5 92
vertex 105.5 -40.9 92
vertex 105.5 -40.9 96
endloop
endfacet
facet normal -0.57 0.82 0
outer loop
vertex 120.3 -30.5 92
vertex 105.5 -40.9 96
vertex 120.3 -30.5 96
endloop
endfacet
facet normal -0.82 -0.57 0
outer loop
vertex 105.5 -40.9 92
vertex 106.7 -42.5 92
vertex 106.7 -42.5 96
endloop
endfacet
facet normal -0.82 -0.57 0
outer loop
vertex 105.5 -40.9 92
vertex 106.7 -42.5 96
vertex 105.5 -40.9 96
endloop
endfacet
facet normal 0 0 -1
outer loop
vertex -129.3 48.6 106
vertex -119.5 55.5 106
vertex -108 39.1 106
endloop
endfacet
facet normal 0 0 -1
outer loop
vertex -129.3 48.6 106
vertex -108 39.1 106
vertex -117.8 32.3 106
endloop
endfacet
facet normal 0 0 1
outer loop
vertex -117.8 32.3 118
vertex -108 39.1 118
vertex -119.5 55.5 118
endloop
endfacet
facet normal 0 0 1
outer loop
vertex -117.8 32.3 118
vertex -119.5 55.5 118
vertex -129.3 48.6 118
endloop
endfacet
facet normal 0.57 -0.82 0
outer loop
vertex -117.8 32.3 106
vertex -108 39.1 106
vertex -108 39.1 118
endloop
endfacet
facet normal 0.57 -0.82 0
outer loop
vertex -117.8 32.3 106
vertex -108 39.1 118
vertex -117.8 32.3 118
endloop
endfacet
facet normal 0.82 0.57 0
outer loop
vertex -108 39.1 106
vertex -119.5 55.5 106
vertex -119.5 55.5 118
endloop
endfacet
facet normal 0.82 0.57 0
outer loop
vertex -108 39.1 106
vertex -119.5 55.5 118
vertex -108 39.1 118
endloop
endfacet
facet normal -0.57 0.82 0
outer loop
vertex -119.5 55.5 106
vertex -129.3 48.6 106
vertex -129.3 48.6 118
endloop
endfacet
facet normal -0.57 0.82 0
outer loop
vertex -119.5 55.5 106
vertex -129.3 48.6 118
vertex -119.5 55.5 118
endloop
endfacet
facet normal -0.82 -0.57 0
outer loop
vertex -129.3 48.6 106
vertex -117.8 32.3 106
vertex -117.8 32.3 118
endloop
endfacet
facet normal -0.82 -0.57 0
outer loop
vertex -129.3 48.6 106
vertex -117.8 32.3 118
vertex -129.3 48.6 118
endloop
endfacet
facet normal 0 0 -1
outer loop
vertex -65.3 28.7 162
vertex 74 126.3 162
vertex 76.3 123 162
endloop
endfacet
facet normal 0 0 -1
outer loop
vertex -65.3 28.7 162
vertex 76.3 123 162
vertex -63 25.5 162
endloop
endfacet
facet normal 0 0 1
outer loop
vertex -63 25.5 166
vertex 76.3 123 166
vertex 74 126.3 166
endloop
endfacet
facet normal 0 0 1
outer loop
vertex -63 25.5 166
vertex 74 126.3 166
vertex -65.3 28.7 166
endloop
endfacet
facet normal 0.57 -0.82 0
outer loop
vertex -63 25.5 162
vertex 76.3 123 162
vertex 76.3 123 166
endloop
endfacet
facet normal 0.57 -0.82 0
outer loop
vertex -63 25.5 162
vertex 76.3 123 166
vertex -63 25.5 166
endloop
endfacet
facet normal 0.82 0.57 0
outer loop
vertex 76.3 123 162
vertex 74 126.3 162
vertex 74 126.3 166
endloop
endfacet
facet normal 0.82 0.57 0
outer loop
vertex 76.3 123 162
vertex 74 126.3 166
vertex 76.3 123 166
endloop
endfacet
facet normal -0.57 0.82 0
outer loop
vertex 74 126.3 162
vertex -65.3 28.7 162
vertex -65.3 28.7 166
endloop
endfacet
facet normal -0.57 0.82 0
outer loop
vertex 74 126.3 162
vertex -65.3 28.7 166
vertex 74 126.3 166
endloop
endfacet
facet normal -0.82 -0.57 0
outer loop
vertex -65.3 28.7 162
vertex -63 25.5 162
vertex -63 25.5 166
endloop
endfacet
facet normal -0.82 -0.57 0
outer loop
vertex -65.3 28.7 162
vertex -63 25.5 166
vertex -65.3 28.7 166
endloop
endfacet
facet normal 0 0 -1
outer loop
vertex -78.8 62 90
vertex -64.1 72.3 90
vertex -62.9 70.7 90
endloop
endfacet
facet normal 0 0 -1
outer loop
vertex -78.8 62 90
vertex -62.9 70.7 90
vertex -77.7 60.4 90
endloop
endfacet
facet normal 0 0 1
outer loop
vertex -77.7 60.4 94
vertex -62.9 70.7 94
vertex -64.1 72.3 94
endloop
endfacet
facet normal 0 0 1
outer loop
vertex -77.7 60.4 94
vertex -64.1 72.3 94
vertex -78.8 62 94
endloop
endfacet
facet normal 0.57 -0.82 0
outer loop
vertex -77.7 60.4 90
vertex -62.9 70.7 90
vertex -62.9 70.7 94
endloop
endfacet
facet normal 0.57 -0.82 0
outer loop
vertex -77.7 60.4 90
vertex -62.9 70.7 94
vertex -77.7 60.4 94
endloop
endfacet
facet normal 0.82 0.57 0
outer loop
vertex -62.9 70.7 90
vertex -64.1 72.3 90
vertex -64.1 72.3 94
endloop
endfacet
facet normal 0.82 0.57 0
outer loop
vertex -62.9 70.7 90
vertex -64.1 72.3 94
vertex -62.9 70.7 94
endloop
endfacet
facet normal -0.57 0.82 0
outer loop
vertex -64.1 72.3 90
vertex -78.8 62 90
vertex -78.8 62 94
endloop
endfacet
facet normal -0.57 0.82 0
outer loop
vertex -64.1 72.3 90
vertex -78.8 62 94
vertex -64.1 72.3 94
endloop
endfacet
facet normal -0.82 -0.57 0
outer loop
vertex -78.8 62 90
vertex -77.7 60.4 90
vertex -77.7 60.4 94
endloop
endfacet
facet normal -0.82 -0.57 0
outer loop
vertex -78.8 62 90
vertex -77.7 60.4 94
vertex -78.8 62 94
endloop
endfacet
facet normal 0 0 -1
outer loop
vertex -3.5 114.8 92
vertex 11.3 125.1 92
vertex 12.4 123.5 92
endloop
endfacet
facet normal 0 0 -1
outer loop
vertex -3.5 114.8 92
vertex 12.4 123.5 92
vertex -2.3 113.1 92
endloop
endfacet
facet normal 0 0 1
outer loop
vertex -2.3 113.1 96
vertex 12.4 123.5 96
vertex 11.3 125.1 96
endloop
endfacet
facet normal 0 0 1
outer loop
vertex -2.3 113.1 96
vertex 11.3 125.1 96
vertex -3.5 114.8 96
endloop
endfacet
facet normal 0.57 -0.82 0
outer loop
vertex -2.3 113.1 92
vertex 12.4 123.5 92
vertex 12.4 123.5 96
endloop
endfacet
facet normal 0.57 -0.82 0
outer loop
vertex -2.3 113.1 92
vertex 12.4 123.5 96
vertex -2.3 113.1 96
endloop
endfacet
facet normal 0.82 0.57 0
outer loop
vertex 12.4 123.5 92
vertex 11.3 125.1 92
vertex 11.3 125.1 96
endloop
endfacet
facet normal 0.82 0.57 0
outer loop
vertex 12.4 123.5 92
vertex 11.3 125.1 96
vertex 12.4 123.5 96
endloop
endfacet
facet normal -0.57 0.82 0
outer loop
vertex 11.3 125.1 92
vertex -3.5 114.8 92
vertex -3.5 114.8 96
endloop
endfacet
facet normal -0.57 0.82 0
outer loop
vertex 11.3 125.1 92
vertex -3.5 114.8 96
vertex 11.3 125.1 96
endloop
endfacet
facet normal -0.82 -0.57 0
outer loop
vertex -3.5 114.8 92
vertex -2.3 113.1 92
vertex -2.3 113.1 96
endloop
endfacet
facet normal -0.82 -0.57 0
outer loop
vertex -3.5 114.8 92
vertex -2.3 113.1 96
vertex -3.5 114.8 96
endloop
endfacet
facet normal 0 0 -1
outer loop
vertex -217.7 -74.3 78
vertex -214.5 -72 78
vertex -141 -176.9 78
endloop
endfacet
facet normal 0 0 -1
outer loop
vertex -217.7 -74.3 78
vertex -141 -176.9 78
vertex -144.3 -179.2 78
endloop
endfacet
facet normal 0 0 1
outer loop
vertex -144.3 -179.2 86
vertex -141 -176.9 86
vertex -214.5 -72 86
endloop
endfacet
facet normal 0 0 1
outer loop
vertex -144.3 -179.2 86
vertex -214.5 -72 86
vertex -217.7 -74.3 86
endloop
endfacet
facet normal 0.57 -0.82 0
outer loop
vertex -144.3 -179.2 78
vertex -141 -176.9 78
vertex -141 -176.9 86
endloop
endfacet
facet normal 0.57 -0.82 0
outer loop
vertex -144.3 -179.2 78
vertex -141 -176.9 86
vertex -144.3 -179.2 86
endloop
endfacet
facet normal 0.82 0.57 0
outer loop
vertex -141 -176.9 78
vertex -214.5 -72 78
vertex -214.5 -72 86
endloop
endfacet
facet normal 0.82 0.57 0
outer loop
vertex -141 -176.9 78
vertex -214.5 -72 86
vertex -141 -176.9 86
endloop
endfacet
facet normal -0.57 0.82 0
outer loop
vertex -214.5 -72 78
vertex -217.7 -74.3 78
vertex -217.7 -74.3 86
endloop
endfacet
facet normal -0.57 0.82 0
outer loop
vertex -214.5 -72 78
vertex -217.7 -74.3 86
vertex -214.5 -72 86
endloop
endfacet
facet normal -0.82 -0.57 0
outer loop
vertex -217.7 -74.3 78
vertex -144.3 -179.2 78
vertex -144.3 -179.2 86
endloop
endfacet
facet normal -0.82 -0.57 0
outer loop
vertex -217.7 -74.3 78
vertex -144.3 -179.2 86
vertex -217.7 -74.3 86
endloop
endfacet
facet normal 0 0 -1
outer loop
vertex -214 -81.5 46
vertex -210.7 -79.2 46
vertex -146.5 -170.9 46
endloop
endfacet
facet normal 0 0 -1
outer loop
vertex -214 -81.5 46
vertex -146.5 -170.9 46
vertex -149.7 -173.2 46
endloop
endfacet
facet normal 0 0 1
outer loop
vertex -149.7 -173.2 66
vertex -146.5 -170.9 66
vertex -210.7 -79.2 66
endloop
endfacet
facet normal 0 0 1
outer loop
vertex -149.7 -173.2 66
vertex -210.7 -79.2 66
vertex -214 -81.5 66
endloop
endfacet
facet normal 0.57 -0.82 0
outer loop
vertex -149.7 -173.2 46
vertex -146.5 -170.9 46
vertex -146.5 -170.9 66
endloop
endfacet
facet normal 0.57 -0.82 0
outer loop
vertex -149.7 -173.2 46
vertex -146.5 -170.9 66
vertex -149.7 -173.2 66
endloop
endfacet
facet normal 0.82 0.57 0
outer loop
vertex -146.5 -170.9 46
vertex -210.7 -79.2 46
vertex -210.7 -79.2 66
endloop
endfacet
facet normal 0.82 0.57 0
outer loop
vertex -146.5 -170.9 46
vertex -210.7 -79.2 66
vertex -146.5 -170.9 66
endloop
endfacet
facet normal -0.57 0.82 0
outer loop
vertex -210.7 -79.2 46
vertex -214 -81.5 46
vertex -214 -81.5 66
endloop
endfacet
facet normal -0.57 0.82 0
outer loop
vertex -210.7 -79.2 46
vertex -214 -81.5 66
vertex -210.7 -79.2 66
endloop
endfacet
facet normal -0.82 -0.57 0
outer loop
vertex -214 -81.5 46
vertex -149.7 -173.2 46
vertex -149.7 -173.2 66
endloop
endfacet
facet normal -0.82 -0.57 0
outer loop
vertex -214 -81.5 46
vertex -149.7 -173.2 66
vertex -214 -81.5 66
endloop
endfacet
facet normal 0 0 -1
outer loop
vertex 135.1 180.1 89
vertex 138.4 182.4 89
vertex 218.7 67.7 89
endloop
endfacet
facet normal 0 0 -1
outer loop
vertex 135.1 180.1 89
vertex 218.7 67.7 89
vertex 215.4 65.4 89
endloop
endfacet
facet normal 0 0 1
outer loop
vertex 215.4 65.4 95
vertex 218.7 67.7 95
vertex 138.4 182.4 95
endloop
endfacet
facet normal 0 0 1
outer loop
vertex 215.4 65.4 95
vertex 138.4 182.4 95
vertex 135.1 180.1 95
endloop
endfacet
facet normal 0.57 -0.82 0
outer loop
vertex 215.4 65.4 89
vertex 218.7 67.7 89
vertex 218.7 67.7 95
endloop
endfacet
facet normal 0.57 -0.82 0
outer loop
vertex 215.4 65.4 89
vertex 218.7 67.7 95
vertex 215.4 65.4 95
endloop
endfacet
facet normal 0.82 0.57 0
outer loop
vertex 218.7 67.7 89
vertex 138.4 182.4 89
vertex 138.4 182.4 95
endloop
endfacet
facet normal 0.82 0.57 0
outer loop
vertex 218.7 67.7 89
vertex 138.4 182.4 95
vertex 218.7 67.7 95
endloop
endfacet
facet normal -0.57 0.82 0
outer loop
vertex 138.4 182.4 89
vertex 135.1 180.1 89
vertex 135.1 180.1 95
endloop
endfacet
facet normal -0.57 0.82 0
outer loop
vertex 138.4 182.4 89
vertex 135.1 180.1 95
vertex 138.4 182.4 95
endloop
endfacet
facet normal -0.82 -0.57 0
outer loop
vertex 135.1 180.1 89
vertex 215.4 65.4 89
vertex 215.4 65.4 95
endloop
endfacet
facet normal -0.82 -0.57 0
outer loop
vertex 135.1 180.1 89
vertex 215.4 65.4 95
vertex 135.1 180.1 95
endloop
endfacet
facet normal -0.57 0.82 0
outer loop
vertex -65 -287.2 202
vertex -60.1 -283.8 202
vertex -60.1 -283.8 0
endloop
endfacet
facet normal -0.57 0.82 0
outer loop
vertex -65 -287.2 202
vertex -60.1 -283.8 0
vertex -65 -287.2 0
endloop
endfacet
facet normal 0.57 -0.82 0
outer loop
vertex -62.7 -290.5 0
vertex -57.8 -287.1 0
vertex -57.8 -287.1 202
endloop
endfacet
facet normal 0.57 -0.82 0
outer loop
vertex -62.7 -290.5 0
vertex -57.8 -287.1 202
vertex -62.7 -290.5 202
endloop
endfacet
facet normal 0 0 -1
outer loop
vertex -65 -287.2 0
vertex -60.1 -283.8 0
vertex -57.8 -287.1 0
endloop
endfacet
facet normal 0 0 -1
outer loop
vertex -65 -287.2 0
vertex -57.8 -287.1 0
vertex -62.7 -290.5 0
endloop
endfacet
facet normal 0.82 0.57 0
outer loop
vertex -60.1 -283.8 0
vertex -60.1 -283.8 202
vertex -57.8 -287.1 202
endloop
endfacet
facet normal 0.82 0.57 0
outer loop
vertex -60.1 -283.8 0
vertex -57.8 -287.1 202
vertex -57.8 -287.1 0
endloop
endfacet
facet normal 0 0 1
outer loop
vertex -60.1 -283.8 202
vertex -65 -287.2 202
vertex -62.7 -290.5 202
endloop
endfacet
facet normal 0 0 1
outer loop
vertex -60.1 -283.8 202
vertex -62.7 -290.5 202
vertex -57.8 -287.1 202
endloop
endfacet
facet normal -0.82 -0.57 0
outer loop
vertex -65 -287.2 202
vertex -65 -287.2 0
vertex -62.7 -290.5 0
endloop
endfacet
facet normal -0.82 -0.57 0
outer loop
vertex -65 -287.2 202
vertex -62.7 -290.5 0
vertex -62.7 -290.5 202
endloop
endfacet
facet normal -0.41 0.58 -0.71
outer loop
vertex -99.4 -238.1 260
vertex -94.5 -234.6 260
vertex -60.1 -283.8 200
endloop
endfacet
facet normal -0.41 0.58 -0.71
outer loop
vertex -99.4 -238.1 260
vertex -60.1 -283.8 200
vertex -65 -287.2 200
endloop
endfacet
facet normal 0.41 -0.58 0.71
outer loop
vertex -62.7 -290.5 204
vertex -57.8 -287.1 204
vertex -92.2 -237.9 264
endloop
endfacet
facet normal 0.41 -0.58 0.71
outer loop
vertex -62.7 -290.5 204
vertex -92.2 -237.9 264
vertex -97.1 -241.4 264
endloop
endfacet
facet normal 0.41 -0.58 -0.71
outer loop
vertex -65 -287.2 200
vertex -60.1 -283.8 200
vertex -57.8 -287.1 204
endloop
endfacet
facet normal 0.41 -0.58 -0.71
outer loop
vertex -65 -287.2 200
vertex -57.8 -287.1 204
vertex -62.7 -290.5 204
endloop
endfacet
facet normal 0.82 0.57 0
outer loop
vertex -60.1 -283.8 200
vertex -94.5 -234.6 260
vertex -92.2 -237.9 264
endloop
endfacet
facet normal 0.82 0.57 0
outer loop
vertex -60.1 -283.8 200
vertex -92.2 -237.9 264
vertex -57.8 -287.1 204
endloop
endfacet
facet normal -0.41 0.58 0.71
outer loop
vertex -94.5 -234.6 260
vertex -99.4 -238.1 260
vertex -97.1 -241.4 264
endloop
endfacet
facet normal -0.41 0.58 0.71
outer loop
vertex -94.5 -234.6 260
vertex -97.1 -241.4 264
vertex -92.2 -237.9 264
endloop
endfacet
facet normal -0.82 -0.57 0
outer loop
vertex -99.4 -238.1 260
vertex -65 -287.2 200
vertex -62.7 -290.5 204
endloop
endfacet
facet normal -0.82 -0.57 0
outer loop
vertex -99.4 -238.1 260
vertex -62.7 -290.5 204
vertex -97.1 -241.4 264
endloop
endfacet
facet normal 0 0 -1
outer loop
vertex -258.9 -10.4 260
vertex -254 -6.9 260
vertex -93.4 -236.3 260
endloop
endfacet
facet normal 0 0 -1
outer loop
vertex -258.9 -10.4 260
vertex -93.4 -236.3 260
vertex -98.3 -239.7 260
endloop
endfacet
facet normal 0 0 1
outer loop
vertex -98.3 -239.7 264
vertex -93.4 -236.3 264
vertex -254 -6.9 264
endloop
endfacet
facet normal 0 0 1
outer loop
vertex -98.3 -239.7 264
vertex -254 -6.9 264
vertex -258.9 -10.4 264
endloop
endfacet
facet normal 0.57 -0.82 0
outer loop
vertex -98.3 -239.7 260
vertex -93.4 -236.3 260
vertex -93.4 -236.3 264
endloop
endfacet
facet normal 0.57 -0.82 0
outer loop
vertex -98.3 -239.7 260
vertex -93.4 -236.3 264
vertex -98.3 -239.7 264
endloop
endfacet
facet normal 0.82 0.57 0
outer loop
vertex -93.4 -236.3 260
vertex -254 -6.9 260
vertex -254 -6.9 264
endloop
endfacet
facet normal 0.82 0.57 0
outer loop
vertex -93.4 -236.3 260
vertex -254 -6.9 264
vertex -93.4 -236.3 264
endloop
endfacet
facet normal -0.57 0.82 0
outer loop
vertex -254 -6.9 260
vertex -258.9 -10.4 260
vertex -258.9 -10.4 264
endloop
endfacet
facet normal -0.57 0.82 0
outer loop
vertex -254 -6.9 260
vertex -258.9 -10.4 264
vertex -254 -6.9 264
endloop
endfacet
facet normal -0.82 -0.57 0
outer loop
vertex -258.9 -10.4 260
vertex -98.3 -239.7 260
vertex -98.3 -239.7 264
endloop
endfacet
facet normal -0.82 -0.57 0
outer loop
vertex -258.9 -10.4 260
vertex -98.3 -239.7 264
vertex -258.9 -10.4 264
endloop
endfacet
facet normal 0.41 -0.58 -0.71
outer loop
vertex -292.1 37.2 200
vertex -287.2 40.6 200
vertex -252.8 -8.6 260
endloop
endfacet
facet normal 0.41 -0.58 -0.71
outer loop
vertex -292.1 37.2 200
vertex -252.8 -8.6 260
vertex -257.7 -12 260
endloop
endfacet
facet normal -0.41 0.58 0.71
outer loop
vertex -260 -8.7 264
vertex -255.1 -5.3 264
vertex -289.5 43.9 204
endloop
endfacet
facet normal -0.41 0.58 0.71
outer loop
vertex -260 -8.7 264
vertex -289.5 43.9 204
vertex -294.4 40.4 204
endloop
endfacet
facet normal 0.41 -0.58 0.71
outer loop
vertex -257.7 -12 260
vertex -252.8 -8.6 260
vertex -255.1 -5.3 264
endloop
endfacet
facet normal 0.41 -0.58 0.71
outer loop
vertex -257.7 -12 260
vertex -255.1 -5.3 264
vertex -260 -8.7 264
endloop
endfacet
facet normal 0.82 0.57 0
outer loop
vertex -252.8 -8.6 260
vertex -287.2 40.6 200
vertex -289.5 43.9 204
endloop
endfacet
facet normal 0.82 0.57 0
outer loop
vertex -252.8 -8.6 260
vertex -289.5 43.9 204
vertex -255.1 -5.3 264
endloop
endfacet
facet normal -0.41 0.58 -0.71
outer loop
vertex -287.2 40.6 200
vertex -292.1 37.2 200
vertex -294.4 40.4 204
endloop
endfacet
facet normal -0.41 0.58 -0.71
outer loop
vertex -287.2 40.6 200
vertex -294.4 40.4 204
vertex -289.5 43.9 204
endloop
endfacet
facet normal -0.82 -0.57 0
outer loop
vertex -292.1 37.2 200
vertex -257.7 -12 260
vertex -260 -8.7 264
endloop
endfacet
facet normal -0.82 -0.57 0
outer loop
vertex -292.1 37.2 200
vertex -260 -8.7 264
vertex -294.4 40.4 204
endloop
endfacet
facet normal 0.57 -0.82 0
outer loop
vertex -292.1 37.2 0
vertex -287.2 40.6 0
vertex -287.2 40.6 202
endloop
endfacet
facet normal 0.57 -0.82 0
outer loop
vertex -292.1 37.2 0
vertex -287.2 40.6 202
vertex -292.1 37.2 202
endloop
endfacet
facet normal -0.57 0.82 0
outer loop
vertex -294.4 40.4 202
vertex -289.5 43.9 202
vertex -289.5 43.9 0
endloop
endfacet
facet normal -0.57 0.82 0
outer loop
vertex -294.4 40.4 202
vertex -289.5 43.9 0
vertex -294.4 40.4 0
endloop
endfacet
facet normal 0 0 1
outer loop
vertex -292.1 37.2 202
vertex -287.2 40.6 202
vertex -289.5 43.9 202
endloop
endfacet
facet normal 0 0 1
outer loop
vertex -292.1 37.2 202
vertex -289.5 43.9 202
vertex -294.4 40.4 202
endloop
endfacet
facet normal 0.82 0.57 0
outer loop
vertex -287.2 40.6 202
vertex -287.2 40.6 0
vertex -289.5 43.9 0
endloop
endfacet
facet normal 0.82 0.57 0
outer loop
vertex -287.2 40.6 202
vertex -289.5 43.9 0
vertex -289.5 43.9 202
endloop
endfacet
facet normal 0 0 -1
outer loop
vertex -287.2 40.6 0
vertex -292.1 37.2 0
vertex -294.4 40.4 0
endloop
endfacet
facet normal 0 0 -1
outer loop
vertex -287.2 40.6 0
vertex -294.4 40.4 0
vertex -289.5 43.9 0
endloop
endfacet
facet normal -0.82 -0.57 0
outer loop
vertex -292.1 37.2 0
vertex -292.1 37.2 202
vertex -294.4 40.4 202
endloop
endfacet
facet normal -0.82 -0.57 0
outer loop
vertex -292.1 37.2 0
vertex -294.4 40.4 202
vertex -294.4 40.4 0
endloop
endfacet
facet normal -0.57 0.82 0
outer loop
vertex 287.2 -40.6 202
vertex 292.1 -37.2 202
vertex 292.1 -37.2 0
endloop
endfacet
facet normal -0.57 0.82 0
outer loop
vertex 287.2 -40.6 202
vertex 292.1 -37.2 0
vertex 287.2 -40.6 0
endloop
endfacet
facet normal 0.57 -0.82 0
outer loop
vertex 289.5 -43.9 0
vertex 294.4 -40.4 0
vertex 294.4 -40.4 202
endloop
endfacet
facet normal 0.57 -0.82 0
outer loop
vertex 289.5 -43.9 0
vertex 294.4 -40.4 202
vertex 289.5 -43.9 202
endloop
endfacet
facet normal 0 0 -1
outer loop
vertex 287.2 -40.6 0
vertex 292.1 -37.2 0
vertex 294.4 -40.4 0
endloop
endfacet
facet normal 0 0 -1
outer loop
vertex 287.2 -40.6 0
vertex 294.4 -40.4 0
vertex 289.5 -43.9 0
endloop
endfacet
facet normal 0.82 0.57 0
outer loop
vertex 292.1 -37.2 0
vertex 292.1 -37.2 202
vertex 294.4 -40.4 202
endloop
endfacet
facet normal 0.82 0.57 0
outer loop
vertex 292.1 -37.2 0
vertex 294.4 -40.4 202
vertex 294.4 -40.4 0
endloop
endfacet
facet normal 0 0 1
outer loop
vertex 292.1 -37.2 202
vertex 287.2 -40.6 202
vertex 289.5 -43.9 202
endloop
endfacet
facet normal 0 0 1
outer loop
vertex 292.1 -37.2 202
vertex 289.5 -43.9 202
vertex 294.4 -40.4 202
endloop
endfacet
facet normal -0.82 -0.57 0
outer loop
vertex 287.2 -40.6 202
vertex 287.2 -40.6 0
vertex 289.5 -43.9 0
endloop
endfacet
facet normal -0.82 -0.57 0
outer loop
vertex 287.2 -40.6 202
vertex 289.5 -43.9 0
vertex 289.5 -43.9 202
endloop
endfacet
facet normal -0.41 0.58 -0.71
outer loop
vertex 252.8 8.6 260
vertex 257.7 12 260
vertex 292.1 -37.2 200
endloop
endfacet
facet normal -0.41 0.58 -0.71
outer loop
vertex 252.8 8.6 260
vertex 292.1 -37.2 200
vertex 287.2 -40.6 200
endloop
endfacet
facet normal 0.41 -0.58 0.71
outer loop
vertex 289.5 -43.9 204
vertex 294.4 -40.4 204
vertex 260 8.7 264
endloop
endfacet
facet normal 0.41 -0.58 0.71
outer loop
vertex 289.5 -43.9 204
vertex 260 8.7 264
vertex 255.1 5.3 264
endloop
endfacet
facet normal 0.41 -0.58 -0.71
outer loop
vertex 287.2 -40.6 200
vertex 292.1 -37.2 200
vertex 294.4 -40.4 204
endloop
endfacet
facet normal 0.41 -0.58 -0.71
outer loop
vertex 287.2 -40.6 200
vertex 294.4 -40.4 204
vertex 289.5 -43.9 204
endloop
endfacet
facet normal 0.82 0.57 0
outer loop
vertex 292.1 -37.2 200
vertex 257.7 12 260
vertex 260 8.7 264
endloop
endfacet
facet normal 0.82 0.57 0
outer loop
vertex 292.1 -37.2 200
vertex 260 8.7 264
vertex 294.4 -40.4 204
endloop
endfacet
facet normal -0.41 0.58 0.71
outer loop
vertex 257.7 12 260
vertex 252.8 8.6 260
vertex 255.1 5.3 264
endloop
endfacet
facet normal -0.41 0.58 0.71
outer loop
vertex 257.7 12 260
vertex 255.1 5.3 264
vertex 260 8.7 264
endloop
endfacet
facet normal -0.82 -0.57 0
outer loop
vertex 252.8 8.6 260
vertex 287.2 -40.6 200
vertex 289.5 -43.9 204
endloop
endfacet
facet normal -0.82 -0.57 0
outer loop
vertex 252.8 8.6 260
vertex 289.5 -43.9 204
vertex 255.1 5.3 264
endloop
endfacet
facet normal 0 0 -1
outer loop
vertex 93.4 236.3 260
vertex 98.3 239.7 260
vertex 258.9 10.4 260
endloop
endfacet
facet normal 0 0 -1
outer loop
vertex 93.4 236.3 260
vertex 258.9 10.4 260
vertex 254 6.9 260
endloop
endfacet
facet normal 0 0 1
outer loop
vertex 254 6.9 264
vertex 258.9 10.4 264
vertex 98.3 239.7 264
endloop
endfacet
facet normal 0 0 1
outer loop
vertex 254 6.9 264
vertex 98.3 239.7 264
vertex 93.4 236.3 264
endloop
endfacet
facet normal 0.57 -0.82 0
outer loop
vertex 254 6.9 260
vertex 258.9 10.4 260
vertex 258.9 10.4 264
endloop
endfacet
facet normal 0.57 -0.82 0
outer loop
vertex 254 6.9 260
vertex 258.9 10.4 264
vertex 254 6.9 264
endloop
endfacet
facet normal 0.82 0.57 0
outer loop
vertex 258.9 10.4 260
vertex 98.3 239.7 260
vertex 98.3 239.7 264
endloop
endfacet
facet normal 0.82 0.57 0
outer loop
vertex 258.9 10.4 260
vertex 98.3 239.7 264
vertex 258.9 10.4 264
endloop
endfacet
facet normal -0.57 0.82 0
outer loop
vertex 98.3 239.7 260
vertex 93.4 236.3 260
vertex 93.4 236.3 264
endloop
endfacet
facet normal -0.57 0.82 0
outer loop
vertex 98.3 239.7 260
vertex 93.4 236.3 264
vertex 98.3 239.7 264
endloop
endfacet
facet normal -0.82 -0.57 0
outer loop
vertex 93.4 236.3 260
vertex 254 6.9 260
vertex 254 6.9 264
endloop
endfacet
facet normal -0.82 -0.57 0
outer loop
vertex 93.4 236.3 260
vertex 254 6.9 264
vertex 93.4 236.3 264
endloop
endfacet
facet normal 0.41 -0.58 -0.71
outer loop
vertex 60.1 283.8 200
vertex 65 287.2 200
vertex 99.4 238.1 260
endloop
endfacet
facet normal 0.41 -0.58 -0.71
outer loop
vertex 60.1 283.8 200
vertex 99.4 238.1 260
vertex 94.5 234.6 260
endloop
endfacet
facet normal -0.41 0.58 0.71
outer loop
vertex 92.2 237.9 264
vertex 97.1 241.4 264
vertex 62.7 290.5 204
endloop
endfacet
facet normal -0.41 0.58 0.71
outer loop
vertex 92.2 237.9 264
vertex 62.7 290.5 204
vertex 57.8 287.1 204
endloop
endfacet
facet normal 0.41 -0.58 0.71
outer loop
vertex 94.5 234.6 260
vertex 99.4 238.1 260
vertex 97.1 241.4 264
endloop
endfacet
facet normal 0.41 -0.58 0.71
outer loop
vertex 94.5 234.6 260
vertex 97.1 241.4 264
vertex 92.2 237.9 264
endloop
endfacet
facet normal 0.82 0.57 0
outer loop
vertex 99.4 238.1 260
vertex 65 287.2 200
vertex 62.7 290.5 204
endloop
endfacet
facet normal 0.82 0.57 0
outer loop
vertex 99.4 238.1 260
vertex 62.7 290.5 204
vertex 97.1 241.4 264
endloop
endfacet
facet normal -0.41 0.58 -0.71
outer loop
vertex 65 287.2 200
vertex 60.1 283.8 200
vertex 57.8 287.1 204
endloop
endfacet
facet normal -0.41 0.58 -0.71
outer loop
vertex 65 287.2 200
vertex 57.8 287.1 204
vertex 62.7 290.5 204
endloop
endfacet
facet normal -0.82 -0.57 0
outer loop
vertex 60.1 283.8 200
vertex 94.5 234.6 260
vertex 92.2 237.9 264
endloop
endfacet
facet normal -0.82 -0.57 0
outer loop
vertex 60.1 283.8 200
vertex 92.2 237.9 264
vertex 57.8 287.1 204
endloop
endfacet
facet normal 0.57 -0.82 0
outer loop
vertex 60.1 283.8 0
vertex 65 287.2 0
vertex 65 287.2 202
endloop
endfacet
facet normal 0.57 -0.82 0
outer loop
vertex 60.1 283.8 0
vertex 65 287.2 202
vertex 60.1 283.8 202
endloop
endfacet
facet normal -0.57 0.82 0
outer loop
vertex 57.8 287.1 202
vertex 62.7 290.5 202
vertex 62.7 290.5 0
endloop
endfacet
facet normal -0.57 0.82 0
outer loop
vertex 57.8 287.1 202
vertex 62.7 290.5 0
vertex 57.8 287.1 0
endloop
endfacet
facet normal 0 0 1
outer loop
vertex 60.1 283.8 202
vertex 65 287.2 202
vertex 62.7 290.5 202
endloop
endfacet
facet normal 0 0 1
outer loop
vertex 60.1 283.8 202
vertex 62.7 290.5 202
vertex 57.8 287.1 202
endloop
endfacet
facet normal 0.82 0.57 0
outer loop
vertex 65 287.2 202
vertex 65 287.2 0
vertex 62.7 290.5 0
endloop
endfacet
facet normal 0.82 0.57 0
outer loop
vertex 65 287.2 202
vertex 62.7 290.5 0
vertex 62.7 290.5 202
endloop
endfacet
facet normal 0 0 -1
outer loop
vertex 65 287.2 0
vertex 60.1 283.8 0
vertex 57.8 287.1 0
endloop
endfacet
facet normal 0 0 -1
outer loop
vertex 65 287.2 0
vertex 57.8 287.1 0
vertex 62.7 290.5 0
endloop
endfacet
facet normal -0.82 -0.57 0
outer loop
vertex 60.1 283.8 0
vertex 60.1 283.8 202
vertex 57.8 287.1 202
endloop
endfacet
facet normal -0.82 -0.57 0
outer loop
vertex 60.1 283.8 0
vertex 57.8 287.1 202
vertex 57.8 287.1 0
endloop
endfacet
facet normal 0.2 -0.28 -0.94
outer loop
vertex 15.3 -243.2 115
vertex 4.4 -227.7 108
vertex 15.8 -219.6 108
endloop
endfacet
facet normal 0.2 -0.28 -0.94
outer loop
vertex 15.3 -243.2 115
vertex 15.8 -219.6 108
vertex 26.7 -235.2 115
endloop
endfacet
facet normal -0.2 0.28 0.94
outer loop
vertex 23.9 -231.1 128
vertex 13 -215.5 121
vertex 1.5 -223.6 121
endloop
endfacet
facet normal -0.2 0.28 0.94
outer loop
vertex 23.9 -231.1 128
vertex 1.5 -223.6 121
vertex 12.4 -239.1 128
endloop
endfacet
facet normal 0.82 0.57 0
outer loop
vertex 26.7 -235.2 115
vertex 15.8 -219.6 108
vertex 13 -215.5 121
endloop
endfacet
facet normal 0.82 0.57 0
outer loop
vertex 26.7 -235.2 115
vertex 13 -215.5 121
vertex 23.9 -231.1 128
endloop
endfacet
facet normal -0.54 0.76 -0.36
outer loop
vertex 15.8 -219.6 108
vertex 4.4 -227.7 108
vertex 1.5 -223.6 121
endloop
endfacet
facet normal -0.54 0.76 -0.36
outer loop
vertex 15.8 -219.6 108
vertex 1.5 -223.6 121
vertex 13 -215.5 121
endloop
endfacet
facet normal -0.82 -0.57 0
outer loop
vertex 4.4 -227.7 108
vertex 15.3 -243.2 115
vertex 12.4 -239.1 128
endloop
endfacet
facet normal -0.82 -0.57 0
outer loop
vertex 4.4 -227.7 108
vertex 12.4 -239.1 128
vertex 1.5 -223.6 121
endloop
endfacet
facet normal 0.54 -0.76 0.36
outer loop
vertex 15.3 -243.2 115
vertex 26.7 -235.2 115
vertex 23.9 -231.1 128
endloop
endfacet
facet normal 0.54 -0.76 0.36
outer loop
vertex 15.3 -243.2 115
vertex 23.9 -231.1 128
vertex 12.4 -239.1 128
endloop
endfacet
facet normal 0.2 -0.28 -0.94
outer loop
vertex 7.4 -226.8 111
vertex 1.1 -217.8 107
vertex 7.6 -213.2 107
endloop
endfacet
facet normal 0.2 -0.28 -0.94
outer loop
vertex 7.4 -226.8 111
vertex 7.6 -213.2 107
vertex 14 -222.2 111
endloop
endfacet
facet normal -0.2 0.28 0.94
outer loop
vertex 12.2 -219.7 119
vertex 5.9 -210.7 115
vertex -0.6 -215.3 115
endloop
endfacet
facet normal -0.2 0.28 0.94
outer loop
vertex 12.2 -219.7 119
vertex -0.6 -215.3 115
vertex 5.7 -224.3 119
endloop
endfacet
facet normal 0.82 0.57 0
outer loop
vertex 14 -222.2 111
vertex 7.6 -213.2 107
vertex 5.9 -210.7 115
endloop
endfacet
facet normal 0.82 0.57 0
outer loop
vertex 14 -222.2 111
vertex 5.9 -210.7 115
vertex 12.2 -219.7 119
endloop
endfacet
facet normal -0.54 0.77 -0.35
outer loop
vertex 7.6 -213.2 107
vertex 1.1 -217.8 107
vertex -0.6 -215.3 115
endloop
endfacet
facet normal -0.54 0.77 -0.35
outer loop
vertex 7.6 -213.2 107
vertex -0.6 -215.3 115
vertex 5.9 -210.7 115
endloop
endfacet
facet normal -0.82 -0.57 0
outer loop
vertex 1.1 -217.8 107
vertex 7.4 -226.8 111
vertex 5.7 -224.3 119
endloop
endfacet
facet normal -0.82 -0.57 0
outer loop
vertex 1.1 -217.8 107
vertex 5.7 -224.3 119
vertex -0.6 -215.3 115
endloop
endfacet
facet normal 0.54 -0.77 0.35
outer loop
vertex 7.4 -226.8 111
vertex 14 -222.2 111
vertex 12.2 -219.7 119
endloop
endfacet
facet normal 0.54 -0.77 0.35
outer loop
vertex 7.4 -226.8 111
vertex 12.2 -219.7 119
vertex 5.7 -224.3 119
endloop
endfacet
facet normal -0.96 -0.28 0
outer loop
vertex 3.2 -213.8 112
vertex -23.2 -123.7 51
vertex 3.2 -213.8 109
endloop
endfacet
facet normal 0.59 0.81 0
outer loop
vertex 3.2 -213.8 109
vertex -72.4 -158.1 51
vertex 3.2 -213.8 112
endloop
endfacet
facet normal -0.63 -0.77 0
outer loop
vertex 3.2 -213.8 112
vertex -82.1 -144.2 96
vertex 3.2 -213.8 109
endloop
endfacet
facet normal 0.94 0.33 0
outer loop
vertex 3.2 -213.8 109
vertex -33 -109.8 96
vertex 3.2 -213.8 112
endloop
endfacet
facet normal -0.2 0.28 -0.94
outer loop
vertex -211.9 105.6 115
vertex -201 90 108
vertex -212.4 82 108
endloop
endfacet
facet normal -0.2 0.28 -0.94
outer loop
vertex -211.9 105.6 115
vertex -212.4 82 108
vertex -223.3 97.5 115
endloop
endfacet
facet normal 0.2 -0.28 0.94
outer loop
vertex -220.5 93.4 128
vertex -209.6 77.9 121
vertex -198.1 85.9 121
endloop
endfacet
facet normal 0.2 -0.28 0.94
outer loop
vertex -220.5 93.4 128
vertex -198.1 85.9 121
vertex -209 101.5 128
endloop
endfacet
facet normal -0.82 -0.57 0
outer loop
vertex -223.3 97.5 115
vertex -212.4 82 108
vertex -209.6 77.9 121
endloop
endfacet
facet normal -0.82 -0.57 0
outer loop
vertex -223.3 97.5 115
vertex -209.6 77.9 121
vertex -220.5 93.4 128
endloop
endfacet
facet normal 0.54 -0.76 -0.36
outer loop
vertex -212.4 82 108
vertex -201 90 108
vertex -198.1 85.9 121
endloop
endfacet
facet normal 0.54 -0.76 -0.36
outer loop
vertex -212.4 82 108
vertex -198.1 85.9 121
vertex -209.6 77.9 121
endloop
endfacet
facet normal 0.82 0.57 0
outer loop
vertex -201 90 108
vertex -211.9 105.6 115
vertex -209 101.5 128
endloop
endfacet
facet normal 0.82 0.57 0
outer loop
vertex -201 90 108
vertex -209 101.5 128
vertex -198.1 85.9 121
endloop
endfacet
facet normal -0.54 0.76 0.36
outer loop
vertex -211.9 105.6 115
vertex -223.3 97.5 115
vertex -220.5 93.4 128
endloop
endfacet
facet normal -0.54 0.76 0.36
outer loop
vertex -211.9 105.6 115
vertex -220.5 93.4 128
vertex -209 101.5 128
endloop
endfacet
facet normal -0.2 0.28 -0.94
outer loop
vertex -204 89.1 111
vertex -197.7 80.1 107
vertex -204.2 75.5 107
endloop
endfacet
facet normal -0.2 0.28 -0.94
outer loop
vertex -204 89.1 111
vertex -204.2 75.5 107
vertex -210.6 84.5 111
endloop
endfacet
facet normal 0.2 -0.28 0.94
outer loop
vertex -208.8 82.1 119
vertex -202.5 73 115
vertex -196 77.6 115
endloop
endfacet
facet normal 0.2 -0.28 0.94
outer loop
vertex -208.8 82.1 119
vertex -196 77.6 115
vertex -202.3 86.6 119
endloop
endfacet
facet normal -0.82 -0.57 0
outer loop
vertex -210.6 84.5 111
vertex -204.2 75.5 107
vertex -202.5 73 115
endloop
endfacet
facet normal -0.82 -0.57 0
outer loop
vertex -210.6 84.5 111
vertex -202.5 73 115
vertex -208.8 82.1 119
endloop
endfacet
facet normal 0.54 -0.77 -0.35
outer loop
vertex -204.2 75.5 107
vertex -197.7 80.1 107
vertex -196 77.6 115
endloop
endfacet
facet normal 0.54 -0.77 -0.35
outer loop
vertex -204.2 75.5 107
vertex -196 77.6 115
vertex -202.5 73 115
endloop
endfacet
facet normal 0.82 0.57 0
outer loop
vertex -197.7 80.1 107
vertex -204 89.1 111
vertex -202.3 86.6 119
endloop
endfacet
facet normal 0.82 0.57 0
outer loop
vertex -197.7 80.1 107
vertex -202.3 86.6 119
vertex -196 77.6 115
endloop
endfacet
facet normal -0.54 0.77 0.35
outer loop
vertex -204 89.1 111
vertex -210.6 84.5 111
vertex -208.8 82.1 119
endloop
endfacet
facet normal -0.54 0.77 0.35
outer loop
vertex -204 89.1 111
vertex -208.8 82.1 119
vertex -202.3 86.6 119
endloop
endfacet
facet normal 0.96 0.28 0
outer loop
vertex -199.8 76.2 112
vertex -173.3 -14 51
vertex -199.8 76.2 109
endloop
endfacet
facet normal -0.59 -0.81 0
outer loop
vertex -199.8 76.2 109
vertex -124.2 20.5 51
vertex -199.8 76.2 112
endloop
endfacet
facet normal 0.63 0.77 0
outer loop
vertex -199.8 76.2 112
vertex -114.4 6.5 96
vertex -199.8 76.2 109
endloop
endfacet
facet normal -0.94 -0.33 0
outer loop
vertex -199.8 76.2 109
vertex -163.6 -27.9 96
vertex -199.8 76.2 112
endloop
endfacet
facet normal 0.2 -0.28 -0.94
outer loop
vertex 211.9 -105.6 115
vertex 201 -90 108
vertex 212.4 -82 108
endloop
endfacet
facet normal 0.2 -0.28 -0.94
outer loop
vertex 211.9 -105.6 115
vertex 212.4 -82 108
vertex 223.3 -97.5 115
endloop
endfacet
facet normal -0.2 0.28 0.94
outer loop
vertex 220.5 -93.4 128
vertex 209.6 -77.9 121
vertex 198.1 -85.9 121
endloop
endfacet
facet normal -0.2 0.28 0.94
outer loop
vertex 220.5 -93.4 128
vertex 198.1 -85.9 121
vertex 209 -101.5 128
endloop
endfacet
facet normal 0.82 0.57 0
outer loop
vertex 223.3 -97.5 115
vertex 212.4 -82 108
vertex 209.6 -77.9 121
endloop
endfacet
facet normal 0.82 0.57 0
outer loop
vertex 223.3 -97.5 115
vertex 209.6 -77.9 121
vertex 220.5 -93.4 128
endloop
endfacet
facet normal -0.54 0.76 -0.36
outer loop
vertex 212.4 -82 108
vertex 201 -90 108
vertex 198.1 -85.9 121
endloop
endfacet
facet normal -0.54 0.76 -0.36
outer loop
vertex 212.4 -82 108
vertex 198.1 -85.9 121
vertex 209.6 -77.9 121
endloop
endfacet
facet normal -0.82 -0.57 0
outer loop
vertex 201 -90 108
vertex 211.9 -105.6 115
vertex 209 -101.5 128
endloop
endfacet
facet normal -0.82 -0.57 0
outer loop
vertex 201 -90 108
vertex 209 -101.5 128
vertex 198.1 -85.9 121
endloop
endfacet
facet normal 0.54 -0.76 0.36
outer loop
vertex 211.9 -105.6 115
vertex 223.3 -97.5 115
vertex 220.5 -93.4 128
endloop
endfacet
facet normal 0.54 -0.76 0.36
outer loop
vertex 211.9 -105.6 115
vertex 220.5 -93.4 128
vertex 209 -101.5 128
endloop
endfacet
facet normal 0.2 -0.28 -0.94
outer loop
vertex 204 -89.1 111
vertex 197.7 -80.1 107
vertex 204.2 -75.5 107
endloop
endfacet
facet normal 0.2 -0.28 -0.94
outer loop
vertex 204 -89.1 111
vertex 204.2 -75.5 107
vertex 210.6 -84.5 111
endloop
endfacet
facet normal -0.2 0.28 0.94
outer loop
vertex 208.8 -82.1 119
vertex 202.5 -73 115
vertex 196 -77.6 115
endloop
endfacet
facet normal -0.2 0.28 0.94
outer loop
vertex 208.8 -82.1 119
vertex 196 -77.6 115
vertex 202.3 -86.6 119
endloop
endfacet
facet normal 0.82 0.57 0
outer loop
vertex 210.6 -84.5 111
vertex 204.2 -75.5 107
vertex 202.5 -73 115
endloop
endfacet
facet normal 0.82 0.57 0
outer loop
vertex 210.6 -84.5 111
vertex 202.5 -73 115
vertex 208.8 -82.1 119
endloop
endfacet
facet normal -0.54 0.77 -0.35
outer loop
vertex 204.2 -75.5 107
vertex 197.7 -80.1 107
vertex 196 -77.6 115
endloop
endfacet
facet normal -0.54 0.77 -0.35
outer loop
vertex 204.2 -75.5 107
vertex 196 -77.6 115
vertex 202.5 -73 115
endloop
endfacet
facet normal -0.82 -0.57 0
outer loop
vertex 197.7 -80.1 107
vertex 204 -89.1 111
vertex 202.3 -86.6 119
endloop
endfacet
facet normal -0.82 -0.57 0
outer loop
vertex 197.7 -80.1 107
vertex 202.3 -86.6 119
vertex 196 -77.6 115
endloop
endfacet
facet normal 0.54 -0.77 0.35
outer loop
vertex 204 -89.1 111
vertex 210.6 -84.5 111
vertex 208.8 -82.1 119
endloop
endfacet
facet normal 0.54 -0.77 0.35
outer loop
vertex 204 -89.1 111
vertex 208.8 -82.1 119
vertex 202.3 -86.6 119
endloop
endfacet
facet normal -0.96 -0.28 0
outer loop
vertex 199.8 -76.2 112
vertex 173.3 14 51
vertex 199.8 -76.2 109
endloop
endfacet
facet normal 0.59 0.81 0
outer loop
vertex 199.8 -76.2 109
vertex 124.2 -20.5 51
vertex 199.8 -76.2 112
endloop
endfacet
facet normal -0.63 -0.77 0
outer loop
vertex 199.8 -76.2 112
vertex 114.4 -6.5 96
vertex 199.8 -76.2 109
endloop
endfacet
facet normal 0.94 0.33 0
outer loop
vertex 199.8 -76.2 109
vertex 163.6 27.9 96
vertex 199.8 -76.2 112
endloop
endfacet
facet normal -0.2 0.28 -0.94
outer loop
vertex -15.3 243.2 115
vertex -4.4 227.7 108
vertex -15.8 219.6 108
endloop
endfacet
facet normal -0.2 0.28 -0.94
outer loop
vertex -15.3 243.2 115
vertex -15.8 219.6 108
vertex -26.7 235.2 115
endloop
endfacet
facet normal 0.2 -0.28 0.94
outer loop
vertex -23.9 231.1 128
vertex -13 215.5 121
vertex -1.5 223.6 121
endloop
endfacet
facet normal 0.2 -0.28 0.94
outer loop
vertex -23.9 231.1 128
vertex -1.5 223.6 121
vertex -12.4 239.1 128
endloop
endfacet
facet normal -0.82 -0.57 0
outer loop
vertex -26.7 235.2 115
vertex -15.8 219.6 108
vertex -13 215.5 121
endloop
endfacet
facet normal -0.82 -0.57 0
outer loop
vertex -26.7 235.2 115
vertex -13 215.5 121
vertex -23.9 231.1 128
endloop
endfacet
facet normal 0.54 -0.76 -0.36
outer loop
vertex -15.8 219.6 108
vertex -4.4 227.7 108
vertex -1.5 223.6 121
endloop
endfacet
facet normal 0.54 -0.76 -0.36
outer loop
vertex -15.8 219.6 108
vertex -1.5 223.6 121
vertex -13 215.5 121
endloop
endfacet
facet normal 0.82 0.57 0
outer loop
vertex -4.4 227.7 108
vertex -15.3 243.2 115
vertex -12.4 239.1 128
endloop
endfacet
facet normal 0.82 0.57 0
outer loop
vertex -4.4 227.7 108
vertex -12.4 239.1 128
vertex -1.5 223.6 121
endloop
endfacet
facet normal -0.54 0.76 0.36
outer loop
vertex -15.3 243.2 115
vertex -26.7 235.2 115
vertex -23.9 231.1 128
endloop
endfacet
facet normal -0.54 0.76 0.36
outer loop
vertex -15.3 243.2 115
vertex -23.9 231.1 128
vertex -12.4 239.1 128
endloop
endfacet
facet normal -0.2 0.28 -0.94
outer loop
vertex -7.4 226.8 111
vertex -1.1 217.8 107
vertex -7.6 213.2 107
endloop
endfacet
facet normal -0.2 0.28 -0.94
outer loop
vertex -7.4 226.8 111
vertex -7.6 213.2 107
vertex -14 222.2 111
endloop
endfacet
facet normal 0.2 -0.28 0.94
outer loop
vertex -12.2 219.7 119
vertex -5.9 210.7 115
vertex 0.6 215.3 115
endloop
endfacet
facet normal 0.2 -0.28 0.94
outer loop
vertex -12.2 219.7 119
vertex 0.6 215.3 115
vertex -5.7 224.3 119
endloop
endfacet
facet normal -0.82 -0.57 0
outer loop
vertex -14 222.2 111
vertex -7.6 213.2 107
vertex -5.9 210.7 115
endloop
endfacet
facet normal -0.82 -0.57 0
outer loop
vertex -14 222.2 111
vertex -5.9 210.7 115
vertex -12.2 219.7 119
endloop
endfacet
facet normal 0.54 -0.77 -0.35
outer loop
vertex -7.6 213.2 107
vertex -1.1 217.8 107
vertex 0.6 215.3 115
endloop
endfacet
facet normal 0.54 -0.77 -0.35
outer loop
vertex -7.6 213.2 107
vertex 0.6 215.3 115
vertex -5.9 210.7 115
endloop
endfacet
facet normal 0.82 0.57 0
outer loop
vertex -1.1 217.8 107
vertex -7.4 226.8 111
vertex -5.7 224.3 119
endloop
endfacet
facet normal 0.82 0.57 0
outer loop
vertex -1.1 217.8 107
vertex -5.7 224.3 119
vertex 0.6 215.3 115
endloop
endfacet
facet normal -0.54 0.77 0.35
outer loop
vertex -7.4 226.8 111
vertex -14 222.2 111
vertex -12.2 219.7 119
endloop
endfacet
facet normal -0.54 0.77 0.35
outer loop
vertex -7.4 226.8 111
vertex -12.2 219.7 119
vertex -5.7 224.3 119
endloop
endfacet
facet normal 0.96 0.28 0
outer loop
vertex -3.2 213.8 112
vertex 23.2 123.7 51
vertex -3.2 213.8 109
endloop
endfacet
facet normal -0.59 -0.81 0
outer loop
vertex -3.2 213.8 109
vertex 72.4 158.1 51
vertex -3.2 213.8 112
endloop
endfacet
facet normal 0.63 0.77 0
outer loop
vertex -3.2 213.8 112
vertex 82.1 144.2 96
vertex -3.2 213.8 109
endloop
endfacet
facet normal -0.94 -0.33 0
outer loop
vertex -3.2 213.8 109
vertex 33 109.8 96
vertex -3.2 213.8 112
endloop
endfacet
facet normal 0.57 -0.82 0
outer loop
vertex -100 -78.6 266
vertex -100 -78.6 246
vertex -88.5 -70.5 246
endloop
endfacet
facet normal 0.57 -0.82 0
outer loop
vertex -100 -78.6 266
vertex -88.5 -70.5 246
vertex -88.5 -70.5 266
endloop
endfacet
facet normal -0.57 0.82 0
outer loop
vertex -96.6 -59.1 266
vertex -96.6 -59.1 246
vertex -108 -67.1 246
endloop
endfacet
facet normal -0.57 0.82 0
outer loop
vertex -96.6 -59.1 266
vertex -108 -67.1 246
vertex -108 -67.1 266
endloop
endfacet
facet normal 0.82 0.57 0
outer loop
vertex -88.5 -70.5 266
vertex -88.5 -70.5 246
vertex -96.6 -59.1 246
endloop
endfacet
facet normal 0.82 0.57 0
outer loop
vertex -88.5 -70.5 266
vertex -96.6 -59.1 246
vertex -96.6 -59.1 266
endloop
endfacet
facet normal 0 0 -1
outer loop
vertex -88.5 -70.5 246
vertex -100 -78.6 246
vertex -108 -67.1 246
endloop
endfacet
facet normal 0 0 -1
outer loop
vertex -88.5 -70.5 246
vertex -108 -67.1 246
vertex -96.6 -59.1 246
endloop
endfacet
facet normal -0.82 -0.57 0
outer loop
vertex -100 -78.6 246
vertex -100 -78.6 266
vertex -108 -67.1 266
endloop
endfacet
facet normal -0.82 -0.57 0
outer loop
vertex -100 -78.6 246
vertex -108 -67.1 266
vertex -108 -67.1 246
endloop
endfacet
facet normal 0 0 1
outer loop
vertex -100 -78.6 266
vertex -88.5 -70.5 266
vertex -96.6 -59.1 266
endloop
endfacet
facet normal 0 0 1
outer loop
vertex -100 -78.6 266
vertex -96.6 -59.1 266
vertex -108 -67.1 266
endloop
endfacet
facet normal 0.57 -0.82 0
outer loop
vertex -99.3 -74.4 248
vertex -99.3 -74.4 236
vertex -92.7 -69.8 236
endloop
endfacet
facet normal 0.57 -0.82 0
outer loop
vertex -99.3 -74.4 248
vertex -92.7 -69.8 236
vertex -92.7 -69.8 248
endloop
endfacet
facet normal -0.57 0.82 0
outer loop
vertex -97.3 -63.3 248
vertex -97.3 -63.3 236
vertex -103.9 -67.8 236
endloop
endfacet
facet normal -0.57 0.82 0
outer loop
vertex -97.3 -63.3 248
vertex -103.9 -67.8 236
vertex -103.9 -67.8 248
endloop
endfacet
facet normal 0.82 0.57 0
outer loop
vertex -92.7 -69.8 248
vertex -92.7 -69.8 236
vertex -97.3 -63.3 236
endloop
endfacet
facet normal 0.82 0.57 0
outer loop
vertex -92.7 -69.8 248
vertex -97.3 -63.3 236
vertex -97.3 -63.3 248
endloop
endfacet
facet normal 0 0 -1
outer loop
vertex -92.7 -69.8 236
vertex -99.3 -74.4 236
vertex -103.9 -67.8 236
endloop
endfacet
facet normal 0 0 -1
outer loop
vertex -92.7 -69.8 236
vertex -103.9 -67.8 236
vertex -97.3 -63.3 236
endloop
endfacet
facet normal -0.82 -0.57 0
outer loop
vertex -99.3 -74.4 236
vertex -99.3 -74.4 248
vertex -103.9 -67.8 248
endloop
endfacet
facet normal -0.82 -0.57 0
outer loop
vertex -99.3 -74.4 236
vertex -103.9 -67.8 248
vertex -103.9 -67.8 236
endloop
endfacet
facet normal 0 0 1
outer loop
vertex -99.3 -74.4 248
vertex -92.7 -69.8 248
vertex -97.3 -63.3 248
endloop
endfacet
facet normal 0 0 1
outer loop
vertex -99.3 -74.4 248
vertex -97.3 -63.3 248
vertex -103.9 -67.8 248
endloop
endfacet
facet normal 0.06 1 0
outer loop
vertex -98.3 -68.8 238
vertex -60 -71.3 131
vertex -98.3 -68.8 234
endloop
endfacet
facet normal 0.96 -0.28 0
outer loop
vertex -98.3 -68.8 238
vertex -109.1 -105.7 131
vertex -98.3 -68.8 234
endloop
endfacet
facet normal -0.06 -1 0
outer loop
vertex -98.3 -68.8 238
vertex -136.6 -66.4 131
vertex -98.3 -68.8 234
endloop
endfacet
facet normal -0.96 0.28 0
outer loop
vertex -98.3 -68.8 238
vertex -87.5 -32 131
vertex -98.3 -68.8 234
endloop
endfacet
facet normal 0.57 -0.82 0
outer loop
vertex 88.4 53.3 266
vertex 88.4 53.3 246
vertex 99.9 61.4 246
endloop
endfacet
facet normal 0.57 -0.82 0
outer loop
vertex 88.4 53.3 266
vertex 99.9 61.4 246
vertex 99.9 61.4 266
endloop
endfacet
facet normal -0.57 0.82 0
outer loop
vertex 91.8 72.8 266
vertex 91.8 72.8 246
vertex 80.4 64.8 246
endloop
endfacet
facet normal -0.57 0.82 0
outer loop
vertex 91.8 72.8 266
vertex 80.4 64.8 246
vertex 80.4 64.8 266
endloop
endfacet
facet normal 0.82 0.57 0
outer loop
vertex 99.9 61.4 266
vertex 99.9 61.4 246
vertex 91.8 72.8 246
endloop
endfacet
facet normal 0.82 0.57 0
outer loop
vertex 99.9 61.4 266
vertex 91.8 72.8 246
vertex 91.8 72.8 266
endloop
endfacet
facet normal 0 0 -1
outer loop
vertex 99.9 61.4 246
vertex 88.4 53.3 246
vertex 80.4 64.8 246
endloop
endfacet
facet normal 0 0 -1
outer loop
vertex 99.9 61.4 246
vertex 80.4 64.8 246
vertex 91.8 72.8 246
endloop
endfacet
facet normal -0.82 -0.57 0
outer loop
vertex 88.4 53.3 246
vertex 88.4 53.3 266
vertex 80.4 64.8 266
endloop
endfacet
facet normal -0.82 -0.57 0
outer loop
vertex 88.4 53.3 246
vertex 80.4 64.8 266
vertex 80.4 64.8 246
endloop
endfacet
facet normal 0 0 1
outer loop
vertex 88.4 53.3 266
vertex 99.9 61.4 266
vertex 91.8 72.8 266
endloop
endfacet
facet normal 0 0 1
outer loop
vertex 88.4 53.3 266
vertex 91.8 72.8 266
vertex 80.4 64.8 266
endloop
endfacet
facet normal 0.57 -0.82 0
outer loop
vertex 89.1 57.5 248
vertex 89.1 57.5 236
vertex 95.7 62.1 236
endloop
endfacet
facet normal 0.57 -0.82 0
outer loop
vertex 89.1 57.5 248
vertex 95.7 62.1 236
vertex 95.7 62.1 248
endloop
endfacet
facet normal -0.57 0.82 0
outer loop
vertex 91.1 68.7 248
vertex 91.1 68.7 236
vertex 84.5 64.1 236
endloop
endfacet
facet normal -0.57 0.82 0
outer loop
vertex 91.1 68.7 248
vertex 84.5 64.1 236
vertex 84.5 64.1 248
endloop
endfacet
facet normal 0.82 0.57 0
outer loop
vertex 95.7 62.1 248
vertex 95.7 62.1 236
vertex 91.1 68.7 236
endloop
endfacet
facet normal 0.82 0.57 0
outer loop
vertex 95.7 62.1 248
vertex 91.1 68.7 236
vertex 91.1 68.7 248
endloop
endfacet
facet normal 0 0 -1
outer loop
vertex 95.7 62.1 236
vertex 89.1 57.5 236
vertex 84.5 64.1 236
endloop
endfacet
facet normal 0 0 -1
outer loop
vertex 95.7 62.1 236
vertex 84.5 64.1 236
vertex 91.1 68.7 236
endloop
endfacet
facet normal -0.82 -0.57 0
outer loop
vertex 89.1 57.5 236
vertex 89.1 57.5 248
vertex 84.5 64.1 248
endloop
endfacet
facet normal -0.82 -0.57 0
outer loop
vertex 89.1 57.5 236
vertex 84.5 64.1 248
vertex 84.5 64.1 236
endloop
endfacet
facet normal 0 0 1
outer loop
vertex 89.1 57.5 248
vertex 95.7 62.1 248
vertex 91.1 68.7 248
endloop
endfacet
facet normal 0 0 1
outer loop
vertex 89.1 57.5 248
vertex 91.1 68.7 248
vertex 84.5 64.1 248
endloop
endfacet
facet normal 0.06 1 0
outer loop
vertex 90.1 63.1 238
vertex 128.4 60.6 131
vertex 90.1 63.1 234
endloop
endfacet
facet normal 0.96 -0.28 0
outer loop
vertex 90.1 63.1 238
vertex 79.3 26.2 131
vertex 90.1 63.1 234
endloop
endfacet
facet normal -0.06 -1 0
outer loop
vertex 90.1 63.1 238
vertex 51.8 65.5 131
vertex 90.1 63.1 234
endloop
endfacet
facet normal -0.96 0.28 0
outer loop
vertex 90.1 63.1 238
vertex 100.9 100 131
vertex 90.1 63.1 234
endloop
endfacet
endsolid visiocaisse
```

Le modèle complet, avec les quatre arches et les jantes : [docs/station.stl](docs/station.stl).

---

## Ce que fait la station

<img src="docs/direct.png" alt="La page Direct : une image de la vidéo d'essai avec les défauts entourés en rouge, la liste des défauts et les photos prises">

*La vraie IA, sur la vidéo d'essai livrée avec le programme (photos publiques). Le bandeau « SIMULATION » s'affiche toujours pendant un essai.*

| | |
|---|---|
| **Voir** | Six défauts : bosse, rayure, éclat, fissure, coulure, tache. Chaque défaut garde son carré rouge quand la pièce bouge, et compte une seule fois. |
| **Voir le minuscule** | Une loupe automatique, un deuxième regard en plus grand, et un petit réseau spécial pour les défauts de quelques pixels. |
| **Voir en ultraviolet** | Un mode UV avec ses réglages : l'image est débruitée, puis tout ce qui dépasse du fond ressort. |
| **Écarter les reflets** | Un reflet de lampe ressemble à un éclat. La station regarde comment il bouge et à quoi il ressemble, puis elle l'écarte. |
| **Garder la preuve** | Le badge du véhicule est lu tout seul. Chaque photo de défaut est rangée sous son numéro, avec le rapport à imprimer. |
| **Prévenir** | Un son discret, un grand écran pour l'atelier, des alertes, et l'envoi des résultats au système de l'usine. |
| **Apprendre** | L'administrateur entoure des défauts sur ses photos. La station s'entraîne, passe un examen, et garde la nouvelle IA seulement si elle est meilleure. |

<img src="docs/ecran.png" alt="Le grand écran de l'atelier pendant une recherche">

*Le grand écran de l'atelier : `/ecran`.*

### Toutes les caméras

| Caméra | Comment la station la trouve |
|---|---|
| Webcam, caméra USB, téléphone branché en USB | Toute seule, dès qu'elle est branchée |
| Basler (USB3, GigE) | Pilote officiel `pypylon` intégré : exposition, gain, déclenchement, zone, toutes les fonctions |
| GigE Vision et USB3 Vision, toutes marques | Standard GenICam, sans installer de pilote |
| Caméra avec un pilote GenTL (`.cti`) | Hikrobot, Daheng, Allied Vision, IDS, The Imaging Source… |
| Caméra du réseau | Recherche ONVIF, puis RTSP, HTTP (MJPEG, photo), HLS, RTMP |
| Téléphone en Wi-Fi | IP Webcam ou DroidCam, lampe et zoom compris |

---

## La logique

### Le chemin d'une image

```mermaid
flowchart LR
    C["Caméras<br/>USB, industrielles,<br/>réseau, téléphone"] --> N{"Image nette ?<br/>Assez claire ?"}
    N -- non --> M["Conseil à l'écran :<br/>trop sombre, floue,<br/>trop rapide"]
    N -- oui --> U{"Mode UV ?"}
    U -- oui --> V["Débruiter,<br/>puis révéler"]
    U -- non --> A
    V --> A["IA : détection<br/>des défauts"]
    A --> S["Suivi : même défaut,<br/>même carré"]
    S --> R{"Reflet ?"}
    R -- oui --> X["Ignoré"]
    R -- non --> K["Confirmé"]
    K --> P["Carré rouge, son,<br/>photo sous le badge"]
    P --> D[("Historique,<br/>rapports, usine")]
```

### Les quatre regards de l'IA

Une rayure de 5 pixels disparaît quand on réduit une photo de 24 mégapixels. La station regarde donc la même image plusieurs fois.

```mermaid
flowchart TB
    I["Image de la caméra, en gris"] --> E["1. Regard d'ensemble<br/>image entière"]
    I --> T["2. Carreaux à pleine taille<br/>1 280 px, recouvrement 160 px"]
    I --> G["3. Grand regard<br/>chaque carreau agrandi 2 fois"]
    I --> P["4. Points isolés<br/>petit réseau spécial"]
    E --> Q["Second regard :<br/>chaque doute, seul et agrandi"]
    T --> Q
    G --> Q
    P --> Q
    Q --> L{"Une lampe ?"}
    L -- oui --> Z["Jamais un défaut"]
    L -- non --> F["Un seul cadre par défaut,<br/>avec sa longueur"]
```

### Défaut ou reflet ?

```mermaid
stateDiagram-v2
    direction LR
    [*] --> Candidat : l'IA l'a vu
    Candidat --> Candidat : la pièce bouge, on mesure
    Candidat --> Confirme : il bouge avec la pièce
    Candidat --> Reflet : il glisse sur la pièce
    Reflet --> Candidat : il ne glisse plus
    Confirme --> [*] : photo, son, historique
    Confirme : Défaut confirmé
```

---

## Les maths

Toutes ces formules sont dans le code. Le nom du fichier est indiqué à chaque fois.

### 1. Le détecteur

Le réseau est un **Faster R-CNN** avec un dos MobileNetV3-Large et une pyramide de caractéristiques (FPN). Il est petit, et il marche sans carte graphique. Il regarde en gris : une rayure n'a pas de couleur à elle, et l'IA ne dépend plus de la teinte de la voiture.

Il apprend quatre choses en même temps : où regarder (RPN), avec quel cadre, quel type de défaut, et le cadre final.

```math
\mathcal{L}=\underbrace{\mathcal{L}^{\text{rpn}}_{\text{cls}}+\mathcal{L}^{\text{rpn}}_{\text{reg}}}_{\text{où regarder}}+\underbrace{\mathcal{L}_{\text{cls}}+\mathcal{L}_{\text{reg}}}_{\text{quel défaut, quel cadre}}
```

Un cadre $`(x,y,w,h)`$ est appris par rapport à une ancre $`(x_a,y_a,w_a,h_a)`$ :

```math
t_x=\frac{x-x_a}{w_a},\quad t_y=\frac{y-y_a}{h_a},\quad t_w=\ln\frac{w}{w_a},\quad t_h=\ln\frac{h}{h_a}
```

Deux cadres qui se recouvrent trop montrent le même défaut. On garde le plus sûr ([`photos.py`](station/photos.py)) :

```math
\mathrm{IoU}(A,B)=\frac{|A\cap B|}{|A\cup B|},\qquad \text{même défaut si } \mathrm{IoU}>0{,}4
```

### 2. Le second regard

Un doute de note $`s`$ est découpé dans l'image d'origine, agrandi à 800 × 800, et montré seul à l'IA, qui donne $`s'`$ :

```math
c=\max\big(260,\;2{,}2\cdot\max(w,h)\big),\qquad \hat s=\max\!\left(\frac{s+s'}{2},\;0{,}9\,s\right),\qquad \text{défaut si } \hat s\ge 0{,}5
```

Un défaut vu seulement dans le grand regard doit être plus sûr : $`s'\ge 0{,}6`$ et $`\hat s\ge 0{,}85`$.

### 3. Les défauts minuscules

Un point isolé se détache de son voisinage ([`points.py`](station/points.py)). La médiane locale enlève le fond, et le seuil suit le grain de la surface :

```math
e=\left|I-\mathrm{med}_{41}(I)\right|,\qquad G_{0{,}8}*e\;>\;\max\!\big(10,\;5\times1{,}4826\cdot\mathrm{med}(e)+3\big)
```

Un petit réseau donne sa note $`p`$. L'IA regarde ensuite ce point à deux distances, et donne en moyenne $`\bar q`$ :

```math
S=p^{\,0{,}65}\cdot\bar q^{\;0{,}35},\qquad S\ge0{,}45\quad(0{,}65\text{ si le point ressemble à un reflet})
```

### 4. Le reflet qui glisse

Un vrai défaut est collé à la pièce. Un reflet dépend de la lampe, qui ne bouge pas : il **glisse** sur la tôle ([`suivi.py`](station/suivi.py)).

Des repères autour du défaut donnent le mouvement $`M_t`$ de la pièce (flot optique de Lucas-Kanade, puis RANSAC). On compare la place attendue $`M_t\,\mathbf{p}`$ et la place mesurée $`\mathbf{q}_t`$, et on additionne les écarts en oubliant peu à peu les anciens :

```math
\mathbf{g}_t=e^{-\delta_t/40}\,\mathbf{g}_{t-1}+\left(\mathbf{q}_t-M_t\,\mathbf{p}_{t-1}\right),\qquad r_t=e^{-\delta_t/40}\,r_{t-1}+\delta_t
```

```math
\text{reflet si}\quad \lVert\mathbf{g}_t\rVert>5+0{,}12\,r_t
```

$`\delta_t`$ est le pas de la pièce entre deux images, en pixels d'une image réduite à 720 pixels de large.

### 5. L'ultraviolet

Sous une lampe UV, l'image est pâle, d'une seule couleur, et bruitée ([`uv.py`](station/uv.py)). La couleur la plus lumineuse compte le plus, puis le fond $`F`$ de la lampe est enlevé, et le contraste monte jusqu'à la limite du bruit $`\hat\sigma`$ :

```math
G=\sum_{c}\frac{\bar I_c^{\,2}}{\sum_k \bar I_k^{\,2}}\,I_c,\qquad I'=118+k\,(G-F),\qquad k=\min\!\left(9,\max\!\left(1,\frac{3{,}2}{\hat\sigma}\right)\right)
```

Le bruit se mesure sans compter les détails, avec le laplacien, dont le gain est $`\sqrt{4^2+4\cdot1^2}=\sqrt{20}`$ :

```math
\hat\sigma=\frac{1{,}4826}{\sqrt{20}}\,\mathrm{med}\left|\nabla^2 G\right|
```

### 6. Les bosses, avec des bandes de lumière

Une bosse ne change pas la couleur de la tôle, elle change sa **pente**. Avec un écran qui affiche des bandes ([`detection.py`](station/detection.py)), une pente $`\Delta\theta`$ dévie le reflet du double, et décale la phase des bandes de période $`P`$ vues à la distance $`D`$ :

```math
\Delta\varphi=\frac{2\pi}{P}\cdot 2D\,\Delta\theta
```

La station extrait cette phase avec une onde complexe $`z`$, et la compare à celle des voitures sans défaut $`z_0`$. La seconde exponentielle enlève les grands écarts lents, qui viennent de la position de la voiture :

```math
u=G_4*(z\,\overline{z_0}),\qquad \Delta\varphi=\arg\!\left(u\cdot\overline{G_{45}*u}\right)
```

Chaque point est ensuite jugé par rapport aux voitures bonnes, de moyenne $`\mu`$ et de dispersion $`\sigma`$ :

```math
Z=\frac{x-\mu}{\sigma+\sigma_0}
```

Avant de comparer, la photo est recalée sur la référence (méthode ECC). Si la corrélation $`\rho`$ est sous 0,80, la station répond « À vérifier », jamais « OK ».

### 7. L'optique : quelle caméra pour quel défaut

Avec des pixels de côté $`p`$, un objectif de focale $`f`$ et une distance $`d`$, un pixel voit sur la tôle :

```math
r=p\,\frac{d-f}{f}\qquad\Longleftrightarrow\qquad d=f\left(1+\frac{r}{p}\right)
```

Exemple avec la caméra conseillée ($`p=2{,}74`$ µm, 5 328 × 4 608 pixels, $`f=25`$ mm) :

| Finesse $`r`$ | Distance $`d`$ | Champ vu | Plus petit défaut (5 à 8 pixels) |
|---|---|---|---|
| 0,2 mm par pixel | 1,85 m | 1 066 × 922 mm | 1 à 1,6 mm |
| 0,1 mm par pixel | 0,94 m | 533 × 461 mm | 0,5 à 0,8 mm |

La zone nette en profondeur, pour une ouverture $`N`$ et un grandissement $`m=p/r`$, et le temps de pose maximum pour une voiture qui avance à la vitesse $`v`$ :

```math
\mathrm{PdC}\approx\frac{2\,N\,p\,(1+m)}{m^2},\qquad t_{\max}=\frac{r}{v}
```

À 0,2 mm par pixel et f/5,6, la zone nette fait environ 165 mm. À 0,1 m/s, la pose doit rester sous 2 ms.

### 8. L'image est-elle nette ?

On compare les bords de l'image à ceux de la même image floutée ([`direct.py`](station/direct.py)). $`Q_{99,7}`$ est la valeur dépassée par 0,3 % des points :

```math
\mathcal{N}=\frac{Q_{99{,}7}\big(|\partial_x (G_{0{,}8}*I)|+|\partial_y (G_{0{,}8}*I)|\big)}{Q_{99{,}7}\big(|\partial_x (G_{2{,}4}*I)|+|\partial_y (G_{2{,}4}*I)|\big)}
```

Une image nette donne environ 2. Sous 1,4, elle est floue.

---

## Résultats mesurés

L'examen se fait sur des photos **jamais apprises**, et qui n'ont pas servi à régler l'IA. Ses chiffres sont livrés avec elle, dans [`depart-photos.json`](station/modele/depart-photos.json). Les panneaux laqués sont en bois : ils montrent bien les petits défauts de laque, mais ce ne sont pas des tôles de voiture.

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="docs/graph-examen-sombre.svg">
  <img src="docs/graph-examen.svg" alt="Part des défauts trouvés : panneaux laqués 88 %, téléphones 80 %, tôles abîmées 71 %, voitures abîmées 54 %, avions 49 %">
</picture>

```math
\text{rappel}=\frac{\text{défauts trouvés}}{\text{défauts notés}},\qquad \text{précision}=\frac{\text{défauts trouvés}}{\text{défauts trouvés}+\text{carrés en trop}}
```

| Photos | Défauts trouvés | Carrés en trop | Rappel | Précision |
|---|---|---|---|---|
| Petits défauts sur panneaux laqués, 64 photos | **138 sur 156** | 1 | 88 % | 99 % |
| Rayures dessinées sur téléphones, 100 photos | **99 sur 123** | 43 | 80 % | 70 % |
| Tôles abîmées, 73 photos | **67 sur 94** | 12 | 71 % | 85 % |
| Voitures abîmées, 121 photos | **689 sur 1 266** | 140 | 54 % | 83 % |
| Avions : bosses et fissures, 45 photos | **23 sur 47** | 213 | 49 % | 10 % |

177 photos ordinaires sans défaut : 11 carrés en trop, sur 10 photos.

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="docs/graph-taille-sombre.svg">
  <img src="docs/graph-taille.svg" alt="Part des défauts vus selon leur taille : un trou sombre est vu à 71 % à 3 pixels et à 100 % à 5 pixels ; un éclat clair à 100 % à 8 pixels ; un trou pâle à 100 % à 10 pixels">
</picture>

**Vitesse**, sur un portable (Intel i7-13650HX, NVIDIA RTX 4050) :

| Image | Avec la carte graphique | Sans carte graphique |
|---|---|---|
| 1 920 × 1 080, recherche complète | 0,2 s | 0,6 s |
| 24 mégapixels, premier regard | 0,6 s | 1,2 s |
| 24 mégapixels, recherche complète | 2,2 s | 8,0 s |

### Ce qu'il faut savoir

- **Voitures abîmées** : presque un défaut sur deux est encore manqué. Des photos prises par la station, avec sa caméra et ses lampes, aideront le plus.
- **Avions** : une grande partie des carrés en trop entourent de vraies petites marques que ces photos ne notent pas. Les autres sont des rivets et des trous.
- **Ultraviolet** : le traitement est essayé sur des images imitées. Il n'a pas encore été essayé avec une vraie lampe UV industrielle.
- **Caméras industrielles** : essayées avec l'émulateur de Basler et des caméras GenICam et ONVIF virtuelles, pas encore avec toutes les vraies.
- **Linux** : le programme est prévu pour, mais l'installation n'a pas encore été essayée sur une vraie machine Linux.
- La station aide l'inspecteur. Elle ne le remplace pas.

---

## Matériel conseillé

| Pièce | Choix | Pourquoi |
|---|---|---|
| Caméra | [Basler ace 2 a2A5328-4gmBAS](https://docs.baslerweb.com/a2a5328-4gmbas), 24,4 mégapixels, **monochrome** | Une image noir et blanc est plus nette pour les rayures. Obturateur global, câble réseau jusqu'à 100 m, alimentation par le câble. |
| Objectif | Basler C12-2524-25M, 25 mm, 25 mégapixels | Il couvre tout le capteur, et reste net sur les bords. |
| Lumière | Grandes barres LED diffuses. En plus : barres UV 365 nm | Une grande lumière douce fait moins de reflets. L'UV montre la colle, les reprises et les micro-rayures. |
| Ordinateur | Un PC normal, 16 Go de mémoire | Une carte graphique est utile, pas nécessaire. |

Pour une voiture entière qui avance, il faut environ six caméras à 0,2 mm par pixel : deux de chaque côté et deux au-dessus.

---

## Installation

### Windows 10 ou 11

1. Télécharger le projet : bouton vert **Code**, puis **Download ZIP**. Extraire tout le ZIP.
2. Dans le dossier `station`, double-cliquer sur **`DEMARRER.bat`**.

La première fois, il installe Python et les bibliothèques (internet nécessaire, quelques minutes). Ensuite, il ouvre la station et pose une icône sur le bureau.

### Linux (Ubuntu 24.04 ou plus récent)

```bash
git clone https://github.com/REDAOUZIDANE/ML-Detcting.git
cd ML-Detcting/station
bash installer.sh
```

### Ensuite

1. Ouvrir `http://localhost:8080` et créer le compte administrateur.
2. Brancher une caméra : la station la trouve toute seule. Caméra du réseau ou téléphone : **Réglages**, **Caméras**.
3. Pas de caméra ? **Réglages**, puis **Vidéo d'essai**.

### L'exécutable

**[Télécharger VisioCaisse pour Windows](https://github.com/REDAOUZIDANE/ML-Detcting/releases/latest)** (540 Mo). Il s'installe sans internet et sans droits d'administrateur.

1. Clic droit sur le ZIP, puis **Extraire tout**.
2. Double-cliquer sur `VisioCaisse.exe`.

Il n'est pas signé. Si Windows affiche un avertissement : **Informations complémentaires**, puis **Exécuter quand même**. Son code source est dans [`executable/`](executable/).


---

## Dans le dépôt

```text
station/              le programme
  main.py             démarre tout
  serveur.py          pages et API (FastAPI)
  direct.py           la recherche en direct
  photos.py           les quatre regards de l'IA
  points.py           les défauts minuscules
  suivi.py            le suivi et les reflets
  uv.py               l'ultraviolet
  detection.py        les bosses, avec les bandes de lumière
  camera.py           caméras USB et Basler
  industrie.py        caméras GenICam et GenTL
  reseau.py           caméras ONVIF, RTSP et téléphones
  usine.py            la ligne de production
  vite.py             l'accélération sans carte graphique
  entrainement/       les programmes d'entraînement
  modele/             les réseaux entraînés
  interface/          la page, en React
  tests/              les tests automatiques
executable/           VisioCaisse.exe : son code source
visuel-3d/            la voiture en 3D : son code (GLSL)
docs/                 la présentation et le dossier technique (PDF et sources LaTeX), les images de cette page
```

Lancer les tests : `cd station`, puis `python -m unittest discover -s tests -t .`

---

## Sources et droits

**Photos d'entraînement publiques** (elles ne sont pas dans ce dépôt) :

- [Car Parts and Car Damages](https://huggingface.co/datasets/DrBimmer/car-parts-and-damage-dataset), Humans in the Loop et DrBimmer, licence MIT.
- [Metal Surface Defect v1](https://huggingface.co/datasets/rltjr/metal-surface-defect-v1), rltjr, licence CC BY 4.0. Noms des défauts adaptés.
- [AUDID-Public](https://doi.org/10.5281/zenodo.24829138), X. Yu, 2026, licence CC BY 4.0.
- [Water-Based Coated Wood Products](https://doi.org/10.5281/zenodo.15679291), N. Jia, K. Chen, C. Liu, N. Wang, 2025, licence CC BY 4.0. Noms des défauts adaptés.
- [Open Images V7](https://storage.googleapis.com/openimages/web/index.html), photos sous licence CC BY 2.0.

**Logiciels** : PyTorch et torchvision, OpenVINO, OpenCV, FastAPI, Uvicorn, pypylon, viva-genicam, Harvesters, ZXing-C++, React. Police : Barlow, licence OFL.

**Méthodes** : Faster R-CNN (Ren et al., 2015), FPN (Lin et al., 2017), MobileNetV3 (Howard et al., 2019), flot optique (Lucas et Kanade, 1981), recalage ECC (Evangelidis et Psarakis, 2008).

La voiture en 3D est une création faite pour ce projet, inspirée du Fiat Grizzly. Fiat, Stellantis, Basler et les autres noms cités sont des marques de leurs propriétaires. Ce projet n'est pas un produit officiel de ces entreprises.

Licence du code : pas encore choisie. En attendant, tous droits réservés, Reda Ouzidane, 2026.
