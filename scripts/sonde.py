"""Sonde temporaire, 3e passage : WNRG en euros."""
import requests
H = {"User-Agent": "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0 Safari/537.36", "Accept": "application/json"}
u = "https://quote.cnbc.com/quote-html-webservice/restQuote/symbolType/symbol"
p = {"symbols": "SPY2-DE|ZPDW-DE|WNRG-SW|WNRG-FR|WNRG-MI|WNRG-PA|STNX-DE|SXLE-DE|WENE-DE|WNRG-XE", "requestMethod": "itv", "noform": "1", "partnerId": "2", "fund": "1", "exthrs": "1", "output": "json"}
for q in requests.get(u, params=p, headers=H, timeout=40).json()["FormattedQuoteResult"]["FormattedQuote"]:
    print("Q", q.get("symbol"), q.get("code"), q.get("name"), q.get("last"), q.get("currencyCode"), q.get("exchange"))
