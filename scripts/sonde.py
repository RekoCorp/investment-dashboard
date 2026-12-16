"""Sonde temporaire, 3e passage : inflation officielle du Japon."""
import requests
for f in ("zmy2025s", "zmi2025s"):
    r = requests.get(f"https://www.stat.go.jp/data/cpi/2025/youshiki/csv/{f}.csv", headers={"User-Agent": "tableau-de-bord-personnel/1.0"}, timeout=(10, 40))
    l = r.content.decode("shift_jis", "replace").splitlines()
    print(f"== {f} : {len(l)} lignes · Last-Modified {r.headers.get('last-modified')}")
    for x in l[:8]:
        print(x[:160])
    pleines = [x for x in l if x[:6].isdigit() and x.split(",")[1].strip()]
    print("premières :", [x[:40] for x in pleines[:3]])
    print("dernières :", [x[:40] for x in pleines[-15:]])
