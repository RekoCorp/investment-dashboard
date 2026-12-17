"""Sonde temporaire : ce que Yahoo renvoie pour la dernière séance, à cette heure-ci."""
import pandas as pd
import yfinance as yf
print("maintenant UTC", pd.Timestamp.now(tz="UTC"))
for t in ("^FCHI", "^N225", "^KS11", "^GSPC", "BZ=F", "XGDU.DE"):
    tk = yf.Ticker(t)
    h = tk.history(start="2026-12-10", auto_adjust=False, actions=False)
    md = tk.get_history_metadata()
    ctp = (md.get("currentTradingPeriod") or {}).get("regular")
    print(f"\n== {t}\n{h['Close'].tail(4).to_string()}\nregular={ctp}\nregularMarketPrice={md.get('regularMarketPrice')} regularMarketTime={md.get('regularMarketTime')}")
