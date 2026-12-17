"""Sonde temporaire, 2e passage : or (Bundesbank), Brent (EIA)."""
import io
import requests, pandas as pd
H = {"User-Agent": "tableau-de-bord-personnel/1.0 (usage personnel, non commercial)"}
for cle in ("D.XAU.USD.EA.AC.C04", "D.XAU.USD.EA.AC.C05", "D.XAU.EUR.EA.AC.C04", "D.XAU.USD.CA.AC.A04"):
    r = requests.get(f"https://api.statistiken.bundesbank.de/rest/data/BBEX3/{cle}", params={"format": "csv", "lang": "en", "startPeriod": "2026-12-01"}, headers=H, timeout=(10, 60))
    print(f"== Bundesbank or {cle} : {r.status_code}\n{r.text[:500]}\n…{r.text[-200:]}")
r = requests.get("https://api.statistiken.bundesbank.de/rest/data/BBEX3/D.XAU.USD.EA.AC.C04", params={"format": "csv", "lang": "en", "startPeriod": "1990-01-01", "endPeriod": "1990-01-10"}, headers=H, timeout=(10, 60))
print("== Bundesbank or début", r.status_code, r.text[-300:])
r = requests.get("https://www.eia.gov/dnav/pet/hist_xls/RBRTEd.xls", headers=H, timeout=(10, 60))
x = pd.read_excel(io.BytesIO(r.content), sheet_name=None, header=None)
for n, df in x.items():
    print("== EIA feuille", n, df.shape); print(df.head(5).to_string()[:600]); print(df.tail(3).to_string()[:400])
for u in ("https://api.gold-api.com/price/XAU", "https://data-asg.goldprice.org/dbXRates/USD"):
    try:
        r = requests.get(u, headers=H, timeout=(10, 30)); print("==", u, r.status_code, r.text[:300])
    except Exception as e:
        print("==", u, "ÉCHEC", e)
