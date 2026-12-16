"""Sonde temporaire : que renvoient réellement les sources officielles candidates, vues depuis GitHub ?"""
import re
import requests

H = {"User-Agent": "Mozilla/5.0 (tableau-de-bord; +https://github.com/reko-co/tableau-de-bord)", "Accept": "*/*"}
C = [
    ("MoF Japon (mois)", "https://www.mof.go.jp/english/policy/jgbs/reference/interest_rate/jgbcme.csv", None),
    ("MoF Japon (historique)", "https://www.mof.go.jp/english/policy/jgbs/reference/interest_rate/historical/jgbcme_all.csv", None),
    ("Bundesbank 10 ans", "https://api.statistiken.bundesbank.de/rest/data/BBSIS/D.I.ZST.ZI.EUR.S1311.B.A604.R10XX.R.A.A._Z._Z.A",
     {"format": "csv", "lang": "en", "startPeriod": "2026-12-01"}),
    ("Banque du Canada 10 ans", "https://www.bankofcanada.ca/valet/observations/BD.CDN.10YR.DQ.YLD/json", {"recent": 3}),
    ("Banque du Canada début", "https://www.bankofcanada.ca/valet/observations/BD.CDN.10YR.DQ.YLD/json", {"start_date": "1990-01-01", "end_date": "2001-12-31"}),
    ("RBA F2", "https://www.rba.gov.au/statistics/tables/csv/f2-data.csv", None),
    ("RBA F2 historique", "https://www.rba.gov.au/statistics/tables/csv/f2.1-data.csv", None),
    ("Banque d'Angleterre 10 ans", "https://www.bankofengland.co.uk/boeapps/database/_iadb-fromshowcolumns.asp",
     {"csv.x": "yes", "Datefrom": "01/Nov/2026", "Dateto": "now", "SeriesCodes": "IUDMNZC", "CSVF": "TN", "UsingCodes": "Y", "VPD": "Y", "VFD": "N"}),
    ("ONS inflation", "https://www.ons.gov.uk/economy/inflationandpriceindices/timeseries/d7g7/mm23/data", None),
    ("ABS CPI mensuel", "https://data.api.abs.gov.au/rest/data/ABS,CPI,2.0.0/3.10001.10.50.M", {"startPeriod": "2026-06", "format": "csvfile"}),
    ("ABS structure", "https://data.api.abs.gov.au/rest/dataflow/ABS/CPI/2.0.0", {"references": "datastructure"}),
    ("Japon CPI page 2025", "https://www.stat.go.jp/data/cpi/2025/youshiki/index.html", None),
    ("Japon CPI page longtime", "https://www.stat.go.jp/data/cpi/longtime/index.html", None),
    ("Statistique Canada IPC", "https://www150.statcan.gc.ca/t1/wds/rest/getDataFromVectorsAndLatestNPeriods", "POST"),
    ("Fed NY", "https://markets.newyorkfed.org/api/rates/unsecured/effr/last/2.json", None),
]
for nom, url, p in C:
    print(f"\n===== {nom} =====\n{url}")
    try:
        if p == "POST":
            r = requests.post(url, json=[{"vectorId": 41690973, "latestN": 3}], headers=H, timeout=(10, 40))
        else:
            r = requests.get(url, params=p, headers=H, timeout=(10, 60))
        t = r.content.decode("utf-8", "replace")
        print(f"statut {r.status_code} · {r.headers.get('content-type')} · {len(t)} caractères")
        if nom.startswith("Japon CPI page"):
            print("\n".join(sorted(set(re.findall(r'href="([^"]+\.(?:csv|xlsx?))"', t)))[:60]))
        elif nom == "ABS structure":
            print("\n".join(re.findall(r'<str:Dimension [^>]*id="([^"]+)"[^>]*position="(\d+)"', t)[:10]) if False else
                  str(re.findall(r'Dimension\b[^>]*\bid="([^"]+)"', t)[:12]))
        else:
            print(t[:700].replace("\r", ""))
            print("…")
            print(t[-400:].replace("\r", ""))
    except Exception as e:
        print("ÉCHEC", type(e).__name__, str(e)[:200])
