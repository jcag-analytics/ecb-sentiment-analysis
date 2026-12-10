"""Décisions de taux de la BCE par réunion (étape S5, contrôle de la convention de signe).

Le guide (l.352) demande de vérifier empiriquement la convention « score élevé = hawkish »
« contre les décisions de politique monétaire connues ». Source des décisions : tableau officiel
des taux directeurs de la BCE,
https://www.ecb.europa.eu/stats/policy_and_exchange_rates/key_ecb_interest_rates/html/index.en.html
Une réunion est classée hausse ou baisse si une variation du taux de la facilité de dépôt
prend effet dans les 21 jours suivants ; sinon, statu quo.
Sortie : data/processed/ecb_decisions.csv (date, decision, dfr_change_bp, dfr_after, effective_date).
"""
import io
import os
import re

import pandas as pd
import requests

URL = "https://www.ecb.europa.eu/stats/policy_and_exchange_rates/key_ecb_interest_rates/html/index.en.html"
RAW = "data/raw_html/key_ecb_interest_rates.html"
OUT = "data/processed/ecb_decisions.csv"
MONTHS = {m: i for i, m in enumerate(["jan", "feb", "mar", "apr", "may", "jun", "jul", "aug", "sep", "oct", "nov", "dec"], 1)}


def load_rate_changes():
    """Lit le tableau officiel : une ligne par date d'effet avec le taux de la facilité de dépôt."""
    if not os.path.exists(RAW):
        r = requests.get(URL, timeout=30, headers={"User-Agent": "ecb-sentiment-research/1.0"})
        r.raise_for_status()
        os.makedirs(os.path.dirname(RAW), exist_ok=True)
        with open(RAW, "w", encoding="utf-8") as f:
            f.write(r.text)
    t = pd.read_html(io.StringIO(open(RAW, encoding="utf-8").read()))[0]
    t.columns = ["year", "day_month", "dfr", "mro_fixed", "mro_min_bid", "mlf"]
    t["year"] = pd.to_numeric(t["year"], errors="coerce").ffill()  # l'année n'est pas répétée sur chaque ligne ancienne
    rows = []
    for _, r in t.iterrows():
        m = re.match(r"(\d{1,2})\s+([A-Za-z]{3})", str(r["day_month"]))
        if not m:
            continue
        d = pd.Timestamp(int(r["year"]), MONTHS[m.group(2).lower()], int(m.group(1)))
        rows.append((d, float(str(r["dfr"]).replace("\u2212", "-"))))
    return pd.DataFrame(rows, columns=["effective_date", "dfr"]).sort_values("effective_date").reset_index(drop=True)


def classify_meetings(meeting_dates):
    """Associe à chaque réunion la variation de taux qui prend effet dans les 21 jours."""
    ch = load_rate_changes()
    ch["prev_dfr"] = ch["dfr"].shift(1)
    out = []
    for d in pd.to_datetime(meeting_dates):
        win = ch[(ch.effective_date > d) & (ch.effective_date <= d + pd.Timedelta(days=21))]
        if len(win):
            r = win.iloc[0]
            bp = round((r.dfr - r.prev_dfr) * 100)
            dec = "hike" if bp > 0 else "cut" if bp < 0 else "hold"
            out.append(dict(date=d, decision=dec, dfr_change_bp=bp, dfr_after=r.dfr, effective_date=r.effective_date))
        else:
            prev = ch[ch.effective_date <= d]
            out.append(dict(date=d, decision="hold", dfr_change_bp=0,
                            dfr_after=prev.dfr.iloc[-1] if len(prev) else None, effective_date=pd.NaT))
    df = pd.DataFrame(out)
    df.to_csv(OUT, index=False, date_format="%Y-%m-%d")
    return df


if __name__ == "__main__":
    s = pd.read_csv("data/processed/sentiment_timeseries.csv", parse_dates=["date"])
    print(classify_meetings(s["date"]).decision.value_counts())
