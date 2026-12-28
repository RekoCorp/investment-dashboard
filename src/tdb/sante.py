"""Bilan de santé économique de chaque pays : chaque indicateur est jugé bien / moyen / mauvais, puis noté."""
from __future__ import annotations

import pandas as pd

from .calculs import REGIMES, Contexte, mensuel, obligations

POINTS = {"bien": 2, "moyen": 1, "mauvais": 0}
COURT = {"croissance": "Croissance", "inflation": "Inflation", "chomage": "Chômage", "dette": "Dette",
         "solde": "Solde public", "primaire": "Solde primaire", "interets": "Intérêts", "spread": "Écart / Bund",
         "courant": "Bal. courante", "taux_reel": "Taux réel", "taux_court_reel": "Taux court réel",
         "stabilite": "Stabilité pol.", "r_g": "r − g", "croissance_actif": "Croiss./hab.", "dette_recettes": "Dette/recettes", "multiplicateur": "Multiplicateur", "depenses": "Poids État", "credit": "Excès crédit",
           "antifragilite": "Antifragilité oblig.", "dependance": "Dépendants", "energie": "Énergie", "dette_etrangers": "Dette à l'étranger", "bigmac": "Big Mac", "monnaie": "Monnaie", "avance": "Avancé", "regime": "Cadran"}


def niveau_bandes(v: float, bandes: list) -> str | None:
    for lo, hi, niv in bandes:
        if lo <= v < hi:
            return niv
    return None


def _f(x: float) -> str:
    return f"{x:g}".replace(".", ",").replace("-", "−")


def legende(bandes: list, unite: str) -> str:
    """« bien : 1 à 3 % · moyen : 0 à 1 ou 3 à 5 % · mauvais : sous 0 ou au-dessus de 5 % »"""
    morceaux = {}
    for lo, hi, niv in bandes:
        if lo <= -98:
            t = f"sous {_f(hi)}"
        elif hi >= 98:
            t = f"au-dessus de {_f(lo)}"
        else:
            t = f"{_f(lo)} à {_f(hi)}"
        morceaux.setdefault(niv, []).append(t)
    u = f" {unite}" if unite else ""
    return " · ".join(f"{n} : {' ou '.join(morceaux[n])}{u}" for n in ("bien", "moyen", "mauvais") if n in morceaux)


def _dernier(s: pd.Series | None) -> tuple:
    """(valeur, valeur précédente, date) de la série."""
    if s is None or not len(s.dropna()):
        return None, None, None
    s = s.dropna()
    return float(s.iloc[-1]), (float(s.iloc[-2]) if len(s) > 1 else None), s.index[-1]


def _mesures(ctx: Contexte, z: dict, sg: dict) -> dict:
    """Valeur actuelle, précédente, période et séries utilisées de chaque indicateur disponible."""
    cle, dev, m = z["cle"], z["devise"], {}
    for nom in ("croissance", "chomage", "dette", "solde", "courant", "primaire"):
        v, p, d = _dernier(ctx.s(f"fmi_{nom}", cle))
        if v is not None:
            m[nom] = {"valeur": v, "avant": p, "periode": f"{d.year} (FMI)", "cles": [(f"fmi_{nom}", cle)]}
    v, p, d = _dernier(ctx.s("inflation", cle))
    if v is not None:
        m["inflation"] = {"valeur": v, "avant": p, "periode": d.strftime("%m/%Y"), "cles": [("inflation", cle)]}
    else:
        v, p, d = _dernier(ctx.s("fmi_inflation", cle))
        if v is not None:
            m["inflation"] = {"valeur": v, "avant": p, "periode": f"{d.year} (FMI)", "cles": [("fmi_inflation", cle)]}
    # charge d'intérêts = solde primaire − solde total, la même année (FMI)
    pr, so = ctx.s("fmi_primaire", cle), ctx.s("fmi_solde", cle)
    if pr is not None and so is not None:
        v, p, d = _dernier((pr - so).dropna())
        if v is not None:
            m["interets"] = {"valeur": v, "avant": p, "periode": f"{d.year} (FMI)", "cles": [("fmi_primaire", cle), ("fmi_solde", cle)]}
    # écart de taux à 10 ans face à l'Allemagne, en points de base (zone euro : même monnaie)
    if dev == "eur" and cle != "de":
        a, b = ctx.s("taux10", cle), ctx.s("taux10", "de")
        if a is not None and b is not None:
            j = pd.concat([a, b], axis=1, sort=True).dropna()
            quotidien = len(j) > 30 and (j.index[-1] - j.index[-20]).days < 40 and (a.index[-1] - j.index[-1]).days <= 7
            if quotidien:     # deux taux quotidiens : écart du dernier jour coté des deux côtés
                e = (j.iloc[:, 0] - j.iloc[:, 1]) * 100
                v, d = float(e.iloc[-1]), e.index[-1]
                p = float(e[e.index <= d - pd.Timedelta(days=28)].iloc[-1]) if len(e[e.index <= d - pd.Timedelta(days=28)]) else None
                per, note = d.strftime("%d/%m/%Y"), "cours de clôture du même jour"
            else:             # au moins un taux mensuel : moyennes du mois
                e = ((a.resample("MS").mean() - b.resample("MS").mean()) * 100).dropna()
                v, p, d = _dernier(e)
                per, note = (d.strftime("%m/%Y") if d is not None else None), "moyennes du mois"
            if v is not None:
                m["spread"] = {"valeur": v, "avant": p, "periode": per, "cles": [("taux10", cle), ("taux10", "de")], "note": note}
    # taux court réel : taux à 3 mois moins inflation
    t3, inf3 = ctx.s("taux3m", z.get("taux_court", cle)), ctx.s("inflation", cle)
    if t3 is not None and inf3 is not None:
        v, p, d = _dernier((mensuel(t3) - mensuel(inf3)).dropna())
        if v is not None:
            m["taux_court_reel"] = {"valeur": v, "avant": p, "periode": d.strftime("%m/%Y"),
                                    "cles": [("taux3m", z.get("taux_court", cle)), ("inflation", cle)]}
    bm = ctx.s("bigmac", cle)
    v, p, d = _dernier(bm)
    if v is not None:
        ref = "face au dollar" if dev == "eur" else "face à l'euro"
        etat = "sous-évaluée" if v < -10 else "surévaluée" if v > 10 else "proche de sa juste valeur"
        m["bigmac"] = {"valeur": v, "avant": p, "periode": d.strftime("%m/%Y"), "cles": [("bigmac", cle)],
                       "note": f"{etat} {ref}"}
    v, p, d = _dernier(ctx.s("bm_stabilite", cle))
    if v is not None:
        m["stabilite"] = {"valeur": v, "avant": p, "periode": f"{d.year} (Banque mondiale)", "cles": [("bm_stabilite", cle)]}
    # trappe à dette : taux à 10 ans (moyenne du dernier mois) moins croissance nominale du PIB de la dernière année connue.
    # g = (1 + croissance réelle) × (1 + inflation) − 1, dernière année connue du FMI (années passées seulement).
    tx10 = ctx.s("taux10", cle)
    if tx10 is not None and len(tx10.dropna()):
        tm = mensuel(tx10).dropna()
        g = None
        cr, fi = ctx.s("fmi_croissance", cle), ctx.s("fmi_inflation", cle)
        if cr is not None and fi is not None:
            ga = (((1 + cr / 100) * (1 + fi / 100) - 1) * 100).dropna()
            if len(ga):
                g, gd = float(ga.iloc[-1]), ga.index[-1]
        if g is not None and len(tm):
            v = float(tm.iloc[-1]) - g
            m["r_g"] = {"valeur": v, "avant": None, "periode": f"r {tm.index[-1]:%m/%Y} · g {gd.year}",
                        "cles": [("taux10", cle), ("fmi_croissance", cle), ("fmi_inflation", cle)],
                        "note": f"r = {tm.iloc[-1]:.1f} % ; g = {g:.1f} %".replace(".", ",") + " (croissance réelle et inflation, FMI)"}
    # croissance réelle par habitant : (1 + croissance réelle) ÷ (1 + croissance de la population) − 1, rythme annuel moyen sur 10 ans (FMI)
    cr, act = ctx.s("fmi_croissance", cle), ctx.s("fmi_population", cle)
    if cr is not None and act is not None:
        # 10 ans : la chute de 2020 et le rebond de 2021 s'annulent ; moyenne géométrique (rythme annuel réellement composé)
        j = pd.concat([cr, act.pct_change() * 100], axis=1, sort=True).dropna().tail(10)
        if len(j) >= 7:
            par = (1 + j.iloc[:, 0] / 100) / (1 + j.iloc[:, 1] / 100)
            m["croissance_actif"] = {"valeur": float((par.prod() ** (1 / len(par)) - 1) * 100), "avant": None,
                                     "periode": f"{j.index[0].year}–{j.index[-1].year}",
                                     "cles": [("fmi_croissance", cle), ("fmi_population", cle)],
                                     "note": f"PIB réel {j.iloc[:, 0].mean():+.1f} %/an ; population {j.iloc[:, 1].mean():+.2f} %/an".replace(".", ",")}
    dt, rec = ctx.s("fmi_dette", cle), ctx.s("fmi_recettes", cle)
    if dt is not None and rec is not None:
        j = pd.concat([dt, rec], axis=1, sort=True).dropna()
        if len(j) and j.iloc[-1, 1] > 0:
            m["dette_recettes"] = {"valeur": float(j.iloc[-1, 0] / j.iloc[-1, 1] * 100), "avant": None,
                                   "periode": f"{j.index[-1].year} (FMI)", "cles": [("fmi_dette", cle), ("fmi_recettes", cle)],
                                   "note": f"{j.iloc[-1, 0] / j.iloc[-1, 1]:.1f} années de recettes".replace(".", ",")}
    # multiplicateur : PIB nominal créé ÷ dette ajoutée sur 10 ans, en monnaie locale (sans effet de change).
    # Avec k = PIB(t) ÷ PIB(t−10) (croissance réelle × inflation, FMI) et d = dette en % du PIB : (k − 1) ÷ (d(t)·k − d(t−10)).
    cr, fi = ctx.s("fmi_croissance", cle), ctx.s("fmi_inflation", cle)
    if dt is not None and cr is not None and fi is not None:
        j = pd.concat([dt, cr, fi], axis=1, sort=True).dropna()
        if len(j) >= 11:
            j = j.tail(11)
            k = float(((1 + j.iloc[1:, 1] / 100) * (1 + j.iloc[1:, 2] / 100)).prod())
            d0, d1 = j.iloc[0, 0] / 100, j.iloc[-1, 0] / 100
            ajout = d1 * k - d0
            v = 5.0 if ajout <= 0 else min(5.0, (k - 1) / ajout)
            m["multiplicateur"] = {"valeur": float(v), "avant": None, "periode": f"{j.index[0].year}–{j.index[-1].year} (FMI)",
                                   "cles": [("fmi_dette", cle), ("fmi_croissance", cle), ("fmi_inflation", cle)],
                                   "note": "dette réduite pendant que l'économie croissait" if ajout <= 0 else
                                           f"PIB nominal {(k - 1) * 100:+.0f} % ; dette publique {ajout / d0 * 100:+.0f} %".replace(".", ",")}
    v, p, d = _dernier(ctx.s("fmi_depenses", cle))
    if v is not None:
        m["depenses"] = {"valeur": v, "avant": p, "periode": f"{d.year} (FMI)", "cles": [("fmi_depenses", cle)]}
    v, p, d = _dernier(ctx.s("credit", cle))
    if v is not None:
        m["credit"] = {"valeur": v, "avant": p, "periode": f"T{(d.month - 1) // 3 + 1} {d.year} (BRI)", "cles": [("credit", cle)],
                       "note": "purge du crédit en cours ou faite" if v < -10 else None}
    eq, ob = ctx.s("bourses", cle), obligations(ctx, cle)
    if eq is not None and ob is not None:
        j = pd.concat([mensuel(eq).pct_change(), mensuel(ob).pct_change()], axis=1, sort=True).dropna().tail(60)
        if len(j) >= 36 and j.std().min() > 0:
            v = float(j.iloc[:, 0].corr(j.iloc[:, 1]))
            m["antifragilite"] = {"valeur": v, "avant": None, "periode": f"{j.index[0]:%m/%Y}–{j.index[-1]:%m/%Y}",
                                  "cles": [("bourses", cle), ctx.cle_oblig(cle)],
                                  "note": ("les obligations protègent quand la bourse chute" if v < -0.2 else
                                           "elles chutent avec les actions : protection à chercher dans l'or" if v > 0.2 else
                                           "protection faible")
                                          + ("" if ctx.cle_oblig(cle)[0] == "oblig_indice" else " · obligations reconstituées depuis le taux")}
    # dette publique détenue par des créanciers étrangers (non-résidents), % du PIB, et sa part dans la dette totale
    v, p, d = _dernier(ctx.s("bm_dette_etrangers", cle))
    if v is not None:
        tot = ctx.s("bm_dette_totale", cle)
        vt = None if tot is None or d not in tot.index or pd.isna(tot.loc[d]) else float(tot.loc[d])
        trimestre = f"T{(d.month - 1) // 3 + 1} {d.year}"
        m["dette_etrangers"] = {"valeur": v, "avant": p, "periode": f"{trimestre} (Banque mondiale)",
                                "note": (f"{round(100 * v / vt)} % de la dette publique est détenue par l'étranger" if vt and vt > 0 else None),
                                "cles": [("bm_dette_etrangers", cle)] + ([("bm_dette_totale", cle)] if vt else [])}
    v, p, d = _dernier(ctx.s("bm_dependance", cle))
    if v is not None:
        s10 = ctx.s("bm_dependance", cle).dropna()
        a = s10[s10.index <= d - pd.Timedelta(days=3650)]
        m["dependance"] = {"valeur": v, "avant": p, "periode": f"{d.year} (Banque mondiale)", "cles": [("bm_dependance", cle)],
                           "note": None if not len(a) else f"{v - a.iloc[-1]:+.0f} en 10 ans".replace("+0 ", "stable, 0 ")}
    v, p, d = _dernier(ctx.s("energie", cle))
    if v is not None:
        m["energie"] = {"valeur": v, "avant": p, "periode": f"{d.year} (Energy Institute)", "cles": [("energie", cle)],
                        "note": "exportateur net" if v >= 100 else "importateur net"}
    tx, inf = ctx.s("taux10", cle), ctx.s("inflation", cle)
    if tx is not None and inf is not None:
        r = (mensuel(tx) - mensuel(inf)).dropna()
        v, p, d = _dernier(r)
        if v is not None:
            m["taux_reel"] = {"valeur": v, "avant": p, "periode": d.strftime("%m/%Y"), "cles": [("taux10", cle), ("inflation", cle)]}
    # monnaie : face à l'euro ; l'euro lui-même face au dollar
    if dev == "eur":
        s, sens, cles = ctx.s("changes", "usd"), 1, [("changes", "usd")]     # dollars pour 1 € : hausse = euro plus fort
    else:
        s, sens, cles = ctx.s("changes", dev), -1, [("changes", dev)]        # monnaie locale pour 1 € : hausse = monnaie plus faible
    if s is not None and len(s) > 300:
        def var(t):
            a, b = s[s.index <= t], s[s.index <= t - pd.Timedelta(days=365)]
            if not len(a) or not len(b):
                return None
            x = a.iloc[-1] / b.iloc[-1]
            return float((x - 1) * 100) if sens == 1 else float((1 / x - 1) * 100)
        v = var(s.index[-1])
        if v is not None:
            m["monnaie"] = {"valeur": v, "avant": var(s.index[-1] - pd.Timedelta(days=30)),
                            "periode": s.index[-1].strftime("%d/%m/%Y"), "cles": cles,
                            "note": "euro face au dollar" if dev == "eur" else "face à l'euro"}
    cli = ctx.s("avance", cle)
    if cli is not None and len(cli) > 6:
        c = mensuel(cli).dropna()
        def juge(i):
            hausse = c.iloc[i] > c.iloc[i - 3]
            return "bien" if c.iloc[i] >= 100 and hausse else "mauvais" if c.iloc[i] < 100 and not hausse else "moyen", hausse
        niv, h = juge(-1)
        m["avance"] = {"valeur": float(c.iloc[-1]), "texte": f"{c.iloc[-1]:.1f}".replace(".", ",") + (" ↗" if h else " ↘"),
                       "niveau": niv, "avant": juge(-2)[0], "periode": c.index[-1].strftime("%m/%Y"), "cles": [("avance", cle)]}
    reg = sg.get("regimes")
    if reg is not None and len(reg):
        niveaux = ctx.cfg["sante"]["indicateurs"]["regime"]["niveaux"]
        nom = REGIMES[int(reg.iloc[-1])]
        m["regime"] = {"valeur": None, "texte": nom, "niveau": niveaux[nom],
                       "avant": niveaux[REGIMES[int(reg.iloc[-2])]] if len(reg) > 1 else None,
                       "periode": reg.index[-1].strftime("%m/%Y"),
                       "cles": [("bourses", cle), ("matieres", "brent_usd"), ("matieres", "or_usd"), ctx.cle_oblig(cle)]}
    return m


def bilan_sante(ctx: Contexte, z: dict, sg: dict) -> dict:
    cs = ctx.cfg["sante"]
    cat = z.get("categorie", "emergent")
    mes, items, absents = _mesures(ctx, z, sg), [], []
    gardes = cs.get("affiches")            # liste des indicateurs affichés (les autres sont calculés mais écartés)
    for k, d in cs["indicateurs"].items():
        if gardes and k not in gardes:
            continue
        if d.get("zone_euro_seulement") and (z.get("devise") != "eur" or z["cle"] == "de"):
            continue                       # sans objet pour ce pays : ni compté, ni signalé absent
        if k not in mes:
            absents.append(d["nom"])
            continue
        x = mes[k]
        it = {"cle": k, "nom": d["nom"], "court": COURT.get(k, d["nom"]), "unite": d.get("unite", ""), "dec": d.get("dec", 1),
              "pourquoi": d["pourquoi"], "valeur": None if x["valeur"] is None else round(x["valeur"], 3),
              "texte": x.get("texte"), "periode": x["periode"], "note": x.get("note"), **ctx.meta(x["cles"])}
        if cat in d:   # indicateur à bandes
            b = d[cat]
            # le niveau se lit sur la valeur telle qu'elle est affichée (arrondie) : « 1,0 » est toujours dans la bande « 1 et plus »
            aff = lambda v: None if v is None else round(v, d.get("dec", 1))
            it.update(niveau=niveau_bandes(aff(x["valeur"]), b["bandes"]), echelle=b["echelle"],
                      avant=None if x["avant"] is None else niveau_bandes(aff(x["avant"]), b["bandes"]),
                      bandes=[[max(lo, b["echelle"][0]), min(hi, b["echelle"][1]), n] for lo, hi, n in b["bandes"]
                              if hi > b["echelle"][0] and lo < b["echelle"][1]],
                      legende=legende(b["bandes"], d.get("unite", "")))
        else:
            it.update(niveau=x["niveau"], avant=x.get("avant"), bandes=[], echelle=[],
                      legende="bien : au-dessus de 100 et en hausse · mauvais : sous 100 et en baisse · moyen : entre les deux"
                      if k == "avance" else "bien : boom déflationniste · moyen : boom inflationniste ou récession déflationniste · mauvais : récession inflationniste")
        items.append(it)
    for it in items:
        it["informatif"] = bool(cs["indicateurs"][it["cle"]].get("informatif"))
    comptes = [i for i in items if not i["informatif"]]
    n = len(comptes)
    # indicateurs que tout pays devrait avoir dans sa note : ceux qui comptent, valables partout
    attendus = [k for k, d in cs["indicateurs"].items() if (not gardes or k in gardes) and not d.get("informatif")
                and not d.get("zone_euro_seulement")]
    manquants = [cs["indicateurs"][k]["nom"] for k in attendus if k not in {i["cle"] for i in comptes}]
    out = {"indicateurs": items, "absents": absents, "nb": n, "attendus": len(attendus), "manquants": manquants,
           "partielle": bool(manquants), "categorie": "pays avancé" if cat == "avance" else "pays émergent"}
    if n < cs.get("minimum_indicateurs", 5):
        out.update(note=None, etat="Données insuffisantes", niveau=None)
        return out
    note = round(100 * sum(POINTS[i["niveau"]] for i in comptes) / (2 * n))
    e = next(e for e in cs["etats"] if note >= e["min"])
    out.update(note=note, etat=e["nom"], niveau=e["niveau"],
               forces=[i["nom"] for i in comptes if i["niveau"] == "bien"],
               faiblesses=[i["nom"] for i in comptes if i["niveau"] == "mauvais"])
    return out


def sante_tableau(zones: list, sante: dict) -> dict:
    """Vue d'ensemble : un pays par ligne, un indicateur par colonne, classés par note."""
    presents = {i["cle"] for b in sante.values() if isinstance(b, dict) for i in b.get("indicateurs", [])}
    cols = [(k, v) for k, v in COURT.items() if k in presents]     # seulement les indicateurs gardés
    lignes = []
    for z in zones:
        b = sante.get(z["cle"]) or {}
        cell = {i["cle"]: {"niveau": i["niveau"], "valeur": i["valeur"], "texte": i["texte"], "dec": i["dec"], "unite": i["unite"],
                           "titre": f"{i['nom']} : {i['periode']}"} for i in b.get("indicateurs", [])}
        lignes.append({"cle": z["cle"], "nom": z["nom"], "region": z.get("region"), "note": b.get("note"), "etat": b.get("etat"),
                       "nb": b.get("nb"), "attendus": b.get("attendus"), "manquants": b.get("manquants", []),
                       "niveau": b.get("niveau"), "cellules": cell})
    lignes.sort(key=lambda l: -1 if l["note"] is None else l["note"], reverse=True)
    return {"colonnes": cols, "lignes": lignes}
