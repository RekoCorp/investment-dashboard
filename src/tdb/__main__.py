"""Commandes :
  python -m tdb mettre-a-jour   récupère toutes les données, contrôle, construit la page (usage normal)
  python -m tdb construire      reconstruit la page à partir des dernières données récupérées
  python -m tdb demo            construit la page avec des données simulées (aucun réseau)
  python -m tdb diagnostic      teste chaque source une par une et affiche la matrice d'audit (pays × indicateur)
  python -m tdb couverture      affiche, sans réseau, les sources prévues pour chaque pays
"""
from __future__ import annotations

import sys
from datetime import datetime, timezone

from . import controles, donnees, page


def _construire(cfg, d, etats, demo):
    from . import calculs
    d = donnees.prolonger_escaliers(d, etats)
    evals = controles.evaluer(etats, d, cfg["reglages"])
    if not demo:   # l'audit d'abord : il reste disponible même si la construction de la page échoue
        controles.ecrire_audit(cfg, evals, donnees.DATA)
    genere = datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M UTC")
    payload = calculs.construire(cfg, controles.affichables(d, evals), evals, demo, genere)
    payload["qualite"] = evals
    payload["meta"]["resume"] = controles.resume(evals)
    chemin = page.ecrire(payload)
    if not demo:
        _resume_valeurs(payload)
    if not demo:
        from . import sources
        c = sources.COMPTEUR
        print(f"\n# Requêtes réseau de cette mise à jour : {sum(c.values())} au total, {len(c)} sites")
        for site, n in c.most_common():
            print(f"requetes | {n:5d} | {site}")
    r = payload["meta"]["resume"]
    print(f"Page écrite : {chemin}  |  séries : {r['vert']} vertes, {r['orange']} orange, {r['rouge']} rouges")
    return payload


def _resume_valeurs(p: dict) -> None:
    """Dans le journal : les valeurs clés réelles, pays par pays, pour contrôler leur vraisemblance."""
    print("\n# Valeurs clés (contrôle de vraisemblance)")
    for z in p["boussole"]["zones"]:
        print(f"  boussole | {z['nom']:13} | {z['regime']:24} | point {z['trace'][-1]}")
    for r in p["regions"]:
        for z in r["zones"]:
            s = z.get("sante") or {}
            ev = {l["nom"].split(",")[0][:22]: (l["valeur"], l.get("a1")) for l in (z.get("evolutions") or {}).get("lignes", [])}
            ind = {i["cle"]: (i["valeur"], i["niveau"], i["periode"]) for i in s.get("indicateurs", [])}
            vides = [g["titre"] for g in z["graphiques"] if g.get("absent")]
            print(f"  pays | {z['nom']:13} | santé {s.get('note')} {s.get('etat')} | {ind} | évol {ev} | vides {vides}")
    for q in p.get("qualite", []):
        if q["groupe"] in ("bourses", "taux10", "etf", "inflation") or q["statut"] != "vert":
            print(f"  serie | {q['groupe']}/{q['cle']} | du {q.get('premiere_date')} au {q.get('derniere_date')} | {q.get('nb')} points | {q.get('source')}")
    t = {x["titre"]: x["valeur"] for x in p.get("tuiles", [])}
    print(f"  tuiles | {t}")
    pf = p.get("portefeuille", {})
    print(f"  portefeuille | {pf.get('erreur') or [(l['nom'], round(l.get('perf') or 0, 1)) for l in pf.get('tableau', [])]}")


def main(argv=None):
    argv = argv or sys.argv[1:]
    cmd = argv[0] if argv else "mettre-a-jour"
    cfg = donnees.charger_config()
    if cmd == "demo":
        from . import demo
        d, etats = demo.generer(cfg)
        _construire(cfg, d, etats, True)
    elif cmd == "mettre-a-jour":
        print("Récupération des données…")
        d, etats = donnees.tout_recuperer(cfg)
        _construire(cfg, d, etats, False)
    elif cmd == "construire":
        d, etats = donnees.charger_depuis_cache(cfg)
        _construire(cfg, d, etats, False)
    elif cmd == "diagnostic":
        print("Diagnostic des sources (une ligne par série) :")
        d, etats = donnees.tout_recuperer(cfg)
        evals = controles.evaluer(etats, d, cfg["reglages"])
        print("\n" + controles.ecrire_audit(cfg, evals, donnees.DATA))
    elif cmd == "couverture":
        print(controles.couverture(cfg))
    else:
        print(__doc__)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
