# ECB Sentiment Analysis

Indicateur de tonalité monétaire (hawkish/dovish) construit à partir des communiqués BCE 2020-2026, corrélé aux mouvements EUR/USD et OAT 10 ans.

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
| OAT 10 ans (TEC 10 quotidien, 1 798 observations du 02/12/2019 au 09/12/2026) | Banque de France, [Webstat `FM.D.FR.EUR.FR2.BB.FRMOYTEC10.HSTA`](https://webstat.banque-france.fr/fr/catalogue/fm/FM.D.FR.EUR.FR2.BB.FRMOYTEC10.HSTA), export manuel (procédure du guide) ; série traitée dans `data/market/oat10y_daily.csv` | 2026-12-10 |
| Décisions de taux (contrôle de la convention de signe) | [BCE — key ECB interest rates](https://www.ecb.europa.eu/stats/policy_and_exchange_rates/key_ecb_interest_rates/html/index.en.html) | 2026-12-10 |

Chaque CSV de `data/` a un fichier compagnon `<nom>_sources.csv` qui donne la source de chaque colonne.
Date de dernière exécution du pipeline : 2026-12-10.

## Résultats clés

Tous les chiffres viennent de `output/` ; discussion complète dans `memo/memo.docx`.

- **Convention de signe infirmée.** Le score LM est plus bas lors des hausses de taux que lors des baisses : corrélation avec la variation du taux de dépôt r = −0,285 (p = 0,035, n = 55) ([`output/convention_check.csv`](output/convention_check.csv)). La convention est donc inversée pour les terciles (hypothèse H5).
- **EUR/USD.** Corrélation de Pearson entre le score et la variation logarithmique à J+1 : r = 0,210 (p = 0,125, n = 55) ; à J+5 : r = 0,259 (p = 0,056, n = 55) ([`output/correlations.csv`](output/correlations.csv)).
- **OAT 10 ans.** Pearson à J+1 : r = -0,116 (p = 0,398, n = 55) ; à J+5 : r = -0,203 (p = 0,137, n = 55). Sous la convention inversée, le signe va dans le sens attendu (ton hawkish, taux en hausse), sans significativité.

## Écarts au guide

| Point du guide | Écart | Raison |
|---|---|---|
| Script de collecte (l.191-209) | index lu via les fichiers annuels `index_include.en.html`, nouvelle forme d'URL | le site de la BCE a changé d'arborescence |
| Dictionnaire 1993-2021 (l.258) | version 1993-2025 | version la plus récente publiée (H2, atome META.H2.1) |
| Tokenisation (l.378) | apostrophes séparatrices | règle écrite l.339 ; aucun effet sur les comptes LM |
| Mémo PDF (l.23) | `memo/memo.docx` | format éditable (H1) |
| Convention hawkish (l.352) | inversée | infirmée par les décisions de taux (H5) |
| FinBERT (l.278) | non livré | pas de GPU (H7) |
| Série OAT « TMO » (l.457) | TEC 10 quotidien | seule série compatible avec des variations J+1/J+5 (H8, atome META.H8.1) |
| URL BdF (l.432) | catalogue Webstat | l'URL du guide répond 404 |

## État du projet

Livré : corpus, dictionnaire, score, robustesse lemmatisée, EUR/USD et OAT 10 ans, analyses, figures 1 à 4, notebooks, mémo (`memo/memo.docx`). Non livrés (optionnels) : FinBERT, vidéo.

## Citation

Jean-Charles, 2026. ECB sentiment analysis, v1.0.0. GitHub repository, https://github.com/jcag-analytics/ecb-sentiment-analysis.

## Licence

MIT, voir [`LICENSE`](LICENSE).











<!-- controles:debut -->
## Contrôles et conformité

Contrôles exécutés le 2026-12-10 ; chemins `ref/…` = guide et prompt du projet (non publiés).

| Contrôle | Source | Atome |
|---|---|---|
| Indicateur LM 2020-2026 construit (55 valeurs) | [`data/processed/sentiment_timeseries.csv`](data/processed/sentiment_timeseries.csv) | E001.1 |
| Pouvoir explicatif mesuré pour l'EUR/USD et l'OAT 10 ans à J+1 et J+5 (cycle refait) | [`output/correlations.csv`](output/correlations.csv) | E002.1 |
| Pipeline reproductible : src/*.py orchestré par run.py, notebooks 01-03 exécutés | [`run.py`](run.py) | E004.1 |
| sentiment_timeseries.csv : colonnes ['date', 'n_words', 'n_pos', 'n_neg', 'n_unc', 'sentiment_lm', 'uncertainty_lm'] ; 55 lignes = 55 fichiers | [`data/processed/sentiment_timeseries.csv#L1`](data/processed/sentiment_timeseries.csv) | E005.1 |
| merged_ecb_market.csv : colonnes du guide (l.22, l.507-509) renseignées pour l'EUR/USD et l'OAT (cycle refait) | [`data/processed/merged_ecb_market.csv#L1`](data/processed/merged_ecb_market.csv) | E006.1 |
| Mémo livré en .docx (memo/memo.docx) selon H1 ; aucun PDF primaire | [`memo/memo.docx`](memo/memo.docx) | E007.1 |
| Dépôt GitHub public jcag-analytics/ecb-sentiment-analysis publié, branche main (cycle refait) | [api.github.com](https://api.github.com/repos/jcag-analytics/ecb-sentiment-analysis) | E008.1 |
| Vidéo 5 min non produite (livrable optionnel) | `ref/guide.md#L25` | E009.1 |
| Docstrings de module dans src/*.py, README.md et LICENSE (MIT) présents ; titulaire du copyright à compléter | [`LICENSE#L1`](LICENSE) | E013.1 |
| Sources avec URL et date de collecte : 6 fichiers compagnons + tableau Données du README | [`README.md`](README.md) | E014.1 |
| Tous les fichiers proviennent des pages .en.html (version anglaise) | [`data/ecb_statements/_sources.csv`](data/ecb_statements/_sources.csv) | E016.1 |
| Deux variables de marché disponibles : EUR/USD (yfinance) et OAT 10 ans (TEC 10, BdF) (cycle refait) | [`data/market/`](data/market/) | E018.1 |
| Aucune colonne Bund ni spread dans merged_ecb_market.csv | [`data/processed/merged_ecb_market.csv#L1`](data/processed/merged_ecb_market.csv) | E020.1 |
| Données de marché en clôtures journalières uniquement | [`data/market/eurusd_daily.csv#L1`](data/market/eurusd_daily.csv) | E021.1 |
| Aucune métrique de stratégie de trading (Sharpe, P&L) dans output/ | [`output/`](output/) | E022.1 |
| Python 3.13.18 (≥ 3.11) | `ref/guide.md#L51` | E023.1 |
| Les 12 bibliothèques du guide figurent dans requirements.txt | [`requirements.txt`](requirements.txt) | E024.1 |
| Bibliothèques FinBERT (transformers, torch) non installées : branche optionnelle, sans GPU (H7) | `ref/guide.md#L51` | E025.1 |
| Arborescence : data/{ecb_statements,lexicons,market,processed}, src/, notebooks/, figures/, memo/, run.py ; ajouts output/ et scripts/ | [`README.md`](README.md) | E026.1 |
| requirements.txt reprend la liste du guide, plus lxml, nbformat, nbconvert, ipykernel | [`requirements.txt#L1`](requirements.txt) | E027.1 |
| .gitignore reprend les 6 lignes du guide et ajoute les fichiers bruts et d'audit | `.gitignore#L1` | E028.1 |
| Setup (pip install -r requirements.txt + modèle spaCy) en 93 s dans un conteneur python:3.11-slim neuf (< 5 min) (cycle refait) | [`log/t7_docker_log.txt`](log/t7_docker_log.txt) | E029.1 |
| np.random.seed(42) présent dans les 3 notebooks | [`notebooks/`](notebooks/) | E030.1 |
| Exécution compressée en une session (2026-12-10) au lieu de 7 semaines | `ref/guide.md#L141` | E031.1 |
| 55 fichiers ≥ 45 | [`data/ecb_statements/_sources.csv`](data/ecb_statements/_sources.csv) | E032.1 |
| Jalon S3 : sentiment_timeseries.csv existe et sa distribution est contrôlée (figures/fig02_sentiment_histogram.png) | [`figures/fig02_sentiment_histogram.png`](figures/fig02_sentiment_histogram.png) | E033.1 |
| Jalon S5 : au moins un coefficient de corrélation chiffré avec p-value (EUR/USD) | [`output/correlations.csv#L2`](output/correlations.csv) | E034.1 |
| Jalon S7 : dépôt public en ligne (cycle refait) | [github.com](https://github.com/jcag-analytics/ecb-sentiment-analysis) | E035.1 |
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
| Source BdF de remplacement : série TEC 10 du catalogue Webstat (https://webstat.banque-france.fr/fr/catalogue/fm/FM.D.FR.EUR.FR2.BB.FRMOYTEC10.HSTA), métadonnées lues par l'API (cycle refait : extrait littéral) | [webstat.banque-france.fr](https://webstat.banque-france.fr/api/explore/v2.1/catalog/datasets/fm-d-fr-eur-fr2-bb-frmoytec10-hsta) | E059.2 |
| Repli OAT non utilisé : série BdF obtenue par export manuel (E058.1) | [`data/market/raw/Webstat_Export_fr_FM.D.FR.EUR.FR2.BB.FRMOYTEC10.HSTA.csv#L1`](data/market/raw/Webstat_Export_fr_FM.D.FR.EUR.FR2.BB.FRMOYTEC10.HSTA.csv) | E060.2 |
| Série EUR/USD démarrée au premier jour coté ≥ 2019-12-01 : 2019-12-02 (le 1er décembre 2019 était un dimanche) | `ref/guide.md#L451` | E061.1 |
| memo.docx : page 11906×16838 DXA (A4), marges 1134 DXA (2 cm), Times New Roman 11 pt, interligne 276/240 = 1,15 ; rendu : 5 pages de corps + 2 pages de table des sources | [`memo/memo.docx`](memo/memo.docx) | E071.1 |
| Mémo rédigé en français | [`memo/memo.md#L1`](memo/memo.md) | E072.1 |
| Source Markdown memo/memo.md ; .docx produit par scripts/build_memo_docx.js (docx-js) au lieu de Pandoc | [`memo/memo.md`](memo/memo.md) | E073.1 |
| Plan du mémo en 5 parties : ['1. Résumé exécutif et problématique', '2. Données et méthodologie', '3. Résultats descriptifs', '4. Résultats économétriques', '5. Limites, extensions, implications'] | [`memo/memo.md`](memo/memo.md) | E074.11 |
| Code et données au commit dd06fd7 du dépôt local | `.git` | E074.9 |
| Commande Pandoc→PDF non utilisée (H1) ; génération .docx par script | [`scripts/build_memo_docx.js`](scripts/build_memo_docx.js) | E075.1 |
| Licence MIT détectée par GitHub (license.spdx_id == MIT) ; titulaire Jean-Charles (cycle refait) | [api.github.com](https://api.github.com/repos/jcag-analytics/ecb-sentiment-analysis) | E076.1 |
| Aucun fichier de data/processed/ ne dépasse 10 Mo | [`data/processed/`](data/processed/) | E077.1 |
| Aucune clé API ni adresse e-mail privée dans les fichiers versionnés (user-agent sans e-mail) | [`src/scrape_ecb.py`](src/scrape_ecb.py) | E078.1 |
| README : titre et pitch, Pour lancer le pipeline, Données, Résultats clés, Citation, Licence, Sources | [`README.md`](README.md) | E080.1 |
| Script vidéo non produit (livrable optionnel) | `ref/guide.md#L686` | E081.1 |
| Fichier video/ecb_sentiment_5min.mp4 absent (optionnel) | `ref/guide.md#L698` | E082.1 |
| Checklist finale exécutée par scripts/final_audit.py (T1-T9) : 7/9 PASS | [`audit/audit_results.csv`](audit/audit_results.csv) | E083.1 |
| Formation IBM SkillsBuild : action humaine hors pipeline | `ref/guide.md#L733` | E084.1 |
| Formation Kaggle : action humaine hors pipeline | `ref/guide.md#L741` | E085.1 |
| Risques matérialisés : changement d'URL BCE (contourné), BdF indisponible (bloquant), FinBERT sans GPU (non livré), résultat non significatif (rapporté) ; structure des communiqués contrôlée | [`README.md`](README.md) | E086.1 |
| H2 appliquée : version 1993-2021 remplacée, version 1993-2025 retenue | [sraf.nd.edu](https://sraf.nd.edu/loughranmcdonald-master-dictionary/) | META.H2.1 |
<!-- controles:fin -->

## Sources

| Affirmation | Source | Atome |
|---|---|---|
| 55 statements, 23/01/2020 → 29/10/2026 | [index BCE](https://www.ecb.europa.eu/press/press_conference/monetary-policy-statement/html/index.en.html) | E003.56, E015.1 |
| Dictionnaire 1993-2025, mise à jour de mars 2026 | [SRAF](https://sraf.nd.edu/loughranmcdonald-master-dictionary/) | E043.2 |
| EUR/USD, ticker `EURUSD=X` | [Yahoo Finance](https://finance.yahoo.com/quote/EURUSD=X) | E057.1 |
| TEC 10 quotidien, export Webstat du 2026-12-10 | [Webstat](https://webstat.banque-france.fr/fr/catalogue/fm/FM.D.FR.EUR.FR2.BB.FRMOYTEC10.HSTA) | E058.1, E058.2 |
| r = −0,285 avec la variation du taux de dépôt | [`output/convention_check.csv`](output/convention_check.csv) ; [taux BCE](https://www.ecb.europa.eu/stats/policy_and_exchange_rates/key_ecb_interest_rates/html/index.en.html) | E051.1, E051.2 |
| Corrélations EUR/USD et OAT | [`output/correlations.csv`](output/correlations.csv) | E066.1, E066.2, E066.3, E066.4 |
