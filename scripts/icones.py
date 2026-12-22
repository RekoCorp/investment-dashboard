"""Dessine les icônes de l'application (assets/appli) : la boussole des 4 cadrans et le point du monde.
À lancer seulement pour changer le dessin : `pip install pillow`, puis `python scripts/icones.py assets/appli`."""
import sys
from PIL import Image, ImageDraw
dest = sys.argv[1]
FOND = (20, 20, 20); BLANC = (245, 245, 240)
COUL = {180: (216, 65, 63), 270: (232, 180, 0), 90: (47, 111, 223), 0: (30, 158, 74)}   # haut-gauche rouge, haut-droit jaune, bas-gauche bleu, bas-droit vert
def icone(n, masquable):
    s = 4 * n
    im = Image.new("RGBA", (s, s), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    if masquable: d.rectangle([0, 0, s, s], fill=FOND); zone = 0.60
    else: d.rounded_rectangle([0, 0, s - 1, s - 1], radius=int(s * 0.22), fill=FOND); zone = 0.74
    R = s * zone / 2; c = s / 2
    for a, col in COUL.items():
        d.pieslice([c - R, c - R, c + R, c + R], a, a + 90, fill=col)
    e = R * 0.07                                        # axes croissance / inflation
    d.rectangle([c - e / 2, c - R, c + e / 2, c + R], fill=FOND); d.rectangle([c - R, c - e / 2, c + R, c + e / 2], fill=FOND)
    d.ellipse([c - R * 0.36, c - R * 0.36, c + R * 0.36, c + R * 0.36], fill=FOND)
    p = R * 0.16; px, py = c + R * 0.42, c - R * 0.42          # le point : où en est le monde
    d.ellipse([px - p - e, py - p - e, px + p + e, py + p + e], fill=FOND); d.ellipse([px - p, py - p, px + p, py + p], fill=BLANC)
    return im.resize((n, n), Image.LANCZOS)
for n, m, nom in [(192, False, "icone-192.png"), (512, False, "icone-512.png"), (512, True, "icone-masquable-512.png"),
                  (180, True, "apple-touch-icon.png"), (48, False, "favicon-48.png")]:
    icone(n, m).save(f"{dest}/{nom}")
