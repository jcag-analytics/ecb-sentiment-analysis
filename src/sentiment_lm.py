"""Sentiment Loughran-McDonald pour les communiqués BCE (étape S3).

Reprend l'implémentation de référence du guide (l.358-416) : mêmes fonctions
`load_lexicons`, `tokenize`, `score_document`, `build_timeseries`.

Sources méthodologiques :
- Dictionnaire : Loughran-McDonald Master Dictionary, version 1993-2025 (mise à jour de mars 2026),
  https://sraf.nd.edu/loughranmcdonald-master-dictionary/ — hypothèse H2 du prompt méta
  (version la plus récente quand celle du guide, 1993-2021, est remplacée).
- Formule : sentiment = (n_pos - n_neg) / (n_pos + n_neg), guide l.348-350.
- Incertitude : n_unc / n_words, guide l.354.
- Prétraitement : minuscules, ponctuation supprimée, apostrophes internes éclatées en deux
  tokens (guide l.338-339), correspondance sur la forme brute (option (a), guide l.341),
  stopwords conservés (guide l.342).

Écart au code de référence : l'expression régulière de référence `[^a-z']+` conserve
l'apostrophe droite dans le token (« don't ») et ignore l'apostrophe typographique « ’ »
utilisée par la BCE. On applique la règle écrite du guide (l.339) : les deux apostrophes
séparent les tokens (« don't » → « don », « t »). Aucune entrée du dictionnaire LM ne contient
d'apostrophe : l'effet sur les comptes de mots positifs et négatifs est nul, seul n_words
augmente légèrement.
"""
import os
import re

import pandas as pd

STATEMENTS_DIR = "data/ecb_statements"
LM_CSV = "data/lexicons/Loughran-McDonald_MasterDictionary_1993-2025.csv"  # src: https://sraf.nd.edu/loughranmcdonald-master-dictionary/
OUT_CSV = "data/processed/sentiment_timeseries.csv"
COLUMNS = ["date", "n_words", "n_pos", "n_neg", "n_unc", "sentiment_lm", "uncertainty_lm"]


def load_lexicons(path=LM_CSV):
    """Renvoie les ensembles (positifs, négatifs, incertitude) en minuscules.

    Une valeur non nulle dans une colonne de catégorie signale l'appartenance (guide l.260).
    """
    lm = pd.read_csv(path)
    pos = set(lm.loc[lm["Positive"] > 0, "Word"].str.lower())
    neg = set(lm.loc[lm["Negative"] > 0, "Word"].str.lower())
    unc = set(lm.loc[lm["Uncertainty"] > 0, "Word"].str.lower())
    return pos, neg, unc


def tokenize(text):
    """Minuscules, puis tout caractère non alphabétique (apostrophes comprises) devient séparateur."""
    text = text.lower()
    text = re.sub(r"[^a-z]+", " ", text)
    return [t for t in text.split() if t]


def score_document(text, pos, neg, unc):
    """Compte les mots LM d'un texte et calcule les deux scores."""
    tokens = tokenize(text)
    n = len(tokens)
    n_pos = sum(1 for t in tokens if t in pos)
    n_neg = sum(1 for t in tokens if t in neg)
    n_unc = sum(1 for t in tokens if t in unc)
    denom = n_pos + n_neg
    sentiment = (n_pos - n_neg) / denom if denom else 0.0  # src: guide l.349
    uncertainty = n_unc / n if n else 0.0  # src: guide l.354
    return dict(n_words=n, n_pos=n_pos, n_neg=n_neg, n_unc=n_unc,
                sentiment_lm=sentiment, uncertainty_lm=uncertainty)


def build_timeseries(statements_dir=STATEMENTS_DIR, out_csv=OUT_CSV):
    """Score chaque fichier YYYY-MM-DD.txt et écrit la série temporelle triée par date."""
    pos, neg, unc = load_lexicons()
    rows = []
    for fn in sorted(os.listdir(statements_dir)):
        if not re.fullmatch(r"\d{4}-\d{2}-\d{2}\.txt", fn):
            continue
        with open(os.path.join(statements_dir, fn), encoding="utf-8") as f:
            text = f.read()
        s = score_document(text, pos, neg, unc)
        s["date"] = fn[:-4]
        rows.append(s)
    df = pd.DataFrame(rows)
    df["date"] = pd.to_datetime(df["date"])
    df = df.sort_values("date").reset_index(drop=True)[COLUMNS]
    os.makedirs(os.path.dirname(out_csv), exist_ok=True)
    df.to_csv(out_csv, index=False, date_format="%Y-%m-%d", float_format="%.10f")
    return df


if __name__ == "__main__":
    df = build_timeseries()
    print(df.describe())
    print(f"\n{len(df)} statements processed.")
