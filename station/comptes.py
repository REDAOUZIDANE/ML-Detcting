"""Comptes personnels. Les mots de passe ne sont jamais écrits, seulement leur empreinte scrypt.
Mot de passe oublié : python comptes.py motdepasse NOM"""
import hashlib, hmac, re, secrets, sys, time
from base import Refus, maintenant

ROLES = {"utilisateur": 1, "admin": 2}  # l'utilisateur regarde, l'admin commande et modifie
DUREE = 12 * 3600  # une session dure 12 heures
ESSAIS, BLOCAGE = 5, 60

def _calcul(mdp, sel):
    return hashlib.scrypt(mdp.encode(), salt=sel, n=2**15, r=8, p=1, maxmem=2**26)

def empreinte(mdp):
    if not isinstance(mdp, str) or not 8 <= len(mdp) <= 128:
        raise Refus("Mot de passe : 8 caractères au minimum")
    sel = secrets.token_bytes(16)
    return sel.hex() + ":" + _calcul(mdp, sel).hex()

def correct(mdp, secret):
    sel, h = secret.split(":")
    return hmac.compare_digest(_calcul(mdp[:128], bytes.fromhex(sel)), bytes.fromhex(h))

class Comptes:
    def __init__(self, base):
        self.b, self.rates = base, {}
        self.leurre = empreinte(secrets.token_hex(8))  # même temps de réponse si le nom n'existe pas

    def vide(self):
        return self.b.un("SELECT 1 x FROM comptes") is None

    def creer(self, nom, role, mdp, premier=False):
        nom = nom.strip().lower()
        if not re.fullmatch(r"[a-z0-9][a-z0-9.@_+-]{1,59}", nom):
            raise Refus("Email ou nom : 2 à 60 lettres sans accent, chiffres, points ou tirets")
        if role not in ROLES:
            raise Refus("Rôle inconnu")
        s = empreinte(mdp)
        with self.b.verrou:
            if premier and not self.vide():
                raise Refus("Le premier compte existe déjà")
            if self.b.un("SELECT 1 x FROM comptes WHERE nom=?", nom):
                raise Refus("Ce nom existe déjà")
            self.b.ecrire(("INSERT INTO comptes (nom, role, secret, cree) VALUES (?,?,?,?)", (nom, role, s, maintenant())))

    def modifier(self, nom, role=None, mdp=None, actif=None):
        with self.b.verrou:
            c = self.b.un("SELECT * FROM comptes WHERE nom=?", nom)
            if not c:
                raise Refus("Compte inconnu")
            role, actif = role or c["role"], c["actif"] if actif is None else int(actif)
            if role not in ROLES:
                raise Refus("Rôle inconnu")
            if c["role"] == "admin" and c["actif"] and (role != "admin" or not actif) and len(self.b.lire("SELECT 1 FROM comptes WHERE role='admin' AND actif=1")) < 2:
                raise Refus("Il faut garder au moins un compte admin")
            self.b.ecrire(("UPDATE comptes SET role=?, actif=?, secret=? WHERE nom=?", (role, actif, empreinte(mdp) if mdp else c["secret"], nom)),
                          ("DELETE FROM sessions WHERE nom=?", (nom,)))

    def entrer(self, nom, mdp):
        nom = nom.strip().lower()[:60]; n, t = self.rates.get(nom, (0, 0))
        if n >= ESSAIS and time.time() - t < BLOCAGE:
            raise Refus(f"Trop d'essais : attendre {int(BLOCAGE - time.time() + t) + 1} secondes")
        c = self.b.un("SELECT * FROM comptes WHERE nom=? AND actif=1", nom)
        if not correct(mdp, c["secret"] if c else self.leurre) or not c:
            if len(self.rates) > 1000: self.rates.clear()
            self.rates[nom] = (1 if n >= ESSAIS else n + 1, time.time())
            raise Refus("Email ou mot de passe incorrect")
        self.rates.pop(nom, None); j = secrets.token_urlsafe(32)
        self.b.ecrire(("INSERT INTO sessions VALUES (?,?,?)", (self._hache(j), nom, time.time() + DUREE)))
        return j

    @staticmethod
    def _hache(j):
        return hashlib.sha256(j.encode()).hexdigest()

    def qui(self, jeton):
        return self.b.un("SELECT c.nom, c.role FROM sessions s JOIN comptes c ON c.nom=s.nom WHERE s.jeton=? AND s.expire>? AND c.actif=1", self._hache(jeton or ""), time.time())

    def sortir(self, jeton):
        self.b.ecrire(("DELETE FROM sessions WHERE jeton=?", (self._hache(jeton or ""),)))

    def liste(self):
        return self.b.lire("SELECT nom, role, actif, cree FROM comptes ORDER BY nom")

if __name__ == "__main__":
    from getpass import getpass
    from base import Base
    if len(sys.argv) != 3 or sys.argv[1] != "motdepasse":
        sys.exit(__doc__)
    try:
        Comptes(Base()).modifier(sys.argv[2].lower(), mdp=getpass("Nouveau mot de passe : "), actif=True); print("Mot de passe changé")
    except Refus as e:
        sys.exit(str(e))
