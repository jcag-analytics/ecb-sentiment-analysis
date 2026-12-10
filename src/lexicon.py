"""Téléchargement et contrôle du dictionnaire Loughran-McDonald (étape S2).

Source officielle : https://sraf.nd.edu/loughranmcdonald-master-dictionary/
(« Updated: March, 2026 » ; fichier Loughran-McDonald_MasterDictionary_1993-2025.csv,
hébergé sur Google Drive, identifiant 1iq2RUf8qGFEAk1g8wQntP3habOnR3fXF).
Le guide (l.258) cite la version 1993-2021 « ou version postérieure disponible » : on retient
la plus récente (hypothèse H2 du prompt méta).
Le fichier n'est pas versionné dans le dépôt (usage académique, redistribution non prévue) :
il est téléchargé, puis son SHA256 est comparé à data/lexicons/LM.sha256.
"""
import hashlib
import os

import requests

LM_CSV = "data/lexicons/Loughran-McDonald_MasterDictionary_1993-2025.csv"
LM_SHA_FILE = "data/lexicons/LM.sha256"
DRIVE_ID = "1iq2RUf8qGFEAk1g8wQntP3habOnR3fXF"  # src: https://sraf.nd.edu/loughranmcdonald-master-dictionary/
URL = f"https://drive.usercontent.google.com/download?id={DRIVE_ID}&export=download&confirm=t"


def sha256(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for b in iter(lambda: f.read(1 << 20), b""):
            h.update(b)
    return h.hexdigest()


def ensure_lexicon():
    """Télécharge le dictionnaire s'il manque et vérifie son empreinte SHA256."""
    if not os.path.exists(LM_CSV):
        r = requests.get(URL, timeout=180)
        r.raise_for_status()
        if not r.content.startswith(b"Word,"):
            raise RuntimeError("Téléchargement LM refusé par Google Drive (quota ?) : réessayer plus tard "
                               "ou déposer le CSV à la main dans data/lexicons/.")
        os.makedirs(os.path.dirname(LM_CSV), exist_ok=True)
        with open(LM_CSV, "wb") as f:
            f.write(r.content)
    expected = open(LM_SHA_FILE).read().split()[0]
    got = sha256(LM_CSV)
    if got != expected:
        raise RuntimeError(f"SHA256 du dictionnaire LM inattendu : {got} (attendu {expected}). "
                           "Le fichier publié a changé : mettre à jour LM.sha256 et le mémo.")
    return LM_CSV


if __name__ == "__main__":
    print(ensure_lexicon(), "OK")
