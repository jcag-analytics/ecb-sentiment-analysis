"""Collecte des monetary policy statements de la BCE, 2020-2026 (étape S1).

Sources méthodologiques :
- Guide, l.145 : page d'index officielle
  https://www.ecb.europa.eu/press/pressconf/html/index.en.html
  (redirige en HTTP 301 vers
  https://www.ecb.europa.eu/press/press_conference/monetary-policy-statement/html/index.en.html).
- Guide, l.160-243 : script de référence (option B) — délai de 2 s par requête, user-agent explicite.

Écarts par rapport au script de référence du guide (constatés le 2026-12-10) :
1. L'index ne contient plus les liens en dur : il charge un fichier par année
   (attribut `data-snippets`), soit `<année>/html/index_include.en.html`. On lit
   directement ces fichiers.
2. Les URL ont changé de forme :
   `/press/press_conference/monetary-policy-statement/YYYY/html/ecb.isYYMMDD~hash.en.html`
   au lieu de `/press/pressconf/YYYY/html/ecb.isYYMMDD...`. L'expression régulière
   accepte les deux formes.
3. On conserve les paragraphes `<p>` du statement situés après la date de publication,
   sans les intertitres `<h2>`, et on coupe avant la phrase
   « We are now ready to take your questions » (exclusion du Q&A, guide l.44 et l.219).
"""
import csv
import hashlib
import os
import re
import time
from datetime import datetime, timezone

import requests
from bs4 import BeautifulSoup

BASE = "https://www.ecb.europa.eu"
INDEX_URL = f"{BASE}/press/pressconf/html/index.en.html"  # src: guide l.145
YEAR_INCLUDE = BASE + "/press/press_conference/monetary-policy-statement/{y}/html/index_include.en.html"
OUT_DIR = "data/ecb_statements"
RAW_DIR = "data/raw_html"
SOURCES_CSV = os.path.join(OUT_DIR, "_sources.csv")
HEADERS = {"User-Agent": "ecb-sentiment-research/1.0 (academic research; contact via GitHub repository)"}
DELAY_SEC = 2.0  # src: guide l.167 « 1 requête / 2 secondes »
YEARS = range(2020, 2027)  # src: guide l.37 « janvier 2020 à décembre 2026 »
QA_MARKER = r"We are now ready to take your questions"  # src: guide l.219
BOILERPLATE = re.compile(r"^(Jump to the transcript of the questions and answers|The first paragraph of the last question was updated on .*)$")
URL_RE = re.compile(
    r"/press/(?:pressconf|press_conference/monetary-policy-statement)/(\d{4})/html/ecb\.is(\d{6})(?:~[^.\"]+)?\.en\.html"
)


def fetch(url):
    """GET avec user-agent explicite et pause de politesse ; renvoie (status, texte)."""
    r = requests.get(url, headers=HEADERS, timeout=30)
    r.raise_for_status()
    time.sleep(DELAY_SEC)
    return r.status_code, r.text


def list_statement_urls():
    """Renvoie la liste triée [(date_iso, url_absolue)] des statements 2020-2026."""
    items = set()
    for y in YEARS:
        _, html = fetch(YEAR_INCLUDE.format(y=y))
        for m in URL_RE.finditer(html):
            ymd = m.group(2)
            iso = f"20{ymd[0:2]}-{ymd[2:4]}-{ymd[4:6]}"
            items.add((iso, BASE + m.group(0)))
    return sorted(items)


def extract_statement_text(html):
    """Extrait le statement : un paragraphe par ligne, sans en-tête, sans Q&A."""
    soup = BeautifulSoup(html, "html.parser")
    main = soup.find("main") or soup
    date_p = main.find("p", class_="ecb-publicationDate")
    paras = date_p.find_all_next("p") if date_p else main.find_all("p")
    lines = []
    for p in paras:
        if p.get("class"):
            continue
        t = " ".join(p.get_text(" ", strip=True).split())
        if not t:
            continue
        if re.search(QA_MARKER, t) or t == "* * *":
            break
        if BOILERPLATE.search(t):  # lien de navigation ou note éditoriale, pas du statement
            continue
        lines.append(t)
    return "\n".join(lines) + "\n"


def sha256(b):
    return hashlib.sha256(b).hexdigest()


def main():
    os.makedirs(OUT_DIR, exist_ok=True)
    os.makedirs(RAW_DIR, exist_ok=True)
    urls = list_statement_urls()
    print(f"Found {len(urls)} statements to fetch.")
    prev = {}
    if os.path.exists(SOURCES_CSV):
        with open(SOURCES_CSV, encoding="utf-8") as f:
            prev = {r["date"]: r for r in csv.DictReader(f)}
    rows = []
    for iso, url in urls:
        out = os.path.join(OUT_DIR, f"{iso}.txt")
        raw = os.path.join(RAW_DIR, f"{iso}.html")
        if os.path.exists(raw) and iso in prev:
            # HTML déjà collecté : on conserve le statut et la date de la collecte d'origine
            status, fetch_date = prev[iso]["fetch_status"], prev[iso]["fetch_date"]
            html = open(raw, encoding="utf-8").read()
        else:
            status, html = fetch(url)
            fetch_date = datetime.now(timezone.utc).isoformat(timespec="seconds")
            with open(raw, "w", encoding="utf-8") as f:
                f.write(html)
        text = extract_statement_text(html)
        with open(out, "w", encoding="utf-8") as f:
            f.write(text)
        rows.append(dict(
            atom_id=f"E003.{len(rows) + 1}", date=iso, file=out, source_url=url, fetch_status=status,
            fetch_date=fetch_date,
            n_lines=text.count("\n"), n_chars=len(text),
            first_line=text.split("\n", 1)[0][:120],
            html_sha256=sha256(html.encode("utf-8")), txt_sha256=sha256(text.encode("utf-8")),
        ))
        print(f"wrote {iso} ({len(text)} chars)")
    with open(SOURCES_CSV, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0]))
        w.writeheader()
        w.writerows(rows)


if __name__ == "__main__":
    main()
