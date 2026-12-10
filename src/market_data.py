"""Données de marché et fusion avec la série de sentiment (étape S4).

Sources :
- EUR/USD : Yahoo Finance via `yfinance`, ticker `EURUSD=X`, cours de clôture (guide l.431, l.443-448),
  https://finance.yahoo.com/quote/EURUSD=X
- OAT 10 ans : Banque de France, Webstat, série quotidienne du Taux de l'Échéance Constante 10 ans
  (TEC 10), clé `FM.D.FR.EUR.FR2.BB.FRMOYTEC10.HSTA`
  https://webstat.banque-france.fr/fr/catalogue/fm/FM.D.FR.EUR.FR2.BB.FRMOYTEC10.HSTA
  L'URL du guide (banque-france.fr/fr/statistiques/taux-indicatifs, l.432) répond 404 au 2026-12-10.
  Accès : API Webstat avec clé (variable d'environnement BANQUEDEFRANCE_KEY) OU fichier CSV
  téléchargé à la main depuis Webstat et placé dans data/market/raw/ (procédure du guide, l.455-459).
- Règles de fusion : J0 = clôture du jour du communiqué, J+k = k-ième jour coté suivant (guide l.466) ;
  EUR/USD en variation logarithmique (l.498), OAT en points de base (l.504).
"""
import glob
import io
import os
import re

import numpy as np
import pandas as pd
import requests

EURUSD_CSV = "data/market/eurusd_daily.csv"
OAT_CSV = "data/market/oat10y_daily.csv"
OAT_RAW_GLOB = "data/market/raw/*.csv"
OAT_SERIES = "FM.D.FR.EUR.FR2.BB.FRMOYTEC10.HSTA"
WEBSTAT_API = "https://webstat.banque-france.fr/api/explore/v2.1/catalog/datasets/observations/exports/csv"
START = "2019-12-01"  # src: guide l.451
END = "2026-12-31"


def fetch_eurusd(start=START, end=END, out=EURUSD_CSV):
    """Télécharge la clôture quotidienne EUR/USD et l'écrit en CSV (Date, eurusd)."""
    import yfinance as yf
    df = yf.download("EURUSD=X", start=start, end=end, progress=False, auto_adjust=False)
    if isinstance(df.columns, pd.MultiIndex):  # yfinance >= 0.2.48 renvoie des colonnes à deux niveaux
        df.columns = df.columns.get_level_values(0)
    df = df[["Close"]].rename(columns={"Close": "eurusd"})
    df.index = pd.to_datetime(df.index).tz_localize(None)
    df.index.name = "Date"
    df = df.dropna()
    os.makedirs(os.path.dirname(out), exist_ok=True)
    df.to_csv(out, float_format="%.6f")
    return df


def _parse_webstat_csv(text):
    """Lit un export Webstat et renvoie un DataFrame (date, oat10y).

    Deux formats acceptés :
    - export manuel du portail (fr) : lignes d'en-tête « Titre :;… », « Code série :;… », puis
      une ligne « AAAA-MM-JJ;valeur » par jour, virgule décimale, « - » pour les jours sans cotation ;
    - export de l'API (colonnes time_period / obs_value).
    """
    rows = re.findall(r"^(\d{4}-\d{2}-\d{2});([^;\r\n]*)\s*$", text, flags=re.M)
    if rows and "obs_value" not in text[:2000].lower():
        out = pd.DataFrame(rows, columns=["date", "oat10y"])
        out["date"] = pd.to_datetime(out["date"])
        out["oat10y"] = pd.to_numeric(out["oat10y"].str.replace(",", "."), errors="coerce")  # « - » → NaN
        return out.dropna()
    sep = ";" if text.count(";") > text.count(",") else ","
    raw = pd.read_csv(io.StringIO(text), sep=sep)
    cols = {c.lower(): c for c in raw.columns}
    dcol = cols.get("time_period_start") or cols.get("time_period") or cols.get("date") or raw.columns[0]
    vcol = cols.get("obs_value") or cols.get("value") or raw.columns[-1]
    out = pd.DataFrame({
        "date": pd.to_datetime(raw[dcol], errors="coerce", dayfirst=sep == ";" and "-" not in str(raw[dcol].iloc[0])),
        "oat10y": pd.to_numeric(raw[vcol].astype(str).str.replace(",", "."), errors="coerce"),
    }).dropna()
    return out


def fetch_oat10y(out=OAT_CSV):
    """Charge le TEC 10 quotidien : API Webstat si une clé est fournie, sinon CSV manuel."""
    key = os.environ.get("BANQUEDEFRANCE_KEY")
    if key:
        r = requests.get(WEBSTAT_API, headers={"Authorization": f"Apikey {key}"},
                         params={"refine": f'series_key:"{OAT_SERIES}"', "delimiter": ";"}, timeout=120)
        r.raise_for_status()
        df = _parse_webstat_csv(r.text)
    else:
        files = sorted(glob.glob(OAT_RAW_GLOB))
        if not files:
            if os.path.exists(out):
                return pd.read_csv(out, parse_dates=["date"])
            raise FileNotFoundError(
                "OAT 10 ans : définir BANQUEDEFRANCE_KEY ou déposer l'export Webstat dans data/market/raw/")
        df = _parse_webstat_csv(open(files[-1], encoding="utf-8-sig").read())
    df = df[(df["date"] >= START) & (df["date"] <= END)].sort_values("date")
    os.makedirs(os.path.dirname(out), exist_ok=True)
    df.to_csv(out, index=False, date_format="%Y-%m-%d", float_format="%.4f")
    return df


def business_day_offset(dates_index, start_date, k):
    """Date du k-ième jour coté strictement après start_date (guide l.473-478)."""
    s = pd.Series(dates_index)
    after = s[s > pd.Timestamp(start_date)].reset_index(drop=True)
    return after.iloc[k - 1] if len(after) >= k else pd.NaT


def build_merged(sentiment_csv="data/processed/sentiment_timeseries.csv",
                 eurusd_csv=EURUSD_CSV, oat_csv=OAT_CSV,
                 out_csv="data/processed/merged_ecb_market.csv"):
    """Fusionne sentiment et marché ; niveaux J0/J1/J5 et variations J+1/J+5."""
    sent = pd.read_csv(sentiment_csv, parse_dates=["date"])
    eur = pd.read_csv(eurusd_csv, parse_dates=["Date"]).rename(columns={"Date": "date"}).set_index("date")
    oat = (pd.read_csv(oat_csv, parse_dates=["date"]).set_index("date")
           if os.path.exists(oat_csv) else pd.DataFrame(columns=["oat10y"], index=pd.DatetimeIndex([], name="date")))
    rows = []
    for _, r in sent.iterrows():
        d0 = r["date"]
        row = r.to_dict()
        row["sentiment"] = r["sentiment_lm"]
        for name, ser, col in (("eurusd", eur, "eurusd"), ("oat10y", oat, "oat10y")):
            d1 = business_day_offset(ser.index, d0, 1)
            d5 = business_day_offset(ser.index, d0, 5)
            row[f"{name}_j0"] = ser.loc[d0, col] if d0 in ser.index else np.nan
            row[f"{name}_j1"] = ser.loc[d1, col] if pd.notna(d1) else np.nan
            row[f"{name}_j5"] = ser.loc[d5, col] if pd.notna(d5) else np.nan
        row["eur_ret_j1"] = np.log(row["eurusd_j1"] / row["eurusd_j0"])  # src: guide l.498
        row["eur_ret_j5"] = np.log(row["eurusd_j5"] / row["eurusd_j0"])
        row["oat_bp_j1"] = (row["oat10y_j1"] - row["oat10y_j0"]) * 100  # src: guide l.504
        row["oat_bp_j5"] = (row["oat10y_j5"] - row["oat10y_j0"]) * 100
        rows.append(row)
    merged = pd.DataFrame(rows)
    merged.to_csv(out_csv, index=False, date_format="%Y-%m-%d", float_format="%.10f")
    return merged


if __name__ == "__main__":
    print(len(fetch_eurusd()), "EUR/USD rows")
    try:
        print(len(fetch_oat10y()), "OAT rows")
    except FileNotFoundError as e:
        print("OAT indisponible :", e)
    m = build_merged()
    print(m[["eur_ret_j1", "oat_bp_j1"]].notna().mean())
