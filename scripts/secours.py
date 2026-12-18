"""Contrôle des sources de secours : fonctionneraient-elles le jour où la source principale tombe ?

Pour chaque série qui a un secours (et pour les ETF du portefeuille), on interroge chaque secours et on compare sa
dernière clôture à celle que la page affiche. Le résultat va dans le journal ; il ne bloque jamais la mise à jour.
Lancement : python scripts/secours.py (après une mise à jour, pour avoir data/).
"""
import sys
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from tdb import donnees, sources as S  # noqa: E402

TESTES = {"cnbc", "eia", "gold_api", "coinbase", "cboe", "yahoo", "oecd", "eurostat", "imf", "bis_taux", "bis_change"}


def main() -> int:
    cfg = donnees.charger_config()
    lignes, ok, ko = [], 0, 0
    def tester(nom, affiche, src):
        nonlocal ok, ko
        params = {k: v for k, v in src.items() if k not in ("type", "echelle", "glissement_annuel")}
        try:
            s = S.SOURCES[src["type"]](debut="2024-01-01", **params)
            v, d = float(s.iloc[-1]), s.index[-1]
            ecart = ""
            if affiche is not None and len(affiche):
                ref = affiche[affiche.index <= d]
                if len(ref):
                    ecart = f"{(v / float(ref.iloc[-1]) - 1) * 100:+.1f} %" if float(ref.iloc[-1]) else ""
            lignes.append(f"  ✅ {nom:38} {S.libelle(src):34} au {d:%d/%m/%Y}  écart avec la page {ecart}")
            ok += 1
        except Exception as e:
            lignes.append(f"  ❌ {nom:38} {S.libelle(src):34} {str(e)[:90]}")
            ko += 1
    for g, grp in cfg["series"].items():
        if not isinstance(grp, dict):
            continue
        for k, defn in grp.items():
            srcs = defn.get("sources", []) if isinstance(defn, dict) else []
            for src in srcs[1:]:
                if src.get("type") in TESTES and src.get("type") in S.SOURCES:
                    tester(f"{g}/{k}", donnees.lire(g, k), src)
    for p in cfg["portefeuille"]["poches"]:
        if p.get("cnbc"):
            tester(f"etf/{p['nom'][:30]}", donnees.lire("etf", p["isin"]), {"type": "cnbc", "symbole": p["cnbc"]})
    print("# Sources de secours\n")
    print("\n".join(lignes))
    print(f"\nSECOURS : {ok} opérationnels, {ko} en échec")
    return 0


if __name__ == "__main__":
    sys.exit(main())
