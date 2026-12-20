"""Faut-il lancer une mise à jour maintenant ?

GitHub ne garantit pas l'heure des tâches planifiées : il les retarde, et en abandonne parfois.
Les relevés sont lancés par cron-job.org. Un passage de rattrapage GitHub tourne toutes les 30 minutes : il ne
relance la mise à jour que si le dernier relevé prévu (config/reglages.yaml : releves_paris) n'a pas été fait. Tous les autres
déclenchements (relevé prévu, bouton, envoi de code) lancent toujours la mise à jour.
"""
import json, os, re, sys
from datetime import datetime, timedelta, timezone
from zoneinfo import ZoneInfo

import requests
import yaml

RATTRAPAGE = "7,37 * * * *"
_depot = os.environ.get("GITHUB_REPOSITORY", "RekoCorp/investment-dashboard").split("/")
SITE = os.environ.get("SITE_URL") or f"https://{_depot[0]}.github.io/{_depot[1]}/"   # marche aussi pour une copie du dépôt
PARIS = ZoneInfo("Europe/Paris")


def dernier_creneau(maintenant: datetime, releves: list[str]) -> datetime:
    """Dernier relevé prévu (heures de Paris) déjà passé, en UTC."""
    cands = []
    local = maintenant.astimezone(PARIS)
    for j in (0, 1):
        jour = (local - timedelta(days=j)).date()
        for hm in releves:
            h, m = map(int, hm.split(":"))
            d = datetime(jour.year, jour.month, jour.day, h, m, tzinfo=PARIS).astimezone(timezone.utc)
            if d <= maintenant:
                cands.append(d)
    return max(cands)


def page_generee_le(html: str) -> datetime | None:
    m = re.search(r'"genere":\s*"(\d{4}-\d{2}-\d{2} \d{2}:\d{2}) UTC"', html)
    return datetime.strptime(m.group(1), "%Y-%m-%d %H:%M").replace(tzinfo=timezone.utc) if m else None


def decider(evenement: str, planif: str, maintenant: datetime, releves: list[str], genere: datetime | None,
            autre_en_cours: bool) -> tuple[bool, str]:
    if evenement != "schedule" or planif != RATTRAPAGE:
        return True, "déclenchement normal"
    if autre_en_cours:
        return False, "une mise à jour tourne déjà"
    c = dernier_creneau(maintenant, releves)
    if genere is None:
        return True, "date de la page publiée illisible : on met à jour par prudence"
    if genere >= c - timedelta(minutes=5):
        return False, f"relevé de {c.astimezone(PARIS):%H:%M} (Paris) déjà fait (page du {genere:%d/%m %H:%M} UTC)"
    return True, f"relevé de {c.astimezone(PARIS):%H:%M} (Paris) manqué par GitHub (page du {genere:%d/%m %H:%M} UTC) : rattrapage"


def main() -> int:
    releves = yaml.safe_load(open("config/reglages.yaml", encoding="utf-8"))["releves_paris"]
    maintenant = datetime.now(timezone.utc)
    ev, planif = os.environ.get("GITHUB_EVENT_NAME", ""), os.environ.get("PLANIF", "")
    genere, autre = None, False
    if ev == "schedule" and planif == RATTRAPAGE:
        try:
            genere = page_generee_le(requests.get(SITE, timeout=(10, 30), headers={"Cache-Control": "no-cache"}).text)
        except requests.RequestException:
            pass
        try:
            h = {"Authorization": f"Bearer {os.environ['GH_TOKEN']}", "Accept": "application/vnd.github+json"}
            depot, moi = os.environ["GITHUB_REPOSITORY"], int(os.environ["GITHUB_RUN_ID"])
            for statut in ("in_progress", "queued"):
                r = requests.get(f"https://api.github.com/repos/{depot}/actions/workflows/mise-a-jour.yml/runs",
                                 params={"status": statut, "per_page": 20}, headers=h, timeout=(10, 30)).json()
                autre = autre or any(x["id"] != moi for x in r.get("workflow_runs", []))
        except (requests.RequestException, KeyError, ValueError):
            pass
    ok, pourquoi = decider(ev, planif, maintenant, releves, genere, autre)
    print(("MISE À JOUR : " if ok else "RIEN À FAIRE : ") + pourquoi)
    with open(os.environ.get("GITHUB_OUTPUT", os.devnull), "a", encoding="utf-8") as f:
        f.write(f"lancer={'oui' if ok else 'non'}\n")
    return 0


if __name__ == "__main__":
    sys.exit(main())
