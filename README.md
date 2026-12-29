<div align="center">

# VisioCaisse

**Une station qui voit les rayures, les éclats et les bosses d'une carrosserie, en direct, et les entoure en rouge.**

<img src="docs/voiture-3d.webp" alt="Une voiture en images de synthèse passe dans un tunnel de lumière. La caméra zoome sur une rayure, une bosse, puis des micro-rayures sous une lampe ultraviolette. Un carré rouge entoure chaque défaut." width="100%">

Par **Reda Ouzidane**

[Modèle 3D](#la-station-en-3d) · [Ce qu'elle fait](#ce-que-fait-la-station) · [La logique](#la-logique) · [Les maths](#les-maths) · [Résultats](#résultats-mesurés) · [Matériel](#matériel-conseillé) · [Installation](#installation)

</div>

> **In English.** VisioCaisse is a car-body inspection station. It finds scratches, chips, dents, cracks, paint runs and stains on live video and draws a red box around each one. It works with USB webcams, industrial cameras (Basler, GigE Vision, USB3 Vision, GenTL), network cameras (ONVIF, RTSP) and phones. It runs on a normal PC, without a graphics card, and nothing leaves the factory network. The backend is Python (FastAPI, PyTorch, OpenVINO, OpenCV) and the interface is React. The rest of this page is in French; the diagrams, formulas and numbers read the same in any language.

---

## La station en 3D

Ce modèle est interactif : **le faire tourner avec la souris**, zoomer avec la molette. On y voit la voiture, six caméras avec leur champ de vision, et deux arches de lumière.

```stl
solid visiocaisse
facet normal 0 0 0
outer loop
vertex -219 62 32
vertex -212 76 24
vertex -212 84 38
endloop
endfacet
facet normal 0 0 0
outer loop
vertex -219 62 32
vertex -212 84 38
vertex -219 70 46
endloop
endfacet
facet normal 0 0 0
outer loop
vertex -219 70 46
vertex -212 84 38
vertex -212 87 68
endloop
endfacet
facet normal 0 0 0
outer loop
vertex -219 70 46
vertex -212 87 68
vertex -219 74 54
endloop
endfacet
facet normal 0 0 0
outer loop
vertex -219 74 54
vertex -212 87 68
vertex -212 84 92
endloop
endfacet
facet normal 0 0 0
outer loop
vertex -219 74 54
vertex -212 84 92
vertex -219 71 78
endloop
endfacet
facet normal 0 0 0
outer loop
vertex -219 71 78
vertex -212 84 92
vertex -212 74 92
endloop
endfacet
facet normal 0 0 0
outer loop
vertex -219 71 78
vertex -212 74 92
vertex -219 66 76
endloop
endfacet
facet normal 0 0 0
outer loop
vertex -219 66 76
vertex -212 74 92
vertex -212 60 96
endloop
endfacet
facet normal 0 0 0
outer loop
vertex -219 66 76
vertex -212 60 96
vertex -219 52 80
endloop
endfacet
facet normal 0 0 0
outer loop
vertex -219 52 80
vertex -212 60 96
vertex -212 -60 96
endloop
endfacet
facet normal 0 0 0
outer loop
vertex -219 52 80
vertex -212 -60 96
vertex -219 -52 80
endloop
endfacet
facet normal 0 0 0
outer loop
vertex -219 -52 80
vertex -212 -60 96
vertex -212 -74 92
endloop
endfacet
facet normal 0 0 0
outer loop
vertex -219 -52 80
vertex -212 -74 92
vertex -219 -66 76
endloop
endfacet
facet normal 0 0 0
outer loop
vertex -219 -66 76
vertex -212 -74 92
vertex -212 -84 92
endloop
endfacet
facet normal 0 0 0
outer loop
vertex -219 -66 76
vertex -212 -84 92
vertex -219 -71 78
endloop
endfacet
facet normal 0 0 0
outer loop
vertex -219 -71 78
vertex -212 -84 92
vertex -212 -87 68
endloop
endfacet
facet normal 0 0 0
outer loop
vertex -219 -71 78
vertex -212 -87 68
vertex -219 -74 54
endloop
endfacet
facet normal 0 0 0
outer loop
vertex -219 -74 54
vertex -212 -87 68
vertex -212 -84 38
endloop
endfacet
facet normal 0 0 0
outer loop
vertex -219 -74 54
vertex -212 -84 38
vertex -219 -70 46
endloop
endfacet
facet normal 0 0 0
outer loop
vertex -219 -70 46
vertex -212 -84 38
vertex -212 -76 24
endloop
endfacet
facet normal 0 0 0
outer loop
vertex -219 -70 46
vertex -212 -76 24
vertex -219 -62 32
endloop
endfacet
facet normal 0 0 0
outer loop
vertex -219 -62 32
vertex -212 -76 24
vertex -212 76 24
endloop
endfacet
facet normal 0 0 0
outer loop
vertex -219 -62 32
vertex -212 76 24
vertex -219 62 32
endloop
endfacet
facet normal 0 0 0
outer loop
vertex -212 76 24
vertex -170 82 22
vertex -170 90 36
endloop
endfacet
facet normal 0 0 0
outer loop
vertex -212 76 24
vertex -170 90 36
vertex -212 84 38
endloop
endfacet
facet normal 0 0 0
outer loop
vertex -212 84 38
vertex -170 90 36
vertex -170 92 73
endloop
endfacet
facet normal 0 0 0
outer loop
vertex -212 84 38
vertex -170 92 73
vertex -212 87 68
endloop
endfacet
facet normal 0 0 0
outer loop
vertex -212 87 68
vertex -170 92 73
vertex -170 89 97
endloop
endfacet
facet normal 0 0 0
outer loop
vertex -212 87 68
vertex -170 89 97
vertex -212 84 92
endloop
endfacet
facet normal 0 0 0
outer loop
vertex -212 84 92
vertex -170 89 97
vertex -170 78 100
endloop
endfacet
facet normal 0 0 0
outer loop
vertex -212 84 92
vertex -170 78 100
vertex -212 74 92
endloop
endfacet
facet normal 0 0 0
outer loop
vertex -212 74 92
vertex -170 78 100
vertex -170 64 104
endloop
endfacet
facet normal 0 0 0
outer loop
vertex -212 74 92
vertex -170 64 104
vertex -212 60 96
endloop
endfacet
facet normal 0 0 0
outer loop
vertex -212 60 96
vertex -170 64 104
vertex -170 -64 104
endloop
endfacet
facet normal 0 0 0
outer loop
vertex -212 60 96
vertex -170 -64 104
vertex -212 -60 96
endloop
endfacet
facet normal 0 0 0
outer loop
vertex -212 -60 96
vertex -170 -64 104
vertex -170 -78 100
endloop
endfacet
facet normal 0 0 0
outer loop
vertex -212 -60 96
vertex -170 -78 100
vertex -212 -74 92
endloop
endfacet
facet normal 0 0 0
outer loop
vertex -212 -74 92
vertex -170 -78 100
vertex -170 -89 97
endloop
endfacet
facet normal 0 0 0
outer loop
vertex -212 -74 92
vertex -170 -89 97
vertex -212 -84 92
endloop
endfacet
facet normal 0 0 0
outer loop
vertex -212 -84 92
vertex -170 -89 97
vertex -170 -92 73
endloop
endfacet
facet normal 0 0 0
outer loop
vertex -212 -84 92
vertex -170 -92 73
vertex -212 -87 68
endloop
endfacet
facet normal 0 0 0
outer loop
vertex -212 -87 68
vertex -170 -92 73
vertex -170 -90 36
endloop
endfacet
facet normal 0 0 0
outer loop
vertex -212 -87 68
vertex -170 -90 36
vertex -212 -84 38
endloop
endfacet
facet normal 0 0 0
outer loop
vertex -212 -84 38
vertex -170 -90 36
vertex -170 -82 22
endloop
endfacet
facet normal 0 0 0
outer loop
vertex -212 -84 38
vertex -170 -82 22
vertex -212 -76 24
endloop
endfacet
facet normal 0 0 0
outer loop
vertex -212 -76 24
vertex -170 -82 22
vertex -170 82 22
endloop
endfacet
facet normal 0 0 0
outer loop
vertex -212 -76 24
vertex -170 82 22
vertex -212 76 24
endloop
endfacet
facet normal 0 0 0
outer loop
vertex -170 82 22
vertex -112 83 22
vertex -112 91 36
endloop
endfacet
facet normal 0 0 0
outer loop
vertex -170 82 22
vertex -112 91 36
vertex -170 90 36
endloop
endfacet
facet normal 0 0 0
outer loop
vertex -170 90 36
vertex -112 91 36
vertex -112 93 76
endloop
endfacet
facet normal 0 0 0
outer loop
vertex -170 90 36
vertex -112 93 76
vertex -170 92 73
endloop
endfacet
facet normal 0 0 0
outer loop
vertex -170 92 73
vertex -112 93 76
vertex -112 90 100
endloop
endfacet
facet normal 0 0 0
outer loop
vertex -170 92 73
vertex -112 90 100
vertex -170 89 97
endloop
endfacet
facet normal 0 0 0
outer loop
vertex -170 89 97
vertex -112 90 100
vertex -112 80 105
endloop
endfacet
facet normal 0 0 0
outer loop
vertex -170 89 97
vertex -112 80 105
vertex -170 78 100
endloop
endfacet
facet normal 0 0 0
outer loop
vertex -170 78 100
vertex -112 80 105
vertex -112 66 109
endloop
endfacet
facet normal 0 0 0
outer loop
vertex -170 78 100
vertex -112 66 109
vertex -170 64 104
endloop
endfacet
facet normal 0 0 0
outer loop
vertex -170 64 104
vertex -112 66 109
vertex -112 -66 109
endloop
endfacet
facet normal 0 0 0
outer loop
vertex -170 64 104
vertex -112 -66 109
vertex -170 -64 104
endloop
endfacet
facet normal 0 0 0
outer loop
vertex -170 -64 104
vertex -112 -66 109
vertex -112 -80 105
endloop
endfacet
facet normal 0 0 0
outer loop
vertex -170 -64 104
vertex -112 -80 105
vertex -170 -78 100
endloop
endfacet
facet normal 0 0 0
outer loop
vertex -170 -78 100
vertex -112 -80 105
vertex -112 -90 100
endloop
endfacet
facet normal 0 0 0
outer loop
vertex -170 -78 100
vertex -112 -90 100
vertex -170 -89 97
endloop
endfacet
facet normal 0 0 0
outer loop
vertex -170 -89 97
vertex -112 -90 100
vertex -112 -93 76
endloop
endfacet
facet normal 0 0 0
outer loop
vertex -170 -89 97
vertex -112 -93 76
vertex -170 -92 73
endloop
endfacet
facet normal 0 0 0
outer loop
vertex -170 -92 73
vertex -112 -93 76
vertex -112 -91 36
endloop
endfacet
facet normal 0 0 0
outer loop
vertex -170 -92 73
vertex -112 -91 36
vertex -170 -90 36
endloop
endfacet
facet normal 0 0 0
outer loop
vertex -170 -90 36
vertex -112 -91 36
vertex -112 -83 22
endloop
endfacet
facet normal 0 0 0
outer loop
vertex -170 -90 36
vertex -112 -83 22
vertex -170 -82 22
endloop
endfacet
facet normal 0 0 0
outer loop
vertex -170 -82 22
vertex -112 -83 22
vertex -112 83 22
endloop
endfacet
facet normal 0 0 0
outer loop
vertex -170 -82 22
vertex -112 83 22
vertex -170 82 22
endloop
endfacet
facet normal 0 0 0
outer loop
vertex -112 83 22
vertex -98 83 22
vertex -98 91 36
endloop
endfacet
facet normal 0 0 0
outer loop
vertex -112 83 22
vertex -98 91 36
vertex -112 91 36
endloop
endfacet
facet normal 0 0 0
outer loop
vertex -112 91 36
vertex -98 91 36
vertex -98 93 77
endloop
endfacet
facet normal 0 0 0
outer loop
vertex -112 91 36
vertex -98 93 77
vertex -112 93 76
endloop
endfacet
facet normal 0 0 0
outer loop
vertex -112 93 76
vertex -98 93 77
vertex -98 90 101
endloop
endfacet
facet normal 0 0 0
outer loop
vertex -112 93 76
vertex -98 90 101
vertex -112 90 100
endloop
endfacet
facet normal 0 0 0
outer loop
vertex -112 90 100
vertex -98 90 101
vertex -98 79 108
endloop
endfacet
facet normal 0 0 0
outer loop
vertex -112 90 100
vertex -98 79 108
vertex -112 80 105
endloop
endfacet
facet normal 0 0 0
outer loop
vertex -112 80 105
vertex -98 79 108
vertex -98 65 112
endloop
endfacet
facet normal 0 0 0
outer loop
vertex -112 80 105
vertex -98 65 112
vertex -112 66 109
endloop
endfacet
facet normal 0 0 0
outer loop
vertex -112 66 109
vertex -98 65 112
vertex -98 -65 112
endloop
endfacet
facet normal 0 0 0
outer loop
vertex -112 66 109
vertex -98 -65 112
vertex -112 -66 109
endloop
endfacet
facet normal 0 0 0
outer loop
vertex -112 -66 109
vertex -98 -65 112
vertex -98 -79 108
endloop
endfacet
facet normal 0 0 0
outer loop
vertex -112 -66 109
vertex -98 -79 108
vertex -112 -80 105
endloop
endfacet
facet normal 0 0 0
outer loop
vertex -112 -80 105
vertex -98 -79 108
vertex -98 -90 101
endloop
endfacet
facet normal 0 0 0
outer loop
vertex -112 -80 105
vertex -98 -90 101
vertex -112 -90 100
endloop
endfacet
facet normal 0 0 0
outer loop
vertex -112 -90 100
vertex -98 -90 101
vertex -98 -93 77
endloop
endfacet
facet normal 0 0 0
outer loop
vertex -112 -90 100
vertex -98 -93 77
vertex -112 -93 76
endloop
endfacet
facet normal 0 0 0
outer loop
vertex -112 -93 76
vertex -98 -93 77
vertex -98 -91 36
endloop
endfacet
facet normal 0 0 0
outer loop
vertex -112 -93 76
vertex -98 -91 36
vertex -112 -91 36
endloop
endfacet
facet normal 0 0 0
outer loop
vertex -112 -91 36
vertex -98 -91 36
vertex -98 -83 22
endloop
endfacet
facet normal 0 0 0
outer loop
vertex -112 -91 36
vertex -98 -83 22
vertex -112 -83 22
endloop
endfacet
facet normal 0 0 0
outer loop
vertex -112 -83 22
vertex -98 -83 22
vertex -98 83 22
endloop
endfacet
facet normal 0 0 0
outer loop
vertex -112 -83 22
vertex -98 83 22
vertex -112 83 22
endloop
endfacet
facet normal 0 0 0
outer loop
vertex -98 83 22
vertex -40 83 22
vertex -40 91 36
endloop
endfacet
facet normal 0 0 0
outer loop
vertex -98 83 22
vertex -40 91 36
vertex -98 91 36
endloop
endfacet
facet normal 0 0 0
outer loop
vertex -98 91 36
vertex -40 91 36
vertex -40 93 79
endloop
endfacet
facet normal 0 0 0
outer loop
vertex -98 91 36
vertex -40 93 79
vertex -98 93 77
endloop
endfacet
facet normal 0 0 0
outer loop
vertex -98 93 77
vertex -40 93 79
vertex -40 90 103
endloop
endfacet
facet normal 0 0 0
outer loop
vertex -98 93 77
vertex -40 90 103
vertex -98 90 101
endloop
endfacet
facet normal 0 0 0
outer loop
vertex -98 90 101
vertex -40 90 103
vertex -40 63 153
endloop
endfacet
facet normal 0 0 0
outer loop
vertex -98 90 101
vertex -40 63 153
vertex -98 79 108
endloop
endfacet
facet normal 0 0 0
outer loop
vertex -98 79 108
vertex -40 63 153
vertex -40 49 157
endloop
endfacet
facet normal 0 0 0
outer loop
vertex -98 79 108
vertex -40 49 157
vertex -98 65 112
endloop
endfacet
facet normal 0 0 0
outer loop
vertex -98 65 112
vertex -40 49 157
vertex -40 -49 157
endloop
endfacet
facet normal 0 0 0
outer loop
vertex -98 65 112
vertex -40 -49 157
vertex -98 -65 112
endloop
endfacet
facet normal 0 0 0
outer loop
vertex -98 -65 112
vertex -40 -49 157
vertex -40 -63 153
endloop
endfacet
facet normal 0 0 0
outer loop
vertex -98 -65 112
vertex -40 -63 153
vertex -98 -79 108
endloop
endfacet
facet normal 0 0 0
outer loop
vertex -98 -79 108
vertex -40 -63 153
vertex -40 -90 103
endloop
endfacet
facet normal 0 0 0
outer loop
vertex -98 -79 108
vertex -40 -90 103
vertex -98 -90 101
endloop
endfacet
facet normal 0 0 0
outer loop
vertex -98 -90 101
vertex -40 -90 103
vertex -40 -93 79
endloop
endfacet
facet normal 0 0 0
outer loop
vertex -98 -90 101
vertex -40 -93 79
vertex -98 -93 77
endloop
endfacet
facet normal 0 0 0
outer loop
vertex -98 -93 77
vertex -40 -93 79
vertex -40 -91 36
endloop
endfacet
facet normal 0 0 0
outer loop
vertex -98 -93 77
vertex -40 -91 36
vertex -98 -91 36
endloop
endfacet
facet normal 0 0 0
outer loop
vertex -98 -91 36
vertex -40 -91 36
vertex -40 -83 22
endloop
endfacet
facet normal 0 0 0
outer loop
vertex -98 -91 36
vertex -40 -83 22
vertex -98 -83 22
endloop
endfacet
facet normal 0 0 0
outer loop
vertex -98 -83 22
vertex -40 -83 22
vertex -40 83 22
endloop
endfacet
facet normal 0 0 0
outer loop
vertex -98 -83 22
vertex -40 83 22
vertex -98 83 22
endloop
endfacet
facet normal 0 0 0
outer loop
vertex -40 83 22
vertex 20 83 22
vertex 20 91 36
endloop
endfacet
facet normal 0 0 0
outer loop
vertex -40 83 22
vertex 20 91 36
vertex -40 91 36
endloop
endfacet
facet normal 0 0 0
outer loop
vertex -40 91 36
vertex 20 91 36
vertex 20 93 80
endloop
endfacet
facet normal 0 0 0
outer loop
vertex -40 91 36
vertex 20 93 80
vertex -40 93 79
endloop
endfacet
facet normal 0 0 0
outer loop
vertex -40 93 79
vertex 20 93 80
vertex 20 90 104
endloop
endfacet
facet normal 0 0 0
outer loop
vertex -40 93 79
vertex 20 90 104
vertex -40 90 103
endloop
endfacet
facet normal 0 0 0
outer loop
vertex -40 90 103
vertex 20 90 104
vertex 20 64 157
endloop
endfacet
facet normal 0 0 0
outer loop
vertex -40 90 103
vertex 20 64 157
vertex -40 63 153
endloop
endfacet
facet normal 0 0 0
outer loop
vertex -40 63 153
vertex 20 64 157
vertex 20 50 161
endloop
endfacet
facet normal 0 0 0
outer loop
vertex -40 63 153
vertex 20 50 161
vertex -40 49 157
endloop
endfacet
facet normal 0 0 0
outer loop
vertex -40 49 157
vertex 20 50 161
vertex 20 -50 161
endloop
endfacet
facet normal 0 0 0
outer loop
vertex -40 49 157
vertex 20 -50 161
vertex -40 -49 157
endloop
endfacet
facet normal 0 0 0
outer loop
vertex -40 -49 157
vertex 20 -50 161
vertex 20 -64 157
endloop
endfacet
facet normal 0 0 0
outer loop
vertex -40 -49 157
vertex 20 -64 157
vertex -40 -63 153
endloop
endfacet
facet normal 0 0 0
outer loop
vertex -40 -63 153
vertex 20 -64 157
vertex 20 -90 104
endloop
endfacet
facet normal 0 0 0
outer loop
vertex -40 -63 153
vertex 20 -90 104
vertex -40 -90 103
endloop
endfacet
facet normal 0 0 0
outer loop
vertex -40 -90 103
vertex 20 -90 104
vertex 20 -93 80
endloop
endfacet
facet normal 0 0 0
outer loop
vertex -40 -90 103
vertex 20 -93 80
vertex -40 -93 79
endloop
endfacet
facet normal 0 0 0
outer loop
vertex -40 -93 79
vertex 20 -93 80
vertex 20 -91 36
endloop
endfacet
facet normal 0 0 0
outer loop
vertex -40 -93 79
vertex 20 -91 36
vertex -40 -91 36
endloop
endfacet
facet normal 0 0 0
outer loop
vertex -40 -91 36
vertex 20 -91 36
vertex 20 -83 22
endloop
endfacet
facet normal 0 0 0
outer loop
vertex -40 -91 36
vertex 20 -83 22
vertex -40 -83 22
endloop
endfacet
facet normal 0 0 0
outer loop
vertex -40 -83 22
vertex 20 -83 22
vertex 20 83 22
endloop
endfacet
facet normal 0 0 0
outer loop
vertex -40 -83 22
vertex 20 83 22
vertex -40 83 22
endloop
endfacet
facet normal 0 0 0
outer loop
vertex 20 83 22
vertex 90 83 22
vertex 90 91 36
endloop
endfacet
facet normal 0 0 0
outer loop
vertex 20 83 22
vertex 90 91 36
vertex 20 91 36
endloop
endfacet
facet normal 0 0 0
outer loop
vertex 20 91 36
vertex 90 91 36
vertex 90 93 81
endloop
endfacet
facet normal 0 0 0
outer loop
vertex 20 91 36
vertex 90 93 81
vertex 20 93 80
endloop
endfacet
facet normal 0 0 0
outer loop
vertex 20 93 80
vertex 90 93 81
vertex 90 90 105
endloop
endfacet
facet normal 0 0 0
outer loop
vertex 20 93 80
vertex 90 90 105
vertex 20 90 104
endloop
endfacet
facet normal 0 0 0
outer loop
vertex 20 90 104
vertex 90 90 105
vertex 90 63 155
endloop
endfacet
facet normal 0 0 0
outer loop
vertex 20 90 104
vertex 90 63 155
vertex 20 64 157
endloop
endfacet
facet normal 0 0 0
outer loop
vertex 20 64 157
vertex 90 63 155
vertex 90 49 159
endloop
endfacet
facet normal 0 0 0
outer loop
vertex 20 64 157
vertex 90 49 159
vertex 20 50 161
endloop
endfacet
facet normal 0 0 0
outer loop
vertex 20 50 161
vertex 90 49 159
vertex 90 -49 159
endloop
endfacet
facet normal 0 0 0
outer loop
vertex 20 50 161
vertex 90 -49 159
vertex 20 -50 161
endloop
endfacet
facet normal 0 0 0
outer loop
vertex 20 -50 161
vertex 90 -49 159
vertex 90 -63 155
endloop
endfacet
facet normal 0 0 0
outer loop
vertex 20 -50 161
vertex 90 -63 155
vertex 20 -64 157
endloop
endfacet
facet normal 0 0 0
outer loop
vertex 20 -64 157
vertex 90 -63 155
vertex 90 -90 105
endloop
endfacet
facet normal 0 0 0
outer loop
vertex 20 -64 157
vertex 90 -90 105
vertex 20 -90 104
endloop
endfacet
facet normal 0 0 0
outer loop
vertex 20 -90 104
vertex 90 -90 105
vertex 90 -93 81
endloop
endfacet
facet normal 0 0 0
outer loop
vertex 20 -90 104
vertex 90 -93 81
vertex 20 -93 80
endloop
endfacet
facet normal 0 0 0
outer loop
vertex 20 -93 80
vertex 90 -93 81
vertex 90 -91 36
endloop
endfacet
facet normal 0 0 0
outer loop
vertex 20 -93 80
vertex 90 -91 36
vertex 20 -91 36
endloop
endfacet
facet normal 0 0 0
outer loop
vertex 20 -91 36
vertex 90 -91 36
vertex 90 -83 22
endloop
endfacet
facet normal 0 0 0
outer loop
vertex 20 -91 36
vertex 90 -83 22
vertex 20 -83 22
endloop
endfacet
facet normal 0 0 0
outer loop
vertex 20 -83 22
vertex 90 -83 22
vertex 90 83 22
endloop
endfacet
facet normal 0 0 0
outer loop
vertex 20 -83 22
vertex 90 83 22
vertex 20 83 22
endloop
endfacet
facet normal 0 0 0
outer loop
vertex 90 83 22
vertex 150 83 22
vertex 150 91 36
endloop
endfacet
facet normal 0 0 0
outer loop
vertex 90 83 22
vertex 150 91 36
vertex 90 91 36
endloop
endfacet
facet normal 0 0 0
outer loop
vertex 90 91 36
vertex 150 91 36
vertex 150 92 82
endloop
endfacet
facet normal 0 0 0
outer loop
vertex 90 91 36
vertex 150 92 82
vertex 90 93 81
endloop
endfacet
facet normal 0 0 0
outer loop
vertex 90 93 81
vertex 150 92 82
vertex 150 89 106
endloop
endfacet
facet normal 0 0 0
outer loop
vertex 90 93 81
vertex 150 89 106
vertex 90 90 105
endloop
endfacet
facet normal 0 0 0
outer loop
vertex 90 90 105
vertex 150 89 106
vertex 150 61 148
endloop
endfacet
facet normal 0 0 0
outer loop
vertex 90 90 105
vertex 150 61 148
vertex 90 63 155
endloop
endfacet
facet normal 0 0 0
outer loop
vertex 90 63 155
vertex 150 61 148
vertex 150 47 152
endloop
endfacet
facet normal 0 0 0
outer loop
vertex 90 63 155
vertex 150 47 152
vertex 90 49 159
endloop
endfacet
facet normal 0 0 0
outer loop
vertex 90 49 159
vertex 150 47 152
vertex 150 -47 152
endloop
endfacet
facet normal 0 0 0
outer loop
vertex 90 49 159
vertex 150 -47 152
vertex 90 -49 159
endloop
endfacet
facet normal 0 0 0
outer loop
vertex 90 -49 159
vertex 150 -47 152
vertex 150 -61 148
endloop
endfacet
facet normal 0 0 0
outer loop
vertex 90 -49 159
vertex 150 -61 148
vertex 90 -63 155
endloop
endfacet
facet normal 0 0 0
outer loop
vertex 90 -63 155
vertex 150 -61 148
vertex 150 -89 106
endloop
endfacet
facet normal 0 0 0
outer loop
vertex 90 -63 155
vertex 150 -89 106
vertex 90 -90 105
endloop
endfacet
facet normal 0 0 0
outer loop
vertex 90 -90 105
vertex 150 -89 106
vertex 150 -92 82
endloop
endfacet
facet normal 0 0 0
outer loop
vertex 90 -90 105
vertex 150 -92 82
vertex 90 -93 81
endloop
endfacet
facet normal 0 0 0
outer loop
vertex 90 -93 81
vertex 150 -92 82
vertex 150 -91 36
endloop
endfacet
facet normal 0 0 0
outer loop
vertex 90 -93 81
vertex 150 -91 36
vertex 90 -91 36
endloop
endfacet
facet normal 0 0 0
outer loop
vertex 90 -91 36
vertex 150 -91 36
vertex 150 -83 22
endloop
endfacet
facet normal 0 0 0
outer loop
vertex 90 -91 36
vertex 150 -83 22
vertex 90 -83 22
endloop
endfacet
facet normal 0 0 0
outer loop
vertex 90 -83 22
vertex 150 -83 22
vertex 150 83 22
endloop
endfacet
facet normal 0 0 0
outer loop
vertex 90 -83 22
vertex 150 83 22
vertex 90 83 22
endloop
endfacet
facet normal 0 0 0
outer loop
vertex 150 83 22
vertex 196 80 24
vertex 196 88 38
endloop
endfacet
facet normal 0 0 0
outer loop
vertex 150 83 22
vertex 196 88 38
vertex 150 91 36
endloop
endfacet
facet normal 0 0 0
outer loop
vertex 150 91 36
vertex 196 88 38
vertex 196 90 82
endloop
endfacet
facet normal 0 0 0
outer loop
vertex 150 91 36
vertex 196 90 82
vertex 150 92 82
endloop
endfacet
facet normal 0 0 0
outer loop
vertex 150 92 82
vertex 196 90 82
vertex 196 87 106
endloop
endfacet
facet normal 0 0 0
outer loop
vertex 150 92 82
vertex 196 87 106
vertex 150 89 106
endloop
endfacet
facet normal 0 0 0
outer loop
vertex 150 89 106
vertex 196 87 106
vertex 196 70 118
endloop
endfacet
facet normal 0 0 0
outer loop
vertex 150 89 106
vertex 196 70 118
vertex 150 61 148
endloop
endfacet
facet normal 0 0 0
outer loop
vertex 150 61 148
vertex 196 70 118
vertex 196 56 122
endloop
endfacet
facet normal 0 0 0
outer loop
vertex 150 61 148
vertex 196 56 122
vertex 150 47 152
endloop
endfacet
facet normal 0 0 0
outer loop
vertex 150 47 152
vertex 196 56 122
vertex 196 -56 122
endloop
endfacet
facet normal 0 0 0
outer loop
vertex 150 47 152
vertex 196 -56 122
vertex 150 -47 152
endloop
endfacet
facet normal 0 0 0
outer loop
vertex 150 -47 152
vertex 196 -56 122
vertex 196 -70 118
endloop
endfacet
facet normal 0 0 0
outer loop
vertex 150 -47 152
vertex 196 -70 118
vertex 150 -61 148
endloop
endfacet
facet normal 0 0 0
outer loop
vertex 150 -61 148
vertex 196 -70 118
vertex 196 -87 106
endloop
endfacet
facet normal 0 0 0
outer loop
vertex 150 -61 148
vertex 196 -87 106
vertex 150 -89 106
endloop
endfacet
facet normal 0 0 0
outer loop
vertex 150 -89 106
vertex 196 -87 106
vertex 196 -90 82
endloop
endfacet
facet normal 0 0 0
outer loop
vertex 150 -89 106
vertex 196 -90 82
vertex 150 -92 82
endloop
endfacet
facet normal 0 0 0
outer loop
vertex 150 -92 82
vertex 196 -90 82
vertex 196 -88 38
endloop
endfacet
facet normal 0 0 0
outer loop
vertex 150 -92 82
vertex 196 -88 38
vertex 150 -91 36
endloop
endfacet
facet normal 0 0 0
outer loop
vertex 150 -91 36
vertex 196 -88 38
vertex 196 -80 24
endloop
endfacet
facet normal 0 0 0
outer loop
vertex 150 -91 36
vertex 196 -80 24
vertex 150 -83 22
endloop
endfacet
facet normal 0 0 0
outer loop
vertex 150 -83 22
vertex 196 -80 24
vertex 196 80 24
endloop
endfacet
facet normal 0 0 0
outer loop
vertex 150 -83 22
vertex 196 80 24
vertex 150 83 22
endloop
endfacet
facet normal 0 0 0
outer loop
vertex 196 80 24
vertex 212 76 28
vertex 212 84 42
endloop
endfacet
facet normal 0 0 0
outer loop
vertex 196 80 24
vertex 212 84 42
vertex 196 88 38
endloop
endfacet
facet normal 0 0 0
outer loop
vertex 196 88 38
vertex 212 84 42
vertex 212 87 80
endloop
endfacet
facet normal 0 0 0
outer loop
vertex 196 88 38
vertex 212 87 80
vertex 196 90 82
endloop
endfacet
facet normal 0 0 0
outer loop
vertex 196 90 82
vertex 212 87 80
vertex 212 84 104
endloop
endfacet
facet normal 0 0 0
outer loop
vertex 196 90 82
vertex 212 84 104
vertex 196 87 106
endloop
endfacet
facet normal 0 0 0
outer loop
vertex 196 87 106
vertex 212 84 104
vertex 212 74 104
endloop
endfacet
facet normal 0 0 0
outer loop
vertex 196 87 106
vertex 212 74 104
vertex 196 70 118
endloop
endfacet
facet normal 0 0 0
outer loop
vertex 196 70 118
vertex 212 74 104
vertex 212 60 108
endloop
endfacet
facet normal 0 0 0
outer loop
vertex 196 70 118
vertex 212 60 108
vertex 196 56 122
endloop
endfacet
facet normal 0 0 0
outer loop
vertex 196 56 122
vertex 212 60 108
vertex 212 -60 108
endloop
endfacet
facet normal 0 0 0
outer loop
vertex 196 56 122
vertex 212 -60 108
vertex 196 -56 122
endloop
endfacet
facet normal 0 0 0
outer loop
vertex 196 -56 122
vertex 212 -60 108
vertex 212 -74 104
endloop
endfacet
facet normal 0 0 0
outer loop
vertex 196 -56 122
vertex 212 -74 104
vertex 196 -70 118
endloop
endfacet
facet normal 0 0 0
outer loop
vertex 196 -70 118
vertex 212 -74 104
vertex 212 -84 104
endloop
endfacet
facet normal 0 0 0
outer loop
vertex 196 -70 118
vertex 212 -84 104
vertex 196 -87 106
endloop
endfacet
facet normal 0 0 0
outer loop
vertex 196 -87 106
vertex 212 -84 104
vertex 212 -87 80
endloop
endfacet
facet normal 0 0 0
outer loop
vertex 196 -87 106
vertex 212 -87 80
vertex 196 -90 82
endloop
endfacet
facet normal 0 0 0
outer loop
vertex 196 -90 82
vertex 212 -87 80
vertex 212 -84 42
endloop
endfacet
facet normal 0 0 0
outer loop
vertex 196 -90 82
vertex 212 -84 42
vertex 196 -88 38
endloop
endfacet
facet normal 0 0 0
outer loop
vertex 196 -88 38
vertex 212 -84 42
vertex 212 -76 28
endloop
endfacet
facet normal 0 0 0
outer loop
vertex 196 -88 38
vertex 212 -76 28
vertex 196 -80 24
endloop
endfacet
facet normal 0 0 0
outer loop
vertex 196 -80 24
vertex 212 -76 28
vertex 212 76 28
endloop
endfacet
facet normal 0 0 0
outer loop
vertex 196 -80 24
vertex 212 76 28
vertex 196 80 24
endloop
endfacet
facet normal 0 0 0
outer loop
vertex 212 76 28
vertex 217 66 36
vertex 217 74 50
endloop
endfacet
facet normal 0 0 0
outer loop
vertex 212 76 28
vertex 217 74 50
vertex 212 84 42
endloop
endfacet
facet normal 0 0 0
outer loop
vertex 212 84 42
vertex 217 74 50
vertex 217 78 74
endloop
endfacet
facet normal 0 0 0
outer loop
vertex 212 84 42
vertex 217 78 74
vertex 212 87 80
endloop
endfacet
facet normal 0 0 0
outer loop
vertex 212 87 80
vertex 217 78 74
vertex 217 75 98
endloop
endfacet
facet normal 0 0 0
outer loop
vertex 212 87 80
vertex 217 75 98
vertex 212 84 104
endloop
endfacet
facet normal 0 0 0
outer loop
vertex 212 84 104
vertex 217 75 98
vertex 217 66 96
endloop
endfacet
facet normal 0 0 0
outer loop
vertex 212 84 104
vertex 217 66 96
vertex 212 74 104
endloop
endfacet
facet normal 0 0 0
outer loop
vertex 212 74 104
vertex 217 66 96
vertex 217 52 100
endloop
endfacet
facet normal 0 0 0
outer loop
vertex 212 74 104
vertex 217 52 100
vertex 212 60 108
endloop
endfacet
facet normal 0 0 0
outer loop
vertex 212 60 108
vertex 217 52 100
vertex 217 -52 100
endloop
endfacet
facet normal 0 0 0
outer loop
vertex 212 60 108
vertex 217 -52 100
vertex 212 -60 108
endloop
endfacet
facet normal 0 0 0
outer loop
vertex 212 -60 108
vertex 217 -52 100
vertex 217 -66 96
endloop
endfacet
facet normal 0 0 0
outer loop
vertex 212 -60 108
vertex 217 -66 96
vertex 212 -74 104
endloop
endfacet
facet normal 0 0 0
outer loop
vertex 212 -74 104
vertex 217 -66 96
vertex 217 -75 98
endloop
endfacet
facet normal 0 0 0
outer loop
vertex 212 -74 104
vertex 217 -75 98
vertex 212 -84 104
endloop
endfacet
facet normal 0 0 0
outer loop
vertex 212 -84 104
vertex 217 -75 98
vertex 217 -78 74
endloop
endfacet
facet normal 0 0 0
outer loop
vertex 212 -84 104
vertex 217 -78 74
vertex 212 -87 80
endloop
endfacet
facet normal 0 0 0
outer loop
vertex 212 -87 80
vertex 217 -78 74
vertex 217 -74 50
endloop
endfacet
facet normal 0 0 0
outer loop
vertex 212 -87 80
vertex 217 -74 50
vertex 212 -84 42
endloop
endfacet
facet normal 0 0 0
outer loop
vertex 212 -84 42
vertex 217 -74 50
vertex 217 -66 36
endloop
endfacet
facet normal 0 0 0
outer loop
vertex 212 -84 42
vertex 217 -66 36
vertex 212 -76 28
endloop
endfacet
facet normal 0 0 0
outer loop
vertex 212 -76 28
vertex 217 -66 36
vertex 217 66 36
endloop
endfacet
facet normal 0 0 0
outer loop
vertex 212 -76 28
vertex 217 66 36
vertex 212 76 28
endloop
endfacet
facet normal 0 0 0
outer loop
vertex -219 0 61
vertex -219 62 32
vertex -219 70 46
endloop
endfacet
facet normal 0 0 0
outer loop
vertex -219 0 61
vertex -219 70 46
vertex -219 74 54
endloop
endfacet
facet normal 0 0 0
outer loop
vertex -219 0 61
vertex -219 74 54
vertex -219 71 78
endloop
endfacet
facet normal 0 0 0
outer loop
vertex -219 0 61
vertex -219 71 78
vertex -219 66 76
endloop
endfacet
facet normal 0 0 0
outer loop
vertex -219 0 61
vertex -219 66 76
vertex -219 52 80
endloop
endfacet
facet normal 0 0 0
outer loop
vertex -219 0 61
vertex -219 52 80
vertex -219 -52 80
endloop
endfacet
facet normal 0 0 0
outer loop
vertex -219 0 61
vertex -219 -52 80
vertex -219 -66 76
endloop
endfacet
facet normal 0 0 0
outer loop
vertex -219 0 61
vertex -219 -66 76
vertex -219 -71 78
endloop
endfacet
facet normal 0 0 0
outer loop
vertex -219 0 61
vertex -219 -71 78
vertex -219 -74 54
endloop
endfacet
facet normal 0 0 0
outer loop
vertex -219 0 61
vertex -219 -74 54
vertex -219 -70 46
endloop
endfacet
facet normal 0 0 0
outer loop
vertex -219 0 61
vertex -219 -70 46
vertex -219 -62 32
endloop
endfacet
facet normal 0 0 0
outer loop
vertex -219 0 61
vertex -219 -62 32
vertex -219 62 32
endloop
endfacet
facet normal 0 0 0
outer loop
vertex 217 0 76
vertex 217 74 50
vertex 217 66 36
endloop
endfacet
facet normal 0 0 0
outer loop
vertex 217 0 76
vertex 217 78 74
vertex 217 74 50
endloop
endfacet
facet normal 0 0 0
outer loop
vertex 217 0 76
vertex 217 75 98
vertex 217 78 74
endloop
endfacet
facet normal 0 0 0
outer loop
vertex 217 0 76
vertex 217 66 96
vertex 217 75 98
endloop
endfacet
facet normal 0 0 0
outer loop
vertex 217 0 76
vertex 217 52 100
vertex 217 66 96
endloop
endfacet
facet normal 0 0 0
outer loop
vertex 217 0 76
vertex 217 -52 100
vertex 217 52 100
endloop
endfacet
facet normal 0 0 0
outer loop
vertex 217 0 76
vertex 217 -66 96
vertex 217 -52 100
endloop
endfacet
facet normal 0 0 0
outer loop
vertex 217 0 76
vertex 217 -75 98
vertex 217 -66 96
endloop
endfacet
facet normal 0 0 0
outer loop
vertex 217 0 76
vertex 217 -78 74
vertex 217 -75 98
endloop
endfacet
facet normal 0 0 0
outer loop
vertex 217 0 76
vertex 217 -74 50
vertex 217 -78 74
endloop
endfacet
facet normal 0 0 0
outer loop
vertex 217 0 76
vertex 217 -66 36
vertex 217 -74 50
endloop
endfacet
facet normal 0 0 0
outer loop
vertex 217 0 76
vertex 217 66 36
vertex 217 -66 36
endloop
endfacet
facet normal 0 0 0
outer loop
vertex -99 -100 35
vertex -99 -76 35
vertex -104 -76 52
endloop
endfacet
facet normal 0 0 0
outer loop
vertex -99 -100 35
vertex -104 -76 52
vertex -104 -100 52
endloop
endfacet
facet normal 0 0 0
outer loop
vertex -99 -100 35
vertex -134 -93 35
vertex -104 -100 52
endloop
endfacet
facet normal 0 0 0
outer loop
vertex -104 -100 52
vertex -104 -76 52
vertex -116 -76 65
endloop
endfacet
facet normal 0 0 0
outer loop
vertex -104 -100 52
vertex -116 -76 65
vertex -116 -100 65
endloop
endfacet
facet normal 0 0 0
outer loop
vertex -104 -100 52
vertex -134 -93 35
vertex -116 -100 65
endloop
endfacet
facet normal 0 0 0
outer loop
vertex -116 -100 65
vertex -116 -76 65
vertex -134 -76 70
endloop
endfacet
facet normal 0 0 0
outer loop
vertex -116 -100 65
vertex -134 -76 70
vertex -134 -100 70
endloop
endfacet
facet normal 0 0 0
outer loop
vertex -116 -100 65
vertex -134 -93 35
vertex -134 -100 70
endloop
endfacet
facet normal 0 0 0
outer loop
vertex -134 -100 70
vertex -134 -76 70
vertex -152 -76 65
endloop
endfacet
facet normal 0 0 0
outer loop
vertex -134 -100 70
vertex -152 -76 65
vertex -152 -100 65
endloop
endfacet
facet normal 0 0 0
outer loop
vertex -134 -100 70
vertex -134 -93 35
vertex -152 -100 65
endloop
endfacet
facet normal 0 0 0
outer loop
vertex -152 -100 65
vertex -152 -76 65
vertex -164 -76 53
endloop
endfacet
facet normal 0 0 0
outer loop
vertex -152 -100 65
vertex -164 -76 53
vertex -164 -100 53
endloop
endfacet
facet normal 0 0 0
outer loop
vertex -152 -100 65
vertex -134 -93 35
vertex -164 -100 53
endloop
endfacet
facet normal 0 0 0
outer loop
vertex -164 -100 53
vertex -164 -76 53
vertex -169 -76 35
endloop
endfacet
facet normal 0 0 0
outer loop
vertex -164 -100 53
vertex -169 -76 35
vertex -169 -100 35
endloop
endfacet
facet normal 0 0 0
outer loop
vertex -164 -100 53
vertex -134 -93 35
vertex -169 -100 35
endloop
endfacet
facet normal 0 0 0
outer loop
vertex -169 -100 35
vertex -169 -76 35
vertex -164 -76 18
endloop
endfacet
facet normal 0 0 0
outer loop
vertex -169 -100 35
vertex -164 -76 18
vertex -164 -100 18
endloop
endfacet
facet normal 0 0 0
outer loop
vertex -169 -100 35
vertex -134 -93 35
vertex -164 -100 18
endloop
endfacet
facet normal 0 0 0
outer loop
vertex -164 -100 18
vertex -164 -76 18
vertex -152 -76 5
endloop
endfacet
facet normal 0 0 0
outer loop
vertex -164 -100 18
vertex -152 -76 5
vertex -152 -100 5
endloop
endfacet
facet normal 0 0 0
outer loop
vertex -164 -100 18
vertex -134 -93 35
vertex -152 -100 5
endloop
endfacet
facet normal 0 0 0
outer loop
vertex -152 -100 5
vertex -152 -76 5
vertex -134 -76 0
endloop
endfacet
facet normal 0 0 0
outer loop
vertex -152 -100 5
vertex -134 -76 0
vertex -134 -100 0
endloop
endfacet
facet normal 0 0 0
outer loop
vertex -152 -100 5
vertex -134 -93 35
vertex -134 -100 0
endloop
endfacet
facet normal 0 0 0
outer loop
vertex -134 -100 0
vertex -134 -76 0
vertex -117 -76 5
endloop
endfacet
facet normal 0 0 0
outer loop
vertex -134 -100 0
vertex -117 -76 5
vertex -117 -100 5
endloop
endfacet
facet normal 0 0 0
outer loop
vertex -134 -100 0
vertex -134 -93 35
vertex -117 -100 5
endloop
endfacet
facet normal 0 0 0
outer loop
vertex -117 -100 5
vertex -117 -76 5
vertex -104 -76 17
endloop
endfacet
facet normal 0 0 0
outer loop
vertex -117 -100 5
vertex -104 -76 17
vertex -104 -100 17
endloop
endfacet
facet normal 0 0 0
outer loop
vertex -117 -100 5
vertex -134 -93 35
vertex -104 -100 17
endloop
endfacet
facet normal 0 0 0
outer loop
vertex -104 -100 17
vertex -104 -76 17
vertex -99 -76 35
endloop
endfacet
facet normal 0 0 0
outer loop
vertex -104 -100 17
vertex -99 -76 35
vertex -99 -100 35
endloop
endfacet
facet normal 0 0 0
outer loop
vertex -104 -100 17
vertex -134 -93 35
vertex -99 -100 35
endloop
endfacet
facet normal 0 0 0
outer loop
vertex -99 76 35
vertex -99 100 35
vertex -104 100 52
endloop
endfacet
facet normal 0 0 0
outer loop
vertex -99 76 35
vertex -104 100 52
vertex -104 76 52
endloop
endfacet
facet normal 0 0 0
outer loop
vertex -99 100 35
vertex -134 93 35
vertex -104 100 52
endloop
endfacet
facet normal 0 0 0
outer loop
vertex -104 76 52
vertex -104 100 52
vertex -116 100 65
endloop
endfacet
facet normal 0 0 0
outer loop
vertex -104 76 52
vertex -116 100 65
vertex -116 76 65
endloop
endfacet
facet normal 0 0 0
outer loop
vertex -104 100 52
vertex -134 93 35
vertex -116 100 65
endloop
endfacet
facet normal 0 0 0
outer loop
vertex -116 76 65
vertex -116 100 65
vertex -134 100 70
endloop
endfacet
facet normal 0 0 0
outer loop
vertex -116 76 65
vertex -134 100 70
vertex -134 76 70
endloop
endfacet
facet normal 0 0 0
outer loop
vertex -116 100 65
vertex -134 93 35
vertex -134 100 70
endloop
endfacet
facet normal 0 0 0
outer loop
vertex -134 76 70
vertex -134 100 70
vertex -152 100 65
endloop
endfacet
facet normal 0 0 0
outer loop
vertex -134 76 70
vertex -152 100 65
vertex -152 76 65
endloop
endfacet
facet normal 0 0 0
outer loop
vertex -134 100 70
vertex -134 93 35
vertex -152 100 65
endloop
endfacet
facet normal 0 0 0
outer loop
vertex -152 76 65
vertex -152 100 65
vertex -164 100 53
endloop
endfacet
facet normal 0 0 0
outer loop
vertex -152 76 65
vertex -164 100 53
vertex -164 76 53
endloop
endfacet
facet normal 0 0 0
outer loop
vertex -152 100 65
vertex -134 93 35
vertex -164 100 53
endloop
endfacet
facet normal 0 0 0
outer loop
vertex -164 76 53
vertex -164 100 53
vertex -169 100 35
endloop
endfacet
facet normal 0 0 0
outer loop
vertex -164 76 53
vertex -169 100 35
vertex -169 76 35
endloop
endfacet
facet normal 0 0 0
outer loop
vertex -164 100 53
vertex -134 93 35
vertex -169 100 35
endloop
endfacet
facet normal 0 0 0
outer loop
vertex -169 76 35
vertex -169 100 35
vertex -164 100 18
endloop
endfacet
facet normal 0 0 0
outer loop
vertex -169 76 35
vertex -164 100 18
vertex -164 76 18
endloop
endfacet
facet normal 0 0 0
outer loop
vertex -169 100 35
vertex -134 93 35
vertex -164 100 18
endloop
endfacet
facet normal 0 0 0
outer loop
vertex -164 76 18
vertex -164 100 18
vertex -152 100 5
endloop
endfacet
facet normal 0 0 0
outer loop
vertex -164 76 18
vertex -152 100 5
vertex -152 76 5
endloop
endfacet
facet normal 0 0 0
outer loop
vertex -164 100 18
vertex -134 93 35
vertex -152 100 5
endloop
endfacet
facet normal 0 0 0
outer loop
vertex -152 76 5
vertex -152 100 5
vertex -134 100 0
endloop
endfacet
facet normal 0 0 0
outer loop
vertex -152 76 5
vertex -134 100 0
vertex -134 76 0
endloop
endfacet
facet normal 0 0 0
outer loop
vertex -152 100 5
vertex -134 93 35
vertex -134 100 0
endloop
endfacet
facet normal 0 0 0
outer loop
vertex -134 76 0
vertex -134 100 0
vertex -117 100 5
endloop
endfacet
facet normal 0 0 0
outer loop
vertex -134 76 0
vertex -117 100 5
vertex -117 76 5
endloop
endfacet
facet normal 0 0 0
outer loop
vertex -134 100 0
vertex -134 93 35
vertex -117 100 5
endloop
endfacet
facet normal 0 0 0
outer loop
vertex -117 76 5
vertex -117 100 5
vertex -104 100 17
endloop
endfacet
facet normal 0 0 0
outer loop
vertex -117 76 5
vertex -104 100 17
vertex -104 76 17
endloop
endfacet
facet normal 0 0 0
outer loop
vertex -117 100 5
vertex -134 93 35
vertex -104 100 17
endloop
endfacet
facet normal 0 0 0
outer loop
vertex -104 76 17
vertex -104 100 17
vertex -99 100 35
endloop
endfacet
facet normal 0 0 0
outer loop
vertex -104 76 17
vertex -99 100 35
vertex -99 76 35
endloop
endfacet
facet normal 0 0 0
outer loop
vertex -104 100 17
vertex -134 93 35
vertex -99 100 35
endloop
endfacet
facet normal 0 0 0
outer loop
vertex 168 -100 35
vertex 168 -76 35
vertex 163 -76 52
endloop
endfacet
facet normal 0 0 0
outer loop
vertex 168 -100 35
vertex 163 -76 52
vertex 163 -100 52
endloop
endfacet
facet normal 0 0 0
outer loop
vertex 168 -100 35
vertex 133 -93 35
vertex 163 -100 52
endloop
endfacet
facet normal 0 0 0
outer loop
vertex 163 -100 52
vertex 163 -76 52
vertex 150 -76 65
endloop
endfacet
facet normal 0 0 0
outer loop
vertex 163 -100 52
vertex 150 -76 65
vertex 150 -100 65
endloop
endfacet
facet normal 0 0 0
outer loop
vertex 163 -100 52
vertex 133 -93 35
vertex 150 -100 65
endloop
endfacet
facet normal 0 0 0
outer loop
vertex 150 -100 65
vertex 150 -76 65
vertex 133 -76 70
endloop
endfacet
facet normal 0 0 0
outer loop
vertex 150 -100 65
vertex 133 -76 70
vertex 133 -100 70
endloop
endfacet
facet normal 0 0 0
outer loop
vertex 150 -100 65
vertex 133 -93 35
vertex 133 -100 70
endloop
endfacet
facet normal 0 0 0
outer loop
vertex 133 -100 70
vertex 133 -76 70
vertex 116 -76 65
endloop
endfacet
facet normal 0 0 0
outer loop
vertex 133 -100 70
vertex 116 -76 65
vertex 116 -100 65
endloop
endfacet
facet normal 0 0 0
outer loop
vertex 133 -100 70
vertex 133 -93 35
vertex 116 -100 65
endloop
endfacet
facet normal 0 0 0
outer loop
vertex 116 -100 65
vertex 116 -76 65
vertex 103 -76 53
endloop
endfacet
facet normal 0 0 0
outer loop
vertex 116 -100 65
vertex 103 -76 53
vertex 103 -100 53
endloop
endfacet
facet normal 0 0 0
outer loop
vertex 116 -100 65
vertex 133 -93 35
vertex 103 -100 53
endloop
endfacet
facet normal 0 0 0
outer loop
vertex 103 -100 53
vertex 103 -76 53
vertex 98 -76 35
endloop
endfacet
facet normal 0 0 0
outer loop
vertex 103 -100 53
vertex 98 -76 35
vertex 98 -100 35
endloop
endfacet
facet normal 0 0 0
outer loop
vertex 103 -100 53
vertex 133 -93 35
vertex 98 -100 35
endloop
endfacet
facet normal 0 0 0
outer loop
vertex 98 -100 35
vertex 98 -76 35
vertex 103 -76 18
endloop
endfacet
facet normal 0 0 0
outer loop
vertex 98 -100 35
vertex 103 -76 18
vertex 103 -100 18
endloop
endfacet
facet normal 0 0 0
outer loop
vertex 98 -100 35
vertex 133 -93 35
vertex 103 -100 18
endloop
endfacet
facet normal 0 0 0
outer loop
vertex 103 -100 18
vertex 103 -76 18
vertex 115 -76 5
endloop
endfacet
facet normal 0 0 0
outer loop
vertex 103 -100 18
vertex 115 -76 5
vertex 115 -100 5
endloop
endfacet
facet normal 0 0 0
outer loop
vertex 103 -100 18
vertex 133 -93 35
vertex 115 -100 5
endloop
endfacet
facet normal 0 0 0
outer loop
vertex 115 -100 5
vertex 115 -76 5
vertex 133 -76 0
endloop
endfacet
facet normal 0 0 0
outer loop
vertex 115 -100 5
vertex 133 -76 0
vertex 133 -100 0
endloop
endfacet
facet normal 0 0 0
outer loop
vertex 115 -100 5
vertex 133 -93 35
vertex 133 -100 0
endloop
endfacet
facet normal 0 0 0
outer loop
vertex 133 -100 0
vertex 133 -76 0
vertex 150 -76 5
endloop
endfacet
facet normal 0 0 0
outer loop
vertex 133 -100 0
vertex 150 -76 5
vertex 150 -100 5
endloop
endfacet
facet normal 0 0 0
outer loop
vertex 133 -100 0
vertex 133 -93 35
vertex 150 -100 5
endloop
endfacet
facet normal 0 0 0
outer loop
vertex 150 -100 5
vertex 150 -76 5
vertex 163 -76 17
endloop
endfacet
facet normal 0 0 0
outer loop
vertex 150 -100 5
vertex 163 -76 17
vertex 163 -100 17
endloop
endfacet
facet normal 0 0 0
outer loop
vertex 150 -100 5
vertex 133 -93 35
vertex 163 -100 17
endloop
endfacet
facet normal 0 0 0
outer loop
vertex 163 -100 17
vertex 163 -76 17
vertex 168 -76 35
endloop
endfacet
facet normal 0 0 0
outer loop
vertex 163 -100 17
vertex 168 -76 35
vertex 168 -100 35
endloop
endfacet
facet normal 0 0 0
outer loop
vertex 163 -100 17
vertex 133 -93 35
vertex 168 -100 35
endloop
endfacet
facet normal 0 0 0
outer loop
vertex 168 76 35
vertex 168 100 35
vertex 163 100 52
endloop
endfacet
facet normal 0 0 0
outer loop
vertex 168 76 35
vertex 163 100 52
vertex 163 76 52
endloop
endfacet
facet normal 0 0 0
outer loop
vertex 168 100 35
vertex 133 93 35
vertex 163 100 52
endloop
endfacet
facet normal 0 0 0
outer loop
vertex 163 76 52
vertex 163 100 52
vertex 150 100 65
endloop
endfacet
facet normal 0 0 0
outer loop
vertex 163 76 52
vertex 150 100 65
vertex 150 76 65
endloop
endfacet
facet normal 0 0 0
outer loop
vertex 163 100 52
vertex 133 93 35
vertex 150 100 65
endloop
endfacet
facet normal 0 0 0
outer loop
vertex 150 76 65
vertex 150 100 65
vertex 133 100 70
endloop
endfacet
facet normal 0 0 0
outer loop
vertex 150 76 65
vertex 133 100 70
vertex 133 76 70
endloop
endfacet
facet normal 0 0 0
outer loop
vertex 150 100 65
vertex 133 93 35
vertex 133 100 70
endloop
endfacet
facet normal 0 0 0
outer loop
vertex 133 76 70
vertex 133 100 70
vertex 116 100 65
endloop
endfacet
facet normal 0 0 0
outer loop
vertex 133 76 70
vertex 116 100 65
vertex 116 76 65
endloop
endfacet
facet normal 0 0 0
outer loop
vertex 133 100 70
vertex 133 93 35
vertex 116 100 65
endloop
endfacet
facet normal 0 0 0
outer loop
vertex 116 76 65
vertex 116 100 65
vertex 103 100 53
endloop
endfacet
facet normal 0 0 0
outer loop
vertex 116 76 65
vertex 103 100 53
vertex 103 76 53
endloop
endfacet
facet normal 0 0 0
outer loop
vertex 116 100 65
vertex 133 93 35
vertex 103 100 53
endloop
endfacet
facet normal 0 0 0
outer loop
vertex 103 76 53
vertex 103 100 53
vertex 98 100 35
endloop
endfacet
facet normal 0 0 0
outer loop
vertex 103 76 53
vertex 98 100 35
vertex 98 76 35
endloop
endfacet
facet normal 0 0 0
outer loop
vertex 103 100 53
vertex 133 93 35
vertex 98 100 35
endloop
endfacet
facet normal 0 0 0
outer loop
vertex 98 76 35
vertex 98 100 35
vertex 103 100 18
endloop
endfacet
facet normal 0 0 0
outer loop
vertex 98 76 35
vertex 103 100 18
vertex 103 76 18
endloop
endfacet
facet normal 0 0 0
outer loop
vertex 98 100 35
vertex 133 93 35
vertex 103 100 18
endloop
endfacet
facet normal 0 0 0
outer loop
vertex 103 76 18
vertex 103 100 18
vertex 115 100 5
endloop
endfacet
facet normal 0 0 0
outer loop
vertex 103 76 18
vertex 115 100 5
vertex 115 76 5
endloop
endfacet
facet normal 0 0 0
outer loop
vertex 103 100 18
vertex 133 93 35
vertex 115 100 5
endloop
endfacet
facet normal 0 0 0
outer loop
vertex 115 76 5
vertex 115 100 5
vertex 133 100 0
endloop
endfacet
facet normal 0 0 0
outer loop
vertex 115 76 5
vertex 133 100 0
vertex 133 76 0
endloop
endfacet
facet normal 0 0 0
outer loop
vertex 115 100 5
vertex 133 93 35
vertex 133 100 0
endloop
endfacet
facet normal 0 0 0
outer loop
vertex 133 76 0
vertex 133 100 0
vertex 150 100 5
endloop
endfacet
facet normal 0 0 0
outer loop
vertex 133 76 0
vertex 150 100 5
vertex 150 76 5
endloop
endfacet
facet normal 0 0 0
outer loop
vertex 133 100 0
vertex 133 93 35
vertex 150 100 5
endloop
endfacet
facet normal 0 0 0
outer loop
vertex 150 76 5
vertex 150 100 5
vertex 163 100 17
endloop
endfacet
facet normal 0 0 0
outer loop
vertex 150 76 5
vertex 163 100 17
vertex 163 76 17
endloop
endfacet
facet normal 0 0 0
outer loop
vertex 150 100 5
vertex 133 93 35
vertex 163 100 17
endloop
endfacet
facet normal 0 0 0
outer loop
vertex 163 76 17
vertex 163 100 17
vertex 168 100 35
endloop
endfacet
facet normal 0 0 0
outer loop
vertex 163 76 17
vertex 168 100 35
vertex 168 76 35
endloop
endfacet
facet normal 0 0 0
outer loop
vertex 163 100 17
vertex 133 93 35
vertex 168 100 35
endloop
endfacet
facet normal 0 0 0
outer loop
vertex -78 -94 106
vertex -66 -94 106
vertex -66 -114 106
endloop
endfacet
facet normal 0 0 0
outer loop
vertex -78 -94 106
vertex -66 -114 106
vertex -78 -114 106
endloop
endfacet
facet normal 0 0 0
outer loop
vertex -78 -114 118
vertex -66 -114 118
vertex -66 -94 118
endloop
endfacet
facet normal 0 0 0
outer loop
vertex -78 -114 118
vertex -66 -94 118
vertex -78 -94 118
endloop
endfacet
facet normal 0 0 0
outer loop
vertex -78 -114 106
vertex -66 -114 106
vertex -66 -114 118
endloop
endfacet
facet normal 0 0 0
outer loop
vertex -78 -114 106
vertex -66 -114 118
vertex -78 -114 118
endloop
endfacet
facet normal 0 0 0
outer loop
vertex -66 -114 106
vertex -66 -94 106
vertex -66 -94 118
endloop
endfacet
facet normal 0 0 0
outer loop
vertex -66 -114 106
vertex -66 -94 118
vertex -66 -114 118
endloop
endfacet
facet normal 0 0 0
outer loop
vertex -66 -94 106
vertex -78 -94 106
vertex -78 -94 118
endloop
endfacet
facet normal 0 0 0
outer loop
vertex -66 -94 106
vertex -78 -94 118
vertex -66 -94 118
endloop
endfacet
facet normal 0 0 0
outer loop
vertex -78 -94 106
vertex -78 -114 106
vertex -78 -114 118
endloop
endfacet
facet normal 0 0 0
outer loop
vertex -78 -94 106
vertex -78 -114 118
vertex -78 -94 118
endloop
endfacet
facet normal 0 0 0
outer loop
vertex -37 -57 162
vertex 133 -57 162
vertex 133 -61 162
endloop
endfacet
facet normal 0 0 0
outer loop
vertex -37 -57 162
vertex 133 -61 162
vertex -37 -61 162
endloop
endfacet
facet normal 0 0 0
outer loop
vertex -37 -61 166
vertex 133 -61 166
vertex 133 -57 166
endloop
endfacet
facet normal 0 0 0
outer loop
vertex -37 -61 166
vertex 133 -57 166
vertex -37 -57 166
endloop
endfacet
facet normal 0 0 0
outer loop
vertex -37 -61 162
vertex 133 -61 162
vertex 133 -61 166
endloop
endfacet
facet normal 0 0 0
outer loop
vertex -37 -61 162
vertex 133 -61 166
vertex -37 -61 166
endloop
endfacet
facet normal 0 0 0
outer loop
vertex 133 -61 162
vertex 133 -57 162
vertex 133 -57 166
endloop
endfacet
facet normal 0 0 0
outer loop
vertex 133 -61 162
vertex 133 -57 166
vertex 133 -61 166
endloop
endfacet
facet normal 0 0 0
outer loop
vertex 133 -57 162
vertex -37 -57 162
vertex -37 -57 166
endloop
endfacet
facet normal 0 0 0
outer loop
vertex 133 -57 162
vertex -37 -57 166
vertex 133 -57 166
endloop
endfacet
facet normal 0 0 0
outer loop
vertex -37 -57 162
vertex -37 -61 162
vertex -37 -61 166
endloop
endfacet
facet normal 0 0 0
outer loop
vertex -37 -57 162
vertex -37 -61 166
vertex -37 -57 166
endloop
endfacet
facet normal 0 0 0
outer loop
vertex -29 -94 90
vertex -11 -94 90
vertex -11 -96 90
endloop
endfacet
facet normal 0 0 0
outer loop
vertex -29 -94 90
vertex -11 -96 90
vertex -29 -96 90
endloop
endfacet
facet normal 0 0 0
outer loop
vertex -29 -96 94
vertex -11 -96 94
vertex -11 -94 94
endloop
endfacet
facet normal 0 0 0
outer loop
vertex -29 -96 94
vertex -11 -94 94
vertex -29 -94 94
endloop
endfacet
facet normal 0 0 0
outer loop
vertex -29 -96 90
vertex -11 -96 90
vertex -11 -96 94
endloop
endfacet
facet normal 0 0 0
outer loop
vertex -29 -96 90
vertex -11 -96 94
vertex -29 -96 94
endloop
endfacet
facet normal 0 0 0
outer loop
vertex -11 -96 90
vertex -11 -94 90
vertex -11 -94 94
endloop
endfacet
facet normal 0 0 0
outer loop
vertex -11 -96 90
vertex -11 -94 94
vertex -11 -96 94
endloop
endfacet
facet normal 0 0 0
outer loop
vertex -11 -94 90
vertex -29 -94 90
vertex -29 -94 94
endloop
endfacet
facet normal 0 0 0
outer loop
vertex -11 -94 90
vertex -29 -94 94
vertex -11 -94 94
endloop
endfacet
facet normal 0 0 0
outer loop
vertex -29 -94 90
vertex -29 -96 90
vertex -29 -96 94
endloop
endfacet
facet normal 0 0 0
outer loop
vertex -29 -94 90
vertex -29 -96 94
vertex -29 -94 94
endloop
endfacet
facet normal 0 0 0
outer loop
vertex 63 -94 92
vertex 81 -94 92
vertex 81 -96 92
endloop
endfacet
facet normal 0 0 0
outer loop
vertex 63 -94 92
vertex 81 -96 92
vertex 63 -96 92
endloop
endfacet
facet normal 0 0 0
outer loop
vertex 63 -96 96
vertex 81 -96 96
vertex 81 -94 96
endloop
endfacet
facet normal 0 0 0
outer loop
vertex 63 -96 96
vertex 81 -94 96
vertex 63 -94 96
endloop
endfacet
facet normal 0 0 0
outer loop
vertex 63 -96 92
vertex 81 -96 92
vertex 81 -96 96
endloop
endfacet
facet normal 0 0 0
outer loop
vertex 63 -96 92
vertex 81 -96 96
vertex 63 -96 96
endloop
endfacet
facet normal 0 0 0
outer loop
vertex 81 -96 92
vertex 81 -94 92
vertex 81 -94 96
endloop
endfacet
facet normal 0 0 0
outer loop
vertex 81 -96 92
vertex 81 -94 96
vertex 81 -96 96
endloop
endfacet
facet normal 0 0 0
outer loop
vertex 81 -94 92
vertex 63 -94 92
vertex 63 -94 96
endloop
endfacet
facet normal 0 0 0
outer loop
vertex 81 -94 92
vertex 63 -94 96
vertex 81 -94 96
endloop
endfacet
facet normal 0 0 0
outer loop
vertex 63 -94 92
vertex 63 -96 92
vertex 63 -96 96
endloop
endfacet
facet normal 0 0 0
outer loop
vertex 63 -94 92
vertex 63 -96 96
vertex 63 -94 96
endloop
endfacet
facet normal 0 0 0
outer loop
vertex -78 114 106
vertex -66 114 106
vertex -66 94 106
endloop
endfacet
facet normal 0 0 0
outer loop
vertex -78 114 106
vertex -66 94 106
vertex -78 94 106
endloop
endfacet
facet normal 0 0 0
outer loop
vertex -78 94 118
vertex -66 94 118
vertex -66 114 118
endloop
endfacet
facet normal 0 0 0
outer loop
vertex -78 94 118
vertex -66 114 118
vertex -78 114 118
endloop
endfacet
facet normal 0 0 0
outer loop
vertex -78 94 106
vertex -66 94 106
vertex -66 94 118
endloop
endfacet
facet normal 0 0 0
outer loop
vertex -78 94 106
vertex -66 94 118
vertex -78 94 118
endloop
endfacet
facet normal 0 0 0
outer loop
vertex -66 94 106
vertex -66 114 106
vertex -66 114 118
endloop
endfacet
facet normal 0 0 0
outer loop
vertex -66 94 106
vertex -66 114 118
vertex -66 94 118
endloop
endfacet
facet normal 0 0 0
outer loop
vertex -66 114 106
vertex -78 114 106
vertex -78 114 118
endloop
endfacet
facet normal 0 0 0
outer loop
vertex -66 114 106
vertex -78 114 118
vertex -66 114 118
endloop
endfacet
facet normal 0 0 0
outer loop
vertex -78 114 106
vertex -78 94 106
vertex -78 94 118
endloop
endfacet
facet normal 0 0 0
outer loop
vertex -78 114 106
vertex -78 94 118
vertex -78 114 118
endloop
endfacet
facet normal 0 0 0
outer loop
vertex -37 61 162
vertex 133 61 162
vertex 133 57 162
endloop
endfacet
facet normal 0 0 0
outer loop
vertex -37 61 162
vertex 133 57 162
vertex -37 57 162
endloop
endfacet
facet normal 0 0 0
outer loop
vertex -37 57 166
vertex 133 57 166
vertex 133 61 166
endloop
endfacet
facet normal 0 0 0
outer loop
vertex -37 57 166
vertex 133 61 166
vertex -37 61 166
endloop
endfacet
facet normal 0 0 0
outer loop
vertex -37 57 162
vertex 133 57 162
vertex 133 57 166
endloop
endfacet
facet normal 0 0 0
outer loop
vertex -37 57 162
vertex 133 57 166
vertex -37 57 166
endloop
endfacet
facet normal 0 0 0
outer loop
vertex 133 57 162
vertex 133 61 162
vertex 133 61 166
endloop
endfacet
facet normal 0 0 0
outer loop
vertex 133 57 162
vertex 133 61 166
vertex 133 57 166
endloop
endfacet
facet normal 0 0 0
outer loop
vertex 133 61 162
vertex -37 61 162
vertex -37 61 166
endloop
endfacet
facet normal 0 0 0
outer loop
vertex 133 61 162
vertex -37 61 166
vertex 133 61 166
endloop
endfacet
facet normal 0 0 0
outer loop
vertex -37 61 162
vertex -37 57 162
vertex -37 57 166
endloop
endfacet
facet normal 0 0 0
outer loop
vertex -37 61 162
vertex -37 57 166
vertex -37 61 166
endloop
endfacet
facet normal 0 0 0
outer loop
vertex -29 96 90
vertex -11 96 90
vertex -11 94 90
endloop
endfacet
facet normal 0 0 0
outer loop
vertex -29 96 90
vertex -11 94 90
vertex -29 94 90
endloop
endfacet
facet normal 0 0 0
outer loop
vertex -29 94 94
vertex -11 94 94
vertex -11 96 94
endloop
endfacet
facet normal 0 0 0
outer loop
vertex -29 94 94
vertex -11 96 94
vertex -29 96 94
endloop
endfacet
facet normal 0 0 0
outer loop
vertex -29 94 90
vertex -11 94 90
vertex -11 94 94
endloop
endfacet
facet normal 0 0 0
outer loop
vertex -29 94 90
vertex -11 94 94
vertex -29 94 94
endloop
endfacet
facet normal 0 0 0
outer loop
vertex -11 94 90
vertex -11 96 90
vertex -11 96 94
endloop
endfacet
facet normal 0 0 0
outer loop
vertex -11 94 90
vertex -11 96 94
vertex -11 94 94
endloop
endfacet
facet normal 0 0 0
outer loop
vertex -11 96 90
vertex -29 96 90
vertex -29 96 94
endloop
endfacet
facet normal 0 0 0
outer loop
vertex -11 96 90
vertex -29 96 94
vertex -11 96 94
endloop
endfacet
facet normal 0 0 0
outer loop
vertex -29 96 90
vertex -29 94 90
vertex -29 94 94
endloop
endfacet
facet normal 0 0 0
outer loop
vertex -29 96 90
vertex -29 94 94
vertex -29 96 94
endloop
endfacet
facet normal 0 0 0
outer loop
vertex 63 96 92
vertex 81 96 92
vertex 81 94 92
endloop
endfacet
facet normal 0 0 0
outer loop
vertex 63 96 92
vertex 81 94 92
vertex 63 94 92
endloop
endfacet
facet normal 0 0 0
outer loop
vertex 63 94 96
vertex 81 94 96
vertex 81 96 96
endloop
endfacet
facet normal 0 0 0
outer loop
vertex 63 94 96
vertex 81 96 96
vertex 63 96 96
endloop
endfacet
facet normal 0 0 0
outer loop
vertex 63 94 92
vertex 81 94 92
vertex 81 94 96
endloop
endfacet
facet normal 0 0 0
outer loop
vertex 63 94 92
vertex 81 94 96
vertex 63 94 96
endloop
endfacet
facet normal 0 0 0
outer loop
vertex 81 94 92
vertex 81 96 92
vertex 81 96 96
endloop
endfacet
facet normal 0 0 0
outer loop
vertex 81 94 92
vertex 81 96 96
vertex 81 94 96
endloop
endfacet
facet normal 0 0 0
outer loop
vertex 81 96 92
vertex 63 96 92
vertex 63 96 96
endloop
endfacet
facet normal 0 0 0
outer loop
vertex 81 96 92
vertex 63 96 96
vertex 81 96 96
endloop
endfacet
facet normal 0 0 0
outer loop
vertex 63 96 92
vertex 63 94 92
vertex 63 94 96
endloop
endfacet
facet normal 0 0 0
outer loop
vertex 63 96 92
vertex 63 94 96
vertex 63 96 96
endloop
endfacet
facet normal 0 0 0
outer loop
vertex -221 64 78
vertex -217 64 78
vertex -217 -64 78
endloop
endfacet
facet normal 0 0 0
outer loop
vertex -221 64 78
vertex -217 -64 78
vertex -221 -64 78
endloop
endfacet
facet normal 0 0 0
outer loop
vertex -221 -64 86
vertex -217 -64 86
vertex -217 64 86
endloop
endfacet
facet normal 0 0 0
outer loop
vertex -221 -64 86
vertex -217 64 86
vertex -221 64 86
endloop
endfacet
facet normal 0 0 0
outer loop
vertex -221 -64 78
vertex -217 -64 78
vertex -217 -64 86
endloop
endfacet
facet normal 0 0 0
outer loop
vertex -221 -64 78
vertex -217 -64 86
vertex -221 -64 86
endloop
endfacet
facet normal 0 0 0
outer loop
vertex -217 -64 78
vertex -217 64 78
vertex -217 64 86
endloop
endfacet
facet normal 0 0 0
outer loop
vertex -217 -64 78
vertex -217 64 86
vertex -217 -64 86
endloop
endfacet
facet normal 0 0 0
outer loop
vertex -217 64 78
vertex -221 64 78
vertex -221 64 86
endloop
endfacet
facet normal 0 0 0
outer loop
vertex -217 64 78
vertex -221 64 86
vertex -217 64 86
endloop
endfacet
facet normal 0 0 0
outer loop
vertex -221 64 78
vertex -221 -64 78
vertex -221 -64 86
endloop
endfacet
facet normal 0 0 0
outer loop
vertex -221 64 78
vertex -221 -64 86
vertex -221 64 86
endloop
endfacet
facet normal 0 0 0
outer loop
vertex -222 56 46
vertex -218 56 46
vertex -218 -56 46
endloop
endfacet
facet normal 0 0 0
outer loop
vertex -222 56 46
vertex -218 -56 46
vertex -222 -56 46
endloop
endfacet
facet normal 0 0 0
outer loop
vertex -222 -56 66
vertex -218 -56 66
vertex -218 56 66
endloop
endfacet
facet normal 0 0 0
outer loop
vertex -222 -56 66
vertex -218 56 66
vertex -222 56 66
endloop
endfacet
facet normal 0 0 0
outer loop
vertex -222 -56 46
vertex -218 -56 46
vertex -218 -56 66
endloop
endfacet
facet normal 0 0 0
outer loop
vertex -222 -56 46
vertex -218 -56 66
vertex -222 -56 66
endloop
endfacet
facet normal 0 0 0
outer loop
vertex -218 -56 46
vertex -218 56 46
vertex -218 56 66
endloop
endfacet
facet normal 0 0 0
outer loop
vertex -218 -56 46
vertex -218 56 66
vertex -218 -56 66
endloop
endfacet
facet normal 0 0 0
outer loop
vertex -218 56 46
vertex -222 56 46
vertex -222 56 66
endloop
endfacet
facet normal 0 0 0
outer loop
vertex -218 56 46
vertex -222 56 66
vertex -218 56 66
endloop
endfacet
facet normal 0 0 0
outer loop
vertex -222 56 46
vertex -222 -56 46
vertex -222 -56 66
endloop
endfacet
facet normal 0 0 0
outer loop
vertex -222 56 46
vertex -222 -56 66
vertex -222 56 66
endloop
endfacet
facet normal 0 0 0
outer loop
vertex 214 70 89
vertex 218 70 89
vertex 218 -70 89
endloop
endfacet
facet normal 0 0 0
outer loop
vertex 214 70 89
vertex 218 -70 89
vertex 214 -70 89
endloop
endfacet
facet normal 0 0 0
outer loop
vertex 214 -70 95
vertex 218 -70 95
vertex 218 70 95
endloop
endfacet
facet normal 0 0 0
outer loop
vertex 214 -70 95
vertex 218 70 95
vertex 214 70 95
endloop
endfacet
facet normal 0 0 0
outer loop
vertex 214 -70 89
vertex 218 -70 89
vertex 218 -70 95
endloop
endfacet
facet normal 0 0 0
outer loop
vertex 214 -70 89
vertex 218 -70 95
vertex 214 -70 95
endloop
endfacet
facet normal 0 0 0
outer loop
vertex 218 -70 89
vertex 218 70 89
vertex 218 70 95
endloop
endfacet
facet normal 0 0 0
outer loop
vertex 218 -70 89
vertex 218 70 95
vertex 218 -70 95
endloop
endfacet
facet normal 0 0 0
outer loop
vertex 218 70 89
vertex 214 70 89
vertex 214 70 95
endloop
endfacet
facet normal 0 0 0
outer loop
vertex 218 70 89
vertex 214 70 95
vertex 218 70 95
endloop
endfacet
facet normal 0 0 0
outer loop
vertex 214 70 89
vertex 214 -70 89
vertex 214 -70 95
endloop
endfacet
facet normal 0 0 0
outer loop
vertex 214 70 89
vertex 214 -70 95
vertex 214 70 95
endloop
endfacet
facet normal 0 0 0
outer loop
vertex -218 -198 202
vertex -212 -198 202
vertex -212 -198 0
endloop
endfacet
facet normal 0 0 0
outer loop
vertex -218 -198 202
vertex -212 -198 0
vertex -218 -198 0
endloop
endfacet
facet normal 0 0 0
outer loop
vertex -218 -202 0
vertex -212 -202 0
vertex -212 -202 202
endloop
endfacet
facet normal 0 0 0
outer loop
vertex -218 -202 0
vertex -212 -202 202
vertex -218 -202 202
endloop
endfacet
facet normal 0 0 0
outer loop
vertex -218 -198 0
vertex -212 -198 0
vertex -212 -202 0
endloop
endfacet
facet normal 0 0 0
outer loop
vertex -218 -198 0
vertex -212 -202 0
vertex -218 -202 0
endloop
endfacet
facet normal 0 0 0
outer loop
vertex -212 -198 0
vertex -212 -198 202
vertex -212 -202 202
endloop
endfacet
facet normal 0 0 0
outer loop
vertex -212 -198 0
vertex -212 -202 202
vertex -212 -202 0
endloop
endfacet
facet normal 0 0 0
outer loop
vertex -212 -198 202
vertex -218 -198 202
vertex -218 -202 202
endloop
endfacet
facet normal 0 0 0
outer loop
vertex -212 -198 202
vertex -218 -202 202
vertex -212 -202 202
endloop
endfacet
facet normal 0 0 0
outer loop
vertex -218 -198 202
vertex -218 -198 0
vertex -218 -202 0
endloop
endfacet
facet normal 0 0 0
outer loop
vertex -218 -198 202
vertex -218 -202 0
vertex -218 -202 202
endloop
endfacet
facet normal 0 0 0
outer loop
vertex -218 -138 260
vertex -212 -138 260
vertex -212 -198 200
endloop
endfacet
facet normal 0 0 0
outer loop
vertex -218 -138 260
vertex -212 -198 200
vertex -218 -198 200
endloop
endfacet
facet normal 0 0 0
outer loop
vertex -218 -202 204
vertex -212 -202 204
vertex -212 -142 264
endloop
endfacet
facet normal 0 0 0
outer loop
vertex -218 -202 204
vertex -212 -142 264
vertex -218 -142 264
endloop
endfacet
facet normal 0 0 0
outer loop
vertex -218 -198 200
vertex -212 -198 200
vertex -212 -202 204
endloop
endfacet
facet normal 0 0 0
outer loop
vertex -218 -198 200
vertex -212 -202 204
vertex -218 -202 204
endloop
endfacet
facet normal 0 0 0
outer loop
vertex -212 -198 200
vertex -212 -138 260
vertex -212 -142 264
endloop
endfacet
facet normal 0 0 0
outer loop
vertex -212 -198 200
vertex -212 -142 264
vertex -212 -202 204
endloop
endfacet
facet normal 0 0 0
outer loop
vertex -212 -138 260
vertex -218 -138 260
vertex -218 -142 264
endloop
endfacet
facet normal 0 0 0
outer loop
vertex -212 -138 260
vertex -218 -142 264
vertex -212 -142 264
endloop
endfacet
facet normal 0 0 0
outer loop
vertex -218 -138 260
vertex -218 -198 200
vertex -218 -202 204
endloop
endfacet
facet normal 0 0 0
outer loop
vertex -218 -138 260
vertex -218 -202 204
vertex -218 -142 264
endloop
endfacet
facet normal 0 0 0
outer loop
vertex -218 140 260
vertex -212 140 260
vertex -212 -140 260
endloop
endfacet
facet normal 0 0 0
outer loop
vertex -218 140 260
vertex -212 -140 260
vertex -218 -140 260
endloop
endfacet
facet normal 0 0 0
outer loop
vertex -218 -140 264
vertex -212 -140 264
vertex -212 140 264
endloop
endfacet
facet normal 0 0 0
outer loop
vertex -218 -140 264
vertex -212 140 264
vertex -218 140 264
endloop
endfacet
facet normal 0 0 0
outer loop
vertex -218 -140 260
vertex -212 -140 260
vertex -212 -140 264
endloop
endfacet
facet normal 0 0 0
outer loop
vertex -218 -140 260
vertex -212 -140 264
vertex -218 -140 264
endloop
endfacet
facet normal 0 0 0
outer loop
vertex -212 -140 260
vertex -212 140 260
vertex -212 140 264
endloop
endfacet
facet normal 0 0 0
outer loop
vertex -212 -140 260
vertex -212 140 264
vertex -212 -140 264
endloop
endfacet
facet normal 0 0 0
outer loop
vertex -212 140 260
vertex -218 140 260
vertex -218 140 264
endloop
endfacet
facet normal 0 0 0
outer loop
vertex -212 140 260
vertex -218 140 264
vertex -212 140 264
endloop
endfacet
facet normal 0 0 0
outer loop
vertex -218 140 260
vertex -218 -140 260
vertex -218 -140 264
endloop
endfacet
facet normal 0 0 0
outer loop
vertex -218 140 260
vertex -218 -140 264
vertex -218 140 264
endloop
endfacet
facet normal 0 0 0
outer loop
vertex -218 198 200
vertex -212 198 200
vertex -212 138 260
endloop
endfacet
facet normal 0 0 0
outer loop
vertex -218 198 200
vertex -212 138 260
vertex -218 138 260
endloop
endfacet
facet normal 0 0 0
outer loop
vertex -218 142 264
vertex -212 142 264
vertex -212 202 204
endloop
endfacet
facet normal 0 0 0
outer loop
vertex -218 142 264
vertex -212 202 204
vertex -218 202 204
endloop
endfacet
facet normal 0 0 0
outer loop
vertex -218 138 260
vertex -212 138 260
vertex -212 142 264
endloop
endfacet
facet normal 0 0 0
outer loop
vertex -218 138 260
vertex -212 142 264
vertex -218 142 264
endloop
endfacet
facet normal 0 0 0
outer loop
vertex -212 138 260
vertex -212 198 200
vertex -212 202 204
endloop
endfacet
facet normal 0 0 0
outer loop
vertex -212 138 260
vertex -212 202 204
vertex -212 142 264
endloop
endfacet
facet normal 0 0 0
outer loop
vertex -212 198 200
vertex -218 198 200
vertex -218 202 204
endloop
endfacet
facet normal 0 0 0
outer loop
vertex -212 198 200
vertex -218 202 204
vertex -212 202 204
endloop
endfacet
facet normal 0 0 0
outer loop
vertex -218 198 200
vertex -218 138 260
vertex -218 142 264
endloop
endfacet
facet normal 0 0 0
outer loop
vertex -218 198 200
vertex -218 142 264
vertex -218 202 204
endloop
endfacet
facet normal 0 0 0
outer loop
vertex -218 198 0
vertex -212 198 0
vertex -212 198 202
endloop
endfacet
facet normal 0 0 0
outer loop
vertex -218 198 0
vertex -212 198 202
vertex -218 198 202
endloop
endfacet
facet normal 0 0 0
outer loop
vertex -218 202 202
vertex -212 202 202
vertex -212 202 0
endloop
endfacet
facet normal 0 0 0
outer loop
vertex -218 202 202
vertex -212 202 0
vertex -218 202 0
endloop
endfacet
facet normal 0 0 0
outer loop
vertex -218 198 202
vertex -212 198 202
vertex -212 202 202
endloop
endfacet
facet normal 0 0 0
outer loop
vertex -218 198 202
vertex -212 202 202
vertex -218 202 202
endloop
endfacet
facet normal 0 0 0
outer loop
vertex -212 198 202
vertex -212 198 0
vertex -212 202 0
endloop
endfacet
facet normal 0 0 0
outer loop
vertex -212 198 202
vertex -212 202 0
vertex -212 202 202
endloop
endfacet
facet normal 0 0 0
outer loop
vertex -212 198 0
vertex -218 198 0
vertex -218 202 0
endloop
endfacet
facet normal 0 0 0
outer loop
vertex -212 198 0
vertex -218 202 0
vertex -212 202 0
endloop
endfacet
facet normal 0 0 0
outer loop
vertex -218 198 0
vertex -218 198 202
vertex -218 202 202
endloop
endfacet
facet normal 0 0 0
outer loop
vertex -218 198 0
vertex -218 202 202
vertex -218 202 0
endloop
endfacet
facet normal 0 0 0
outer loop
vertex 212 -198 202
vertex 218 -198 202
vertex 218 -198 0
endloop
endfacet
facet normal 0 0 0
outer loop
vertex 212 -198 202
vertex 218 -198 0
vertex 212 -198 0
endloop
endfacet
facet normal 0 0 0
outer loop
vertex 212 -202 0
vertex 218 -202 0
vertex 218 -202 202
endloop
endfacet
facet normal 0 0 0
outer loop
vertex 212 -202 0
vertex 218 -202 202
vertex 212 -202 202
endloop
endfacet
facet normal 0 0 0
outer loop
vertex 212 -198 0
vertex 218 -198 0
vertex 218 -202 0
endloop
endfacet
facet normal 0 0 0
outer loop
vertex 212 -198 0
vertex 218 -202 0
vertex 212 -202 0
endloop
endfacet
facet normal 0 0 0
outer loop
vertex 218 -198 0
vertex 218 -198 202
vertex 218 -202 202
endloop
endfacet
facet normal 0 0 0
outer loop
vertex 218 -198 0
vertex 218 -202 202
vertex 218 -202 0
endloop
endfacet
facet normal 0 0 0
outer loop
vertex 218 -198 202
vertex 212 -198 202
vertex 212 -202 202
endloop
endfacet
facet normal 0 0 0
outer loop
vertex 218 -198 202
vertex 212 -202 202
vertex 218 -202 202
endloop
endfacet
facet normal 0 0 0
outer loop
vertex 212 -198 202
vertex 212 -198 0
vertex 212 -202 0
endloop
endfacet
facet normal 0 0 0
outer loop
vertex 212 -198 202
vertex 212 -202 0
vertex 212 -202 202
endloop
endfacet
facet normal 0 0 0
outer loop
vertex 212 -138 260
vertex 218 -138 260
vertex 218 -198 200
endloop
endfacet
facet normal 0 0 0
outer loop
vertex 212 -138 260
vertex 218 -198 200
vertex 212 -198 200
endloop
endfacet
facet normal 0 0 0
outer loop
vertex 212 -202 204
vertex 218 -202 204
vertex 218 -142 264
endloop
endfacet
facet normal 0 0 0
outer loop
vertex 212 -202 204
vertex 218 -142 264
vertex 212 -142 264
endloop
endfacet
facet normal 0 0 0
outer loop
vertex 212 -198 200
vertex 218 -198 200
vertex 218 -202 204
endloop
endfacet
facet normal 0 0 0
outer loop
vertex 212 -198 200
vertex 218 -202 204
vertex 212 -202 204
endloop
endfacet
facet normal 0 0 0
outer loop
vertex 218 -198 200
vertex 218 -138 260
vertex 218 -142 264
endloop
endfacet
facet normal 0 0 0
outer loop
vertex 218 -198 200
vertex 218 -142 264
vertex 218 -202 204
endloop
endfacet
facet normal 0 0 0
outer loop
vertex 218 -138 260
vertex 212 -138 260
vertex 212 -142 264
endloop
endfacet
facet normal 0 0 0
outer loop
vertex 218 -138 260
vertex 212 -142 264
vertex 218 -142 264
endloop
endfacet
facet normal 0 0 0
outer loop
vertex 212 -138 260
vertex 212 -198 200
vertex 212 -202 204
endloop
endfacet
facet normal 0 0 0
outer loop
vertex 212 -138 260
vertex 212 -202 204
vertex 212 -142 264
endloop
endfacet
facet normal 0 0 0
outer loop
vertex 212 140 260
vertex 218 140 260
vertex 218 -140 260
endloop
endfacet
facet normal 0 0 0
outer loop
vertex 212 140 260
vertex 218 -140 260
vertex 212 -140 260
endloop
endfacet
facet normal 0 0 0
outer loop
vertex 212 -140 264
vertex 218 -140 264
vertex 218 140 264
endloop
endfacet
facet normal 0 0 0
outer loop
vertex 212 -140 264
vertex 218 140 264
vertex 212 140 264
endloop
endfacet
facet normal 0 0 0
outer loop
vertex 212 -140 260
vertex 218 -140 260
vertex 218 -140 264
endloop
endfacet
facet normal 0 0 0
outer loop
vertex 212 -140 260
vertex 218 -140 264
vertex 212 -140 264
endloop
endfacet
facet normal 0 0 0
outer loop
vertex 218 -140 260
vertex 218 140 260
vertex 218 140 264
endloop
endfacet
facet normal 0 0 0
outer loop
vertex 218 -140 260
vertex 218 140 264
vertex 218 -140 264
endloop
endfacet
facet normal 0 0 0
outer loop
vertex 218 140 260
vertex 212 140 260
vertex 212 140 264
endloop
endfacet
facet normal 0 0 0
outer loop
vertex 218 140 260
vertex 212 140 264
vertex 218 140 264
endloop
endfacet
facet normal 0 0 0
outer loop
vertex 212 140 260
vertex 212 -140 260
vertex 212 -140 264
endloop
endfacet
facet normal 0 0 0
outer loop
vertex 212 140 260
vertex 212 -140 264
vertex 212 140 264
endloop
endfacet
facet normal 0 0 0
outer loop
vertex 212 198 200
vertex 218 198 200
vertex 218 138 260
endloop
endfacet
facet normal 0 0 0
outer loop
vertex 212 198 200
vertex 218 138 260
vertex 212 138 260
endloop
endfacet
facet normal 0 0 0
outer loop
vertex 212 142 264
vertex 218 142 264
vertex 218 202 204
endloop
endfacet
facet normal 0 0 0
outer loop
vertex 212 142 264
vertex 218 202 204
vertex 212 202 204
endloop
endfacet
facet normal 0 0 0
outer loop
vertex 212 138 260
vertex 218 138 260
vertex 218 142 264
endloop
endfacet
facet normal 0 0 0
outer loop
vertex 212 138 260
vertex 218 142 264
vertex 212 142 264
endloop
endfacet
facet normal 0 0 0
outer loop
vertex 218 138 260
vertex 218 198 200
vertex 218 202 204
endloop
endfacet
facet normal 0 0 0
outer loop
vertex 218 138 260
vertex 218 202 204
vertex 218 142 264
endloop
endfacet
facet normal 0 0 0
outer loop
vertex 218 198 200
vertex 212 198 200
vertex 212 202 204
endloop
endfacet
facet normal 0 0 0
outer loop
vertex 218 198 200
vertex 212 202 204
vertex 218 202 204
endloop
endfacet
facet normal 0 0 0
outer loop
vertex 212 198 200
vertex 212 138 260
vertex 212 142 264
endloop
endfacet
facet normal 0 0 0
outer loop
vertex 212 198 200
vertex 212 142 264
vertex 212 202 204
endloop
endfacet
facet normal 0 0 0
outer loop
vertex 212 198 0
vertex 218 198 0
vertex 218 198 202
endloop
endfacet
facet normal 0 0 0
outer loop
vertex 212 198 0
vertex 218 198 202
vertex 212 198 202
endloop
endfacet
facet normal 0 0 0
outer loop
vertex 212 202 202
vertex 218 202 202
vertex 218 202 0
endloop
endfacet
facet normal 0 0 0
outer loop
vertex 212 202 202
vertex 218 202 0
vertex 212 202 0
endloop
endfacet
facet normal 0 0 0
outer loop
vertex 212 198 202
vertex 218 198 202
vertex 218 202 202
endloop
endfacet
facet normal 0 0 0
outer loop
vertex 212 198 202
vertex 218 202 202
vertex 212 202 202
endloop
endfacet
facet normal 0 0 0
outer loop
vertex 218 198 202
vertex 218 198 0
vertex 218 202 0
endloop
endfacet
facet normal 0 0 0
outer loop
vertex 218 198 202
vertex 218 202 0
vertex 218 202 202
endloop
endfacet
facet normal 0 0 0
outer loop
vertex 218 198 0
vertex 212 198 0
vertex 212 202 0
endloop
endfacet
facet normal 0 0 0
outer loop
vertex 218 198 0
vertex 212 202 0
vertex 218 202 0
endloop
endfacet
facet normal 0 0 0
outer loop
vertex 212 198 0
vertex 212 198 202
vertex 212 202 202
endloop
endfacet
facet normal 0 0 0
outer loop
vertex 212 198 0
vertex 212 202 202
vertex 212 202 0
endloop
endfacet
facet normal 0 0 0
outer loop
vertex -127 -208 115
vertex -127 -189 108
vertex -113 -189 108
endloop
endfacet
facet normal 0 0 0
outer loop
vertex -127 -208 115
vertex -113 -189 108
vertex -113 -208 115
endloop
endfacet
facet normal 0 0 0
outer loop
vertex -113 -203 128
vertex -113 -184 121
vertex -127 -184 121
endloop
endfacet
facet normal 0 0 0
outer loop
vertex -113 -203 128
vertex -127 -184 121
vertex -127 -203 128
endloop
endfacet
facet normal 0 0 0
outer loop
vertex -113 -208 115
vertex -113 -189 108
vertex -113 -184 121
endloop
endfacet
facet normal 0 0 0
outer loop
vertex -113 -208 115
vertex -113 -184 121
vertex -113 -203 128
endloop
endfacet
facet normal 0 0 0
outer loop
vertex -113 -189 108
vertex -127 -189 108
vertex -127 -184 121
endloop
endfacet
facet normal 0 0 0
outer loop
vertex -113 -189 108
vertex -127 -184 121
vertex -113 -184 121
endloop
endfacet
facet normal 0 0 0
outer loop
vertex -127 -189 108
vertex -127 -208 115
vertex -127 -203 128
endloop
endfacet
facet normal 0 0 0
outer loop
vertex -127 -189 108
vertex -127 -203 128
vertex -127 -184 121
endloop
endfacet
facet normal 0 0 0
outer loop
vertex -127 -208 115
vertex -113 -208 115
vertex -113 -203 128
endloop
endfacet
facet normal 0 0 0
outer loop
vertex -127 -208 115
vertex -113 -203 128
vertex -127 -203 128
endloop
endfacet
facet normal 0 0 0
outer loop
vertex -124 -190 111
vertex -124 -179 107
vertex -116 -179 107
endloop
endfacet
facet normal 0 0 0
outer loop
vertex -124 -190 111
vertex -116 -179 107
vertex -116 -190 111
endloop
endfacet
facet normal 0 0 0
outer loop
vertex -116 -187 119
vertex -116 -176 115
vertex -124 -176 115
endloop
endfacet
facet normal 0 0 0
outer loop
vertex -116 -187 119
vertex -124 -176 115
vertex -124 -187 119
endloop
endfacet
facet normal 0 0 0
outer loop
vertex -116 -190 111
vertex -116 -179 107
vertex -116 -176 115
endloop
endfacet
facet normal 0 0 0
outer loop
vertex -116 -190 111
vertex -116 -176 115
vertex -116 -187 119
endloop
endfacet
facet normal 0 0 0
outer loop
vertex -116 -179 107
vertex -124 -179 107
vertex -124 -176 115
endloop
endfacet
facet normal 0 0 0
outer loop
vertex -116 -179 107
vertex -124 -176 115
vertex -116 -176 115
endloop
endfacet
facet normal 0 0 0
outer loop
vertex -124 -179 107
vertex -124 -190 111
vertex -124 -187 119
endloop
endfacet
facet normal 0 0 0
outer loop
vertex -124 -179 107
vertex -124 -187 119
vertex -124 -176 115
endloop
endfacet
facet normal 0 0 0
outer loop
vertex -124 -190 111
vertex -116 -190 111
vertex -116 -187 119
endloop
endfacet
facet normal 0 0 0
outer loop
vertex -124 -190 111
vertex -116 -187 119
vertex -124 -187 119
endloop
endfacet
facet normal 0 0 0
outer loop
vertex -120 -177 112
vertex -90 -88 51
vertex -120 -177 109
endloop
endfacet
facet normal 0 0 0
outer loop
vertex -120 -177 112
vertex -150 -88 51
vertex -120 -177 109
endloop
endfacet
facet normal 0 0 0
outer loop
vertex -120 -177 112
vertex -150 -71 96
vertex -120 -177 109
endloop
endfacet
facet normal 0 0 0
outer loop
vertex -120 -177 112
vertex -90 -71 96
vertex -120 -177 109
endloop
endfacet
facet normal 0 0 0
outer loop
vertex -113 208 115
vertex -113 189 108
vertex -127 189 108
endloop
endfacet
facet normal 0 0 0
outer loop
vertex -113 208 115
vertex -127 189 108
vertex -127 208 115
endloop
endfacet
facet normal 0 0 0
outer loop
vertex -127 203 128
vertex -127 184 121
vertex -113 184 121
endloop
endfacet
facet normal 0 0 0
outer loop
vertex -127 203 128
vertex -113 184 121
vertex -113 203 128
endloop
endfacet
facet normal 0 0 0
outer loop
vertex -127 208 115
vertex -127 189 108
vertex -127 184 121
endloop
endfacet
facet normal 0 0 0
outer loop
vertex -127 208 115
vertex -127 184 121
vertex -127 203 128
endloop
endfacet
facet normal 0 0 0
outer loop
vertex -127 189 108
vertex -113 189 108
vertex -113 184 121
endloop
endfacet
facet normal 0 0 0
outer loop
vertex -127 189 108
vertex -113 184 121
vertex -127 184 121
endloop
endfacet
facet normal 0 0 0
outer loop
vertex -113 189 108
vertex -113 208 115
vertex -113 203 128
endloop
endfacet
facet normal 0 0 0
outer loop
vertex -113 189 108
vertex -113 203 128
vertex -113 184 121
endloop
endfacet
facet normal 0 0 0
outer loop
vertex -113 208 115
vertex -127 208 115
vertex -127 203 128
endloop
endfacet
facet normal 0 0 0
outer loop
vertex -113 208 115
vertex -127 203 128
vertex -113 203 128
endloop
endfacet
facet normal 0 0 0
outer loop
vertex -116 190 111
vertex -116 179 107
vertex -124 179 107
endloop
endfacet
facet normal 0 0 0
outer loop
vertex -116 190 111
vertex -124 179 107
vertex -124 190 111
endloop
endfacet
facet normal 0 0 0
outer loop
vertex -124 187 119
vertex -124 176 115
vertex -116 176 115
endloop
endfacet
facet normal 0 0 0
outer loop
vertex -124 187 119
vertex -116 176 115
vertex -116 187 119
endloop
endfacet
facet normal 0 0 0
outer loop
vertex -124 190 111
vertex -124 179 107
vertex -124 176 115
endloop
endfacet
facet normal 0 0 0
outer loop
vertex -124 190 111
vertex -124 176 115
vertex -124 187 119
endloop
endfacet
facet normal 0 0 0
outer loop
vertex -124 179 107
vertex -116 179 107
vertex -116 176 115
endloop
endfacet
facet normal 0 0 0
outer loop
vertex -124 179 107
vertex -116 176 115
vertex -124 176 115
endloop
endfacet
facet normal 0 0 0
outer loop
vertex -116 179 107
vertex -116 190 111
vertex -116 187 119
endloop
endfacet
facet normal 0 0 0
outer loop
vertex -116 179 107
vertex -116 187 119
vertex -116 176 115
endloop
endfacet
facet normal 0 0 0
outer loop
vertex -116 190 111
vertex -124 190 111
vertex -124 187 119
endloop
endfacet
facet normal 0 0 0
outer loop
vertex -116 190 111
vertex -124 187 119
vertex -116 187 119
endloop
endfacet
facet normal 0 0 0
outer loop
vertex -120 177 112
vertex -150 88 51
vertex -120 177 109
endloop
endfacet
facet normal 0 0 0
outer loop
vertex -120 177 112
vertex -90 88 51
vertex -120 177 109
endloop
endfacet
facet normal 0 0 0
outer loop
vertex -120 177 112
vertex -90 71 96
vertex -120 177 109
endloop
endfacet
facet normal 0 0 0
outer loop
vertex -120 177 112
vertex -150 71 96
vertex -120 177 109
endloop
endfacet
facet normal 0 0 0
outer loop
vertex 113 -208 115
vertex 113 -189 108
vertex 127 -189 108
endloop
endfacet
facet normal 0 0 0
outer loop
vertex 113 -208 115
vertex 127 -189 108
vertex 127 -208 115
endloop
endfacet
facet normal 0 0 0
outer loop
vertex 127 -203 128
vertex 127 -184 121
vertex 113 -184 121
endloop
endfacet
facet normal 0 0 0
outer loop
vertex 127 -203 128
vertex 113 -184 121
vertex 113 -203 128
endloop
endfacet
facet normal 0 0 0
outer loop
vertex 127 -208 115
vertex 127 -189 108
vertex 127 -184 121
endloop
endfacet
facet normal 0 0 0
outer loop
vertex 127 -208 115
vertex 127 -184 121
vertex 127 -203 128
endloop
endfacet
facet normal 0 0 0
outer loop
vertex 127 -189 108
vertex 113 -189 108
vertex 113 -184 121
endloop
endfacet
facet normal 0 0 0
outer loop
vertex 127 -189 108
vertex 113 -184 121
vertex 127 -184 121
endloop
endfacet
facet normal 0 0 0
outer loop
vertex 113 -189 108
vertex 113 -208 115
vertex 113 -203 128
endloop
endfacet
facet normal 0 0 0
outer loop
vertex 113 -189 108
vertex 113 -203 128
vertex 113 -184 121
endloop
endfacet
facet normal 0 0 0
outer loop
vertex 113 -208 115
vertex 127 -208 115
vertex 127 -203 128
endloop
endfacet
facet normal 0 0 0
outer loop
vertex 113 -208 115
vertex 127 -203 128
vertex 113 -203 128
endloop
endfacet
facet normal 0 0 0
outer loop
vertex 116 -190 111
vertex 116 -179 107
vertex 124 -179 107
endloop
endfacet
facet normal 0 0 0
outer loop
vertex 116 -190 111
vertex 124 -179 107
vertex 124 -190 111
endloop
endfacet
facet normal 0 0 0
outer loop
vertex 124 -187 119
vertex 124 -176 115
vertex 116 -176 115
endloop
endfacet
facet normal 0 0 0
outer loop
vertex 124 -187 119
vertex 116 -176 115
vertex 116 -187 119
endloop
endfacet
facet normal 0 0 0
outer loop
vertex 124 -190 111
vertex 124 -179 107
vertex 124 -176 115
endloop
endfacet
facet normal 0 0 0
outer loop
vertex 124 -190 111
vertex 124 -176 115
vertex 124 -187 119
endloop
endfacet
facet normal 0 0 0
outer loop
vertex 124 -179 107
vertex 116 -179 107
vertex 116 -176 115
endloop
endfacet
facet normal 0 0 0
outer loop
vertex 124 -179 107
vertex 116 -176 115
vertex 124 -176 115
endloop
endfacet
facet normal 0 0 0
outer loop
vertex 116 -179 107
vertex 116 -190 111
vertex 116 -187 119
endloop
endfacet
facet normal 0 0 0
outer loop
vertex 116 -179 107
vertex 116 -187 119
vertex 116 -176 115
endloop
endfacet
facet normal 0 0 0
outer loop
vertex 116 -190 111
vertex 124 -190 111
vertex 124 -187 119
endloop
endfacet
facet normal 0 0 0
outer loop
vertex 116 -190 111
vertex 124 -187 119
vertex 116 -187 119
endloop
endfacet
facet normal 0 0 0
outer loop
vertex 120 -177 112
vertex 150 -88 51
vertex 120 -177 109
endloop
endfacet
facet normal 0 0 0
outer loop
vertex 120 -177 112
vertex 90 -88 51
vertex 120 -177 109
endloop
endfacet
facet normal 0 0 0
outer loop
vertex 120 -177 112
vertex 90 -71 96
vertex 120 -177 109
endloop
endfacet
facet normal 0 0 0
outer loop
vertex 120 -177 112
vertex 150 -71 96
vertex 120 -177 109
endloop
endfacet
facet normal 0 0 0
outer loop
vertex 127 208 115
vertex 127 189 108
vertex 113 189 108
endloop
endfacet
facet normal 0 0 0
outer loop
vertex 127 208 115
vertex 113 189 108
vertex 113 208 115
endloop
endfacet
facet normal 0 0 0
outer loop
vertex 113 203 128
vertex 113 184 121
vertex 127 184 121
endloop
endfacet
facet normal 0 0 0
outer loop
vertex 113 203 128
vertex 127 184 121
vertex 127 203 128
endloop
endfacet
facet normal 0 0 0
outer loop
vertex 113 208 115
vertex 113 189 108
vertex 113 184 121
endloop
endfacet
facet normal 0 0 0
outer loop
vertex 113 208 115
vertex 113 184 121
vertex 113 203 128
endloop
endfacet
facet normal 0 0 0
outer loop
vertex 113 189 108
vertex 127 189 108
vertex 127 184 121
endloop
endfacet
facet normal 0 0 0
outer loop
vertex 113 189 108
vertex 127 184 121
vertex 113 184 121
endloop
endfacet
facet normal 0 0 0
outer loop
vertex 127 189 108
vertex 127 208 115
vertex 127 203 128
endloop
endfacet
facet normal 0 0 0
outer loop
vertex 127 189 108
vertex 127 203 128
vertex 127 184 121
endloop
endfacet
facet normal 0 0 0
outer loop
vertex 127 208 115
vertex 113 208 115
vertex 113 203 128
endloop
endfacet
facet normal 0 0 0
outer loop
vertex 127 208 115
vertex 113 203 128
vertex 127 203 128
endloop
endfacet
facet normal 0 0 0
outer loop
vertex 124 190 111
vertex 124 179 107
vertex 116 179 107
endloop
endfacet
facet normal 0 0 0
outer loop
vertex 124 190 111
vertex 116 179 107
vertex 116 190 111
endloop
endfacet
facet normal 0 0 0
outer loop
vertex 116 187 119
vertex 116 176 115
vertex 124 176 115
endloop
endfacet
facet normal 0 0 0
outer loop
vertex 116 187 119
vertex 124 176 115
vertex 124 187 119
endloop
endfacet
facet normal 0 0 0
outer loop
vertex 116 190 111
vertex 116 179 107
vertex 116 176 115
endloop
endfacet
facet normal 0 0 0
outer loop
vertex 116 190 111
vertex 116 176 115
vertex 116 187 119
endloop
endfacet
facet normal 0 0 0
outer loop
vertex 116 179 107
vertex 124 179 107
vertex 124 176 115
endloop
endfacet
facet normal 0 0 0
outer loop
vertex 116 179 107
vertex 124 176 115
vertex 116 176 115
endloop
endfacet
facet normal 0 0 0
outer loop
vertex 124 179 107
vertex 124 190 111
vertex 124 187 119
endloop
endfacet
facet normal 0 0 0
outer loop
vertex 124 179 107
vertex 124 187 119
vertex 124 176 115
endloop
endfacet
facet normal 0 0 0
outer loop
vertex 124 190 111
vertex 116 190 111
vertex 116 187 119
endloop
endfacet
facet normal 0 0 0
outer loop
vertex 124 190 111
vertex 116 187 119
vertex 124 187 119
endloop
endfacet
facet normal 0 0 0
outer loop
vertex 120 177 112
vertex 90 88 51
vertex 120 177 109
endloop
endfacet
facet normal 0 0 0
outer loop
vertex 120 177 112
vertex 150 88 51
vertex 120 177 109
endloop
endfacet
facet normal 0 0 0
outer loop
vertex 120 177 112
vertex 150 71 96
vertex 120 177 109
endloop
endfacet
facet normal 0 0 0
outer loop
vertex 120 177 112
vertex 90 71 96
vertex 120 177 109
endloop
endfacet
facet normal 0 0 0
outer loop
vertex -127 -7 266
vertex -127 -7 246
vertex -113 -7 246
endloop
endfacet
facet normal 0 0 0
outer loop
vertex -127 -7 266
vertex -113 -7 246
vertex -113 -7 266
endloop
endfacet
facet normal 0 0 0
outer loop
vertex -113 7 266
vertex -113 7 246
vertex -127 7 246
endloop
endfacet
facet normal 0 0 0
outer loop
vertex -113 7 266
vertex -127 7 246
vertex -127 7 266
endloop
endfacet
facet normal 0 0 0
outer loop
vertex -113 -7 266
vertex -113 -7 246
vertex -113 7 246
endloop
endfacet
facet normal 0 0 0
outer loop
vertex -113 -7 266
vertex -113 7 246
vertex -113 7 266
endloop
endfacet
facet normal 0 0 0
outer loop
vertex -113 -7 246
vertex -127 -7 246
vertex -127 7 246
endloop
endfacet
facet normal 0 0 0
outer loop
vertex -113 -7 246
vertex -127 7 246
vertex -113 7 246
endloop
endfacet
facet normal 0 0 0
outer loop
vertex -127 -7 246
vertex -127 -7 266
vertex -127 7 266
endloop
endfacet
facet normal 0 0 0
outer loop
vertex -127 -7 246
vertex -127 7 266
vertex -127 7 246
endloop
endfacet
facet normal 0 0 0
outer loop
vertex -127 -7 266
vertex -113 -7 266
vertex -113 7 266
endloop
endfacet
facet normal 0 0 0
outer loop
vertex -127 -7 266
vertex -113 7 266
vertex -127 7 266
endloop
endfacet
facet normal 0 0 0
outer loop
vertex -124 -4 248
vertex -124 -4 236
vertex -116 -4 236
endloop
endfacet
facet normal 0 0 0
outer loop
vertex -124 -4 248
vertex -116 -4 236
vertex -116 -4 248
endloop
endfacet
facet normal 0 0 0
outer loop
vertex -116 4 248
vertex -116 4 236
vertex -124 4 236
endloop
endfacet
facet normal 0 0 0
outer loop
vertex -116 4 248
vertex -124 4 236
vertex -124 4 248
endloop
endfacet
facet normal 0 0 0
outer loop
vertex -116 -4 248
vertex -116 -4 236
vertex -116 4 236
endloop
endfacet
facet normal 0 0 0
outer loop
vertex -116 -4 248
vertex -116 4 236
vertex -116 4 248
endloop
endfacet
facet normal 0 0 0
outer loop
vertex -116 -4 236
vertex -124 -4 236
vertex -124 4 236
endloop
endfacet
facet normal 0 0 0
outer loop
vertex -116 -4 236
vertex -124 4 236
vertex -116 4 236
endloop
endfacet
facet normal 0 0 0
outer loop
vertex -124 -4 236
vertex -124 -4 248
vertex -124 4 248
endloop
endfacet
facet normal 0 0 0
outer loop
vertex -124 -4 236
vertex -124 4 248
vertex -124 4 236
endloop
endfacet
facet normal 0 0 0
outer loop
vertex -124 -4 248
vertex -116 -4 248
vertex -116 4 248
endloop
endfacet
facet normal 0 0 0
outer loop
vertex -124 -4 248
vertex -116 4 248
vertex -124 4 248
endloop
endfacet
facet normal 0 0 0
outer loop
vertex -120 0 238
vertex -90 -24 131
vertex -120 0 234
endloop
endfacet
facet normal 0 0 0
outer loop
vertex -120 0 238
vertex -150 -24 131
vertex -120 0 234
endloop
endfacet
facet normal 0 0 0
outer loop
vertex -120 0 238
vertex -150 24 131
vertex -120 0 234
endloop
endfacet
facet normal 0 0 0
outer loop
vertex -120 0 238
vertex -90 24 131
vertex -120 0 234
endloop
endfacet
facet normal 0 0 0
outer loop
vertex 103 -7 266
vertex 103 -7 246
vertex 117 -7 246
endloop
endfacet
facet normal 0 0 0
outer loop
vertex 103 -7 266
vertex 117 -7 246
vertex 117 -7 266
endloop
endfacet
facet normal 0 0 0
outer loop
vertex 117 7 266
vertex 117 7 246
vertex 103 7 246
endloop
endfacet
facet normal 0 0 0
outer loop
vertex 117 7 266
vertex 103 7 246
vertex 103 7 266
endloop
endfacet
facet normal 0 0 0
outer loop
vertex 117 -7 266
vertex 117 -7 246
vertex 117 7 246
endloop
endfacet
facet normal 0 0 0
outer loop
vertex 117 -7 266
vertex 117 7 246
vertex 117 7 266
endloop
endfacet
facet normal 0 0 0
outer loop
vertex 117 -7 246
vertex 103 -7 246
vertex 103 7 246
endloop
endfacet
facet normal 0 0 0
outer loop
vertex 117 -7 246
vertex 103 7 246
vertex 117 7 246
endloop
endfacet
facet normal 0 0 0
outer loop
vertex 103 -7 246
vertex 103 -7 266
vertex 103 7 266
endloop
endfacet
facet normal 0 0 0
outer loop
vertex 103 -7 246
vertex 103 7 266
vertex 103 7 246
endloop
endfacet
facet normal 0 0 0
outer loop
vertex 103 -7 266
vertex 117 -7 266
vertex 117 7 266
endloop
endfacet
facet normal 0 0 0
outer loop
vertex 103 -7 266
vertex 117 7 266
vertex 103 7 266
endloop
endfacet
facet normal 0 0 0
outer loop
vertex 106 -4 248
vertex 106 -4 236
vertex 114 -4 236
endloop
endfacet
facet normal 0 0 0
outer loop
vertex 106 -4 248
vertex 114 -4 236
vertex 114 -4 248
endloop
endfacet
facet normal 0 0 0
outer loop
vertex 114 4 248
vertex 114 4 236
vertex 106 4 236
endloop
endfacet
facet normal 0 0 0
outer loop
vertex 114 4 248
vertex 106 4 236
vertex 106 4 248
endloop
endfacet
facet normal 0 0 0
outer loop
vertex 114 -4 248
vertex 114 -4 236
vertex 114 4 236
endloop
endfacet
facet normal 0 0 0
outer loop
vertex 114 -4 248
vertex 114 4 236
vertex 114 4 248
endloop
endfacet
facet normal 0 0 0
outer loop
vertex 114 -4 236
vertex 106 -4 236
vertex 106 4 236
endloop
endfacet
facet normal 0 0 0
outer loop
vertex 114 -4 236
vertex 106 4 236
vertex 114 4 236
endloop
endfacet
facet normal 0 0 0
outer loop
vertex 106 -4 236
vertex 106 -4 248
vertex 106 4 248
endloop
endfacet
facet normal 0 0 0
outer loop
vertex 106 -4 236
vertex 106 4 248
vertex 106 4 236
endloop
endfacet
facet normal 0 0 0
outer loop
vertex 106 -4 248
vertex 114 -4 248
vertex 114 4 248
endloop
endfacet
facet normal 0 0 0
outer loop
vertex 106 -4 248
vertex 114 4 248
vertex 106 4 248
endloop
endfacet
facet normal 0 0 0
outer loop
vertex 110 0 238
vertex 140 -24 131
vertex 110 0 234
endloop
endfacet
facet normal 0 0 0
outer loop
vertex 110 0 238
vertex 80 -24 131
vertex 110 0 234
endloop
endfacet
facet normal 0 0 0
outer loop
vertex 110 0 238
vertex 80 24 131
vertex 110 0 234
endloop
endfacet
facet normal 0 0 0
outer loop
vertex 110 0 238
vertex 140 24 131
vertex 110 0 234
endloop
endfacet
endsolid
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
e=\left|I-\operatorname{med}_{41}(I)\right|,\qquad G_{0{,}8}*e\;>\;\max\!\big(10,\;5\times1{,}4826\cdot\operatorname{med}(e)+3\big)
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
\hat\sigma=\frac{1{,}4826}{\sqrt{20}}\,\operatorname{med}\left|\nabla^2 G\right|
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

L'examen se fait sur des photos **jamais apprises**, et qui n'ont pas servi à régler l'IA. Ses chiffres sont livrés avec elle, dans [`depart-photos.json`](station/modele/depart-photos.json).

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="docs/graph-examen-sombre.svg">
  <img src="docs/graph-examen.svg" alt="Part des défauts trouvés : plaques peintes 88 %, téléphones 80 %, tôles abîmées 71 %, voitures abîmées 54 %, avions 49 %">
</picture>

```math
\text{rappel}=\frac{\text{défauts trouvés}}{\text{défauts notés}},\qquad \text{précision}=\frac{\text{défauts trouvés}}{\text{défauts trouvés}+\text{carrés en trop}}
```

| Photos | Défauts trouvés | Carrés en trop | Rappel | Précision |
|---|---|---|---|---|
| Petits défauts sur plaques peintes, 64 photos | **138 sur 156** | 1 | 88 % | 99 % |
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

`VisioCaisse.exe` installe tout en un seul double-clic, sans internet et sans droits d'administrateur. Son code source est dans [`executable/`](executable/). Le paquet complet pèse environ 540 Mo : il est trop lourd pour ce dépôt.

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
docs/                 les images de cette page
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
