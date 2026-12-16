"""Sonde temporaire, 4e passage : fichier officiel e-Stat (inflation du Japon)."""
import io, re
import requests
import pandas as pd
H = {"User-Agent": "tableau-de-bord-personnel/1.0 (usage personnel, non commercial)"}
liste = ("https://www.e-stat.go.jp/stat-search/files?tstat=000001243876&toukei=00200573&cycle=0"
         "&tclass1=000001243880&tclass2=000001243882&layout=datalist&page=1&tclass3val=0")
t = requests.get(liste, headers=H, timeout=(10, 40)).text
ids = re.findall(r"statInfId=(\d+)&(?:amp;)?fileKind=(\d)", t)
print("identifiants :", ids[:8])
sid = ids[0][0]
for k in ("0", "1", "4"):
    r = requests.get("https://www.e-stat.go.jp/stat-search/file-download", params={"statInfId": sid, "fileKind": k}, headers=H, timeout=(10, 60))
    print(f"\n== fileKind {k} : {r.status_code} {r.headers.get('content-type')} {r.headers.get('content-disposition')} {len(r.content)}")
    if r.ok and len(r.content) > 1000:
        try:
            x = pd.read_excel(io.BytesIO(r.content), header=None, sheet_name=["A00101"])
            for nom, df in x.items():
                pd.set_option("display.width", 250)
                print(df.iloc[:16, :12].to_string()[:3000])
                print("feuille", nom, df.shape)
                print(df.iloc[:12, :6].to_string()[:1500])
                print(df.dropna(subset=[df.columns[0]]).iloc[-6:, :6].to_string()[:900])
                break
        except Exception as e:
            print("pas Excel :", e, r.content[:300])
