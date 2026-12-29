"""Un serveur sans carte graphique : OpenVINO (Intel, gratuit) calcule la partie lourde de l'IA sur le processeur, deux fois plus vite, avec les mêmes réponses.
Il marche sur les processeurs Intel et AMD. Sans lui, PyTorch fait tout : la station marche quand même, plus lentement."""
import os
from collections import OrderedDict
import numpy as np
os.environ["OPENVINO_TELEMETRY_OPTOUT"] = "1"  # OpenVINO n'envoie aucune statistique : rien ne sort de l'usine

def accelerer(m):
    """Remplace dans l'IA les calculs lourds. Rend l'IA inchangée si OpenVINO est absent ou ne sait pas la lire."""
    try: return _accelerer(m)
    except Exception: return m

def _accelerer(m):
    import openvino as ov, torch
    from torch.export import Dim, export
    M = torch.nn.Module; rendu = lambda r, k: torch.from_numpy(np.array(r[k])); libre = Dim.AUTO
    class Corps(M):  # tout ce qui regarde l'image entière
        def __init__(s): super().__init__(); s.corps, s.tete = m.backbone, m.rpn.head
        def forward(s, x): f = list(s.corps(x).values()); a, b = s.tete(f); return (*f, *a, *b)
    class Boites(M):  # ce qui nomme chaque zone
        def __init__(s): super().__init__(); s.tete, s.fin = m.roi_heads.box_head, m.roi_heads.box_predictor
        def forward(s, x): return s.fin(s.tete(x))
    def compiler(x, exemple, formes):
        with torch.no_grad(): return ov.Core().compile_model(ov.convert_model(export(x.eval(), (exemple,), dynamic_shapes=dict(x=formes), strict=False)), "CPU", {"PERFORMANCE_HINT": "LATENCY"})
    corps, boites = compiler(Corps(), torch.rand(2, 3, 256, 320), {0: libre, 2: libre, 3: libre}), compiler(Boites(), torch.rand(4, 256, 7, 7), {0: libre}); n = len(corps.outputs) // 3; vus = []
    class Dos(M):
        def forward(s, x): r = corps(x.contiguous().numpy()); r = [rendu(r, k) for k in range(3 * n)]; vus[:] = r[n:2 * n], r[2 * n:]; return OrderedDict(zip(("0", "1", "pool"), r))
    class Zones(M):
        def forward(s, f): return vus[0], vus[1]
    class Noms(M):
        def forward(s, x): r = boites(x.contiguous().numpy()); return rendu(r, 0), rendu(r, 1)
    canaux, m.tete = m.backbone.out_channels, m.roi_heads.box_head; m.backbone, m.rpn.head, m.roi_heads.box_head, m.roi_heads.box_predictor = Dos(), Zones(), torch.nn.Identity(), Noms(); m.backbone.out_channels = canaux; m.rapide = True; return m.eval()
