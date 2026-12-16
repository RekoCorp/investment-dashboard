"""Sonde temporaire, 2e passage."""
import re
import requests

UA = [{"User-Agent": "tableau-de-bord-personnel/1.0 (usage personnel, non commercial)"},
      {"User-Agent": "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0 Safari/537.36",
       "Accept": "text/html,application/xhtml+xml,*/*", "Accept-Language": "ja,en;q=0.8"}]
J = ["https://www.stat.go.jp/data/cpi/2025/youshiki/index.html", "https://www.stat.go.jp/data/cpi/1.htm",
     "https://www.stat.go.jp/data/cpi/2025/csv/zmy2025s.csv", "https://www.stat.go.jp/data/cpi/2025/youshiki/csv/zmy2025s.csv",
     "https://www.stat.go.jp/data/cpi/2025/kekka/csv/zmy2025s.csv", "https://www.stat.go.jp/data/cpi/longtime/csv/zmy2025s.csv",
     "https://www.stat.go.jp/data/cpi/2020/youshiki/index.html"]
for u in J:
    for h in UA:
        try:
            r = requests.get(u, headers=h, timeout=(10, 40))
            t = r.content.decode("shift_jis" if u.endswith(".csv") else "utf-8", "replace")
            print(f"\n== {u} [{h['User-Agent'][:12]}] statut {r.status_code} {len(t)}")
            if r.ok and u.endswith(".csv"):
                print(t[:900]); print("…"); print(t[-500:])
            elif r.ok:
                print("\n".join(sorted(set(re.findall(r'href="([^"]*(?:csv|zmy|zmi)[^"]*)"', t)))[:40]))
        except Exception as e:
            print(u, "ÉCHEC", e)
r = requests.get("https://www.bankofengland.co.uk/boeapps/database/_iadb-fromshowcolumns.asp", headers=UA[0], timeout=(10, 40),
                 params={"csv.x": "yes", "Datefrom": "01/Jan/1990", "Dateto": "now", "SeriesCodes": "IUDMNPY", "CSVF": "TN", "UsingCodes": "Y", "VPD": "Y", "VFD": "N"})
print("\n== BoE IUDMNPY", r.status_code, len(r.text)); print(r.text[:200]); print(r.text[-200:])
r = requests.get("https://www.rba.gov.au/statistics/tables/csv/f2-data.csv", headers=UA[0], timeout=(10, 40))
lignes = r.content.decode("utf-8-sig", "replace").splitlines()
print("\n== RBA"); [print(l[:200]) for l in lignes[:14]]; [print(l[:200]) for l in [x for x in lignes if x.strip(", ")][-3:]]
