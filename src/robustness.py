"""Tests de robustesse du score LM (étape S3).

Option (b) du guide, l.341 : lemmatiser les communiqués ET les listes LM avant la
correspondance, avec spaCy `en_core_web_sm` (guide l.340, hypothèse H4 du prompt méta).
Le score de base (option (a), forme brute) reste dans `sentiment_timeseries.csv`.
Sortie : data/processed/sentiment_robustness.csv (date, sentiment_lm_lemma, n_pos_lemma, n_neg_lemma).
"""
import os
import re

import pandas as pd
import spacy

from sentiment_lm import STATEMENTS_DIR, load_lexicons

OUT_CSV = "data/processed/sentiment_robustness.csv"


def lemmatize_words(nlp, words):
    """Lemme de chaque mot isolé, en minuscules."""
    return {doc[0].lemma_.lower() for doc in nlp.pipe(sorted(words), batch_size=1000) if len(doc)}


def build_robustness():
    """Score lemmatisé de chaque communiqué."""
    nlp = spacy.load("en_core_web_sm", disable=["parser", "ner"])
    pos, neg, _ = load_lexicons()
    pos_l, neg_l = lemmatize_words(nlp, pos), lemmatize_words(nlp, neg)
    both = pos_l & neg_l  # un lemme présent dans les deux listes est neutralisé
    pos_l, neg_l = pos_l - both, neg_l - both
    rows = []
    for fn in sorted(os.listdir(STATEMENTS_DIR)):
        if not re.fullmatch(r"\d{4}-\d{2}-\d{2}\.txt", fn):
            continue
        text = open(os.path.join(STATEMENTS_DIR, fn), encoding="utf-8").read()
        lemmas = [t.lemma_.lower() for t in nlp(text) if t.is_alpha]
        n_pos = sum(1 for t in lemmas if t in pos_l)
        n_neg = sum(1 for t in lemmas if t in neg_l)
        d = n_pos + n_neg
        rows.append(dict(date=fn[:-4], n_pos_lemma=n_pos, n_neg_lemma=n_neg,
                         sentiment_lm_lemma=(n_pos - n_neg) / d if d else 0.0))
    df = pd.DataFrame(rows)
    df.to_csv(OUT_CSV, index=False, float_format="%.10f")
    return df


if __name__ == "__main__":
    print(build_robustness().describe())
