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
          "fmi_courant": (-30, 40), "fmi_inflation": (-10, 100), "fmi_primaire": (-30, 35), "bm_stabilite": (-3, 3), "bm_dependance": (10, 150), "energie": (0, 1000), "fmi_depenses": (5, 80), "fmi_recettes": (5, 80), "fmi_population": (1e5, 2e9), "credit": (-80, 80), "bm_dette_etrangers": (0, 300), "bm_dette_totale": (0, 400), "hongkong": (1e4, 1e8), "styles": (0.1, 1e5),  "crypto": (1e-3, 1e7), "themes": (0.01, 1e5)}
PAR_CLE = {("crypto", "capi_totale"): (1e11, 1e14), ("matieres", "brent_mensuel"): (5, 250), ("cycle_us", "prix_conso"): (90, 600), ("bitcoin", "mvrv"): (0.1, 20), ("bitcoin", "hauteur"): (8e5, 3e6),
           ("cycle_us", "m2"): (3000, 60000), ("cycle_us", "pib_nominal"): (5000, 1e5),
           ("zone_euro", "m3"): (-15, 30), ("matieres", "or_usd"): (250, 10000), ("matieres", "brent_usd"): (10, 250),
           ("matieres", "cuivre_usd"): (0.5, 20)}
TROU_MAX = {"D": 15, "M": 70, "Q": 200, "S": 400, "A": 800}


def integrite(d: dict, evals: list, raccords: set = frozenset()) -> None:
    print("\n## 1. Intégrité de chaque série")
    aujourd_hui = pd.Timestamp.today().normalize()
    freq = {(e["groupe"], e["cle"]): e.get("frequence", "D") for e in evals}
    for (g, k), s in sorted(d.items()):
        nom = f"{g}/{k}"
        ok(s.index.is_monotonic_increasing and s.index.is_unique, nom, "dates non triées ou en double")
        ok(np.isfinite(s.values).all(), nom, "valeurs non finies")
        ok(s.index.max() <= aujourd_hui + pd.Timedelta(days=1), nom,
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
        if (g in ("bourses", "crypto", "themes", "etf") or (g, k) in PAR_CLE and g == "matieres") and f == "D":   # mensuel : recoupé plus bas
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
        eq = d.get(("bourses", cle))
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
                va = round(i["valeur"], cfg["sante"]["indicateurs"][i["cle"]].get("dec", 1))   # la valeur telle qu'affichée
                niv = next((n for lo, hi, n in b["bandes"] if lo <= va < hi), None)
                ok(niv == i["niveau"], f"{cle} santé {i['cle']}", f"valeur {i['valeur']} → attendu {niv}, affiché {i['niveau']}")
        items = [i for i in pz["sante"]["indicateurs"] if not i.get("informatif")]   # le Big Mac informe, ne note pas
        if pz["sante"]["note"] is not None:
            note = round(100 * sum(pts[i["niveau"]] for i in items) / (2 * len(items)))
            ok(note == pz["sante"]["note"], f"{cle} note de santé", f"affichée {pz['sante']['note']} / recalculée {note}")
        # 2e bis. notes harmonisées : mêmes indicateurs comptés pour tous les pays (ceux de la configuration, valables partout)
        attendus = {k for k, x in cfg["sante"]["indicateurs"].items() if k in cfg["sante"].get("affiches", [k])
                    and not x.get("informatif") and not x.get("zone_euro_seulement")}
        comptes_ = {i["cle"] for i in items}
        ok(comptes_ <= attendus and pz["sante"].get("attendus") == len(attendus), f"{cle} note sur les indicateurs communs",
           f"comptés hors liste commune : {sorted(comptes_ - attendus)} · attendus {pz['sante'].get('attendus')} / {len(attendus)}")
        ok(sorted(pz["sante"].get("manquants", [])) == sorted(cfg["sante"]["indicateurs"][k]["nom"] for k in attendus - comptes_),
           f"{cle} indicateurs manquants signalés", str(pz["sante"].get("manquants")))
        # 2e ter. croissance réelle par habitant, recalculée autrement : indice du PIB réel sur 10 ans ÷ rapport des populations
        g_, pop_ = d.get(("fmi_croissance", cle)), d.get(("fmi_population", cle))
        if "croissance_actif" in sante and g_ is not None and pop_ is not None:
            ans = [a_ for a_ in g_.dropna().index if a_ in pop_.index and (a_ - pd.DateOffset(years=1)) in pop_.index][-10:]
            if len(ans) >= 7:
                indice = float(np.prod([1 + g_[a_] / 100 for a_ in ans]))
                rapport = float(pop_[ans[-1]] / pop_[ans[0] - pd.DateOffset(years=1)])
                att = ((indice / rapport) ** (1 / len(ans)) - 1) * 100
                ok(proche(sante["croissance_actif"]["valeur"], att, 0.02, rel=False), f"{cle} croissance réelle par habitant",
                   f"affichée {sante['croissance_actif']['valeur']:.3f} / recalculée {att:.3f} ({ans[0].year}–{ans[-1].year})")
                print(f"CROISSANCE | {z['nom']} | PIB réel {(indice ** (1 / len(ans)) - 1) * 100:+.2f} %/an | population "
                      f"{(rapport ** (1 / len(ans)) - 1) * 100:+.2f} %/an | par habitant {att:+.2f} %/an | {ans[0].year}–{ans[-1].year}")
        # 2f. indicateurs FMI : bonne année (jamais une prévision)
        for k in ("croissance", "dette"):
            if k in sante:
                an = int(sante[k]["periode"][:4])
                ok(an <= pd.Timestamp.today().year - 1, f"{cle} FMI {k}", f"année {an} = prévision ?")
        # 2g. règle des cadrans recalculée : (actions ÷ Brent en monnaie locale), moyenne 12 mois ÷ moyenne 84 mois − 1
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
            prix[po["nom"]] = s                       # cours quotidiens, comme la page
        df = pd.DataFrame(prix).sort_index().ffill().dropna()
        df = df[df.index >= pd.Timestamp(pc["debut"])]
        w = np.array([po["part"] for po in pc["poches"]]) / 100
        u = w * 100 / df.iloc[0].values
        deja = set()
        fin = df.index[-1]
        an_cours = max(fin.year, pd.Timestamp.now(tz="Europe/Paris").year)   # l'année suit le calendrier de Paris
        base = df.index[df.index <= pd.Timestamp(an_cours - 1, 12, 31)]
        base = base[-1] if len(base) else df.index[0]
        u_base = v_base = None
        valeurs, unites = {}, {}
        for i, (dt, row) in enumerate(df.iterrows()):
            v = float((u * row.values).sum())
            valeurs[dt] = v
            if i > 0 and dt.month in pc["reequilibrage_mois"] and (dt.year, dt.month) not in deja and df.index[i - 1].month != dt.month:
                u = w * v / row.values
                deja.add((dt.year, dt.month))
            unites[dt] = u.copy()                              # parts détenues après la clôture (rééquilibrage compris)
            if dt == base:
                u_base, v_base = u.copy(), v                 # positions détenues à la clôture du 31 décembre
        perf_rb = v - 100                                     # depuis le départ (sert au contrôle du suivi annuel)
        # année en cours : rééquilibré = valeur du jour ÷ valeur au 31/12 ; jamais rééquilibré = positions du 31/12 gardées
        rb_an = (v / v_base - 1) * 100
        bh_an = (float((u_base * df.iloc[-1].values).sum()) / v_base - 1) * 100
        aff = {l["nom"]: l["perf"] for l in pf["tableau"]}
        if not aff:     # 1er janvier et jours fériés : aucune séance depuis la clôture du 31/12, le tableau doit être vide
            ok(fin <= pd.Timestamp(an_cours - 1, 12, 31) and abs(rb_an) < 1e-9, "année en cours sans séance : tableau vide",
               f"dernière séance {fin:%d/%m/%Y}")
        else:
            ok(proche(aff["Rééquilibré"], rb_an, 0.3, rel=False), "portefeuille rééquilibré, année en cours", f"affiché {aff['Rééquilibré']:.2f} / recalculé {rb_an:.2f}")
            ok(proche(aff["Jamais rééquilibré cette année"], bh_an, 0.3, rel=False), "portefeuille jamais rééquilibré cette année",
               f"affiché {aff['Jamais rééquilibré cette année']:.2f} / recalculé {bh_an:.2f}")
            for po in pc["poches"]:
                att = (df[po["nom"]].iloc[-1] / df.loc[base, po["nom"]] - 1) * 100
                ok(proche(aff[po["nom"]], att, 0.3, rel=False), f"poche {po['nom']}, année en cours", f"affiché {aff[po['nom']]:.2f} / recalculé {att:.2f}")
        ok(pf["debut"] == f"{base:%d/%m/%Y}", "année en cours : date de base", f"affichée {pf['debut']} / attendue {base:%d/%m/%Y}")
        poids = sum(x["actuel"] for x in pf["derive"])
        ok(proche(poids, 100, 0.5, rel=False), "poids actuels du portefeuille", f"somme {poids:.2f} %")
        # suivi année par année : les années s'enchaînent jusqu'au total ; hors inflation et en or suivent leur formule ;
        # chaque ETF de comparaison est recalculé depuis sa propre série
        S = pf.get("suivi")
        if S:
            T = S["total"]
            ok(proche(T["perf"], perf_rb, 0.3, rel=False), "suivi : total = portefeuille rééquilibré", f"{T['perf']} / {perf_rb:.2f}")
            chaine = np.prod([1 + l["perf"] / 100 for l in S["lignes"] if l["perf"] is not None]) * 100 - 100
            ok(proche(chaine, T["perf"], 0.05, rel=False), "suivi : années enchaînées = total", f"{chaine:.2f} / {T['perf']}")
            for l in S["lignes"] + [T]:
                if l["perf"] is not None and l["inflation"] is not None:
                    r = ((1 + l["perf"] / 100) / (1 + l["inflation"] / 100) - 1) * 100
                    ok(proche(l["reel"], r, 0.02, rel=False), f"suivi : hors inflation {l['nom']}", f"{l['reel']} / {r:.2f}")
                print(f"SUIVI | {l['nom']} | {l['perf']} % | inflation {l['inflation']} % ({l['periode_inflation']}) | "
                      f"hors inflation {l['reel']} % | en or {l['en_or']} % | {l['refs']}")
            # 30 derniers jours (en tête de la vue d'ensemble) : recalculé sur la simulation ; inflation = dernier mois publié
            M = S.get("mois")
            ok(M is not None and M["perf"] is not None, "suivi : 30 derniers jours présent", str(M))
            if M and M["perf"] is not None:
                vs = pd.Series(valeurs)
                a30 = vs[vs.index <= fin - pd.Timedelta(days=30)]
                att = (vs.iloc[-1] / a30.iloc[-1] - 1) * 100
                ok(proche(M["perf"], att, 0.3, rel=False), "suivi : 30 derniers jours", f"affiché {M['perf']:.2f} / recalculé {att:.2f}")
                ipc = d.get(("prix_indice", pc.get("inflation_pays", "fr")))
                if ipc is not None and len(ipc.dropna()) >= 2:
                    ip = ipc.dropna()
                    im = (ip.iloc[-1] / ip.iloc[-2] - 1) * 100
                    ok(proche(M["inflation"], im, 0.01, rel=False), "suivi : inflation du dernier mois publié", f"{M['inflation']} / {im:.3f}")
                    r = ((1 + M["perf"] / 100) / (1 + M["inflation"] / 100) - 1) * 100
                    ok(proche(M["reel"], r, 0.02, rel=False), "suivi : 30 jours hors inflation", f"{M['reel']} / {r:.2f}")
                print(f"SUIVI | 30 derniers jours | {M['perf']} % | inflation {M['inflation']} % ({M['periode_inflation']}) | hors inflation {M['reel']} %")
            # ce que chaque poche a fait (vue d'ensemble) : performance de l'ETF entre les deux clôtures, et apport en points
            # recalculé autrement, avec les parts détenues chaque jour : Σ parts × variation de cours ÷ valeur de départ
            vs = pd.Series(valeurs)
            for l in (S.get("mois"), S["lignes"][-1], S["total"]):
                if not l or not l.get("poches"):
                    ok(False, f"poches : {l and l['nom']} présentes", "absentes"); continue
                d0 = vs.index[vs.index <= pd.Timestamp(l["du"])]
                d0 = d0[-1] if len(d0) else vs.index[0]
                jours = df.index[(df.index > d0) & (df.index <= fin)]
                somme = 0.0
                for j, x in enumerate(l["poches"]):
                    col = df.columns[j]
                    ok(x["nom"] == col, f"poches : ordre {col}", x["nom"])
                    pf_ = (df[col].iloc[-1] / df[col].loc[d0] - 1) * 100
                    ap = sum(unites[df.index[df.index.get_loc(t_) - 1]][j] * (df[col].loc[t_] - df[col].iloc[df.index.get_loc(t_) - 1]) for t_ in jours) / valeurs[d0] * 100
                    somme += x["apport"]
                    ok(proche(x["perf"], pf_, 0.05, rel=False), f"poches : {l['nom']} · {col} performance", f"{x['perf']:.2f} / {pf_:.2f}")
                    ok(proche(x["apport"], ap, 0.3, rel=False), f"poches : {l['nom']} · {col} apport", f"{x['apport']:.2f} / {ap:.2f}")
                    print(f"POCHE | {l['nom']} | {col} | {x['perf']:+.2f} % | apport {x['apport']:+.2f} pt | poids {x['poids']} %")
                ok(proche(somme, l["perf"], 0.01, rel=False), f"poches : {l['nom']} · somme des apports = performance", f"{somme:.3f} / {l['perf']:.3f}")
            cur = S["lignes"][-1]
            for ref in pc.get("comparaison") or []:
                k = "".join(ch for ch in str(ref["ticker"]).lower() if ch.isalnum())
                if ("comparaison", k) not in d or cur["refs"].get(k) is None:
                    continue
                s = d[("comparaison", k)].dropna()
                if ref.get("devise", "EUR").upper() != "EUR":
                    fx = loc_par_eur(ref["devise"].lower())
                    s = (s / fx.reindex(s.index.union(fx.index)).ffill().reindex(s.index)).dropna()
                a = s[s.index <= pd.Timestamp(cur["du"])].iloc[-1]
                att = (s.iloc[-1] / a - 1) * 100
                ok(proche(cur["refs"][k], att, 0.05, rel=False), f"suivi : {ref['nom']} depuis le 1er janvier", f"{cur['refs'][k]} / {att:.2f}")

    # 2j. classements : pays par note décroissante ; franc suisse en or sur 10 ans, recalculé indépendamment
    o, fx = d[("matieres", "or_usd")], usd
    notes = [g["note"] for g in p.get("mieux_geres", [])]
    ok(notes == sorted(notes, reverse=True), "pays les mieux gérés : ordre", f"{notes}")
    for g in p.get("mieux_geres", []):        # taux à 10 ans du tableau = dernier point de la série publiée
        s = d.get(("taux10", g["cle"]))
        if g.get("taux10") is not None and s is not None and len(s.dropna()):
            ok(proche(g["taux10"], float(s.dropna().iloc[-1]), 0.006, rel=False), f"taux 10 ans du classement {g['cle']}",
               f"affiché {g['taux10']} / série {float(s.dropna().iloc[-1]):.3f}")
    mch = next((m for m in (p.get("monnaies") or {}).get("lignes", []) if m["devise"] == "chf"), None)
    if mch and mch.get("or10") is not None and ("changes", "chf") in d:
        om = o.resample("ME").last()
        chf_usd = (d[("changes", "chf")].resample("ME").last() / fx.resample("ME").last()).reindex(om.index, method="ffill")
        oc = (om * chf_usd).dropna()
        a = oc[oc.index <= oc.index[-1] - pd.DateOffset(years=10)].iloc[-1]
        att = ((a / oc.iloc[-1]) ** 0.1 - 1) * 100
        ok(proche(mch["or10"], att, 0.15, rel=False), "franc suisse en or sur 10 ans", f"affiché {mch['or10']} / recalculé {att:.2f}")

    # 2j ter. Brent mensuel recoupé avec la moyenne des cours quotidiens (autre source), mois par mois sur 3 ans
    if ("matieres", "brent_mensuel") in d and ("matieres", "brent_usd") in d:
        bm = d[("matieres", "brent_mensuel")].dropna()
        bq = d[("matieres", "brent_usd")].dropna()
        mq = bq.groupby(bq.index.to_period("M")).mean()
        mm = bm.groupby(bm.index.to_period("M")).mean()
        j = pd.concat([mm, mq], axis=1, join="inner").dropna()
        j = j[j.index >= (pd.Timestamp.today() - pd.Timedelta(days=3 * 365)).to_period("M")]
        if len(j):
            e = (j.iloc[:, 0] / j.iloc[:, 1] - 1).abs()
            # comptant (EIA) contre contrat à terme (Yahoo) : ils divergent en période de tension (avril 2026 : 14,5 %) ;
            # on exige un accord d'ensemble et aucun mois aberrant
            ok(e.median() < 0.04 and e.max() < 0.20, "Brent mensuel face aux cours quotidiens",
               f"écart médian {e.median():.1%}, max {e.max():.1%} en {e.idxmax()} ({len(j)} mois)")
            print(f"VAL | matieres/brent_mensuel recoupé | écart médian {e.median():.1%}, max {e.max():.1%} sur {len(j)} mois")

    # 2j ter. baromètre de l'énergie : rang du cours du jour parmi les mois depuis 1987, en dollars d'aujourd'hui
    E = p.get("energie")
    if E and ("matieres", "brent_mensuel") in d and ("cycle_us", "prix_conso") in d:
        bm = d[("matieres", "brent_mensuel")].dropna().groupby(pd.Grouper(freq="ME")).mean().dropna()
        cp = d[("cycle_us", "prix_conso")].dropna().groupby(pd.Grouper(freq="ME")).mean().dropna()
        cp = cp.reindex(bm.index.union(cp.index)).ffill().reindex(bm.index)
        reel = (bm * float(d[("cycle_us", "prix_conso")].dropna().iloc[-1]) / cp).dropna()
        jour = float(d[("matieres", "brent_usd")].dropna().iloc[-1])
        rg = (reel < jour).mean() * 100
        ok(abs(E["rang"] - rg) <= 1, "baromètre de l'énergie : rang", f"affiché {E['rang']} / recalculé {rg:.1f} (cours {jour})")
        ok(abs(E["prix"] - jour) < 0.01, "baromètre de l'énergie : cours", f"affiché {E['prix']} / série {jour}")
        dj = d[("matieres", "brent_usd")].dropna().index[-1].strftime("%Y-%m-%d")
        ok(E["date"] == dj, "baromètre de l'énergie : date du cours", f"affichée {E['date']} / dernier cours {dj}")
        print(f"VAL | energie/barometre | Brent {jour} $ | plus cher que {rg:.0f} % des mois depuis {reel.index[0]:%Y} | {E['zone']} | "
              f"seuils {E['seuils']} | en or {E.get('or')}")

    # 2j bis. capitalisation du bitcoin = bitcoins émis (somme géométrique, calcul indépendant) × dernier cours
    tb = next((x for x in (p.get("crypto") or {}).get("tuiles", []) if x.get("emis")), None)
    if tb and ("bitcoin", "hauteur") in d and ("crypto", "btc") in d:
        hh = int(d[("bitcoin", "hauteur")].dropna().iloc[-1])
        ere, reste = divmod(hh + 1, 210000)
        emis = sum(210000 * 50 / 2 ** k for k in range(ere)) + reste * 50 / 2 ** ere
        ok(abs(tb["emis"] - emis) < 1, "bitcoins minés", f"affiché {tb['emis']} / recalculé {emis:.0f} (bloc {hh})")
        ok(18e6 < emis <= 21e6, "bitcoins minés : bornes", f"{emis:.0f}")
        att = emis * float(d[("crypto", "btc")].dropna().iloc[-1]) / 1e9
        ok(abs(tb["valeur"] - att) <= 0.5 + 1e-9, "capitalisation du bitcoin", f"affiché {tb['valeur']} / recalculé {att:.1f} Md$")
        print(f"VAL | bitcoin/capitalisation | {tb['valeur']} Md$ | {emis:.0f} BTC minés au bloc {hh}")

    # 2j ter. bitcoin face à la tech américaine : base 100 au premier point commun, dernier point recalculé depuis les séries brutes
    gt = next((g for g in (p.get("crypto") or {}).get("graphiques", []) if g["id"] == "cr_tech"), None)
    if gt and ("crypto", "btc") in d and ("bitcoin", "tech_us") in d:
        sb, sn = d[("crypto", "btc")].dropna(), d[("bitcoin", "tech_us")].dropna()
        d0 = pd.Timestamp(gt["series"][0]["data"][0][0])
        for serie_aff, s in zip(gt["series"], (sb, sn)):
            x0 = s[s.index <= d0]
            dl = pd.Timestamp(serie_aff["data"][-1][0])
            x1 = s[s.index <= dl]
            ok(abs(serie_aff["data"][0][1] - 100) < 1e-6, f"bitcoin / tech : {serie_aff['nom']} part de 100", str(serie_aff["data"][0]))
            ok((sb.index[-1] - dl).days <= 7 if s is sb else True, "bitcoin / tech : graphique à jour", f"{dl:%d/%m/%Y}")
            att = x1.iloc[-1] / x0.iloc[-1] * 100
            ok(proche(serie_aff["data"][-1][1], att, 0.03), f"bitcoin / tech : {serie_aff['nom']} dernier point",
               f"affiché {serie_aff['data'][-1][1]:.1f} / recalculé {att:.1f}")
        for x, s in zip(gt.get("perfs", []), (sb, sn)):
            r1 = s[s.index <= s.index[-1] - pd.Timedelta(days=365)]
            if x.get("a1") is not None and len(r1):
                att = (s.iloc[-1] / r1.iloc[-1] - 1) * 100
                ok(proche(x["a1"], att, 0.15, rel=False), f"bitcoin / tech : {x['nom']} sur 1 an", f"{x['a1']} / {att:.1f}")
            print(f"TECH | {x['nom']} | 1 an {x.get('a1')} % | 5 ans {x.get('a5')} % par an | 10 ans {x.get('a10')} % par an")

    # 2j quater. tableaux des cryptomonnaies (en dollars) et de l'hypercroissance (en euros) : année en cours et 1 an,
    # recalculés depuis les séries brutes ; l'année suit le calendrier de Paris
    an_c = pd.Timestamp.now(tz="Europe/Paris").year
    def ytd_1an(s):
        s = s.dropna()
        an_ = max(s.index[-1].year, an_c)
        r0 = s[s.index <= pd.Timestamp(an_ - 1, 12, 31)]
        y = (s.iloc[-1] / r0.iloc[-1] - 1) * 100 if len(r0) and (pd.Timestamp(an_ - 1, 12, 31) - r0.index[-1]).days <= 10 else None
        r1 = s[s.index <= s.index[-1] - pd.Timedelta(days=int(365.25))]
        return y, ((s.iloc[-1] / r1.iloc[-1] - 1) * 100 if len(r1) else None)
    def en_euros(s):
        return (s / usd.reindex(s.index.union(usd.index)).ffill().reindex(s.index)).dropna()
    lignes_tab = [(f"crypto · {l['nom']}", l, d.get(("crypto", l.get("cle")))) for l in (p.get("crypto") or {}).get("tableau", [])]
    noms_th = {x["nom"]: k for k, x in cfg["series"].get("themes", {}).items()}
    for l in (p.get("themes") or {}).get("tableau", []):
        brut = d.get(("themes", noms_th[l["nom"]])) if l["nom"] in noms_th else d.get(("crypto", "btc")) if "bitcoin" in l["nom"] \
            else d.get(("matieres", "cuivre_usd")) if l["nom"] == "Cuivre" else None
        lignes_tab.append((f"hypercroissance · {l['nom']}", l, None if brut is None else en_euros(brut)))
    for nom_, l, s in lignes_tab:
        if s is None:
            ok(False, f"{nom_} : série brute retrouvée", "absente"); continue
        y, a1 = ytd_1an(s)
        ok((l.get("ytd") is None) == (y is None) and (y is None or proche(l["ytd"], y, 0.1, rel=False)),
           f"{nom_} : depuis le 1er janvier", f"affiché {l.get('ytd')} / recalculé {y}")
        ok(a1 is None or proche(l.get("a1"), a1, 0.15, rel=False), f"{nom_} : 1 an", f"affiché {l.get('a1')} / recalculé {a1}")
        print(f"TABLEAU | {nom_} | depuis le 1er janvier {y if y is None else round(y, 2)} % | 1 an {a1 if a1 is None else round(a1, 1)} % | dernier cours {s.index[-1]:%d/%m/%Y}")
        # corrélation avec le portefeuille : rendements hebdomadaires (vendredi), 52 dernières semaines, valeur simulée complète
        if nom_.startswith("hypercroissance") and l.get("correlation") is not None and "valeurs" in dir() and valeurs:
            vp = pd.Series(valeurs).sort_index()
            rs = np.log(s.resample("W-FRI").last().dropna()).diff()
            rp = np.log(vp.resample("W-FRI").last().dropna()).diff()
            jj = pd.concat([rs, rp], axis=1).dropna().tail(52)
            if len(jj) > 30:
                cc = float(jj.iloc[:, 0].corr(jj.iloc[:, 1]))
                ok(proche(l["correlation"], cc, 0.08, rel=False), f"{nom_} : corrélation avec le portefeuille (52 semaines)",
                   f"affichée {l['correlation']:.2f} / recalculée {cc:.2f} sur {len(jj)} semaines")

    # 2k. bitcoin en onces d'or
    cr = next((g for g in p["crypto"]["graphiques"] if g["id"] == "cr_onces"), None)
    if cr:
        btc = d[("crypto", "btc")].resample("W-FRI").last()
        oo = o.resample("W-FRI").last().reindex(btc.index, method="ffill")
        att = (btc / oo).dropna().iloc[-1]
        ok(proche(cr["series"][0]["data"][-1][1], att, 1e-3), "bitcoin en onces d'or", f"affiché {cr['series'][0]['data'][-1][1]} / recalculé {att:.4f}")

    # 2l. boussole : saturation de l'axe (|signal| au bord) ; le cadran, lui, ne dépend que du signe de l'écart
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
                        (("bourses", "jp"), "Nikkei 225"), (("crypto", "btc"), "bitcoin $")]:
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
    for z in p["boussole"]["zones"]:
        q = z["trace"] or [[None, None, None]]
        print(f"CADRAN | {z['nom']} | {z.get('regime')} | croissance {q[-1][0]} · inflation {q[-1][1]} · {q[-1][2]}")
    for g in p.get("mieux_geres", []):
        print(f"PAYS | {g['nom']} | {g['note']}/100 | {g['etat']} | taux 10 ans {g.get('taux10')} au {g.get('taux10_date')}")
    for m in (p.get("monnaies") or {}).get("lignes", []):
        print(f"MONNAIE | {m['nom']} | rang moyen {m['score']} | or 10 ans {m['or10']} %/an | inflation {m['inflation']} | "
              f"taux réel {m['taux_reel']} | courant {m['courant']} | Big Mac {m['bigmac']}")
    for f in p.get("frise", []):      # historique des régimes : premier mois, trous éventuels
        mois = pd.PeriodIndex([m for m, _ in f["data"]], freq="M")
        trous = [str(m) for m in pd.period_range(mois.min(), mois.max(), freq="M") if m not in set(mois)] if len(mois) else []
        print(f"FRISE | {f['nom']} | du {mois.min() if len(mois) else '–'} au {mois.max() if len(mois) else '–'} | "
              f"{len(mois)} mois | trous : {len(trous)} {trous[:6]}")
    for t in p.get("decision", {}).get("cadrans", []):
        print(f"DÉCISION | {t['nom']} | pays : {', '.join(t['pays']) or '–'}")
    for po in p.get("decision", {}).get("poches", []):
        print(f"DÉCISION | poche {po['nom']} | cadran {po['reference']} : {po['cadran_actuel']} | favorisée : {po['favorisee']}")
    P = p.get("portefeuille") or {}
    for l in P.get("tableau", []):
        print(f"PORTEFEUILLE {P.get('annee')} | {l.get('nom')} | depuis le 31/12 {l.get('perf'):.2f} % | volatilité {l.get('vol')} | perte max {l.get('perte_max')}")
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
    for (g, k) in [("bitcoin", "mvrv"), ("cycle_us", "m2"), ("styles", "efficacite"), ("styles", "rarete")]:
        s = affich.get((g, k))
        print(f"  {g}/{k} : " + ("absent" if s is None or not len(s) else f"{s.iloc[-1]:,.4g} au {s.index[-1]:%d/%m/%Y}"))
    for r in p["regions"]:
        for z in r["zones"]:
            if z.get("sante"):
                i = {x["cle"]: x for x in z["sante"]["indicateurs"]}
                txt = " · ".join(f"{c} {i[c]['valeur']:.1f} ({i[c]['niveau']}, {i[c]['periode']})" for c in ("r_g", "dependance", "energie", "croissance_actif", "depenses", "credit", "antifragilite", "dette_recettes", "dette", "dette_etrangers") if c in i)
                print(f"  santé {z['cle']} : note {z['sante']['note']} · {txt}")
    releve_complet(affich, p)
    print(f"\nBILAN : {NB_OK} contrôles conformes, {len(PROBLEMES)} écarts")
    for x in PROBLEMES:
        print(f"  - {x}")
    # un chiffre affiché qui ne se recalcule pas à l'identique bloque la publication : la page précédente reste en ligne
    if PROBLEMES:
        print("PUBLICATION BLOQUÉE : au moins un résultat affiché diffère de son recalcul indépendant")
    return 1 if PROBLEMES else 0


if __name__ == "__main__":
    sys.exit(main())
