"""Orchestration de bout en bout du Projet 5 (guide l.86, critère l.29).

Étapes : collecte BCE (fichiers déjà présents conservés) → dictionnaire LM → score LM →
robustesse lemmatisée → décisions de taux → marché (EUR/USD, OAT 10 ans) → fusion → analyse
→ exécution des notebooks.
Usage : python run.py            (tout)
        python run.py --offline  (sans réseau : réutilise les fichiers de données versionnés)
"""
import os
import subprocess
import sys

import numpy as np

np.random.seed(42)  # src: guide l.120
ROOT = os.path.dirname(os.path.abspath(__file__))
os.chdir(ROOT)
sys.path.insert(0, os.path.join(ROOT, "src"))


def step(name, fn):
    print(f"\n=== {name} ===", flush=True)
    return fn()


def main(offline=False):
    import scrape_ecb, lexicon, sentiment_lm, decisions, market_data, analysis

    n_files = len([f for f in os.listdir("data/ecb_statements") if f.endswith(".txt")]) if os.path.isdir("data/ecb_statements") else 0
    if not offline and n_files < 45:
        step("S1 collecte des statements BCE", scrape_ecb.main)
    step("S2 dictionnaire Loughran-McDonald", lexicon.ensure_lexicon)
    step("S3 score de tonalité LM", sentiment_lm.build_timeseries)
    try:
        import robustness
        step("S3 robustesse (lemmatisation spaCy)", robustness.build_robustness)
    except (ImportError, OSError) as e:
        print("Robustesse lemmatisée ignorée :", e)
    step("S5 décisions de taux BCE", lambda: decisions.classify_meetings(
        __import__("pandas").read_csv(sentiment_lm.OUT_CSV)["date"]))
    if not offline:
        step("S4 EUR/USD", market_data.fetch_eurusd)
        try:
            step("S4 OAT 10 ans", market_data.fetch_oat10y)
        except FileNotFoundError as e:
            print("OAT 10 ans indisponible :", e)
    step("S4 fusion", market_data.build_merged)
    step("S5 analyse et figures", analysis.main)
    for nb in sorted(os.listdir("notebooks")):
        if nb.endswith(".ipynb"):
            step(f"Notebook {nb}", lambda nb=nb: subprocess.run(
                [sys.executable, "-m", "nbconvert", "--to", "notebook", "--execute", "--inplace",
                 os.path.join("notebooks", nb)], check=True))


if __name__ == "__main__":
    main(offline="--offline" in sys.argv)
