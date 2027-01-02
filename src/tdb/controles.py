"""Contrôles de fiabilité : chaque série reçoit une pastille verte, orange ou rouge, avec la raison."""
from __future__ import annotations

import numpy as np
import pandas as pd
from . import horloge

GROUPES_NIVEAU = {"taux10", "inflation", "avance", "cycle_us", "taux3m", "bigmac", "fmi_croissance", "fmi_chomage", "fmi_dette", "fmi_solde", "fmi_courant", "fmi_inflation", "fmi_primaire", "bm_stabilite", "bm_dependance", "energie", "zone_euro", "fmi_depenses", "credit"}  # variations en points, pas en %


# durée pendant laquelle une variation anormale reste signalée, selon le rythme de la série (2 à 3 publications)
FENETRE_SAUTS = {"D": 14, "B": 14, "W": 30, "M": 75, "Q": 200, "A": 800}


def sauts(s: pd.Series, groupe: str, sigma: float, fenetre_jours: int = 400, relative: bool = False) -> list[str]:
    """Variations anormales récentes : plus de `sigma` fois la variation habituelle (écart absolu médian)."""
    if len(s) < 60:
        return []
    niveau = groupe in GROUPES_NIVEAU and not relative
    d = s.diff() if niveau else np.log(s).diff()
    d = d.dropna()
    mad = 1.4826 * np.median(np.abs(d - np.median(d)))
    if not mad or not np.isfinite(mad):
        return []
    recents = d[d.index >= d.index.max() - pd.Timedelta(days=fenetre_jours)]
    hors = recents[np.abs(recents - np.median(d)) > sigma * mad]
    if niveau:
        hors = hors[np.abs(hors) >= 0.15]   # en points (taux, inflation…) : un écart de quelques centièmes n'est jamais une erreur
    # Une vraie secousse de marché dure ; une erreur de donnée est un pic isolé, annulé dès l'observation suivante.
    suivant = d.shift(-1)
    hors = hors[[pd.notna(suivant.get(t)) and abs(v + suivant[t]) < 0.3 * abs(v) for t, v in hors.items()]]
    msgs = []
    for date, v in hors.tail(3).items():
        txt = f"{v:+.2f} pt" if niveau else f"{np.expm1(v):+.1%}"
        msgs.append(f"variation inhabituelle le {date:%d/%m/%Y} ({txt}) : à vérifier")
    return msgs


def evaluer(etats: list, donnees: dict, reglages: dict, aujourd_hui: pd.Timestamp | None = None) -> list:
    c = reglages["controles"]
    aujourd_hui = aujourd_hui or horloge.aujourd_hui()
    out = []
    for e in etats:
        e = dict(e)
        s = donnees.get((e["groupe"], e["cle"]))
        msgs = list(e.get("messages", []))
        if s is None or s.empty:
            e.update(statut="rouge", derniere_date=None, nb=0, messages=msgs, masquee="aucune donnée récupérée")
            out.append(e)
            continue
        e["derniere_date"] = s.index.max().strftime("%Y-%m-%d")
        e["premiere_date"] = s.index.min().strftime("%Y-%m-%d")
        e["nb"] = int(len(s))
        retard = 0 if e.get("escalier") else (aujourd_hui - s.index.max()).days
        limite = e.get("fraicheur_jours") or c["fraicheur_jours"].get(e.get("frequence", "D"), 7)
        e["masquee"] = None
        if retard > (e.get("masquer_jours") or c.get("masquer_apres_jours", {}).get(e.get("frequence", "D"), 10**6)):
            e["masquee"] = f"plus mise à jour depuis {retard} jours : série probablement arrêtée"
            e.update(statut="rouge", messages=msgs, nb=int(len(s)),
                     derniere_date=s.index.max().strftime("%Y-%m-%d"), premiere_date=s.index.min().strftime("%Y-%m-%d"))
            out.append(e)
            continue
        if retard > limite:
            msgs.append(f"dernière valeur vieille de {retard} jours")
        # une secousse n'est « à vérifier » que tant qu'elle est récente : passé ce délai, c'est de l'histoire
        # (sinon la baisse du bitcoin du 05/02/2026 laissait la pastille orange pendant toute l'année)
        fenetre = FENETRE_SAUTS.get(e.get("frequence", "D"), 14)
        msgs += sauts(s, e["groupe"], float(c["saut_sigma"]), fenetre_jours=fenetre, relative=e.get("variation") == "relative")
        e["messages"] = msgs
        e["statut"] = "orange" if msgs else "vert"
        out.append(e)
    return out


def affichables(donnees: dict, evals: list) -> dict:
    """Règle de sécurité : seules les séries vivantes entrent dans les calculs et les graphiques."""
    masquees = {(e["groupe"], e["cle"]) for e in evals if e.get("masquee")}
    return {k: v for k, v in donnees.items() if k not in masquees}


def resume(evals: list) -> dict:
    r = {"vert": 0, "orange": 0, "rouge": 0}
    for e in evals:
        r[e["statut"]] += 1
    return r


# --- rapport d'audit : une matrice pays × indicateur, écrite à chaque mise à jour -----------------------
COLONNES_AUDIT = [("bourses", "Bourse"), ("changes", "Change"), ("taux10", "Taux État"), ("inflation", "Inflation"),
                  ("bigmac", "Big Mac"), ("fmi_croissance", "Croissance"), ("fmi_chomage", "Chômage"), ("fmi_dette", "Dette"),
                  ("fmi_primaire", "Primaire"), ("fmi_depenses", "Dépenses"), ("fmi_courant", "Bal. cour."), ("energie", "Énergie"),
                  ("credit", "Crédit"), ("bm_stabilite", "Stabilité"), ("bm_dependance", "Dépendants")]
SYMBOLES = {"vert": "🟢", "orange": "🟠", "rouge": "🔴"}


def rapport_audit(cfg: dict, evals: list) -> str:
    """Markdown : chaque case = état et date de la dernière donnée ; « · » = pas de source prévue pour ce pays."""
    par = {(e["groupe"], e["cle"]): e for e in evals}
    zones = [z for r in cfg["zones"]["regions"] for z in r["zones"]]
    r = resume(evals)
    l = ["# Audit des données", "", f"Bilan : {r['vert']} fiables, {r['orange']} à vérifier, {r['rouge']} retirées", "",
         "| Pays | " + " | ".join(n for _, n in COLONNES_AUDIT) + " |", "|---|" + "---|" * len(COLONNES_AUDIT)]
    for z in zones:
        cases = []
        for g, _ in COLONNES_AUDIT:
            k = z["devise"] if g == "changes" else z.get("taux_court", z["cle"]) if g == "taux3m" else z["cle"]
            if g == "changes" and k == "eur":
                cases.append("€")
                continue
            e = par.get((g, k))
            if e is None:
                cases.append("·")
                continue
            d = str(e.get("derniere_date") or "")[:4 if e.get("frequence") == "A" else 7]
            cases.append(f"{SYMBOLES.get(e['statut'], '?')} {d}{' ↺' if e.get('secours') else ''}")
        l.append(f"| {z['nom']} | " + " | ".join(cases) + " |")
    l += ["", "↺ = source de secours utilisée · · = aucune source gratuite prévue · € = pays de la zone euro", "",
          "## Séries à regarder", ""]
    for e in sorted(evals, key=lambda e: {"rouge": 0, "orange": 1, "vert": 2}[e["statut"]]):
        if e["statut"] != "vert":
            l.append(f"- {SYMBOLES[e['statut']]} **{e['nom']}** ({e['groupe']}/{e['cle']}, dernière donnée {e.get('derniere_date') or '–'}) : "
                     f"{'; '.join(e.get('messages') or []) or e.get('masquee') or ''}")
    retards = [(e, i) for e in evals for i in (e.get("infos") or []) if "en retard" in i]
    if retards:
        l += ["", "## Sources en retard remplacées par une autre", ""]
        l += [f"- {e['nom']} : {i}" for e, i in retards]
    return "\n".join(l) + "\n"


def ecrire_audit(cfg: dict, evals: list, dossier) -> str:
    import os
    from pathlib import Path
    txt = rapport_audit(cfg, evals)
    Path(dossier).mkdir(parents=True, exist_ok=True)
    (Path(dossier) / "audit.md").write_text(txt, encoding="utf-8")
    resume_gh = os.environ.get("GITHUB_STEP_SUMMARY")   # affiché sur la page de l'exécution GitHub Actions
    if resume_gh:
        with open(resume_gh, "a", encoding="utf-8") as f:
            f.write(txt)
    return txt


def couverture(cfg: dict) -> str:
    """Matrice statique (sans réseau) : nombre de sources prévues par pays et par indicateur."""
    S = cfg["series"]
    zones = [z for r in cfg["zones"]["regions"] for z in r["zones"]]
    l = ["| Pays | " + " | ".join(n for _, n in COLONNES_AUDIT) + " |", "|---|" + "---|" * len(COLONNES_AUDIT)]
    for z in zones:
        cases = []
        for g, _ in COLONNES_AUDIT:
            k = z["devise"] if g == "changes" else z.get("taux_court", z["cle"]) if g == "taux3m" else z["cle"]
            if g == "changes" and k == "eur":
                cases.append("€")
                continue
            d = (S.get(g) or {}).get(k)
            if not d:
                cases.append("·")
                continue
            n = len([x for x in d["sources"] if x["type"] != "stooq"])
            cases.append(f"{n}{'+S' if any(x['type'] == 'stooq' for x in d['sources']) else ''}{' ≈' if d.get('approximation') else ''}")
        l.append(f"| {z['nom']} | " + " | ".join(cases) + " |")
    return "\n".join(l) + "\n\nChiffre = nombre de sources (la première, puis les secours ; le FMI compte pour 1 mais passe par deux adresses officielles) · +S = secours Stooq facultatif · ≈ = approximation signalée · · = aucune source gratuite\n"
