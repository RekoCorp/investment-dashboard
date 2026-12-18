"""Sonde temporaire : secours possibles pour Yahoo (indices, matières premières, ETF)."""
import json
import requests
H = {"User-Agent": "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0 Safari/537.36",
     "Accept": "application/json,text/plain,*/*"}
def essai(nom, url, params=None, n=700):
    try:
        r = requests.get(url, params=params, headers=H, timeout=(10, 40))
        print(f"\n== {nom} : {r.status_code} · {r.headers.get('content-type')} · {len(r.content)} o\n{r.text[:n]}")
        return r
    except Exception as e:
        print(f"\n== {nom} : ÉCHEC {type(e).__name__} {str(e)[:120]}")
sym = ".N225|.KS11|.AXJO|.NSEI|.SPX|.STOXX50E|.FCHI|.GDAXI|.FTSE|.GSPTSE|.BVSP|.FTMIB|.MXX|.SSEC|@LCO.1|@GC.1|@HG.1|SMH|URA|XJSE-DE|XGDU-DE|CEBL-DE|WNRG-NL"
r = essai("CNBC cours", "https://quote.cnbc.com/quote-html-webservice/restQuote/symbolType/symbol",
          {"symbols": sym, "requestMethod": "itv", "noform": "1", "partnerId": "2", "fund": "1", "exthrs": "1", "output": "json"}, 300)
try:
    for q in r.json()["FormattedQuoteResult"]["FormattedQuote"]:
        print(f"  {q.get('symbol'):10} {q.get('name','')[:28]:28} last={q.get('last')} heure={q.get('last_time')} code={q.get('code')}")
except Exception as e:
    print("  lecture :", e)
for t in ("ALL", "5Y"):
    r = essai(f"CNBC historique {t} .N225", f"https://ts-api.cnbc.com/harmony/app/charts/{t}.json", {"symbol": ".N225"}, 300)
    try:
        b = r.json()["barData"]["priceBars"]; print("  barres :", len(b), b[0], b[-1])
    except Exception as e:
        print("  lecture :", e)
essai("Nasdaq SMH", "https://api.nasdaq.com/api/quote/SMH/historical", {"assetclass": "etf", "fromdate": "2026-12-01", "limit": 30}, 400)
essai("Euronext CAC", "https://live.euronext.com/en/ajax/AwlHistoricalPrice/getFullDownloadAjax/FR0003500008-XPAR",
      {"format": "csv", "decimal_separator": ".", "date_form": "d/m/Y"}, 300)
