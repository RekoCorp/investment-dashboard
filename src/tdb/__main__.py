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
    r = payload["meta"]["resume"]
    print(f"Page écrite : {chemin}  |  séries : {r['vert']} vertes, {r['orange']} orange, {r['rouge']} rouges")
    return payload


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
