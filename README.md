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
| Dictionnaire 1993-2021 (l.258) | version 1993-2025 | version la plus récente publiée (H2, atome META.H2.1) |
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

<!-- controles:debut -->
## Contrôles et conformité

Contrôles exécutés le 2026-12-10 ; chemins `ref/…` = guide et prompt du projet (non publiés).

| Contrôle | Source | Atome |
|---|---|---|
| Pipeline reproductible : src/*.py orchestré par run.py, notebooks 01-03 exécutés | [`run.py`](run.py) | E004.1 |
| sentiment_timeseries.csv : colonnes ['date', 'n_words', 'n_pos', 'n_neg', 'n_unc', 'sentiment_lm', 'uncertainty_lm'] ; 55 lignes = 55 fichiers | [`data/processed/sentiment_timeseries.csv#L1`](data/processed/sentiment_timeseries.csv) | E005.1 |
| merged_ecb_market.csv contient les colonnes du guide (l.22 et l.507-509) ; colonnes OAT vides | [`data/processed/merged_ecb_market.csv#L1`](data/processed/merged_ecb_market.csv) | E006.1 |
| Tous les fichiers proviennent des pages .en.html (version anglaise) | [`data/ecb_statements/_sources.csv`](data/ecb_statements/_sources.csv) | E016.1 |
| Aucune colonne Bund ni spread dans merged_ecb_market.csv | [`data/processed/merged_ecb_market.csv#L1`](data/processed/merged_ecb_market.csv) | E020.1 |
| Données de marché en clôtures journalières uniquement | [`data/market/eurusd_daily.csv#L1`](data/market/eurusd_daily.csv) | E021.1 |
| Python 3.13.18 (≥ 3.11) | `ref/guide.md#L51` | E023.1 |
| Bibliothèques FinBERT (transformers, torch) non installées : branche optionnelle, sans GPU (H7) | `ref/guide.md#L51` | E025.1 |
| np.random.seed(42) présent dans les 3 notebooks | [`notebooks/`](notebooks/) | E030.1 |
| Jalon S3 : sentiment_timeseries.csv existe et sa distribution est contrôlée (figures/fig02_sentiment_histogram.png) | [`figures/fig02_sentiment_histogram.png`](figures/fig02_sentiment_histogram.png) | E033.1 |
| Jalon S5 : au moins un coefficient de corrélation chiffré avec p-value (EUR/USD) | [`output/correlations.csv#L2`](output/correlations.csv) | E034.1 |
| URL d'index du guide accessible ; redirection 301 vers /press/press_conference/monetary-policy-statement/html/index.en.html (HTTP 200) | [www.ecb.europa.eu](https://www.ecb.europa.eu/press/pressconf/html/index.en.html) | E036.1 |
| UTF-8, un paragraphe par ligne, sans en-tête ; premières lignes distinctes : ['Good afternoon, the Vice-Presi', 'Ladies and gentlemen, the Vice'] | `ref/guide.md#L149` | E038.1 |
| Option A non utilisée (option B réussie) ; documentée comme repli dans le README. Seuil « >50 lignes » de l.158 incompatible avec la règle un paragraphe par ligne (l.149) : 13 à 30 lignes observées | `ref/guide.md#L158` | E039.1 |
| QA : 0 fichier avec « 404 » ou <html> ; 3 fichiers ouverts (2020-03-12, 2022-07-21, 2025-06-05) démarrent sur le statement | `ref/guide.md#L247` | E041.1 |
| Repli du téléchargement LM : export CSV de la version XLSX officielle (lien de la page SRAF) ; listes Positive/Negative/Uncertainty identiques au CSV (empreinte d1a7df3d…) | [docs.google.com](https://docs.google.com/spreadsheets/d/1P3KtWuDyQT2Eu_VwTU3D2sEeQxR9dWCS/export?format=csv) | E042.2 |
| Dictionnaire placé dans data/lexicons/ ; SHA256 consigné dans data/lexicons/LM.sha256 | [`data/lexicons/LM.sha256`](data/lexicons/LM.sha256) | E044.1 |
| Colonnes Word, Positive, Negative, Uncertainty (et Litigious, Constraining, Strong_Modal, Weak_Modal) présentes | [`data/lexicons/Loughran-McDonald_MasterDictionary_1993-2025.csv#L1`](data/lexicons/Loughran-McDonald_MasterDictionary_1993-2025.csv) | E045.1 |
| Découpage FinBERT 400 tokens non exécuté (branche optionnelle écartée, H7) | `ref/guide.md#L301` | E048.1 |
| src/sentiment_lm.py reprend load_lexicons, tokenize, score_document, build_timeseries (écart documenté sur les apostrophes) | [`src/sentiment_lm.py`](src/sentiment_lm.py) | E053.1 |
| n_pos > 5 et n_neg > 5 pour chaque communiqué (min n_pos 7, min n_neg 15) | [`data/processed/sentiment_timeseries.csv`](data/processed/sentiment_timeseries.csv) | E054.3 |
| Série EUR/USD démarrée au premier jour coté ≥ 2019-12-01 : 2019-12-02 (le 1er décembre 2019 était un dimanche) | `ref/guide.md#L451` | E061.1 |
| eur_ret_j1 non nul pour 100% des lignes (seuil 90 %) | [`data/processed/merged_ecb_market.csv`](data/processed/merged_ecb_market.csv) | E065.1 |
| Code et données au commit dd06fd7 du dépôt local | `.git` | E074.9 |
| H2 appliquée : version 1993-2021 remplacée, version 1993-2025 retenue | [sraf.nd.edu](https://sraf.nd.edu/loughranmcdonald-master-dictionary/) | META.H2.1 |
<!-- controles:fin -->

## Sources

| Affirmation | Source | Atome |
|---|---|---|
| 55 statements, 23/01/2020 → 29/10/2026 | [index BCE](https://www.ecb.europa.eu/press/press_conference/monetary-policy-statement/html/index.en.html) | E003.56, E015.1 |
| Dictionnaire 1993-2025, mise à jour de mars 2026 | [SRAF](https://sraf.nd.edu/loughranmcdonald-master-dictionary/) | E043.2 |
| EUR/USD, ticker `EURUSD=X` | [Yahoo Finance](https://finance.yahoo.com/quote/EURUSD=X) | E057.1 |
| TEC 10 quotidien, clé API requise | [Webstat](https://webstat.banque-france.fr/fr/catalogue/fm/FM.D.FR.EUR.FR2.BB.FRMOYTEC10.HSTA) | E058.1 |
| r = −0,285 avec la variation du taux de dépôt | [`output/convention_check.csv`](output/convention_check.csv) ; [taux BCE](https://www.ecb.europa.eu/stats/policy_and_exchange_rates/key_ecb_interest_rates/html/index.en.html) | E051.1, E051.2 |
| Corrélations EUR/USD | [`output/correlations.csv`](output/correlations.csv) | E066.1, E066.2 |
