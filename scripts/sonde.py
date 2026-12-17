"""Sonde temporaire : sources de secours gratuites, sans clé, vues depuis GitHub."""
import requests
H = {"User-Agent": "tableau-de-bord-personnel/1.0 (usage personnel, non commercial)"}
C = [
    ("LBMA or (PM)", "https://prices.lbma.org.uk/json/gold_pm.json", None),
    ("CBOE VIX", "https://cdn.cboe.com/api/global/us_indices/daily_prices/VIX_History.csv", None),
    ("Kraken BTC/USD", "https://api.kraken.com/0/public/OHLC", {"pair": "XBTUSD", "interval": 1440}),
    ("Coinbase BTC-USD", "https://api.exchange.coinbase.com/products/BTC-USD/candles", {"granularity": 86400}),
    ("Banque de France OAT 10 ans", "https://webstat.banque-france.fr/api/explore/v2.1/catalog/datasets/observations/exports/json",
     {"where": "series_key='FM.D.FR.EUR.FR2.BB.FR10YT_RR.YLD' and time_period_start>='2026-12-01'", "select": "time_period_start,obs_value"}),
    ("Banque de France (recherche)", "https://webstat.banque-france.fr/api/explore/v2.1/catalog/datasets/observations/records",
     {"where": "series_key like 'FM.D.FR.EUR.FR2.BB.FR10YT%'", "limit": 3, "order_by": "time_period_start desc"}),
    ("Stooq sans clé", "https://stooq.com/q/d/l/", {"s": "^spx", "i": "d"}),
    ("EIA Brent sans clé", "https://www.eia.gov/dnav/pet/hist_xls/RBRTEd.xls", None),
]
for nom, url, p in C:
    try:
        r = requests.get(url, params=p, headers=H, timeout=(10, 60))
        t = r.content[:600].decode("utf-8", "replace").replace("\r", "")
        print(f"\n== {nom} : statut {r.status_code} · {r.headers.get('content-type')} · {len(r.content)} octets\n{t}\n… fin : {r.content[-250:].decode('utf-8','replace')}")
    except Exception as e:
        print(f"\n== {nom} : ÉCHEC {type(e).__name__} {str(e)[:150]}")
try:
    import yfinance as yf
    for t in ("XGDU.DE", "XGDU.L", "XGDU.MI"):
        h = yf.Ticker(t).history(period="max")
        print(f"\n== Yahoo {t} : {len(h)} jours, de {h.index.min()} à {h.index.max()}, dernier {h['Close'].iloc[-1] if len(h) else None}")
except Exception as e:
    print("yfinance", e)
