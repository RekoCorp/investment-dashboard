"""Sonde temporaire, 3e passage : structure de H6_data.xml."""
import io, re, zipfile
import requests
H = {"User-Agent": "tableau-de-bord-personnel/1.0 (usage personnel, non commercial)"}
z = zipfile.ZipFile(io.BytesIO(requests.get("https://www.federalreserve.gov/datadownload/Output.aspx", params={"rel": "H6", "filetype": "zip"}, headers=H, timeout=(10, 90)).content))
x = z.read("H6_data.xml").decode("utf-8", "replace")
print("taille", len(x)); print(x[:600])
for m in re.finditer(r"<[\w:]*Series\b[^>]*>", x):
    if "M2" in m.group(0):
        print("SERIE", m.group(0)[:400])
i = x.find('M2_N.M'); print("autour", x[i-200:i+900] if i > 0 else "pas M2_N.M")
