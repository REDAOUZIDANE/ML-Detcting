"""La vidéo d'essai : à sa vraie vitesse, en boucle, et une erreur claire si elle manque."""
import time, unittest
from pathlib import Path
from unittest import mock
from tests.outils import TEMP
import cv2, numpy as np
import base as B, camera as C

class Video(unittest.TestCase):
    def setUp(self):
        self.f = TEMP / "petite.mp4"; w = cv2.VideoWriter(str(self.f), cv2.VideoWriter_fourcc(*"mp4v"), 25, (320, 180))
        for k in range(50): w.write(np.full((180, 320, 3), 5 * k, np.uint8))  # deux secondes, de plus en plus claires
        w.release(); self.s = C.Simulation(); self.p = [mock.patch.object(C, "ESSAI", self.f), mock.patch.dict(B.CONFIG, simulation_video=True)]; [p.start() for p in self.p]
        self.addCleanup(lambda: (self.s.fermer(), [p.stop() for p in self.p]))

    def test_vitesse_et_boucle(self):
        t, l = time.time(), []
        while time.time() - t < 1.5: l.append(self.s.image().mean())
        self.assertAlmostEqual(l[-1] / 5 / 25, 1.5, delta=.35); self.assertTrue(all(b >= a - 2 for a, b in zip(l, l[1:]))); n = self.s.numero
        while time.time() - t < 2.6: i = self.s.image()
        self.assertEqual(self.s.numero, n + 1); self.assertLess(i.mean(), 120)  # elle est repartie du début

    def test_absente(self):
        with mock.patch.object(C, "ESSAI", Path(TEMP) / "rien.mp4"), self.assertRaises(C.ErreurCamera): self.s.image()
        self.assertEqual(self.s.image().shape, (180, 320, 3))  # la vidéo revient : la station repart

    def test_livree(self):
        for p in self.p: p.stop()
        self.p = []; c = cv2.VideoCapture(str(C.ESSAI)); self.assertTrue(c.isOpened()); self.assertGreater(c.get(cv2.CAP_PROP_FRAME_COUNT), 500); c.release()

if __name__ == "__main__": unittest.main()
