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

TESTES = {"cnbc", "eia", "gold_api", "coinbase", "cboe", "yahoo", "oecd", "eurostat", "imf", "bis_taux", "bis_change",
          "dbnomics", "imf_weo_dbnomics", "bis_credit_dbnomics", "banque_mondiale", "blockchain_info", "owid_energie", "ecb_serie", "fred", "fred_cross"}
# groupes de 15 pays construits sur le même modèle : on teste un échantillon de 2 pays (même source, même format)
ECHANTILLON = ("fmi_", "bm_", "credit", "energie")


def main() -> int:
    cfg = donnees.charger_config()
    lignes, ok, ko = [], 0, 0
    def tester(nom, affiche, src):
        nonlocal ok, ko
        params = {k: v for k, v in src.items() if k not in ("type", "echelle", "glissement_annuel")}
        try:
            s = donnees._appliquer(src, S.SOURCES[src["type"]](debut="2023-01-01", **params)).dropna()   # même unité que la page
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
        items = list(grp.items())
        if g.startswith(ECHANTILLON):
            items = items[:2]
        for k, defn in items:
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
