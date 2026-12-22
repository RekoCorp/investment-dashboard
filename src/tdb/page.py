"""Écrit la page : site/index.html (+ ses fichiers) et une version autonome en un seul fichier."""
from __future__ import annotations

import json
import shutil
from pathlib import Path

RACINE = Path(__file__).resolve().parents[2]
SITE = RACINE / "site"


def _json(payload) -> str:
    return json.dumps(payload, ensure_ascii=False, separators=(",", ":"), default=str).replace("</", "<\\/")


def ecrire(payload: dict) -> Path:
    modele = (RACINE / "templates" / "index.html").read_text(encoding="utf-8")
    echarts = (RACINE / "assets" / "echarts.min.js").read_text(encoding="utf-8")
    monde = "const MONDE = " + (RACINE / "assets" / "monde.geo.json").read_text(encoding="utf-8") + ";"
    donnees = _json(payload)
    SITE.mkdir(exist_ok=True)
    (SITE / "assets").mkdir(exist_ok=True)
    shutil.copy(RACINE / "assets" / "echarts.min.js", SITE / "assets" / "echarts.min.js")
    (SITE / "assets" / "monde.js").write_text(monde, encoding="utf-8")
    # application installable (écran d'accueil d'Android) : manifeste, icônes, service worker à la racine du site
    shutil.copytree(RACINE / "assets" / "appli", SITE / "assets" / "appli", dirs_exist_ok=True)
    shutil.copy(RACINE / "assets" / "appli" / "manifest.webmanifest", SITE / "manifest.webmanifest")
    shutil.copy(RACINE / "assets" / "appli" / "sw.js", SITE / "sw.js")
    page = modele.replace("__ECHARTS__", '<script src="assets/echarts.min.js"></script>\n<script src="assets/monde.js"></script>')
    (SITE / "index.html").write_text(page.replace("__DONNEES__", donnees), encoding="utf-8")
    autonome = modele.replace("__ECHARTS__", f"<script>{echarts}</script>\n<script>{monde}</script>")
    (SITE / "tableau-de-bord-autonome.html").write_text(autonome.replace("__DONNEES__", donnees), encoding="utf-8")
    (SITE / ".nojekyll").write_text("")
    return SITE / "index.html"
