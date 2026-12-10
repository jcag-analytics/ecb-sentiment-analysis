"""Analyse économétrique et figures (étape S5).

Sources méthodologiques (guide) :
- Corrélations Pearson et Spearman du sentiment avec les 4 variations de marché : l.526-537.
- Terciles de sentiment et test de Welch hawkish contre dovish : l.542-563 (Mann-Whitney ajouté, l.543).
- Régression MCO avec erreurs HC3 : l.566-579.
- Figures PNG 300 dpi : l.583-589.
- Convention de signe : l.352 (score élevé = hawkish, à vérifier contre les décisions de taux) et
  hypothèse H5 du prompt méta (si la vérification l'infirme, on inverse la convention et on le consigne).

Les variables OAT ne sont analysées que si data/market/oat10y_daily.csv existe.
"""
import os

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import statsmodels.api as sm
from scipy.stats import mannwhitneyu, pearsonr, spearmanr, ttest_ind, t as student_t

np.random.seed(42)  # src: guide l.120
OUT = "output"
FIG = "figures"
MERGED = "data/processed/merged_ecb_market.csv"
DECISIONS = "data/processed/ecb_decisions.csv"
MARKET_VARS = ["eur_ret_j1", "eur_ret_j5", "oat_bp_j1", "oat_bp_j5"]
BLUE, ORANGE, INK, INK2, GRID = "#257de0", "#f47230", "#191919", "#666666", "#e6e6e6"
plt.rcParams.update({"font.family": "DejaVu Sans", "font.size": 9, "axes.edgecolor": INK2,
                     "axes.labelcolor": INK, "xtick.color": INK2, "ytick.color": INK2,
                     "axes.spines.top": False, "axes.spines.right": False})


def load():
    m = pd.read_csv(MERGED, parse_dates=["date"])
    d = pd.read_csv(DECISIONS, parse_dates=["date"])
    return m.merge(d[["date", "decision", "dfr_change_bp"]], on="date", how="left")


def convention_check(m):
    """Compare le score aux décisions de taux ; renvoie +1 (convention du guide) ou -1 (inversée, H5)."""
    pr, pp = pearsonr(m["sentiment_lm"], m["dfr_change_bp"])
    sr, sp = spearmanr(m["sentiment_lm"], m["dfr_change_bp"])
    by = m.groupby("decision")["sentiment_lm"].agg(["mean", "std", "count"])
    hike = m.loc[m.decision == "hike", "sentiment_lm"]
    cut = m.loc[m.decision == "cut", "sentiment_lm"]
    t, tp = ttest_ind(hike, cut, equal_var=False)
    sign = 1 if pr > 0 else -1
    rows = [dict(test="pearson_sentiment_vs_dfr_change", stat=pr, p_value=pp, n=len(m)),
            dict(test="spearman_sentiment_vs_dfr_change", stat=sr, p_value=sp, n=len(m)),
            dict(test="welch_t_hike_vs_cut", stat=t, p_value=tp, n=len(hike) + len(cut))]
    rows += [dict(test=f"mean_sentiment_{k}", stat=v["mean"], p_value=np.nan, n=int(v["count"])) for k, v in by.iterrows()]
    rows.append(dict(test="convention_sign_retained", stat=sign, p_value=np.nan, n=len(m)))
    pd.DataFrame(rows).to_csv(f"{OUT}/convention_check.csv", index=False, float_format="%.6f")
    return sign


def correlations(m):
    rows = []
    for y in MARKET_VARS:
        sub = m[["sentiment_lm", y]].dropna()
        if len(sub) < 3:
            rows.append(dict(variable=y, n=len(sub), pearson_r=np.nan, pearson_p=np.nan,
                             spearman_rho=np.nan, spearman_p=np.nan, status="données indisponibles"))
            continue
        pr, pp = pearsonr(sub["sentiment_lm"], sub[y])
        sr, sp = spearmanr(sub["sentiment_lm"], sub[y])
        rows.append(dict(variable=y, n=len(sub), pearson_r=pr, pearson_p=pp,
                         spearman_rho=sr, spearman_p=sp, status="ok"))
    df = pd.DataFrame(rows)
    df.to_csv(f"{OUT}/correlations.csv", index=False, float_format="%.6f")
    return df


def terciles(m, sign):
    """Terciles sur le score orienté (sign × sentiment) : bas = dovish, haut = hawkish."""
    score = sign * m["sentiment_lm"]
    q = score.quantile([1 / 3, 2 / 3])
    m["tercile"] = np.where(score <= q.iloc[0], "dovish", np.where(score <= q.iloc[1], "neutral", "hawkish"))
    rows, tests = [], []
    for y in MARKET_VARS:
        if m[y].notna().sum() < 3:
            continue
        g = m.groupby("tercile")[y].agg(["mean", "std", "count"]).reindex(["dovish", "neutral", "hawkish"])
        for k, v in g.iterrows():
            half = student_t.ppf(0.975, v["count"] - 1) * v["std"] / np.sqrt(v["count"])
            rows.append(dict(variable=y, tercile=k, mean=v["mean"], std=v["std"], count=int(v["count"]),
                             ci95_low=v["mean"] - half, ci95_high=v["mean"] + half))
        a = m.loc[m.tercile == "hawkish", y].dropna()
        b = m.loc[m.tercile == "dovish", y].dropna()
        t, p = ttest_ind(a, b, equal_var=False)
        u, up = mannwhitneyu(a, b, alternative="two-sided")
        tests.append(dict(variable=y, welch_t=t, welch_p=p, mannwhitney_u=u, mannwhitney_p=up,
                          n_hawkish=len(a), n_dovish=len(b)))
    pd.DataFrame(rows).to_csv(f"{OUT}/terciles.csv", index=False, float_format="%.8f")
    pd.DataFrame(tests).to_csv(f"{OUT}/ttest_hawkish_vs_dovish.csv", index=False, float_format="%.6f")
    return q


def ols(m):
    """MCO avec erreurs HC3 : variation J+1 sur sentiment et incertitude (guide l.571-578)."""
    lines, rows = [], []
    for y in ["oat_bp_j1", "eur_ret_j1"]:
        sub = m[["sentiment_lm", "uncertainty_lm", y]].dropna()
        if len(sub) < 10:
            lines.append(f"=== {y} : données indisponibles (n={len(sub)}) ===\n")
            continue
        X = sm.add_constant(sub[["sentiment_lm", "uncertainty_lm"]])
        res = sm.OLS(sub[y], X).fit(cov_type="HC3")
        lines.append(f"=== {y} ===\n{res.summary()}\n")
        for k in res.params.index:
            rows.append(dict(dependent=y, regressor=k, coef=res.params[k], se_hc3=res.bse[k],
                             p_value=res.pvalues[k], r2=res.rsquared, n=int(res.nobs)))
    open(f"{OUT}/ols_summary.txt", "w").write("\n".join(lines))
    pd.DataFrame(rows).to_csv(f"{OUT}/ols_coefficients.csv", index=False, float_format="%.8f")


def by_year(m):
    g = m.groupby(m.date.dt.year).agg(n=("sentiment_lm", "size"), sentiment_mean=("sentiment_lm", "mean"),
                                       hikes=("decision", lambda s: (s == "hike").sum()),
                                       cuts=("decision", lambda s: (s == "cut").sum()),
                                       holds=("decision", lambda s: (s == "hold").sum()),
                                       dfr_change_bp=("dfr_change_bp", "sum"))
    g.index.name = "year"
    g.to_csv(f"{OUT}/descriptive_by_year.csv", float_format="%.6f")


def figures(m, q, sign):
    os.makedirs(FIG, exist_ok=True)
    # Figure 1 — série temporelle avec décisions repères
    fig, ax = plt.subplots(figsize=(6.5, 3.2))
    ax.grid(axis="y", color=GRID, lw=0.6)
    ax.plot(m.date, m.sentiment_lm, color=BLUE, lw=2, marker="o", ms=3.5, zorder=3)
    marks = {"2020-03-12": "12/03/2020\nchoc Covid", "2022-07-21": "21/07/2022\n1re hausse",
             "2023-09-14": "14/09/2023\ndernière hausse", "2024-06-06": "06/06/2024\n1re baisse",
             "2026-06-11": "11/06/2026\nreprise des hausses"}
    for i, (d, lab) in enumerate(marks.items()):
        d = pd.Timestamp(d)
        ax.axvline(d, color=INK2, lw=0.8, ls=":", zorder=1)
        ax.annotate(lab, (d, 0.33 if i % 2 == 0 else 0.17), fontsize=6.5, color=INK2, ha="center", va="bottom",
                    bbox=dict(facecolor="white", edgecolor="none", pad=0.5))
    ax.set_ylim(-0.75, 0.45)
    ax.set_ylabel("Score LM (n_pos − n_neg)/(n_pos + n_neg)")
    ax.set_title("Score de tonalité Loughran-McDonald par communiqué BCE, 2020-2026 (n=55)", fontsize=9.5, loc="left")
    fig.text(0.01, 0.01, "Source : statements BCE, dictionnaire LM 1993-2025 ; repères : tableau des taux directeurs BCE.",
             fontsize=6.5, color=INK2)
    fig.tight_layout(rect=(0, 0.03, 1, 1))
    fig.savefig(f"{FIG}/fig01_sentiment_timeseries.png", dpi=300)
    plt.close(fig)
    # Figure 2 — histogramme avec quantiles 1/3 et 2/3 du score brut
    raw_q = m.sentiment_lm.quantile([1 / 3, 2 / 3])
    fig, ax = plt.subplots(figsize=(6.5, 3))
    ax.hist(m.sentiment_lm, bins=14, color=BLUE, edgecolor="white", linewidth=2)
    for v, lab in zip(raw_q, ["q 1/3", "q 2/3"]):
        ax.axvline(v, color=INK, lw=1, ls="--")
        ax.text(v, ax.get_ylim()[1] * 0.95, f" {lab} = {v:.3f}", fontsize=7, color=INK, va="top")
    ax.axvline(0, color=INK2, lw=0.8)
    ax.set_xlabel("Score LM")
    ax.set_ylabel("Nombre de communiqués")
    ax.set_title(f"Distribution du score LM (moyenne {m.sentiment_lm.mean():.3f}, écart-type {m.sentiment_lm.std():.3f}, n={len(m)})",
                 fontsize=9.5, loc="left")
    fig.tight_layout()
    fig.savefig(f"{FIG}/fig02_sentiment_histogram.png", dpi=300)
    plt.close(fig)
    # Figure 3 — nuages de points (OAT si disponible, EUR/USD toujours)
    for y, fname, ylab, scale, title in [
            ("oat_bp_j1", "fig03_scatter_sentiment_oat.png", "Variation OAT 10 ans J0→J+1 (pb)", 1,
             "Score LM et variation de l'OAT 10 ans à J+1, par communiqué"),
            ("eur_ret_j1", "fig03b_scatter_sentiment_eurusd.png", "Variation log EUR/USD J0→J+1 (pb)", 1e4,
             "Score LM et variation de l'EUR/USD à J+1, par communiqué")]:
        sub = m[["sentiment_lm", y]].dropna()
        if len(sub) < 3:
            continue
        fig, ax = plt.subplots(figsize=(5.5, 3.4))
        ax.grid(color=GRID, lw=0.6)
        ax.scatter(sub.sentiment_lm, sub[y] * scale, s=22, color=BLUE, edgecolor="white", linewidth=1, zorder=3)
        b, a = np.polyfit(sub.sentiment_lm, sub[y] * scale, 1)
        xs = np.linspace(sub.sentiment_lm.min(), sub.sentiment_lm.max(), 50)
        ax.plot(xs, a + b * xs, color=ORANGE, lw=2)
        r, p = pearsonr(sub.sentiment_lm, sub[y])
        ax.text(0.98, 0.97, f"Droite MCO ; Pearson r = {r:.3f} (p = {p:.3f}), n = {len(sub)}",
                transform=ax.transAxes, fontsize=7.5, color=INK, va="top", ha="right",
                bbox=dict(facecolor="white", edgecolor="none", pad=1))
        ax.set_xlabel("Score LM")
        ax.set_ylabel(ylab)
        ax.set_title(title, fontsize=9.5, loc="left")
        fig.tight_layout()
        fig.savefig(f"{FIG}/{fname}", dpi=300)
        plt.close(fig)
    # Figure 4 — moyennes par tercile avec IC 95 %
    t = pd.read_csv(f"{OUT}/terciles.csv")
    vars_ok = [v for v in ["eur_ret_j1", "oat_bp_j1"] if v in set(t.variable)]
    fig, axes = plt.subplots(1, len(vars_ok), figsize=(max(5.5, 3.4 * len(vars_ok)), 3.1), squeeze=False)
    for ax, v in zip(axes[0], vars_ok):
        s = t[t.variable == v].set_index("tercile").reindex(["dovish", "neutral", "hawkish"])
        sc = 1e4 if v.startswith("eur") else 1
        ax.grid(axis="y", color=GRID, lw=0.6)
        ax.bar(range(3), s["mean"] * sc, width=0.55, color=BLUE, zorder=2)
        ax.errorbar(range(3), s["mean"] * sc, yerr=[(s["mean"] - s["ci95_low"]) * sc, (s["ci95_high"] - s["mean"]) * sc],
                    fmt="none", ecolor=INK, elinewidth=1, capsize=3, zorder=3)
        ax.axhline(0, color=INK2, lw=0.8)
        ax.set_xticks(range(3), [f"{k}\n(n={int(c)})" for k, c in zip(s.index, s["count"])])
        ax.set_ylabel("EUR/USD J+1 (pb, log)" if sc != 1 else "OAT 10 ans J+1 (pb)")
    fig.suptitle("Variation moyenne à J+1 par tercile de tonalité\n(barres : IC 95 %)", fontsize=9.5, x=0.02, ha="left")
    conv = "convention inversée (H5) : tercile hawkish = scores LM les plus bas" if sign < 0 else "convention du guide : hawkish = scores LM les plus hauts"
    fig.text(0.02, 0.01, conv, fontsize=6.5, color=INK2)
    fig.tight_layout(rect=(0, 0.04, 1, 0.88))
    fig.savefig(f"{FIG}/fig04_terciles_barplot.png", dpi=300)
    plt.close(fig)


def flatten_png(folder=FIG):
    """Convertit les PNG en RGB opaque (certains lecteurs .docx rognent les PNG à canal alpha)."""
    from PIL import Image
    for f in sorted(os.listdir(folder)):
        if f.endswith(".png"):
            im = Image.open(os.path.join(folder, f))
            if im.mode == "RGBA":
                bg = Image.new("RGB", im.size, "white")
                bg.paste(im, mask=im.split()[3])
                bg.save(os.path.join(folder, f), dpi=(300, 300))


def main():
    os.makedirs(OUT, exist_ok=True)
    m = load()
    sign = convention_check(m)
    correlations(m)
    q = terciles(m, sign)
    ols(m)
    by_year(m)
    figures(m, q, sign)
    flatten_png()
    print(pd.read_csv(f"{OUT}/correlations.csv").to_string())
    print("convention sign:", sign)


if __name__ == "__main__":
    main()
