"""Le vrai pilote pypylon avec la caméra ÉMULÉE de Basler : pas une vraie caméra."""
import os, unittest
from unittest import mock
os.environ["PYLON_CAMEMU"] = "1"
from tests.outils import nettoyer
import base as B, camera as C

class Emulee(unittest.TestCase):
    def test_photo_et_liberation(self):
        self.addCleanup(nettoyer)
        with mock.patch.dict(B.CONFIG, camera="basler", camera_id=""):
            c = C.Camera(); g = c.photo(); self.assertEqual(g.ndim, 2); self.assertTrue(c.identite().startswith("basler-")); c.fermer()
            d = C.Camera(); self.assertEqual(d.photo().shape, g.shape); d.fermer()  # la première l'a bien libérée
        with mock.patch.dict(B.CONFIG, camera="basler", camera_id="absente"):
            self.assertRaisesRegex(C.ErreurCamera, "vérifier le câble", c.photo, 1)

if __name__ == "__main__":
    unittest.main()
