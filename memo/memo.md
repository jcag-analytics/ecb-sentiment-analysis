# Mesurer la tonalité monétaire de la BCE par NLP : construction d'un indicateur et test de pouvoir explicatif sur les marchés

*Mémo analytique — version 1.0 du 10 décembre 2026 — Jean-Charles* (src: <.git> | extrait: "git rev-parse --short HEAD = f6fab2a" | atome: E074.9b)

## 1. Résumé exécutif et problématique

### Résumé exécutif

Question : la tonalité des communiqués de politique monétaire de la BCE, mesurée par dictionnaire, explique-t-elle les mouvements de l'EUR/USD et de l'OAT 10 ans après chaque réunion ? Méthode : 55 communiqués de janvier 2020 à octobre 2026 (src: <data/ecb_statements/_sources.csv> | extrait: "ls data/ecb_statements/*.txt | wc -l = 55" | atome: E003.56), score Loughran-McDonald (n_pos − n_neg)/(n_pos + n_neg) (src: <data/processed/sentiment_timeseries.csv> | extrait: "sentiment = (n_pos - n_neg) / denom if denom else 0.0" | atome: E050.1), variations de marché à J+1 et J+5. Résultats : le score est négatif en moyenne (-0,318) (src: <data/processed/sentiment_timeseries.csv> | extrait: "mean -0.3183 median -0.3115 std 0.1815" | atome: E074.1) et contredit la convention « score élevé = hawkish » : il baisse quand la BCE relève ses taux (corrélation avec la variation du taux de dépôt -0,285, p = 0,035) (src: <output/convention_check.csv> | extrait: "convention_sign_retained,-1.000000" | atome: E051.1). Aucune corrélation avec les marchés n'est significative à 5 % (n = 55) : EUR/USD r = 0,210 à J+1 (p = 0,125) et 0,259 à J+5 (p = 0,056) (src: <output/correlations.csv#L2> | extrait: "eur_ret_j1,55,0.20953,0.124704,0.162316,0.236417" | atome: E066.1) (src: <output/correlations.csv#L3> | extrait: "eur_ret_j5,55,0.258967,0.056243,0.155497,0.256952" | atome: E066.2) ; OAT 10 ans r = -0,116 à J+1 (p = 0,398) et -0,203 à J+5 (p = 0,137) (src: <output/correlations.csv#L4> | extrait: "oat_bp_j1,55,-0.116191,0.39824,0.02241,0.870991" | atome: E066.3) (src: <output/correlations.csv#L5> | extrait: "oat_bp_j5,55,-0.202847,0.137467,-0.092356,0.502456" | atome: E066.4). Portée : l'indicateur lexical capte le ton conjoncturel du communiqué plus que l'orientation de la politique monétaire.

### Problématique

Les communiqués de la BCE sont lus par les marchés autant pour leurs décisions que pour leur ton. Un indicateur lexical compte des mots : il est transparent et reproductible, mais il ignore l'ordre des mots, la négation et le sens propre au vocabulaire monétaire. Ce mémo teste ce que vaut un tel indicateur sur la période Lagarde, qui couvre le choc Covid, le cycle de hausses de 2022-2023, les baisses de 2024-2025 et les hausses de 2026 (src: <https://www.ecb.europa.eu/stats/policy_and_exchange_rates/key_ecb_interest_rates/html/index.en.html> | extrait: "Date (with effect from) Deposit facility Main refinancing operations Marginal lending facility" | atome: E051.2).

## 2. Données et méthodologie

Corpus. 55 monetary policy statements en anglais, du 23 janvier 2020 au 29 octobre 2026, soit 8 par an et 7 en 2026 (src: <ref/guide.md#L39> | extrait: "Documents : Monetary policy statements publiés après chaque réunion du Conseil des gouverneurs (~8 par an)." | atome: E017.1), collectés sur le site de la BCE le 10 décembre 2026 avec un délai de 2 secondes entre requêtes (src: <src/scrape_ecb.py> | extrait: "DELAY_SEC = 2.0 # src: guide l.167" | atome: E040.1). La partie questions-réponses est exclue (src: <ref/guide.md#L44> | extrait: "Pas de press conference transcripts (Q&A), uniquement les statements écrits." | atome: E019.1). La réunion de décembre 2026 n'avait pas eu lieu à la date de collecte (src: <ref/guide.md#L37> | extrait: "Période : janvier 2020 à décembre 2026" | atome: E015.1).

Lexique. Dictionnaire Loughran-McDonald, version 1993-2025 mise à jour en mars 2026 (src: <https://sraf.nd.edu/loughranmcdonald-master-dictionary/> | extrait: "Updated: March, 2026 … Loughran-McDonald_MasterDictionary_1993-2025.csv" | atome: E043.2) : 347 mots positifs, 2 345 négatifs et 297 d'incertitude (src: <notebooks/01_corpus_exploration.ipynb> | extrait: "Taille des listes LM : 347 positifs, 2345 négatifs, 297 incertitude" | atome: E046.1). Ce dictionnaire est préféré à un lexique général parce qu'il a été construit sur des documents financiers, où des mots comme « cost » ou « liability » sont neutres ; il a toutefois été construit sur des rapports annuels d'entreprises américaines (src: <ref/guide.md#L766> | extrait: "LM a été construit sur rapports annuels d'entreprises US (10-K), pas sur communications de banques centrales." | atome: E074.6).

Score. Score = (n_pos − n_neg)/(n_pos + n_neg), compris entre −1 et +1 (src: <data/processed/sentiment_timeseries.csv> | extrait: "sentiment = (n_pos - n_neg) / denom if denom else 0.0" | atome: E050.1), après passage en minuscules et suppression de la ponctuation, sans lemmatisation ; un score d'incertitude n_unc/n_mots complète la mesure (src: <src/sentiment_lm.py> | extrait: "uncertainty = n_unc / n if n else 0.0" | atome: E052.1). Deux exécutions successives produisent un fichier identique au bit près (src: <data/processed/sentiment_timeseries.csv> | extrait: "SHA256 identique : 1bceed206d0bf851ffba65f9ea1b066a3f904e779e57ae5639e913b0381c157d" | atome: E011.1). Variante de robustesse : texte et dictionnaire lemmatisés avec spaCy (src: <data/processed/sentiment_robustness.csv> | extrait: "Le projet retient (a) par défaut et documente (b) comme robustness check." | atome: E049.2). FinBERT n'est pas utilisé, faute de GPU (src: <https://huggingface.co/ProsusAI/finbert> | extrait: "ProsusAI/finbert (page modèle, HTTP 200)" | atome: E047.1).

Convention de signe. Le guide pose « score élevé = hawkish » et demande de la vérifier contre les décisions connues. Les décisions de chaque réunion viennent du tableau officiel des taux directeurs de la BCE : 12 hausses, 8 baisses, 35 statu quo (src: <https://www.ecb.europa.eu/stats/policy_and_exchange_rates/key_ecb_interest_rates/html/index.en.html> | extrait: "Date (with effect from) Deposit facility Main refinancing operations Marginal lending facility" | atome: E051.2). La convention est infirmée (section 4) ; elle est donc inversée pour définir les terciles : le tercile « hawkish » regroupe les scores les plus bas (src: <output/convention_check.csv> | extrait: "convention_sign_retained,-1.000000" | atome: META.H5.1).

Marchés. EUR/USD : clôture quotidienne Yahoo Finance (EURUSD=X), 1 829 observations depuis le 2 décembre 2019 (src: <https://query1.finance.yahoo.com/v8/finance/chart/EURUSD=X> | extrait: "2019-12-02 close 1.101904" | atome: E057.1). OAT 10 ans : Taux de l'Échéance Constante 10 ans (TEC 10) de la Banque de France, série quotidienne FM.D.FR.EUR.FR2.BB.FRMOYTEC10.HSTA exportée de Webstat le 10 décembre 2026, 1798 observations du 2 décembre 2019 au 9 décembre 2026 (src: <data/market/raw/Webstat_Export_fr_FM.D.FR.EUR.FR2.BB.FRMOYTEC10.HSTA.csv#L2> | extrait: "Code série :;FM.D.FR.EUR.FR2.BB.FRMOYTEC10.HSTA" | atome: E058.1) (src: <https://webstat.banque-france.fr/api/explore/v2.1/catalog/datasets/fm-d-fr-eur-fr2-bb-frmoytec10-hsta> | extrait: "Taux de l'Echéance Constante - 10 ans" | atome: E058.2). Hypothèse H8 : le guide cite la série « TMO - Taux moyen OAT 10 ans » ; le TEC 10, quotidien, est la série adaptée à des variations J+1/J+5 en clôture journalière (src: <https://webstat.banque-france.fr/api/explore/v2.1/catalog/datasets/fm-d-fr-eur-fr2-bb-frmoytec10-hsta> | extrait: "Taux de l'Echéance Constante - 10 ans" | atome: META.H8.1). Variations : logarithmique pour l'EUR/USD, en points de base pour l'OAT, entre la clôture du jour du communiqué et celle du 1er ou du 5e jour coté suivant (src: <src/market_data.py> | extrait: "Date du k-ième jour coté strictement après start_date (guide l.473-478)." | atome: E062.1) (src: <src/market_data.py> | extrait: "row["eur_ret_j1"] = np.log(row["eurusd_j1"] / row["eurusd_j0"]) # src: guide l.498" | atome: E063.1) (src: <src/market_data.py> | extrait: "row["oat_bp_j1"] = (row["oat10y_j1"] - row["oat10y_j0"]) * 100 # src: guide l.504" | atome: E064.1). Toutes les réunions ont une valeur à J+1 et J+5 pour les deux marchés (src: <data/processed/merged_ecb_market.csv> | extrait: "notna().mean() = 1.000" | atome: E065.1) (src: <data/processed/merged_ecb_market.csv> | extrait: "notna().mean() = 1.000" | atome: E065.2).

## 3. Résultats descriptifs

![Figure 1 — Score LM par communiqué, avec cinq décisions repères.](../figures/fig01_sentiment_timeseries.png)

*Figure 1 — Score LM par communiqué, avec cinq décisions repères.* (src: <figures/> | extrait: "fig01_sentiment_timeseries.png fig02_sentiment_histogram.png fig03_scatter_sentiment_oat.png fig03b_scatter_sentiment_eurusd.png fig04_terciles_barplot.png" | atome: E070.1) (src: <https://www.ecb.europa.eu/stats/policy_and_exchange_rates/key_ecb_interest_rates/html/index.en.html> | extrait: "Date (with effect from) Deposit facility Main refinancing operations Marginal lending facility" | atome: E051.2)

Le score le plus bas est celui du 12 mars 2020, au début du choc Covid (src: <data/processed/sentiment_timeseries.csv> | extrait: "min sentiment_lm au 2020-03-12 = -0.6667" | atome: E056.1). Mais les réunions de resserrement ne tirent pas le score vers le haut : l'année 2022, qui compte 4 hausses, a la moyenne la plus basse de la période (-0,469) (src: <output/descriptive_by_year.csv> | extrait: "year,n,sentiment_mean,hikes,cuts,holds,dfr_change_bp" | atome: E074.3). Le score maximal tombe le 10 septembre 2020, hors de la période de hausses où le guide l'attendait (src: <ref/guide.md#L421> | extrait: "le plus haut score doit tomber sur un communiqué 2022–2023" | atome: E055.1). Les mots qui pèsent le plus expliquent ce décalage : « tightening » (51 occurrences) et « easing » (42) sont tous deux classés négatifs par LM, à côté de « decline », « weaker » ou « weak » (src: <notebooks/01_corpus_exploration.ipynb> | extrait: "('decline', 83), ('against', 74), ('declined', 69), ('weaker', 60), ('weak', 53), ('tightening', 51) … ('easing', 42)" | atome: E074.2).

![Figure 2 — Distribution du score et quantiles 1/3 et 2/3.](../figures/fig02_sentiment_histogram.png)

*Figure 2 — Distribution du score et quantiles 1/3 et 2/3.* (src: <figures/> | extrait: "fig01_sentiment_timeseries.png fig02_sentiment_histogram.png fig03_scatter_sentiment_oat.png fig03b_scatter_sentiment_eurusd.png fig04_terciles_barplot.png" | atome: E070.1)

La distribution n'est pas centrée sur zéro comme le guide l'anticipait : moyenne -0,318, médiane -0,311, écart-type 0,182 (src: <data/processed/sentiment_timeseries.csv> | extrait: "mean -0.3183 median -0.3115 std 0.1815" | atome: E074.1). La dispersion est dans la fourchette attendue (0,15-0,35) (src: <data/processed/sentiment_timeseries.csv> | extrait: "std = 0.1815" | atome: E054.1). Le score lemmatisé a une moyenne plus proche de zéro (-0,115) et reste corrélé à 0,861 avec le score brut (src: <data/processed/sentiment_robustness.csv> | extrait: "mean -0.1151 corr 0.8608" | atome: E074.7).

*[Tableau year : voir memo.docx et output/]* (src: <output/> | atome: E074.3)

## 4. Résultats économétriques

Convention de signe. Le score moyen vaut -0,388 lors des 12 hausses et -0,289 lors des 8 baisses ; l'écart n'est pas significatif (Welch p = 0,155) (src: <output/convention_check.csv> | extrait: "mean_sentiment_cut,-0.289289 mean_sentiment_hike,-0.387564 mean_sentiment_hold,-0.301208" | atome: E074.5). La corrélation de Pearson avec la variation du taux de dépôt est de -0,285 (p = 0,035), celle de Spearman de -0,196 (p = 0,151) (src: <output/convention_check.csv> | extrait: "convention_sign_retained,-1.000000" | atome: E051.1). Le signe contredit la convention du guide, sans que l'inversion soit solidement établie.

*[Tableau corr : voir memo.docx et output/]* (src: <output/> | atome: E066.1)

Lecture. Pour l'EUR/USD, le coefficient positif signifie qu'un vocabulaire plus positif s'accompagne d'un euro plus fort ; sous la convention inversée, un ton « hawkish » irait donc avec un euro plus faible, à l'opposé du signe attendu (src: <output/correlations.csv#L2> | extrait: "eur_ret_j1,55,0.209530" | atome: E067.1). Pour l'OAT, le coefficient est négatif : un ton « hawkish » (score bas) va avec une hausse des taux, conforme au signe attendu (src: <output/correlations.csv#L4> | extrait: "oat_bp_j1,55,-0.116191" | atome: E067.2). Aucun coefficient n'est significatif à 5 % ; seul l'EUR/USD à J+5 l'est à 10 % (src: <output/correlations.csv#L3> | extrait: "eur_ret_j5,55,0.258967,0.056243" | atome: E012.1). Les mouvements à expliquer sont larges : variation absolue médiane de 35 pb pour l'EUR/USD et de 3,0 pb pour l'OAT à J+1, avec un maximum de 33 pb (src: <data/processed/merged_ecb_market.csv> | extrait: "median |eur_ret_j1| = 0.003538" | atome: E074.8) (src: <ref/guide.md#L519> | extrait: "Variation OAT 10 ans à J+1 typique : quelques bps." | atome: E064.2).

*[Tableau terc : voir memo.docx et output/]* (src: <output/> | atome: E074.4)

Les écarts entre terciles hawkish et dovish ne sont pas significatifs : EUR/USD J+1 Welch p = 0,172 (Mann-Whitney p = 0,281) (src: <output/ttest_hawkish_vs_dovish.csv#L2> | extrait: "eur_ret_j1,-1.400081,0.172459,135.0,0.280707,18,19" | atome: E068.1) ; OAT J+1 Welch p = 0,508 (Mann-Whitney p = 0,927) (src: <output/ttest_hawkish_vs_dovish.csv#L4> | extrait: "0.673265,0.507777,174.500000,0.927089,18.000000,19.000000" | atome: E068.2). En régression avec erreurs HC3, le coefficient du score vaut 0,0064 sur la variation de l'EUR/USD à J+1 (p = 0,122, R² = 0,047) (src: <output/ols_summary.txt> | extrait: "sentiment_lm coef 0.0064" | atome: E069.1) et -5,51 pb sur celle de l'OAT (p = 0,552, R² = 0,018) (src: <output/ols_summary.txt> | extrait: "sentiment_lm coef -5.5062" | atome: E069.2) ; n = 55 dans les deux cas. Les nuages de points correspondants sont les figures 3 (OAT, figures/fig03_scatter_sentiment_oat.png) et 3b (EUR/USD).

![Figure 4 — Variation moyenne à J+1 par tercile de tonalité, EUR/USD et OAT 10 ans (IC 95 %).](../figures/fig04_terciles_barplot.png)

*Figure 4 — Variation moyenne à J+1 par tercile de tonalité, EUR/USD et OAT 10 ans (IC 95 %).* (src: <figures/> | extrait: "fig01_sentiment_timeseries.png fig02_sentiment_histogram.png fig03_scatter_sentiment_oat.png fig03b_scatter_sentiment_eurusd.png fig04_terciles_barplot.png" | atome: E070.1) (src: <output/ttest_hawkish_vs_dovish.csv#L2> | extrait: "eur_ret_j1,-1.400081,0.172459,135.0,0.280707,18,19" | atome: E068.1) (src: <output/ttest_hawkish_vs_dovish.csv#L4> | extrait: "0.673265,0.507777,174.500000,0.927089,18.000000,19.000000" | atome: E068.2)

## 5. Limites, extensions, implications

### Limites méthodologiques

Le guide impose de reconnaître cinq limites (src: <ref/guide.md#L765> | extrait: "Bag-of-words. Le score LM ignore l'ordre des mots et la négation." | atome: E087.1). Sac de mots : le score ignore l'ordre et la négation (« growth is not strong » compte « strong » comme positif). Non-spécificité de LM : construit sur des 10-K, il classe négatifs « tightening » et « easing », deux termes centraux du vocabulaire monétaire (src: <notebooks/01_corpus_exploration.ipynb> | extrait: "('tightening', 51) … ('easing', 42)" | atome: E074.10) ; c'est l'explication la plus directe de l'échec de la convention de signe. Taille d'échantillon : 55 observations donnent des intervalles de confiance larges (figure 4). Simultanéité : d'autres nouvelles (données américaines, Fed) tombent dans les fenêtres J+1 et J+5. Endogénéité : le ton de la BCE réagit aux marchés récents, aucune corrélation ne se lit comme un effet causal. S'y ajoute la précision de la série OAT, publiée avec 2 décimales entre août 2020 et juillet 2026, soit une résolution de 1 pb sur la plus grande partie de l'échantillon (src: <data/market/raw/Webstat_Export_fr_FM.D.FR.EUR.FR2.BB.FRMOYTEC10.HSTA.csv#L2325> | extrait: "2020-08-03;-0,225" | atome: E058.3).

### Extensions

Annoter quelques centaines de phrases BCE en hawkish/dovish/neutre et affiner un modèle BERT ; séparer le ton par thème (inflation, croissance, risques) ; étendre le pipeline à la Fed et à la Banque d'Angleterre ; mesurer des réactions intrajournalières autour de la publication ; comparer avec un LLM utilisé comme annotateur (src: <ref/guide.md#L775> | extrait: "Fine-tuning BERT sur corpus BCE. Annoter manuellement 200 phrases en hawkish/dovish/neutre" | atome: E088.1).

### Implications pour un économiste de marché

Un dictionnaire financier générique ne mesure pas l'orientation monétaire de la BCE : il mesure le ton conjoncturel du texte, sombre quand l'inflation et les risques dominent, ce qui coïncide avec les phases de resserrement. Utilisé tel quel dans un tableau de bord, il donnerait un signal de sens contraire à l'intuition ; une fois la convention inversée, il s'aligne sur les taux mais pas sur le change, et sans significativité. Il reste utile pour objectiver le ton conjoncturel d'un communiqué à l'autre, relu à côté des décisions (src: <output/convention_check.csv> | extrait: "convention_sign_retained,-1.000000" | atome: E051.1) (src: <notebooks/01_corpus_exploration.ipynb> | extrait: "('tightening', 51) … ('easing', 42)" | atome: E074.10).

### Reproductibilité

Code, données et sorties au commit f6fab2a du dépôt public github.com/jcag-analytics/ecb-sentiment-analysis (src: <.git> | extrait: "git rev-parse --short HEAD = f6fab2a" | atome: E074.9b) (src: <https://api.github.com/repos/jcag-analytics/ecb-sentiment-analysis> | extrait: ""visibility": "public"" | atome: E076.2), licence MIT ; « python run.py » reconstruit toutes les sorties depuis un clone neuf (src: <log/t7_docker_log.txt> | extrait: "T7_EXIT_OK 24s" | atome: E010.1).

## Sources

| Atome | Source | Extrait |
|---|---|---|
| E074.9b | .git | git rev-parse --short HEAD = f6fab2a |
| E003.56 | data/ecb_statements/_sources.csv | ls data/ecb_statements/*.txt | wc -l = 55 |
| E050.1 | data/processed/sentiment_timeseries.csv | sentiment = (n_pos - n_neg) / denom if denom else 0.0 |
| E074.1 | data/processed/sentiment_timeseries.csv | mean -0.3183 median -0.3115 std 0.1815 |
| E051.1 | output/convention_check.csv | convention_sign_retained,-1.000000 |
| E066.1 | output/correlations.csv#L2 | eur_ret_j1,55,0.20953,0.124704,0.162316,0.236417 |
| E066.2 | output/correlations.csv#L3 | eur_ret_j5,55,0.258967,0.056243,0.155497,0.256952 |
| E066.3 | output/correlations.csv#L4 | oat_bp_j1,55,-0.116191,0.39824,0.02241,0.870991 |
| E066.4 | output/correlations.csv#L5 | oat_bp_j5,55,-0.202847,0.137467,-0.092356,0.502456 |
| E051.2 | https://www.ecb.europa.eu/stats/policy_and_exchange_rates/key_ecb_interest_rates/html/index.en.html | Date (with effect from) Deposit facility Main refinancing operations Marginal lending facility |
| E017.1 | ref/guide.md#L39 | Documents : Monetary policy statements publiés après chaque réunion du Conseil des gouverneurs (~8 par an). |
| E040.1 | src/scrape_ecb.py | DELAY_SEC = 2.0 # src: guide l.167 |
| E019.1 | ref/guide.md#L44 | Pas de press conference transcripts (Q&A), uniquement les statements écrits. |
| E015.1 | ref/guide.md#L37 | Période : janvier 2020 à décembre 2026 |
| E043.2 | https://sraf.nd.edu/loughranmcdonald-master-dictionary/ | Updated: March, 2026 … Loughran-McDonald_MasterDictionary_1993-2025.csv |
| E046.1 | notebooks/01_corpus_exploration.ipynb | Taille des listes LM : 347 positifs, 2345 négatifs, 297 incertitude |
| E074.6 | ref/guide.md#L766 | LM a été construit sur rapports annuels d'entreprises US (10-K), pas sur communications de banques centrales. |
| E052.1 | src/sentiment_lm.py | uncertainty = n_unc / n if n else 0.0 |
| E011.1 | data/processed/sentiment_timeseries.csv | SHA256 identique : 1bceed206d0bf851ffba65f9ea1b066a3f904e779e57ae5639e913b0381c157d |
| E049.2 | data/processed/sentiment_robustness.csv | Le projet retient (a) par défaut et documente (b) comme robustness check. |
| E047.1 | https://huggingface.co/ProsusAI/finbert | ProsusAI/finbert (page modèle, HTTP 200) |
| META.H5.1 | output/convention_check.csv | convention_sign_retained,-1.000000 |
| E057.1 | https://query1.finance.yahoo.com/v8/finance/chart/EURUSD=X | 2019-12-02 close 1.101904 |
| E058.1 | data/market/raw/Webstat_Export_fr_FM.D.FR.EUR.FR2.BB.FRMOYTEC10.HSTA.csv#L2 | Code série :;FM.D.FR.EUR.FR2.BB.FRMOYTEC10.HSTA |
| E058.2 | https://webstat.banque-france.fr/api/explore/v2.1/catalog/datasets/fm-d-fr-eur-fr2-bb-frmoytec10-hsta | Taux de l'Echéance Constante - 10 ans |
| META.H8.1 | https://webstat.banque-france.fr/api/explore/v2.1/catalog/datasets/fm-d-fr-eur-fr2-bb-frmoytec10-hsta | Taux de l'Echéance Constante - 10 ans |
| E062.1 | src/market_data.py | Date du k-ième jour coté strictement après start_date (guide l.473-478). |
| E063.1 | src/market_data.py | row["eur_ret_j1"] = np.log(row["eurusd_j1"] / row["eurusd_j0"]) # src: guide l.498 |
| E064.1 | src/market_data.py | row["oat_bp_j1"] = (row["oat10y_j1"] - row["oat10y_j0"]) * 100 # src: guide l.504 |
| E065.1 | data/processed/merged_ecb_market.csv | notna().mean() = 1.000 |
| E065.2 | data/processed/merged_ecb_market.csv | notna().mean() = 1.000 |
| E056.1 | data/processed/sentiment_timeseries.csv | min sentiment_lm au 2020-03-12 = -0.6667 |
| E074.3 | output/descriptive_by_year.csv | year,n,sentiment_mean,hikes,cuts,holds,dfr_change_bp |
| E055.1 | ref/guide.md#L421 | le plus haut score doit tomber sur un communiqué 2022–2023 |
| E074.2 | notebooks/01_corpus_exploration.ipynb | ('decline', 83), ('against', 74), ('declined', 69), ('weaker', 60), ('weak', 53), ('tightening', 51) … ('easing', 42) |
| E054.1 | data/processed/sentiment_timeseries.csv | std = 0.1815 |
| E074.7 | data/processed/sentiment_robustness.csv | mean -0.1151 corr 0.8608 |
| E074.5 | output/convention_check.csv | mean_sentiment_cut,-0.289289 mean_sentiment_hike,-0.387564 mean_sentiment_hold,-0.301208 |
| E067.1 | output/correlations.csv#L2 | eur_ret_j1,55,0.209530 |
| E067.2 | output/correlations.csv#L4 | oat_bp_j1,55,-0.116191 |
| E012.1 | output/correlations.csv#L3 | eur_ret_j5,55,0.258967,0.056243 |
| E074.8 | data/processed/merged_ecb_market.csv | median |eur_ret_j1| = 0.003538 |
| E064.2 | ref/guide.md#L519 | Variation OAT 10 ans à J+1 typique : quelques bps. |
| E068.1 | output/ttest_hawkish_vs_dovish.csv#L2 | eur_ret_j1,-1.400081,0.172459,135.0,0.280707,18,19 |
| E068.2 | output/ttest_hawkish_vs_dovish.csv#L4 | 0.673265,0.507777,174.500000,0.927089,18.000000,19.000000 |
| E069.1 | output/ols_summary.txt | sentiment_lm coef 0.0064 |
| E069.2 | output/ols_summary.txt | sentiment_lm coef -5.5062 |
| E087.1 | ref/guide.md#L765 | Bag-of-words. Le score LM ignore l'ordre des mots et la négation. |
| E074.10 | notebooks/01_corpus_exploration.ipynb | ('tightening', 51) … ('easing', 42) |
| E058.3 | data/market/raw/Webstat_Export_fr_FM.D.FR.EUR.FR2.BB.FRMOYTEC10.HSTA.csv#L2325 | 2020-08-03;-0,225 |
| E088.1 | ref/guide.md#L775 | Fine-tuning BERT sur corpus BCE. Annoter manuellement 200 phrases en hawkish/dovish/neutre |
| E076.2 | https://api.github.com/repos/jcag-analytics/ecb-sentiment-analysis | "visibility": "public" |
| E010.1 | log/t7_docker_log.txt | T7_EXIT_OK 24s |
| E070.1 | figures/ | fig01_sentiment_timeseries.png fig02_sentiment_histogram.png fig03_scatter_sentiment_oat.png fig03b_scatter_sentiment_eurusd.png fig04_terciles_barplot.png |
| E074.4 | output/terciles.csv | 0.001196,0.000392,-0.001270 |