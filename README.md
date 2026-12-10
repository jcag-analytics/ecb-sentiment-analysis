# ECB Sentiment Analysis

Indicateur de tonalité monétaire (hawkish/dovish) construit à partir des communiqués BCE 2020-2026, corrélé aux mouvements EUR/USD et OAT 10 ans.
Version de travail : le volet OAT 10 ans attend la série quotidienne de la Banque de France (voir [État](#état-du-projet)).

## Pour lancer le pipeline

```bash
python -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
python -m spacy download en_core_web_sm
python run.py   # collecte, scoring, fusion, analyse
```

`python run.py --offline` rejoue le scoring, la fusion et l'analyse à partir des fichiers de données versionnés, sans appel réseau (le dictionnaire LM doit alors être présent dans `data/lexicons/`).

Données OAT 10 ans : définir la variable d'environnement `BANQUEDEFRANCE_KEY` (clé gratuite du portail développeur Webstat), ou déposer l'export CSV de la série dans `data/market/raw/`.

Collecte manuelle de repli (option A du guide) : si le site de la BCE change, copier le texte de chaque statement (sans le Q&A) dans `data/ecb_statements/YYYY-MM-DD.txt`, un paragraphe par ligne.

## Données

| Source | URL | Date de collecte |
|---|---|---|
| Communiqués BCE (55 *monetary policy statements*, 23/01/2020 → 29/10/2026) | [ecb.europa.eu — monetary policy statements](https://www.ecb.europa.eu/press/press_conference/monetary-policy-statement/html/index.en.html) ; URL, statut HTTP et SHA256 par fichier dans `data/ecb_statements/_sources.csv` | 2026-12-10 |
| Dictionnaire Loughran-McDonald, version 1993-2025 (mise à jour de mars 2026) | [sraf.nd.edu — Master Dictionary](https://sraf.nd.edu/loughranmcdonald-master-dictionary/) ; SHA256 dans `data/lexicons/LM.sha256` | 2026-12-10 |
| EUR/USD, clôture quotidienne | Yahoo Finance, ticker [`EURUSD=X`](https://finance.yahoo.com/quote/EURUSD=X) | 2026-12-10 |
| OAT 10 ans (TEC 10 quotidien) | Banque de France, [Webstat `FM.D.FR.EUR.FR2.BB.FRMOYTEC10.HSTA`](https://webstat.banque-france.fr/fr/catalogue/fm/FM.D.FR.EUR.FR2.BB.FRMOYTEC10.HSTA) | non collectée |
| Décisions de taux (contrôle de la convention de signe) | [BCE — key ECB interest rates](https://www.ecb.europa.eu/stats/policy_and_exchange_rates/key_ecb_interest_rates/html/index.en.html) | 2026-12-10 |

Chaque CSV de `data/` a un fichier compagnon `<nom>_sources.csv` qui donne la source de chaque colonne.
Date de dernière exécution du pipeline : 2026-12-10.

## Résultats clés

Tous les chiffres viennent de `output/` ; discussion complète dans `memo/memo.docx`.

- **Convention de signe infirmée.** Le score LM est plus bas lors des hausses de taux que lors des baisses : corrélation avec la variation du taux de dépôt r = −0,285 (p = 0,035, n = 55) ([`output/convention_check.csv`](output/convention_check.csv)). La convention est donc inversée pour les terciles (hypothèse H5).
- **EUR/USD.** Corrélation de Pearson entre le score et la variation logarithmique à J+1 : r = 0,210 (p = 0,125, n = 55) ; à J+5 : r = 0,259 (p = 0,056, n = 55) ([`output/correlations.csv`](output/correlations.csv)).
- **OAT 10 ans.** Non estimé : série quotidienne non collectée.

## Écarts au guide

| Point du guide | Écart | Raison |
|---|---|---|
| Script de collecte (l.191-209) | index lu via les fichiers annuels `index_include.en.html`, nouvelle forme d'URL | le site de la BCE a changé d'arborescence |
| Dictionnaire 1993-2021 (l.258) | version 1993-2025 | version la plus récente publiée (H2) |
| Tokenisation (l.378) | apostrophes séparatrices | règle écrite l.339 ; aucun effet sur les comptes LM |
| Mémo PDF (l.23) | `memo/memo.docx` | format éditable (H1) |
| Convention hawkish (l.352) | inversée | infirmée par les décisions de taux (H5) |
| FinBERT (l.278) | non livré | pas de GPU (H7) |

## État du projet

- Fait : corpus, dictionnaire, score, robustesse lemmatisée, EUR/USD, analyses, figures 1, 2, 3b, 4, notebooks, mémo.
- En attente : série OAT 10 ans (clé Webstat ou export CSV), figure 3, publication GitHub et tag `v1.0.0`, nom de l'auteur dans `LICENSE` et dans la citation.

## Citation

[Prénom Nom], 2026. ECB sentiment analysis, v1.0.0. GitHub repository.

## Licence

MIT, voir [`LICENSE`](LICENSE).

## Sources

| Affirmation | Source | Atome |
|---|---|---|
| 55 statements, 23/01/2020 → 29/10/2026 | [index BCE](https://www.ecb.europa.eu/press/press_conference/monetary-policy-statement/html/index.en.html) | E003.56, E015.1 |
| Dictionnaire 1993-2025, mise à jour de mars 2026 | [SRAF](https://sraf.nd.edu/loughranmcdonald-master-dictionary/) | E043.2 |
| EUR/USD, ticker `EURUSD=X` | [Yahoo Finance](https://finance.yahoo.com/quote/EURUSD=X) | E057.1 |
| TEC 10 quotidien, clé API requise | [Webstat](https://webstat.banque-france.fr/fr/catalogue/fm/FM.D.FR.EUR.FR2.BB.FRMOYTEC10.HSTA) | E058.1 |
| r = −0,285 avec la variation du taux de dépôt | [`output/convention_check.csv`](output/convention_check.csv) ; [taux BCE](https://www.ecb.europa.eu/stats/policy_and_exchange_rates/key_ecb_interest_rates/html/index.en.html) | E051.1, E051.2 |
| Corrélations EUR/USD | [`output/correlations.csv`](output/correlations.csv) | E066.1, E066.2 |
