"""Sonde temporaire : masse monétaire M2 américaine depuis la Fed (sans clé)."""
import requests
H = {"User-Agent": "tableau-de-bord-personnel/1.0 (usage personnel, non commercial)"}
def essai(nom, url, params=None, n=900):
    try:
        r = requests.get(url, params=params, headers=H, timeout=(10, 60))
        t = r.content.decode("utf-8", "replace")
        print(f"\n== {nom} : {r.status_code} · {r.headers.get('content-type')} · {len(t)}\n{t[:n]}\n… fin : {t[-400:]}")
    except Exception as e:
        print(f"\n== {nom} : ÉCHEC {type(e).__name__} {str(e)[:150]}")
essai("Fed DDP H6 (tout)", "https://www.federalreserve.gov/datadownload/Output.aspx",
      {"rel": "H6", "filetype": "csv", "label": "include", "layout": "seriescolumn", "from": "01/01/2024", "to": "12/31/2026"}, 1500)
essai("Fed H6 courant", "https://www.federalreserve.gov/releases/h6/current/default.htm", None, 300)
essai("FRED graph M2SL", "https://fred.stlouisfed.org/graph/fredgraph.csv", {"id": "M2SL"}, 200)
