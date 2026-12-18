"""Sonde temporaire, 2e passage : fichiers tout prêts de la Fed (H.6)."""
import html, re
import requests
H = {"User-Agent": "tableau-de-bord-personnel/1.0 (usage personnel, non commercial)"}
p = requests.get("https://www.federalreserve.gov/datadownload/Choose.aspx", params={"rel": "H6"}, headers=H, timeout=(10, 60)).text
liens = [html.unescape(l) for l in re.findall(r'href="([^"]*Output\.aspx[^"]*)"', p)]
for l in liens[:12]:
    print("LIEN", l)
t1 = next((l for l in liens if "csv" in l.lower()), None)
blocs = re.findall(r'(H\.6 [^<\[]{0,60})', p)
print("TITRES", blocs[:14])
for l in liens[:4]:
    u = l if l.startswith("http") else "https://www.federalreserve.gov/datadownload/" + l.lstrip("/")
    r = requests.get(u, headers=H, timeout=(10, 60))
    t = r.content[:900].decode("utf-8", "replace")
    print(f"\n== {u}\n{r.status_code} {r.headers.get('content-type')} {len(r.content)}\n{t}\n…{r.content[-300:].decode('utf-8','replace')}")
