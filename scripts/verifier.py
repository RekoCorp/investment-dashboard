"""Audit approfondi sur les vraies données : intégrité de chaque série et recalcul indépendant des résultats affichés.

Les calculs sont refaits ici avec du code séparé (pas les fonctions du tableau de bord), puis comparés à ce que la page
affiche. Lancé par GitHub après chaque mise à jour ; écrit son rapport dans le journal.
"""
from __future__ import annotations

import math
import sys
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from tdb import calculs, controles, donnees  # noqa: E402

PROBLEMES: list[str] = []
NB_OK = 0


def ok(cond: bool, quoi: str, detail: str = "") -> None:
    global NB_OK
    if cond:
        NB_OK += 1
    else:
        PROBLEMES.append(f"{quoi} : {detail}")
        print(f"  ÉCART  {quoi} : {detail}")


def proche(a, b, tol=1e-6, rel=True) -> bool:
    if a is None or b is None or (isinstance(a, float) and math.isnan(a)) or (isinstance(b, float) and math.isnan(b)):
        return False
    return abs(a - b) <= (tol * max(abs(a), abs(b), 1e-12) if rel else tol)


# bornes plausibles par groupe (au-delà : valeur impossible ou unité fausse)
BORNES = {"bourses": (1e-3, 1e7), "changes": (1e-4, 1e6), "taux10": (-1.5, 30), "inflation": (-10, 60),
          "taux3m": (-1.5, 40), "avance": (50, 130), "bigmac": (-90, 150),
          "fmi_croissance": (-25, 25), "fmi_chomage": (0, 40), "fmi_dette": (0, 300), "fmi_solde": (-30, 20),
          "fmi_courant": (-30, 40), "fmi_inflation": (-10, 100), "fmi_primaire": (-30, 20), "bm_stabilite": (-3, 3), "bm_dependance": (10, 150), "energie": (0, 1000), "fmi_depenses": (5, 80), "fmi_recettes": (5, 80), "fmi_population": (1e5, 2e9), "credit": (-80, 80), "hongkong": (1e4, 1e8), "styles": (0.1, 1e5), "crypto": (1e-3, 1e7), "themes": (0.01, 1e5)}
PAR_CLE = {("cycle_us", "m2"): (3000, 60000), ("cycle_us", "pib_nominal"): (5000, 1e5), ("cycle_us", "capi_actions"): (1e6, 5e8),
           ("cycle_us", "bilan_fed"): (1e5, 3e7), ("zone_euro", "m3"): (-15, 30), ("zone_euro", "bilan_bce"): (1e5, 3e7), ("matieres", "or_usd"): (250, 10000), ("matieres", "brent_usd"): (10, 250),
           ("matieres", "cuivre_usd"): (0.5, 20), ("cycle_us", "vix"): (5, 90),
           ("cycle_us", "courbe_10_2"): (-4, 5), ("cycle_us", "fed"): (-1, 25), ("cycle_us", "inflation_anticipee"): (-2, 6),
           ("cycle_us", "taux_reel"): (-3, 6), ("cycle_us", "recession"): (0, 1), ("cycle_us", "chomage"): (2, 20)}
TROU_MAX = {"D": 15, "M": 70, "Q": 200, "S": 400, "A": 800}


def integrite(d: dict, evals: list, raccords: set = frozenset()) -> None:
    print("\n## 1. Intégrité de chaque série")
    aujourd_hui = pd.Timestamp.today().normalize()
    freq = {(e["groupe"], e["cle"]): e.get("frequence", "D") for e in evals}
    for (g, k), s in sorted(d.items()):
        nom = f"{g}/{k}"
        ok(s.index.is_monotonic_increasing and s.index.is_unique, nom, "dates non triées ou en double")
        ok(np.isfinite(s.values).all(), nom, "valeurs non finies")
        ok(s.index.max() <= aujourd_hui + pd.Timedelta(days=1) or (g, k) == ("cycle_us", "recession"), nom,
           f"date future {s.index.max():%Y-%m-%d}")
        if g == "taux10" and len(s) > 60:   # les taux courts bougent par décisions de banque centrale : sauts réels
            # rupture de niveau (ex. raccord de deux séries de nature différente) : saut mensuel hors de toute proportion
            m = s.resample("ME").last().dropna()
            sauts = m.diff().abs().dropna()
            if len(sauts) > 24:
                seuil = max(1.5, 8 * float(sauts.median()))
                gros = sauts[sauts > seuil]
                ok(gros.empty, nom, f"rupture de niveau de {gros.iloc[0]:.2f} pt en {gros.index[0]:%m/%Y} (seuil {seuil:.2f})" if len(gros) else "")
        lo, hi = PAR_CLE.get((g, k), BORNES.get(g, (-1e12, 1e12)))
        hors = s[(s < lo) | (s > hi)]
        ok(hors.empty, nom, f"{len(hors)} valeurs hors [{lo}, {hi}], ex. {hors.index[0]:%Y-%m-%d} = {hors.iloc[0]:.4g}" if len(hors) else "")
        f = freq.get((g, k), "D")
        # série raccordée (source rapide récente + historique plus espacé) : on ne juge les trous que sur la partie récente
        recent = s[s.index >= aujourd_hui - pd.Timedelta(days=365 if (g, k) in raccords else 730)]
        if len(recent) > 3 and g != "etf":
            trou = recent.index.to_series().diff().dt.days.max()
            ok(trou <= TROU_MAX.get(f, 999), nom, f"trou de {trou:.0f} jours sur les 2 dernières années (fréquence {f})")
        if g in ("bourses", "crypto", "themes", "etf") or (g, k) in PAR_CLE and g == "matieres":
            r = np.log(s[s > 0]).diff().dropna()
            r = r[r.index >= aujourd_hui - pd.Timedelta(days=365 * 3)]
            if len(r):
                ok(r.abs().max() < 0.35, nom, f"variation d'un jour à l'autre de {np.expm1(r.abs().max()):.0%} le {r.abs().idxmax():%Y-%m-%d}")
    # cohérence croisée des changes : EUR/JPY ÷ EUR/USD = USD/JPY plausible
    if ("changes", "jpy") in d and ("changes", "usd") in d:
        usdjpy = (d[("changes", "jpy")] / d[("changes", "usd")]).dropna()
        ok(90 < usdjpy.iloc[-1] < 250, "change croisé USD/JPY", f"{usdjpy.iloc[-1]:.1f}")


def recalculs(cfg: dict, d: dict, evals: list, p: dict) -> None:
    print("\n## 2. Recalcul indépendant des résultats affichés")
    zones = {z["cle"]: z for r in cfg["zones"]["regions"] for z in r["zones"]}
    pages = {z["cle"]: z for r in p["regions"] for z in r["zones"]}
    usd = d[("changes", "usd")]

    def loc_par_eur(dev):
        return usd if dev == "usd" else d.get(("changes", dev))

    def dernier_avant(s, date):
        x = s[s.index <= date]
        return x.iloc[-1] if len(x) else None

    for cle, z in zones.items():
        pz, dev = pages.get(cle), z["devise"]
        if pz is None:
            ok(False, f"page {cle}", "absente")
            continue
        ev = {l["nom"]: l for l in pz["evolutions"]["lignes"]}
        eq = d.get(("bourses", cle))
        # 2a. variation sur 1 an de la bourse (monnaie locale), recalculée
        if eq is not None:
            dfin = eq.index[-1]
            ref = dernier_avant(eq, dfin - pd.Timedelta(days=365))
            attendu = (eq.iloc[-1] / ref - 1) * 100
            ok(proche(ev["Bourse, en monnaie locale"]["a1"], attendu, 0.02, rel=False), f"{cle} bourse 1 an",
               f"affiché {ev['Bourse, en monnaie locale']['a1']} / recalculé {attendu:.2f}")
            # 2b. bourse en euros = indice ÷ (monnaie locale pour 1 €), à la dernière date
            if dev != "eur":
                fx = dernier_avant(loc_par_eur(dev), dfin)
                ok(proche(ev["Bourse, en euros"]["valeur"], eq.iloc[-1] / fx, 1e-3), f"{cle} bourse en euros",
                   f"affiché {ev['Bourse, en euros']['valeur']} / recalculé {eq.iloc[-1] / fx:.4f}")
        # 2c. monnaie face à l'euro sur 1 an (l'euro face au dollar pour la zone euro)
        s = usd if dev == "eur" else loc_par_eur(dev)
        if s is not None:
            ref = dernier_avant(s, s.index[-1] - pd.Timedelta(days=365))
            att = (s.iloc[-1] / ref - 1) * 100 if dev == "eur" else (ref / s.iloc[-1] - 1) * 100
            nom = [n for n in ev if n.startswith("Sa monnaie")][0]
            ok(proche(ev[nom]["a1"], att, 0.02, rel=False), f"{cle} monnaie 1 an", f"affiché {ev[nom]['a1']} / recalculé {att:.2f}")
        # 2d. taux réel = dernier taux 10 ans − dernière inflation, au même mois
        sante = {i["cle"]: i for i in pz["sante"]["indicateurs"]}
        tx, inf = d.get(("taux10", cle)), d.get(("inflation", cle))
        if "taux_reel" in sante and tx is not None and inf is not None:
            m = (tx.resample("ME").last() - inf.resample("ME").last()).dropna()
            ok(proche(sante["taux_reel"]["valeur"], m.iloc[-1], 1e-3, rel=False), f"{cle} taux réel",
               f"affiché {sante['taux_reel']['valeur']} / recalculé {m.iloc[-1]:.3f} ({m.index[-1]:%m/%Y})")
        # 2d bis. trappe à dette r − g = taux à 10 ans du dernier mois − croissance du PIB nominal de la dernière année
        if "r_g" in sante and tx is not None:
            r = tx.resample("ME").last().dropna().iloc[-1]
            cr, fi = d.get(("fmi_croissance", cle)), d.get(("fmi_inflation", cle))
            cands = []
            if cr is not None and fi is not None:
                j = pd.concat([cr, fi], axis=1).dropna()
                if len(j):
                    cands.append((j.index[-1], ((1 + j.iloc[-1, 0] / 100) * (1 + j.iloc[-1, 1] / 100) - 1) * 100))
            if cands:
                g = max(cands, key=lambda x: x[0])[1]
                ok(proche(sante["r_g"]["valeur"], r - g, 1e-3, rel=False), f"{cle} r − g",
                   f"affiché {sante['r_g']['valeur']} / recalculé {r - g:.3f}")
        # 2d ter. écart avec l'Allemagne recalculé (dernier jour commun ou moyennes du mois)
        if "spread" in sante and tx is not None and d.get(("taux10", "de")) is not None:
            j = pd.concat([tx, d[("taux10", "de")]], axis=1).dropna()
            if sante["spread"].get("note") == "cours de clôture du même jour":
                attendu = (j.iloc[-1, 0] - j.iloc[-1, 1]) * 100
            else:
                attendu = ((tx.resample("MS").mean() - d[("taux10", "de")].resample("MS").mean()) * 100).dropna().iloc[-1]
            ok(proche(sante["spread"]["valeur"], attendu, 0.01, rel=False), f"{cle} écart avec l'Allemagne",
               f"affiché {sante['spread']['valeur']:.1f} / recalculé {attendu:.1f} pb")
        # 2e. niveaux du bilan de santé = seuils de config/sante.yaml ; note = moyenne des points
        cat = z.get("categorie", "emergent")
        pts = {"bien": 2, "moyen": 1, "mauvais": 0}
        for i in pz["sante"]["indicateurs"]:
            b = cfg["sante"]["indicateurs"][i["cle"]].get(cat)
            if b and i["valeur"] is not None:
                niv = next((n for lo, hi, n in b["bandes"] if lo <= i["valeur"] < hi), None)
                ok(niv == i["niveau"], f"{cle} santé {i['cle']}", f"valeur {i['valeur']} → attendu {niv}, affiché {i['niveau']}")
        items = [i for i in pz["sante"]["indicateurs"] if not i.get("informatif")]   # le Big Mac informe, ne note pas
        if pz["sante"]["note"] is not None:
            note = round(100 * sum(pts[i["niveau"]] for i in items) / (2 * len(items)))
            ok(note == pz["sante"]["note"], f"{cle} note de santé", f"affichée {pz['sante']['note']} / recalculée {note}")
        # 2f. indicateurs FMI : bonne année (jamais une prévision)
        for k in ("croissance", "dette"):
            if k in sante:
                an = int(sante[k]["periode"][:4])
                ok(an <= pd.Timestamp.today().year - 1, f"{cle} FMI {k}", f"année {an} = prévision ?")
        # 2g. règle de Gave recalculée : (actions ÷ Brent en monnaie locale), moyenne 12 mois ÷ moyenne 84 mois − 1
        g = {x["id"]: x for x in pz["graphiques"]}
        rc = g.get(f"{cle}_rcroiss")
        if rc and not rc.get("absent") and eq is not None:
            brent = d[("matieres", "brent_usd")]
            lpu = pd.Series(1.0, index=usd.index) if dev == "usd" else (pd.Series(1.0, index=usd.index) / usd if dev == "eur" else loc_par_eur(dev) / usd)
            bm = brent.resample("ME").last()
            en = bm * lpu.resample("ME").last().reindex(bm.index).ffill()
            ratio = (eq.resample("ME").last() / en).dropna()
            e = (ratio.rolling(12).mean() / ratio.rolling(84).mean() - 1) * 100
            aff = rc["series"][0]["data"][-1]
            ok(proche(aff[1], e.dropna().iloc[-1], 5e-3), f"{cle} règle croissance",   # affichage arrondi à 3 chiffres
               f"affiché {aff} / recalculé {e.dropna().iloc[-1]:.3f} ({e.dropna().index[-1]:%Y-%m})")

    # 2h. indice obligataire reconstitué : rendements annuels connus du Trésor américain 7-10 ans
    tx = d.get(("taux10", "us"))
    if tx is not None:
        y = tx.resample("ME").last() / 100
        r = y.shift(1) / 12 + 8 * (y.shift(1) - y)
        ind = (1 + r.fillna(0)).cumprod()
        ann = ind.resample("YE").last().pct_change() * 100
        print("  indice obligataire américain reconstitué, rendement par an (réf. indices 7-10 ans du Trésor : "
              "2008 ≈ +17 %, 2013 ≈ −6 %, 2020 ≈ +10 %, 2022 ≈ −15 %) :",
              {a.year: round(v, 1) for a, v in ann.items() if a.year in (2008, 2013, 2020, 2022, 2023, 2024, 2025)})
        for an, lo, hi in [(2008, 8, 25), (2013, -12, -1), (2020, 5, 15), (2022, -22, -9)]:
            v = ann[ann.index.year == an]
            if len(v):
                ok(lo <= v.iloc[0] <= hi, f"indice obligataire US {an}", f"{v.iloc[0]:.1f} % hors [{lo}, {hi}]")

    # 2i. portefeuille : recalcul de la simulation rééquilibrée (avril et octobre)
    pf, pc = p["portefeuille"], cfg["portefeuille"]
    if not pf.get("erreur"):
        prix = {}
        for po in pc["poches"]:
            s = d[("etf", po["isin"])]
            if po.get("debut_cotation"):
                s = s[s.index >= pd.Timestamp(str(po["debut_cotation"]))]
            e = next(x for x in evals if x["groupe"] == "etf" and x["cle"] == po["isin"])
            dev = (e.get("devise") or "EUR").lower()
            if dev != "eur":
                fx = loc_par_eur(dev).reindex(s.index.union(loc_par_eur(dev).index)).ffill().reindex(s.index)
                s = (s / fx).dropna()
            prix[po["nom"]] = s.resample("W-FRI").last()
        df = pd.DataFrame(prix).ffill().dropna()
        df = df[df.index >= pd.Timestamp(pc["debut"])]
        w = np.array([po["part"] for po in pc["poches"]]) / 100
        u = w * 100 / df.iloc[0].values
        deja = set()
        for i, (dt, row) in enumerate(df.iterrows()):
            v = float((u * row.values).sum())
            if i > 0 and dt.month in pc["reequilibrage_mois"] and (dt.year, dt.month) not in deja and df.index[i - 1].month != dt.month:
                u = w * v / row.values
                deja.add((dt.year, dt.month))
        perf_rb = v - 100
        bh = float((w * 100 / df.iloc[0].values * df.iloc[-1].values).sum()) - 100
        aff = {l["nom"]: l["perf"] for l in pf["tableau"]}
        ok(proche(aff["Rééquilibré"], perf_rb, 0.3, rel=False), "portefeuille rééquilibré", f"affiché {aff['Rééquilibré']:.2f} / recalculé {perf_rb:.2f}")
        ok(proche(aff["Jamais rééquilibré"], bh, 0.3, rel=False), "portefeuille jamais rééquilibré", f"affiché {aff['Jamais rééquilibré']:.2f} / recalculé {bh:.2f}")
        for po in pc["poches"]:
            att = (df[po["nom"]].iloc[-1] / df[po["nom"]].iloc[0] - 1) * 100
            ok(proche(aff[po["nom"]], att, 0.3, rel=False), f"poche {po['nom']}", f"affiché {aff[po['nom']]:.2f} / recalculé {att:.2f}")
        poids = sum(x["actuel"] for x in pf["derive"])
        ok(proche(poids, 100, 0.5, rel=False), "poids actuels du portefeuille", f"somme {poids:.2f} %")

    # 2j. tuiles : or en euros = or en dollars ÷ (dollars pour 1 €)
    t = {x["titre"]: x for x in p["tuiles"]}
    o, fx = d[("matieres", "or_usd")], usd
    att = o.iloc[-1] / dernier_avant(fx, o.index[-1])
    ok(proche(t["Or"]["valeur"], att, 2e-3), "tuile or en euros", f"affiché {t['Or']['valeur']} / recalculé {att:.1f}")

    # 2k. bitcoin en onces d'or
    cr = next((g for g in p["crypto"]["graphiques"] if g["id"] == "cr_onces"), None)
    if cr:
        btc = d[("crypto", "btc")].resample("W-FRI").last()
        oo = o.resample("W-FRI").last().reindex(btc.index, method="ffill")
        att = (btc / oo).dropna().iloc[-1]
        ok(proche(cr["series"][0]["data"][-1][1], att, 1e-3), "bitcoin en onces d'or", f"affiché {cr['series'][0]['data'][-1][1]} / recalculé {att:.4f}")

    # 2l. boussole : saturation de l'axe (|signal| au bord) ; le cadran, lui, ne dépend que du signe de l'écart de Gave
    lim = p["boussole"]["reglages"].get("limite", 3) - 1e-3
    sat = [z["nom"] for z in p["boussole"]["zones"] if max(abs(z["trace"][-1][0]), abs(z["trace"][-1][1])) >= lim]
    print(f"  boussole : {len(sat)} points sur {len(p['boussole']['zones'])} au maximum de l'axe inflation : {sat}")


def pertinence(cfg, d, p) -> None:
    print("\n## 3. Valeurs du jour (à comparer à des sources extérieures)")
    for (g, k), lib in [(("taux10", "us"), "taux 10 ans US"), (("taux10", "de"), "taux 10 ans Allemagne"),
                        (("taux10", "fr"), "taux 10 ans France"), (("taux10", "jp"), "taux 10 ans Japon"),
                        (("taux10", "gb"), "taux 10 ans Royaume-Uni"), (("taux10", "ca"), "taux 10 ans Canada"),
                        (("taux10", "au"), "taux 10 ans Australie"), (("inflation", "jp"), "inflation Japon"),
                        (("inflation", "gb"), "inflation Royaume-Uni"), (("inflation", "au"), "inflation Australie"),
                        (("inflation", "ca"), "inflation Canada"),
                        (("inflation", "us"), "inflation US"), (("inflation", "ez"), "inflation zone euro"),
                        (("inflation", "fr"), "inflation France (IPCH)"), (("matieres", "brent_usd"), "Brent $"),
                        (("matieres", "or_usd"), "or $"), (("changes", "usd"), "euro en dollars"),
                        (("changes", "jpy"), "euro en yens"), (("bourses", "us"), "S&P 500"), (("bourses", "fr"), "CAC 40"),
                        (("bourses", "jp"), "Nikkei 225"), (("crypto", "btc"), "bitcoin $"), (("cycle_us", "chomage"), "chômage US"),
                        (("cycle_us", "fed"), "taux de la Fed"), (("taux3m", "ez"), "taux 3 mois zone euro")]:
        s = d.get((g, k))
        if s is not None:
            print(f"  {lib:28} {s.iloc[-1]:>12.4g}  au {s.index[-1]:%Y-%m-%d}   (il y a 1 an : {s[s.index <= s.index[-1] - pd.Timedelta(days=365)].iloc[-1]:.4g})")


def releve_complet(affich: dict, p: dict) -> None:
    """Toutes les valeurs affichées, pour comparaison humaine avec des sources indépendantes (journal seulement)."""
    print("\n## RELEVÉ COMPLET (groupe/clé | dernière valeur | date | variation sur 1 an)")
    for (g, k), s in sorted(affich.items()):
        s = s.dropna()
        if not len(s):
            continue
        a = s[s.index <= s.index[-1] - pd.Timedelta(days=365)]
        v1 = f"{(s.iloc[-1] / a.iloc[-1] - 1) * 100:+.1f} %" if len(a) and a.iloc[-1] else "–"
        print(f"VAL | {g}/{k} | {s.iloc[-1]:.6g} | {s.index[-1]:%Y-%m-%d} | {v1}")
    for t in p.get("tuiles", []):
        print(f"TUILE | {t['titre']} | {t.get('valeur')} {t.get('unite', '')} | {t.get('date')} | 1 an {t.get('d1a')}")
    for r in p["regions"]:
        for z in r["zones"]:
            q = (z.get("quadrant") or {}).get("trace") or [[None, None, None]]
            print(f"CADRAN | {z['cle']} | {z.get('regime')} | croissance {q[-1][0]} · inflation {q[-1][1]} · {q[-1][2]}")
    P = p.get("portefeuille") or {}
    for l in P.get("tableau", []):
        print(f"PORTEFEUILLE | {l.get('nom')} | perf {l.get('perf'):.2f} % | par an {l.get('par_an'):.2f} % | perte max {l.get('perte_max'):.2f} %")
    for x in P.get("derive") or []:
        print(f"POCHE | {x['nom']} | objectif {x['objectif']} % | actuel {x['actuel']} %")
    print(f"PORTEFEUILLE | début {P.get('debut')} · fin {P.get('fin')} · régime {P.get('regime_actuel')}")


def main() -> int:
    cfg = donnees.charger_config()
    d, etats = donnees.charger_depuis_cache(cfg)
    d = donnees.prolonger_escaliers(d, etats)
    evals = controles.evaluer(etats, d, cfg["reglages"])
    p = calculs.construire(cfg, controles.affichables(d, evals), evals, False, "audit")
    affich = controles.affichables(d, evals)
    print(f"# Audit approfondi — {len(affich)} séries affichées sur {len(d)} récupérées")
    raccords = {(g, k) for g, grp in cfg["series"].items() if isinstance(grp, dict)
                for k, v in grp.items() if isinstance(v, dict) and v.get("historique")}
    integrite(affich, evals, raccords)
    recalculs(cfg, affich, evals, p)
    pertinence(cfg, affich, p)
    print("\n## Relevé des indicateurs structurels (pour relecture humaine)")
    for (g, k) in [("hongkong", "depots_usd"), ("hongkong", "depots_tous"), ("cycle_us", "bilan_fed"), ("cycle_us", "pib_nominal"), ("cycle_us", "capi_actions"), ("cycle_us", "m2"),
                   ("zone_euro", "m3"), ("zone_euro", "bilan_bce"), ("styles", "efficacite"), ("styles", "rarete")]:
        s = affich.get((g, k))
        print(f"  {g}/{k} : " + ("absent" if s is None or not len(s) else f"{s.iloc[-1]:,.4g} au {s.index[-1]:%d/%m/%Y}"))
    for r in p["regions"]:
        for z in r["zones"]:
            if z.get("sante"):
                i = {x["cle"]: x for x in z["sante"]["indicateurs"]}
                txt = " · ".join(f"{c} {i[c]['valeur']:.1f} ({i[c]['niveau']}, {i[c]['periode']})" for c in ("r_g", "dependance", "energie", "croissance_actif", "depenses", "credit", "antifragilite", "dette_recettes", "multiplicateur") if c in i)
                print(f"  santé {z['cle']} : note {z['sante']['note']} · {txt}")
    releve_complet(affich, p)
    print(f"\nBILAN : {NB_OK} contrôles conformes, {len(PROBLEMES)} écarts")
    for x in PROBLEMES:
        print(f"  - {x}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
