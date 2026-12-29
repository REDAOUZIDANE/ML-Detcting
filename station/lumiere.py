"""Lumière : la page /lumiere en plein écran sur l'écran LG de 86 pouces.
La page dit ce qu'elle affiche vraiment : on ne photographie jamais avec la mauvaise lumière."""
import threading, time

MODES = ("blanc", "bandes", "noir")

class ErreurLumiere(Exception):
    pass

class Lumiere:
    def __init__(self):
        self.mode, self.affiche, self.vu, self.c = "noir", "", 0.0, threading.Condition()

    @property
    def ouverte(self):
        return time.time() - self.vu < 3

    def signaler(self, affiche):
        """Appelé par la page plusieurs fois par seconde."""
        with self.c:
            self.affiche, self.vu = affiche if affiche in MODES else "", time.time(); self.c.notify_all()
            return self.mode

    def demander(self, mode):
        with self.c:
            self.mode = mode; self.affiche = ""

    def allumer(self, mode, stabiliser, verifier=lambda: None, delai=5):
        """Change la lumière, attend que l'écran le confirme, puis qu'elle soit stable."""
        self.demander(mode); fin = time.time() + delai
        with self.c:
            while self.affiche != mode:
                verifier()
                if time.time() > fin:
                    raise ErreurLumiere("La lumière ne répond pas : ouvrir la page Lumière sur l'écran LG, puis F11")
                self.c.wait(.2)
        fin = time.time() + stabiliser
        while time.time() < fin:
            verifier(); time.sleep(.05)
