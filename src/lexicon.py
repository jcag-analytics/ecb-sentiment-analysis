"""Téléchargement et contrôle du dictionnaire Loughran-McDonald (étape S2).

Source officielle : https://sraf.nd.edu/loughranmcdonald-master-dictionary/
(« Updated: March, 2026 » ; fichier Loughran-McDonald_MasterDictionary_1993-2025.csv,
hébergé sur Google Drive, identifiant 1iq2RUf8qGFEAk1g8wQntP3habOnR3fXF).
Le guide (l.258) cite la version 1993-2021 « ou version postérieure disponible » : on retient
la plus récente (hypothèse H2 du prompt méta).
Repli : si Google Drive refuse le CSV (quota de téléchargement), on exporte en CSV la version XLSX
officielle liée sur la même page (Google Sheets 1P3KtWuDyQT2Eu_VwTU3D2sEeQxR9dWCS). Les octets diffèrent,
donc le contrôle porte alors sur l'empreinte des trois listes utilisées (Positive, Negative, Uncertainty),
identique pour les deux fichiers (data/lexicons/LM.lists.sha256).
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
SHEET_URL = "https://docs.google.com/spreadsheets/d/1P3KtWuDyQT2Eu_VwTU3D2sEeQxR9dWCS/export?format=csv"  # src: même page SRAF (lien XLSX)
LISTS_SHA_FILE = "data/lexicons/LM.lists.sha256"


def sha256(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for b in iter(lambda: f.read(1 << 20), b""):
            h.update(b)
    return h.hexdigest()


def lists_sha256(path):
    """Empreinte des listes Positive / Negative / Uncertainty (mots en minuscules, triés)."""
    import pandas as pd
    lm = pd.read_csv(path, keep_default_na=False, low_memory=False)
    parts = []
    for tag, col in (("P", "Positive"), ("N", "Negative"), ("U", "Uncertainty")):
        words = sorted(lm.loc[pd.to_numeric(lm[col]) > 0, "Word"].str.lower())
        parts.append(f"{tag}:" + ",".join(words))
    return hashlib.sha256("|".join(parts).encode()).hexdigest()


def ensure_lexicon():
    """Télécharge le dictionnaire s'il manque et vérifie son empreinte."""
    if not os.path.exists(LM_CSV):
        os.makedirs(os.path.dirname(LM_CSV), exist_ok=True)
        content = None
        for url in (URL, SHEET_URL):
            r = requests.get(url, timeout=180)
            if r.ok and r.content.startswith(b"Word,"):
                content = r.content
                break
            print(f"Dictionnaire LM indisponible à {url[:60]}… (HTTP {r.status_code})")
        if content is None:
            raise RuntimeError("Téléchargement LM refusé (quota Google Drive) : réessayer plus tard "
                               "ou déposer le CSV à la main dans data/lexicons/.")
        with open(LM_CSV, "wb") as f:
            f.write(content)
    if sha256(LM_CSV) == open(LM_SHA_FILE).read().split()[0]:
        return LM_CSV
    expected = open(LISTS_SHA_FILE).read().split()[0]
    got = lists_sha256(LM_CSV)
    if got != expected:
        raise RuntimeError(f"Listes LM inattendues : {got} (attendu {expected}). "
                           "Le fichier publié a changé : mettre à jour les empreintes et le mémo.")
    return LM_CSV


if __name__ == "__main__":
    print(ensure_lexicon(), "OK")
