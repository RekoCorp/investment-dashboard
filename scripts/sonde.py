"""Sonde temporaire, 2e passage : champs CNBC, historique 1 an, WNRG."""
import requests
H = {"User-Agent": "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0 Safari/537.36", "Accept": "application/json"}
u = "https://quote.cnbc.com/quote-html-webservice/restQuote/symbolType/symbol"
p = {"symbols": ".N225|.FCHI|.SPX|@LCO.1|WNRG-AS|WNRG-NL|WNRG-GB|WNRG.AS|WNRG-IT|WNRG-DE|SPYN-DE", "requestMethod": "itv", "noform": "1", "partnerId": "2", "fund": "1", "exthrs": "1", "output": "json"}
for q in requests.get(u, params=p, headers=H, timeout=40).json()["FormattedQuoteResult"]["FormattedQuote"]:
    print(q.get("symbol"), q.get("code"), q.get("name"), {k: q.get(k) for k in ("last", "last_time", "curmktstatus", "previous_day_closing", "currencyCode", "exchange", "realTime")})
for t in ("1Y", "1M", "5D"):
    js = requests.get(f"https://ts-api.cnbc.com/harmony/app/charts/{t}.json", params={"symbol": ".FCHI"}, headers=H, timeout=40).json()
    b = js["barData"]["priceBars"]
    print(f"{t} .FCHI : {len(b)} barres ; premières {[x['tradeTime'] for x in b[:2]]} ; dernières {[(x['tradeTime'], x['close']) for x in b[-3:]]}")
