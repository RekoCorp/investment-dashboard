"""Tous les calculs : conversions, boussole des cadrans, ratios, portefeuille.
Produit un dictionnaire prêt à afficher (la page ne fait aucun calcul financier)."""
from __future__ import annotations

import math

import numpy as np
import pandas as pd

REGIMES = ["Boom déflationniste", "Boom inflationniste", "Récession inflationniste", "Récession déflationniste"]
COULEURS_ZONES = ["#257de0", "#f47230", "#00b894", "#f2a600", "#ee7fac", "#008a17", "#6a4ce2", "#ec4647", "#8a6d3b",
                  "#17becf", "#b5179e", "#7f7f00", "#3a0ca3", "#d62828", "#2a9d8f", "#e76f51", "#6c757d", "#9c6644",
                  "#4361ee", "#80b918"]
ORDRE_STATUT = {"vert": 0, "orange": 1, "rouge": 2}
# rythme de publication par la source, affiché sous chaque graphique (le tableau, lui, se relève 3 fois par jour)
RYTHME = {"D": "chaque jour ouvré", "W": "chaque semaine", "M": "chaque mois", "Q": "chaque trimestre",
          "S": "deux fois par an (janvier et juillet)", "A": "chaque année"}


def rythme_serie(e: dict) -> str:
    if e.get("publication"):
        return e["publication"]
    if e.get("groupe") == "crypto":
        return "en continu, 7 jours sur 7 (relevé à chaque mise à jour)"
    return RYTHME.get(e.get("frequence", "D"), "chaque jour ouvré")


# --- outils --------------------------------------------------------------------------------------
def _borne(r: pd.Series, s: pd.Series) -> pd.Series:
    """Le dernier point regroupé porte la date de la dernière observation réelle, jamais une date future."""
    if len(r) and r.index[-1] > s.index.max():
        r.index = r.index[:-1].append(pd.DatetimeIndex([s.index.max()]))
    return r


def mensuel(s: pd.Series) -> pd.Series:
    """Une valeur par mois, datée de la fin du mois : deux séries mensuelles s'alignent toujours sur le même mois,
    quel que soit le jour de leur dernière mise à jour (l'affichage ramène les dates futures à aujourd'hui)."""
    return s.resample("ME").last().dropna()


def hebdo(s: pd.Series) -> pd.Series:
    return _borne(s.resample("W-FRI").last().dropna(), s)


def pts(s: pd.Series | None, n: int = 4) -> list:
    if s is None:
        return []
    s = s.replace([np.inf, -np.inf], np.nan).dropna()
    auj = pd.Timestamp.today().normalize()
    return [[min(d, auj).strftime("%Y-%m-%d"), float(f"{v:.{n}g}")] for d, v in s.items()]   # jamais de date future affichée


def base100(s: pd.Series) -> pd.Series:
    s = s.dropna()
    return s / s.iloc[0] * 100 if len(s) else s


class Contexte:
    def __init__(self, cfg: dict, donnees: dict, evals: list):
        self.cfg, self.d = cfg, donnees
        self.etat = {(e["groupe"], e["cle"]): e for e in evals}

    def s(self, groupe: str, cle: str) -> pd.Series | None:
        x = self.d.get((groupe, cle))
        if x is not None and groupe == "bourses":
            # indice coté dans une autre monnaie (ex. ETF en dollars) : converti dans la monnaie du pays
            dc = (self.cfg["series"]["bourses"].get(cle) or {}).get("devise_cotation")
            dz = self.devise_zone().get(cle)
            if dc and dz and dc.lower() != dz.lower():
                lpu_z, lpu_c = self.local_par_usd(dz), self.local_par_usd(dc)
                if lpu_z is None or lpu_c is None:
                    return None
                fx = (lpu_z / lpu_c).reindex(x.index.union(lpu_z.index)).ffill().reindex(x.index)
                x = (x * fx).dropna()
        return x

    def devise_zone(self) -> dict:
        if not hasattr(self, "_dz"):
            self._dz = {z["cle"]: z["devise"] for r in self.cfg["zones"]["regions"] for z in r["zones"]}
        return self._dz

    def cle_oblig(self, cle: str) -> tuple:
        """Indice obligataire publié s'il existe, sinon le taux d'État dont on reconstitue l'indice."""
        return ("oblig_indice", cle) if self.s("oblig_indice", cle) is not None else ("taux10", cle)

    def local_par_eur(self, devise: str) -> pd.Series | None:
        if devise.lower() == "eur":
            return None
        return self.s("changes", devise.lower())

    def local_par_usd(self, devise: str) -> pd.Series | None:
        usd = self.s("changes", "usd")
        if usd is None:
            return None
        if devise.lower() == "usd":
            return pd.Series(1.0, index=usd.index)
        if devise.lower() == "eur":
            return 1 / usd
        loc = self.local_par_eur(devise)
        return None if loc is None else (loc / usd).dropna()

    def en_eur(self, s: pd.Series, devise: str) -> pd.Series | None:
        if devise.upper() == "EUR":
            return s
        fx = self.local_par_eur(devise)
        if fx is None:
            return None
        fx = fx.reindex(s.index.union(fx.index)).ffill().reindex(s.index)
        return (s / fx).dropna()

    def meta(self, cles: list[tuple]) -> dict:
        """Statut, sources, date et approximations des séries utilisées par un graphique."""
        es = [self.etat[k] for k in cles if k in self.etat]
        if not es:
            return {"statut": "rouge", "sources": [], "date": None, "notes": ["données absentes"], "rythme": ""}
        statut = max((e.get("statut", "rouge") for e in es), key=lambda x: ORDRE_STATUT[x])
        dates = [e.get("derniere_date") for e in es if e.get("derniere_date")]
        notes = [e["approximation"] for e in es if e.get("approximation")]
        notes += [m for e in es for m in e.get("messages", [])]
        sources = sorted({e["source"] for e in es if e.get("source")})
        ordre = list(RYTHME.values())
        rythmes = sorted(dict.fromkeys(rythme_serie(e) for e in es), key=lambda r: ordre.index(r) if r in ordre else -1)
        return {"statut": statut, "sources": sources, "date": min(dates) if dates else None,
                "notes": list(dict.fromkeys(notes)), "rythme": " / ".join(rythmes)}


RYTHME_GAVE = "un point par mois, recalculé à chaque relevé avec les cours du jour"


def graphique(id, titre, series, ctx: Contexte, cles, unite="", log=False, refs=None, type_="ligne", **kw):
    if ("_rcroiss" in id or "_rinfl" in id) and "rythme" not in kw:
        kw["rythme"] = RYTHME_GAVE
    g = {"id": id, "titre": titre, "type": type_, "unite": unite, "log": log, "series": series,
         "refs": refs or [], **ctx.meta(cles), **kw}
    return g


# --- boussole --------------------------------------------------------------------------------------
def indice_obligataire(taux: pd.Series, duration: float) -> pd.Series:
    """Indice obligataire à 10 ans reconstitué à partir du taux (portage + effet prix). Approximation documentée."""
    y = mensuel(taux) / 100
    r = y.shift(1) / 12 + duration * (y.shift(1) - y)
    return (1 + r.fillna(0)).cumprod() * 100


def ecart_moyennes(ratio: pd.Series, courte: int, longue: int) -> pd.Series:
    """Règle de Charles Gave : moyenne du ratio sur `courte` mois rapportée à sa moyenne sur `longue` mois, moins 1, en %.
    Positif = croissance (actions ÷ énergie) ou inflation (or ÷ obligations)."""
    m = ratio.resample("ME").last().dropna()
    return ((m.rolling(courte, min_periods=courte).mean() / m.rolling(longue, min_periods=longue).mean() - 1) * 100).dropna()


def signal(ecart: pd.Series, norm: int) -> pd.Series:
    """Position dans la boussole : l'écart de Gave rapporté à sa variabilité habituelle (même signe que l'écart)."""
    sd = ecart.rolling(norm, min_periods=24).std()
    return (ecart / sd).clip(-3, 3).dropna()


def indice_liquidites(taux3m: pd.Series) -> pd.Series:
    """Placement au taux à 3 mois, réinvesti chaque mois."""
    t = mensuel(taux3m) / 100
    return (1 + (t.shift(1) / 12).fillna(0)).cumprod() * 100


def portefeuille_permanent(actions, oor, oblig, liquid) -> tuple[pd.Series, pd.Series] | None:
    """25 % actions, 25 % or, 25 % obligations, 25 % liquidités, rééquilibré chaque janvier. Mensuel, base 100."""
    df = pd.concat({"a": mensuel(actions), "o": mensuel(oor), "b": oblig, "c": liquid}, axis=1, sort=True).dropna()
    if len(df) < 24:
        return None
    v, _ = simuler(df, np.full(4, 0.25), [1], True)
    return base100(v), base100(df["a"])


def regimes(x: pd.Series, y: pd.Series, marge: float) -> pd.Series:
    j = pd.concat([x, y], axis=1, sort=True, keys=["x", "y"]).dropna()
    sx = sy = None
    out = []
    for _, r in j.iterrows():
        if sx is None or abs(r.x) > marge:
            sx = bool(r.x >= 0)
        if sy is None or abs(r.y) > marge:
            sy = bool(r.y >= 0)
        out.append(0 if sx and not sy else 1 if sx and sy else 2 if not sx and sy else 3)
    return pd.Series(out, index=j.index)


def zone_signaux(ctx: Contexte, z: dict) -> dict:
    b = ctx.cfg["reglages"]["boussole"]
    cle, dev = z["cle"], z["devise"]
    out = {}
    eq, brent = ctx.s("bourses", cle), ctx.s("matieres", "brent_usd")
    lpu = ctx.local_par_usd(dev)
    if eq is not None and brent is not None and lpu is not None:
        en = mensuel(brent) * mensuel(lpu).reindex(mensuel(brent).index).ffill()
        ratio = (mensuel(eq) / en).dropna()
        out["croissance_ratio"] = ratio
        out["regle_croissance"] = ecart_moyennes(ratio, b["moyenne_courte_mois"], b["moyenne_longue_mois"])
        out["croissance"] = signal(out["regle_croissance"], b["normalisation_mois"])
    gold = ctx.s("matieres", "or_usd")
    oblig = obligations(ctx, cle)
    if gold is not None and oblig is not None and lpu is not None:
        g = mensuel(gold) * mensuel(lpu).reindex(mensuel(gold).index).ffill()
        ratio = (g / oblig.reindex(g.index)).dropna()
        out["inflation_ratio"] = ratio
        out["regle_inflation"] = ecart_moyennes(ratio, b["moyenne_courte_mois"], b["moyenne_longue_mois"])
        out["inflation"] = signal(out["regle_inflation"], b["normalisation_mois"])
    if "croissance" in out and "inflation" in out and str(z.get("boussole")).lower() in ("oui", "true"):
        out["regimes"] = regimes(out["croissance"], out["inflation"], b["marge_bascule"])
        if not len(out["regimes"]):     # historique commun trop court : pas de boussole plutôt qu'un plantage
            del out["regimes"]
    return out


def obligations(ctx: Contexte, cle: str) -> pd.Series | None:
    """Indice obligataire d'État mensuel, en monnaie locale : publié directement, ou reconstitué à partir du taux."""
    ind = ctx.s("oblig_indice", cle)
    if ind is not None:
        return mensuel(ind)
    taux = ctx.s("taux10", cle)
    return None if taux is None else indice_obligataire(taux, ctx.cfg["reglages"]["boussole"]["duration_obligations"])


# --- le monde ------------------------------------------------------------------------------------
def moyenne_ponderee(rendements: dict, poids: dict) -> pd.Series:
    """Rendement mensuel moyen pondéré ; les poids sont renormalisés quand une zone manque ce mois-là."""
    df = pd.DataFrame(rendements).sort_index()
    w = pd.Series({k: float(poids[k]) for k in df.columns})
    masque = df.notna()
    tot = (masque * w).sum(axis=1)
    r = (df.fillna(0) * w).sum(axis=1) / tot.replace(0, np.nan)
    return r[tot >= 0.5 * w.sum()].dropna()


def signaux_monde(ctx: Contexte, zones: list) -> dict:
    cm = ctx.cfg["zones"].get("monde")
    if not cm:
        return {}
    b = ctx.cfg["reglages"]["boussole"]
    dev = {z["cle"]: z["devise"] for z in zones}
    ra, ro, cles = {}, {}, [("matieres", "brent_usd"), ("matieres", "or_usd"), ("changes", "usd")]
    for k in cm["poids_actions"]:
        eq, lpu = ctx.s("bourses", k), ctx.local_par_usd(dev.get(k, "usd"))
        if eq is not None and lpu is not None:
            e = (mensuel(eq) / mensuel(lpu).reindex(mensuel(eq).index, method="ffill")).dropna()
            ra[k] = e.pct_change()
            cles.append(("bourses", k))
    for k in cm["poids_obligations"]:
        ind, lpu = obligations(ctx, k), ctx.local_par_usd(dev.get(k, "usd"))
        if ind is not None and lpu is not None:
            ro[k] = (ind / mensuel(lpu).reindex(ind.index, method="ffill")).dropna().pct_change()
            cles.append(ctx.cle_oblig(k))
    brent, gold = ctx.s("matieres", "brent_usd"), ctx.s("matieres", "or_usd")
    if not ra or not ro or brent is None or gold is None:
        return {}
    actions = (1 + moyenne_ponderee(ra, cm["poids_actions"])).cumprod() * 100
    oblig = (1 + moyenne_ponderee(ro, cm["poids_obligations"])).cumprod() * 100
    out = {"actions_usd": actions, "cles": cles}
    rc = (actions / mensuel(brent).reindex(actions.index, method="ffill")).dropna()
    ri = (mensuel(gold).reindex(oblig.index, method="ffill") / oblig).dropna()
    out["regle_croissance"] = ecart_moyennes(rc, b["moyenne_courte_mois"], b["moyenne_longue_mois"])
    out["croissance"] = signal(out["regle_croissance"], b["normalisation_mois"])
    out["regle_inflation"] = ecart_moyennes(ri, b["moyenne_courte_mois"], b["moyenne_longue_mois"])
    out["inflation"] = signal(out["regle_inflation"], b["normalisation_mois"])
    out["regimes"] = regimes(out["croissance"], out["inflation"], b["marge_bascule"])
    if not len(out["regimes"]):
        return {}
    return out


def page_monde(ctx: Contexte, sg: dict) -> dict:
    cles = sg["cles"]
    bb = ctx.cfg["reglages"]["boussole"]
    t = f"moyenne sur {bb['moyenne_courte_mois'] // 12} an face à la moyenne sur {bb['moyenne_longue_mois'] // 12} ans"
    a = sg["actions_usd"]
    ae = ctx.en_eur(a, "USD")
    gs = [graphique("monde_bourse", "Bourse mondiale reconstituée, base 100",
                    [{"nom": "En dollars", "data": pts(base100(a))}] + ([{"nom": "En euros", "data": pts(base100(ae)), "style": "pointille"}] if ae is not None else []),
                    ctx, cles, log=True, note_calcul="moyenne pondérée des bourses suivies, poids fixes proches du MSCI ACWI (config/zones.yaml)"),
          graphique("monde_rcroiss", "Règle croissance : actions mondiales ÷ pétrole", [{"nom": "Écart", "data": pts(sg["regle_croissance"], 3)}],
                    ctx, cles, unite="%", type_="regle", refs=[{"valeur": 0, "nom": ""}],
                    lecture=f"au-dessus de zéro : les actions mondiales battent l'énergie, le monde est en croissance ({t})"),
          graphique("monde_rinfl", "Règle inflation : or ÷ obligations d'État mondiales", [{"nom": "Écart", "data": pts(sg["regle_inflation"], 3)}],
                    ctx, cles, unite="%", type_="regle", inverse=True, refs=[{"valeur": 0, "nom": ""}],
                    lecture=f"au-dessus de zéro : l'or bat les obligations, régime inflationniste mondial ({t})",
                    note_calcul="obligations reconstituées à partir des taux à 10 ans, pondérées par la taille des marchés")]
    j = pd.concat([sg["croissance"], sg["inflation"]], axis=1, sort=True).dropna().tail(int(bb["trace_mois"]))
    return {"cle": "monde", "nom": "Monde", "couleur": "#2c2c2c", "regime": REGIMES[int(sg["regimes"].iloc[-1])],
            "quadrant": {"trace": [[round(float(x), 2), round(float(y), 2), d.strftime("%m/%Y")] for d, (x, y) in j.iterrows()], **ctx.meta(cles)},
            "sans_boussole": None, "graphiques": gs}


# --- tuiles ---------------------------------------------------------------------------------------
def tuile(ctx: Contexte, titre: str, s: pd.Series | None, cles: list, unite: str = "", dec: int = 1,
          niveau: bool = False) -> dict:
    t = {"titre": titre, "unite": unite, **ctx.meta(cles)}
    if s is None or s.dropna().empty:
        t.update(valeur=None)
        return t
    s = s.dropna()
    last, d = s.iloc[-1], s.index[-1]

    def avant(jours):
        p = s[s.index <= d - pd.Timedelta(days=jours)]
        return p.iloc[-1] if len(p) else None

    m1, a1 = avant(30), avant(365)
    var = (lambda p: None if p is None else (last - p if niveau else (last / p - 1) * 100))
    t.update(valeur=round(float(last), dec), dec=dec, niveau=niveau, d1m=var(m1), d1a=var(a1),
             date=d.strftime("%Y-%m-%d"),
             spark=[float(f"{v:.4g}") for v in hebdo(s[s.index >= d - pd.Timedelta(days=730)]).values])
    return t


# --- portefeuille ---------------------------------------------------------------------------------
def simuler(prix: pd.DataFrame, poids: np.ndarray, mois_reeq: list[int], reequilibrer: bool = True):
    """Simulation hebdomadaire, base 100. Rééquilibrage la première semaine qui suit le 1er des mois indiqués."""
    valeurs, poids_hist = [], []
    unites = poids * 100 / prix.iloc[0].values
    deja = set()
    for i, (d, p) in enumerate(prix.iterrows()):
        v = float((unites * p.values).sum())
        cle = (d.year, d.month)
        if reequilibrer and i > 0 and d.month in mois_reeq and cle not in deja:
            prec = prix.index[i - 1]
            if prec.month != d.month or prec.day > d.day:
                unites = poids * v / p.values
                deja.add(cle)
        valeurs.append(v)
        poids_hist.append(unites * p.values / v)
    return pd.Series(valeurs, index=prix.index), pd.DataFrame(poids_hist, index=prix.index, columns=prix.columns)


def stats(v: pd.Series) -> dict:
    r = np.log(v).diff().dropna()
    ans = (v.index[-1] - v.index[0]).days / 365.25
    dd = v / v.cummax() - 1
    fin_dd = dd.idxmin()
    debut_dd = v[:fin_dd].idxmax()
    return {"perf": (v.iloc[-1] / v.iloc[0] - 1) * 100,
            "par_an": ((v.iloc[-1] / v.iloc[0]) ** (1 / ans) - 1) * 100 if ans > 0.5 else None,
            "vol": float(r.std() * math.sqrt(52) * 100), "perte_max": float(dd.min() * 100),
            "perte_max_periode": f"{debut_dd:%m/%Y} – {fin_dd:%m/%Y}"}


def episodes_baisse(v: pd.Series, n: int = 3) -> list:
    """Les n plus fortes baisses : date du plus haut, du plus bas, de la remontée, profondeur et durées."""
    out, dd = [], v / v.cummax() - 1
    vus = pd.Series(False, index=v.index)
    for _ in range(n):
        d2 = dd[~vus]
        if d2.empty or d2.min() >= -0.02:
            break
        creux = d2.idxmin()
        haut = v[:creux].idxmax()
        apres = v[creux:]
        rem = apres[apres >= v[haut]]
        fin = rem.index[0] if len(rem) else None
        out.append({"haut": haut.strftime("%m/%Y"), "creux": creux.strftime("%m/%Y"), "profondeur": float(dd[creux] * 100),
                    "baisse_mois": round((creux - haut).days / 30.44), "remontee_mois": round((fin - creux).days / 30.44) if fin is not None else None})
        vus[haut:(fin or v.index[-1])] = True
    return out


def poches_et_regimes(prix_m: pd.DataFrame, reg: pd.Series) -> dict | None:
    """Rendement annualisé moyen de chaque poche selon le régime connu le mois précédent (pas de regard vers l'avenir)."""
    r = prix_m.pct_change()
    connu = reg.shift(1).reindex(r.index, method="ffill")
    j = r.join(connu.rename("regime"), how="inner").dropna()
    if len(j) < 36:
        return None
    res = {"regimes": REGIMES, "poches": list(prix_m.columns), "valeurs": [], "mois": []}
    for i in range(4):
        sous = j[j["regime"] == i]
        res["mois"].append(int(len(sous)))
        res["valeurs"].append([None if len(sous) < 6 else round(float(((1 + sous[c].mean()) ** 12 - 1) * 100), 1)
                               for c in prix_m.columns])
    res["debut"], res["fin"] = j.index[0].strftime("%m/%Y"), j.index[-1].strftime("%m/%Y")
    return res


def verifier_regles(ctx: Contexte, derive: list, mois_reeq: list) -> list:
    out, today = [], pd.Timestamp.today().normalize()
    for r in (ctx.cfg.get("regles") or {}).get("regles", []):
        t = r.get("type")
        it = {"nom": r["nom"], "type": t}
        if t == "reequilibrage":
            prochaines = sorted(pd.Timestamp(a, m, 1) for a in (today.year, today.year + 1) for m in mois_reeq if pd.Timestamp(a, m, 1) >= today)
            j = (prochaines[0] - today).days
            it.update(statut="orange" if j <= 14 else "vert", detail=f"prochain : {prochaines[0]:%d/%m/%Y}, dans {j} jours")
        elif t == "derive" and derive:
            pire = max(derive, key=lambda d: abs(d["actuel"] - d["objectif"]))
            e = pire["actuel"] - pire["objectif"]
            it.update(statut="vert" if abs(e) <= r["seuil"] else "rouge",
                      detail=f"plus grand écart : {pire['nom']}, {e:+.1f} point".replace(".", ","))
        elif t == "poche_max" and derive:
            m = max(derive, key=lambda d: d["actuel"])
            it.update(statut="vert" if m["actuel"] <= r["seuil"] else "rouge", detail=f"plus grosse poche : {m['nom']}, {m['actuel']:.1f} %".replace(".", ","))
        else:
            it.update(statut="note", detail="")
        out.append(it)
    return out


def portefeuille(ctx: Contexte) -> dict:
    pf = ctx.cfg["portefeuille"]
    poches = pf["poches"]
    debut = pd.Timestamp(pf["debut"])
    cols, cles = {}, []
    for p in poches:
        s = ctx.s("etf", p["isin"])
        e = ctx.etat.get(("etf", p["isin"]), {})
        cles.append(("etf", p["isin"]))
        if s is None:
            continue
        s_eur = ctx.en_eur(s, e.get("devise", "EUR"))
        if s_eur is not None:
            cols[p["nom"]] = hebdo(s_eur)
    if len(cols) < len(poches):
        manquantes = [p["nom"] for p in poches if p["nom"] not in cols]
        return {"erreur": "Poches sans données : " + ", ".join(manquantes)}
    prix_tout = pd.DataFrame(cols).ffill().dropna()
    prix = prix_tout[prix_tout.index >= debut]
    if len(prix) < 8:
        return {"erreur": "Pas encore assez d'historique depuis la date de départ."}
    poids = np.array([p["part"] for p in poches], float) / 100
    mois = list(pf.get("reequilibrage_mois", [4, 10]))
    v, w = simuler(prix, poids, mois, True)
    v_bh, _ = simuler(prix, poids, mois, False)
    meta_cles = cles + [("changes", "usd")]

    lignes = [{"nom": n, "data": pts(base100(prix[n]))} for n in prix.columns]
    lignes.append({"nom": "Portefeuille rééquilibré", "data": pts(v), "epais": True, "couleur": "texte"})
    lignes.append({"nom": "Jamais rééquilibré", "data": pts(v_bh), "style": "pointille", "couleur": "gris"})
    g_perf = graphique("pf_perf", "Le portefeuille et ses poches, base 100", lignes, ctx, meta_cles,
                       refs=[{"valeur": 100, "nom": "départ"}])
    g_poids = graphique("pf_poids", "Part de chaque poche dans le portefeuille",
                        [{"nom": n, "data": pts(w[n] * 100, 3)} for n in w.columns], ctx, meta_cles,
                        unite="%", type_="aire_empilee",
                        refs=[{"valeur": float(sum(poids[:i + 1]) * 100), "nom": ""} for i in range(len(poids) - 1)])
    dd = (v / v.cummax() - 1) * 100
    g_dd = graphique("pf_dd", "Recul depuis le plus haut", [{"nom": "Portefeuille", "data": pts(dd, 3), "aire": True,
                                                              "couleur": "danger"}], ctx, meta_cles, unite="%")
    derive = [{"nom": p["nom"], "objectif": p["part"], "actuel": round(float(w[p["nom"]].iloc[-1] * 100), 1)}
              for p in poches]
    r = np.log(prix).diff().dropna()
    n_rec = int(ctx.cfg["reglages"]["portefeuille"]["correlation_recente_semaines"])

    def corr(df):
        c = df.corr().round(2)
        seuil = 1.96 / math.sqrt(max(len(df), 4))
        return {"valeurs": c.values.tolist(), "n": len(df), "seuil": round(seuil, 2)}

    s_rb, s_bh = stats(v), stats(v_bh)
    # longue période : depuis que les 4 ETF existent tous
    long = None
    if len(prix_tout) > 150:
        vl, _ = simuler(prix_tout, poids, mois, True)
        ddl = (vl / vl.cummax() - 1) * 100
        long = {"debut": prix_tout.index[0].strftime("%m/%Y"), "stats": stats(vl), "episodes": episodes_baisse(vl),
                "graphiques": [graphique("pf_long", f"Ton portefeuille depuis {prix_tout.index[0]:%Y} (simulation, base 100)",
                                         [{"nom": "Portefeuille rééquilibré", "data": pts(vl), "epais": True, "couleur": "texte"}],
                                         ctx, meta_cles, log=True),
                               graphique("pf_long_dd", "Ses baisses depuis le plus haut", [{"nom": "Recul", "data": pts(ddl, 3), "aire": True,
                                         "couleur": "danger"}], ctx, meta_cles, unite="%")]}
    us = getattr(ctx, "sig", {}).get("us", {})
    lien = poches_et_regimes(prix_tout.resample("ME").last(), us["regimes"]) if "regimes" in us else None
    tableau = [{"nom": "Rééquilibré", **s_rb}, {"nom": "Jamais rééquilibré", **s_bh}] + \
              [{"nom": n, **stats(prix[n])} for n in prix.columns]
    g_change = effet_change(ctx, poches, prix)
    return {"graphiques": [g_perf, g_poids, g_dd] + g_change, "derive": derive, "tableau": tableau,
            "noms": list(prix.columns),
            "correlations": {"tout": corr(r), "recent": corr(r.tail(n_rec))},
            "debut": prix.index[0].strftime("%d/%m/%Y"), "fin": prix.index[-1].strftime("%d/%m/%Y"),
            "effet_reequilibrage": round(float(v.iloc[-1] - v_bh.iloc[-1]), 1),
            "long": long, "lien_regimes": lien, "regles": verifier_regles(ctx, derive, mois),
            "regime_actuel": REGIMES[int(us["regimes"].iloc[-1])] if "regimes" in us else None}


def _pc(x: float) -> str:
    return f"{x:+.1f} %".replace(".", ",")


def effet_change(ctx: Contexte, poches: list, prix: pd.DataFrame) -> list:
    """ETF non couvert (ex. obligations japonaises en yens) : performance de l'actif dans sa monnaie, et effet du change."""
    gs = []
    for p in poches:
        dev = str(p.get("devise_exposition", "")).lower()
        if not dev or dev == "eur" or str(p.get("couverture", "non")).lower() in ("oui", "true") or p["nom"] not in prix:
            continue
        fx = ctx.s("changes", dev)          # monnaie pour 1 euro
        if fx is None:
            continue
        etf = prix[p["nom"]].dropna()
        val = (1 / hebdo(fx)).reindex(etf.index, method="ffill").dropna()   # euros pour 1 unité de la monnaie
        etf = etf.reindex(val.index)
        if len(etf) < 5:
            continue
        b_etf, b_fx = base100(etf), base100(val)
        local = (b_etf / b_fx * 100)
        nm = {"jpy": "yen", "usd": "dollar", "gbp": "livre", "chf": "franc suisse", "cny": "yuan"}.get(dev, dev.upper())
        pe, pf_, pl = (b_etf.iloc[-1] / 100 - 1) * 100, (b_fx.iloc[-1] / 100 - 1) * 100, (local.iloc[-1] / 100 - 1) * 100
        cles = [("etf", p["isin"]), ("changes", dev)]
        gs.append(graphique(f"pf_change_{dev}", f"{p['nom']} : l'actif et le {nm}",
                            [{"nom": "ETF, en euros", "data": pts(b_etf), "epais": True, "couleur": "texte"},
                             {"nom": f"Actif seul, en {nm}s (déduit)", "data": pts(local)},
                             {"nom": f"Le {nm} face à l'euro", "data": pts(b_fx), "style": "pointille"}],
                            ctx, cles, lecture=f"ETF non couvert : sa performance en euros = celle de l'actif en {nm}s × celle du {nm}. "
                            f"Depuis le {etf.index[0]:%d/%m/%Y} : {_pc(pe)} en euros = {_pc(pl)} en {nm}s, et {_pc(pf_)} pour le {nm}."))
        long = 1 / fx
        gs.append(graphique(f"pf_change_{dev}_long", f"Le {nm} face à l'euro, sur longue période (€ pour 100 {nm}s)",
                            [{"nom": f"€ pour 100 {nm}s", "data": pts(hebdo(long) * 100, 4)},
                             {"nom": "Moyenne 5 ans", "data": pts(hebdo(long).rolling(260).mean() * 100, 4), "style": "pointille", "couleur": "gris"}],
                            ctx, [("changes", dev)], bandes=[[etf.index[0].strftime("%Y-%m-%d"), etf.index[-1].strftime("%Y-%m-%d")]],
                            lecture=f"zone grisée : ta période de détention ; un {nm} bas face à sa moyenne a souvent été un point d'entrée favorable pour un actif non couvert"))
    return gs


# --- barres mondiales -----------------------------------------------------------------------------
def perf_periodes(s: pd.Series, annees=(1, 5, 10)) -> dict:
    """Performance sur 1 an, puis rendement annuel moyen sur 5 et 10 ans, en %."""
    s = s.dropna()
    out = {}
    if len(s) < 2:
        return out
    d = s.index[-1]
    for a in annees:
        ref = s[s.index <= d - pd.Timedelta(days=int(365.25 * a))]
        if len(ref) and (d - ref.index[-1]).days < 365.25 * a + 45:
            out[f"a{a}"] = ((s.iloc[-1] / ref.iloc[-1]) ** (1 / a) - 1) * 100
    return out


def barres(id, titre, valeurs: list, ctx, cles, unite="%", periodes=("a1", "a5", "a10"), **kw):
    noms = {"a1": "1 an", "a5": "5 ans, par an", "a10": "10 ans, par an", "v": "Dernière valeur"}
    pers = []
    for p in periodes:
        vs = [{"nom": v["nom"], "v": round(float(v[p]), 2)} for v in valeurs if v.get(p) is not None]
        if vs:
            pers.append({"nom": noms.get(p, p), "valeurs": sorted(vs, key=lambda x: x["v"])})
    return {"id": id, "titre": titre, "type": "barres", "unite": unite, "periodes": pers, **ctx.meta(cles), **kw}


def vue_barres(ctx: Contexte, zones: list) -> list:
    b = ctx.cfg["reglages"]["boussole"]
    out = []
    # Actions, en euros
    v, cles = [], []
    for z in zones:
        eq = ctx.s("bourses", z["cle"])
        e = ctx.en_eur(eq, z["devise"]) if eq is not None else None
        if e is not None:
            v.append({"nom": z["nom"], **perf_periodes(e)})
            cles.append(("bourses", z["cle"]))
    out.append(barres("b_actions", "Performance des actions, en euros", v, ctx, cles,
                      note_calcul="indices hors dividendes (sauf DAX), convertis au taux BCE"))
    # Obligations d'État à 10 ans, en euros
    v, cles = [], []
    for z in zones:
        tx = ctx.s("taux10", z["cle"])
        if tx is None:
            continue
        ind = indice_obligataire(tx, b["duration_obligations"])
        e = ctx.en_eur(ind, z["devise"]) if z["devise"] != "eur" else ind
        if e is not None:
            v.append({"nom": z["nom"], **perf_periodes(e)})
            cles.append(("taux10", z["cle"]))
    out.append(barres("b_oblig", "Performance des obligations d'État à 10 ans, en euros", v, ctx, cles,
                      note_calcul="indices reconstitués à partir des taux à 10 ans, mensuels"))
    # Classes d'actifs, en euros
    v, cles = [], [("changes", "usd")]
    usd = ctx.s("changes", "usd")
    def ajoute(nom, s, cle):
        if s is not None and len(s.dropna()):
            v.append({"nom": nom, **perf_periodes(s)})
            cles.append(cle)
    if usd is not None:
        for nom, k in [("Or", "or_usd"), ("Pétrole Brent", "brent_usd"), ("Cuivre", "cuivre_usd")]:
            if ctx.s("matieres", k) is not None:
                ajoute(nom, ctx.en_eur(ctx.s("matieres", k), "USD"), ("matieres", k))
        ajoute("Dollar", 1 / usd, ("changes", "usd"))
    if ctx.s("changes", "jpy") is not None:
        ajoute("Yen", 1 / ctx.s("changes", "jpy"), ("changes", "jpy"))
    if ctx.s("taux3m", "ez") is not None:
        ajoute("Liquidités en euros", indice_liquidites(ctx.s("taux3m", "ez")), ("taux3m", "ez"))
    for nom, z in [("Obligations zone euro", "ez"), ("Obligations américaines", "us"), ("Obligations japonaises", "jp")]:
        zz = next((x for x in zones if x["cle"] == z), None)
        if zz and ctx.s("taux10", z) is not None:
            ind = indice_obligataire(ctx.s("taux10", z), b["duration_obligations"])
            ajoute(nom, ctx.en_eur(ind, zz["devise"]) if zz["devise"] != "eur" else ind, ("taux10", z))
    for nom, z in [("Actions zone euro", "ez"), ("Actions américaines", "us"), ("Actions japonaises", "jp"),
                   ("Actions chinoises", "cn")]:
        zz = next((x for x in zones if x["cle"] == z), None)
        if zz and ctx.s("bourses", z) is not None:
            ajoute(nom, ctx.en_eur(ctx.s("bourses", z), zz["devise"]), ("bourses", z))
    out.append(barres("b_classes", "Performance des classes d'actifs, en euros", v, ctx, cles))
    # Taux réels
    v, cles = [], []
    for z in zones:
        tx, inf = ctx.s("taux10", z["cle"]), ctx.s("inflation", z["cle"])
        if tx is not None and inf is not None:
            v.append({"nom": z["nom"], "v": float(tx.iloc[-1] - inf.iloc[-1])})
            cles += [("taux10", z["cle"]), ("inflation", z["cle"])]
    out.append(barres("b_reels", "Taux réels : taux à 10 ans moins inflation", v, ctx, cles, unite="pt", periodes=("v",),
                      lecture="négatif : l'épargnant en obligations perd du pouvoir d'achat ; très positif : crédit cher, freine l'économie"))
    # Devises, Big Mac
    v, cles = [], []
    for z in zones:
        bm = ctx.s("bigmac", z["cle"])
        if bm is not None and z["devise"] != "eur":   # l'euro est jugé face au dollar : pas sur la même échelle
            v.append({"nom": z["nom"], "v": float(bm.iloc[-1])})
            cles.append(("bigmac", z["cle"]))
    if v:
        out.append(barres("b_devises", "Valorisation des devises face à l'euro (Big Mac)", v, ctx, cles, periodes=("v",),
                          lecture="sous zéro : monnaie sous-évaluée face à l'euro selon la parité de pouvoir d'achat ; zone euro = 0"))
    return out


# --- cryptomonnaies --------------------------------------------------------------------------------
def crypto(ctx: Contexte) -> dict:
    noms = {"btc": "Bitcoin", "eth": "Ethereum", "sol": "Solana"}
    eur = {}
    for k in noms:
        s = ctx.s("crypto", k)
        if s is not None:
            e = ctx.en_eur(s, "USD")
            if e is not None and len(e):
                eur[k] = e
    if not eur:
        return {}
    cles = [("crypto", k) for k in eur] + [("changes", "usd")]
    tuiles = [tuile(ctx, noms[k], s, [("crypto", k), ("changes", "usd")], "€", 0 if s.iloc[-1] > 100 else 2) for k, s in eur.items()]
    gs = [graphique("cr_prix", "Cours en euros", [{"nom": noms[k], "data": pts(hebdo(s))} for k, s in eur.items()], ctx, cles, log=True)]
    gs.append(graphique("cr_dd", "Recul depuis le plus haut historique",
                        [{"nom": noms[k], "data": pts(hebdo((s / s.cummax() - 1) * 100), 3)} for k, s in eur.items()], ctx, cles,
                        unite="%", lecture="des reculs de 70 à 90 % ont déjà eu lieu plusieurs fois : c'est la mesure du risque"))
    vol = {k: (np.log(s).diff().rolling(90, min_periods=60).std() * math.sqrt(365) * 100).dropna() for k, s in eur.items()}
    gs.append(graphique("cr_vol", "Volatilité annualisée, sur 3 mois glissants",
                        [{"nom": noms[k], "data": pts(hebdo(v), 3)} for k, v in vol.items()], ctx, cles, unite="%",
                        lecture="pour comparer : environ 15 % pour les actions mondiales, 15 à 20 % pour l'or"))
    btc_usd, oor, t10 = ctx.s("crypto", "btc"), ctx.s("matieres", "or_usd"), ctx.s("taux10", "us")
    if btc_usd is not None and oor is not None:
        cl = [("crypto", "btc"), ("matieres", "or_usd")]
        ratio = (hebdo(btc_usd) / hebdo(oor).reindex(hebdo(btc_usd).index, method="ffill")).dropna()
        gs.append(graphique("cr_onces", "Prix d'un bitcoin en onces d'or",
                            [{"nom": "Onces d'or", "data": pts(ratio, 4)},
                             {"nom": "Moyenne 1 an", "data": pts(ratio.rolling(52).mean(), 4), "style": "pointille", "couleur": "gris"}],
                            ctx, cl, unite="onces", log=True,
                            lecture="en hausse : le bitcoin gagne du pouvoir d'achat face à l'or ; en baisse : l'or reprend l'avantage"))
        j = pd.concat([hebdo(btc_usd), hebdo(oor)], axis=1, sort=True).ffill().dropna()
        series = [{"nom": "Bitcoin (base 100)", "data": pts(base100(j.iloc[:, 0]))},
                  {"nom": "Or (base 100)", "data": pts(base100(j.iloc[:, 1]))}]
        if t10 is not None:
            tt = hebdo(t10)
            series.append({"nom": "Taux 10 ans américain", "data": pts(tt[tt.index >= j.index[0]], 3), "axe": 2,
                           "style": "pointille", "couleur": "texte"})
            cl.append(("taux10", "us"))
        gs.append(graphique("cr_or_taux", "Bitcoin, or et taux 10 ans américain", series, ctx, cl, log=True, unite2="%",
                            lecture="prix en dollars, base 100 au départ commun (échelle de gauche, logarithmique) ; taux 10 ans à droite. "
                                    "Un taux qui grimpe rend l'argent cher : historiquement défavorable aux actifs sans rendement comme l'or et le bitcoin"))
    btc = eur.get("btc")
    if btc is not None:
        rb = np.log(hebdo(btc)).diff()
        lignes, cl = [], [("crypto", "btc")]
        us = ctx.s("bourses", "us")
        oor = ctx.s("matieres", "or_usd")
        for nom, ref, k in [("Avec les actions américaines", ctx.en_eur(us, "USD") if us is not None else None, ("bourses", "us")),
                            ("Avec l'or", ctx.en_eur(oor, "USD") if oor is not None else None, ("matieres", "or_usd"))]:
            if ref is not None:
                rr = np.log(hebdo(ref)).diff()
                j = pd.concat([rb, rr], axis=1, sort=True).dropna()
                corr = j.iloc[:, 0].rolling(52, min_periods=40).corr(j.iloc[:, 1]).dropna()
                lignes.append({"nom": nom, "data": pts(corr, 2)})
                cl.append(k)
        if t10 is not None:   # rendement du bitcoin face à la variation du taux (en points)
            j = pd.concat([np.log(hebdo(btc_usd)).diff(), hebdo(t10).diff()], axis=1, sort=True).dropna()
            corr = j.iloc[:, 0].rolling(52, min_periods=40).corr(j.iloc[:, 1]).dropna()
            lignes.append({"nom": "Avec le taux 10 ans américain", "data": pts(corr, 2), "style": "pointille"})
            cl.append(("taux10", "us"))
        if lignes:
            gs.append(graphique("cr_corr", "Bitcoin : corrélation sur 52 semaines glissantes", lignes, ctx, cl,
                                refs=[{"valeur": 0, "nom": ""}],
                                lecture="proche de 1 : le bitcoin monte et baisse avec cet actif ; proche de 0 : indépendant ; "
                                        "négative avec le taux 10 ans : le bitcoin baisse quand les taux montent"))
    tab = [{"nom": noms[k], **perf_periodes(s, (1, 3, 5)), "perte_max": float((s / s.cummax() - 1).min() * 100),
            "recul": float((s.iloc[-1] / s.max() - 1) * 100)} for k, s in eur.items()]
    return {"tuiles": tuiles, "graphiques": gs, "tableau": tab}


# --- thèmes d'hypercroissance ------------------------------------------------------------------------
def themes(ctx: Contexte, pf_hebdo: pd.Series | None) -> dict:
    items = ctx.cfg["series"].get("themes", {})
    eur = {}
    for k, d in items.items():
        s = ctx.s("themes", k)
        e = ctx.en_eur(s, "USD") if s is not None else None
        if e is not None and len(e) > 260:
            eur[d["nom"]] = e
    btc = ctx.s("crypto", "btc")
    if btc is not None:
        e = ctx.en_eur(btc, "USD")
        if e is not None:
            eur["Cryptomonnaies (bitcoin)"] = e
    if not eur:
        return {}
    cles = [("themes", k) for k in items] + [("changes", "usd")]
    tab = []
    for nom, s in eur.items():
        r = np.log(hebdo(s)).diff().dropna()
        corr = None
        if pf_hebdo is not None:
            j = pd.concat([r, np.log(pf_hebdo).diff()], axis=1, sort=True).dropna().tail(52)
            corr = float(j.iloc[:, 0].corr(j.iloc[:, 1])) if len(j) > 30 else None
        tab.append({"nom": nom, **perf_periodes(s, (1, 3, 5)), "recul": float((s.iloc[-1] / s.max() - 1) * 100),
                    "vol": float(r.tail(52).std() * math.sqrt(52) * 100), "correlation": corr})
    gs = [barres("th_perf", "Les 8 secteurs : performance en euros", [{"nom": t["nom"], **{k: t.get(k) for k in ("a1", "a3", "a5")}} for t in tab],
                 ctx, cles, periodes=("a1", "a3", "a5"), note_calcul="ETF américains représentatifs, convertis au taux BCE"),
          barres("th_recul", "Recul depuis leur plus haut", [{"nom": t["nom"], "v": t["recul"]} for t in tab], ctx, cles, periodes=("v",),
                 lecture="un secteur à −50 % ou plus a déjà connu un krach : ces thèmes sont très volatils")]
    base = {nom: base100(hebdo(s[s.index >= s.index.max() - pd.Timedelta(days=1100)])) for nom, s in eur.items()}
    gs.append(graphique("th_courbes", "Les 8 secteurs sur 3 ans, base 100", [{"nom": n, "data": pts(b)} for n, b in base.items()],
                        ctx, cles, log=True))
    return {"tableau": tab, "graphiques": gs}


# --- test de l'avance de la boussole ---------------------------------------------------------------
def test_avance(ctx: Contexte, sig_us: dict) -> dict | None:
    rec = ctx.s("cycle_us", "recession")
    if rec is None or "croissance" not in sig_us:
        return None
    c = sig_us["croissance"]
    marge = ctx.cfg["reglages"]["boussole"]["marge_bascule"]
    rm = rec.resample("ME").last().reindex(c.index, method="ffill").fillna(0)
    debuts = rm[(rm == 1) & (rm.shift(1) == 0)].index
    fins = rm[(rm == 0) & (rm.shift(1) == 1)].index
    lignes = []
    for d in debuts:
        avant = c[(c.index <= d) & (c.index >= d - pd.DateOffset(months=24))]
        neg = avant[avant < -marge]
        if len(neg):
            debut_neg = neg.index[0]
            # premier mois d'une série continue de signaux négatifs menant à la récession
            for dt in reversed(avant.index):
                if avant[dt] >= -marge and dt < neg.index[-1]:
                    suivants = neg[neg.index > dt]
                    debut_neg = suivants.index[0] if len(suivants) else debut_neg
                    break
            lignes.append({"recession": d.strftime("%m/%Y"), "signal": debut_neg.strftime("%m/%Y"),
                           "avance_mois": round((d - debut_neg).days / 30.44)})
        else:
            lignes.append({"recession": d.strftime("%m/%Y"), "signal": None, "avance_mois": None})
    bandes = [[a.strftime("%Y-%m-%d"), (fins[fins > a][0] if len(fins[fins > a]) else c.index[-1]).strftime("%Y-%m-%d")] for a in debuts]
    g = graphique("avance", "États-Unis : règle croissance et récessions officielles", [{"nom": "Signal croissance", "data": pts(c, 3)}],
                  ctx, [("cycle_us", "recession"), ("bourses", "us"), ("matieres", "brent_usd")], type_="regle", bandes=bandes,
                  refs=[{"valeur": 0, "nom": ""}],
                  lecture="zones grises : récessions datées par le NBER (publiées des mois après coup). Le signal est-il passé sous zéro avant ?")
    return {"lignes": lignes, "graphique": g}


# --- changements depuis la semaine dernière ----------------------------------------------------------
def changements(ctx: Contexte, sig: dict, zones: list, pf: dict, sante: dict) -> dict:
    out = {"regimes": [], "variations": [], "seuils": [], "derive": []}
    for z in zones:   # indicateurs de santé qui ont changé de niveau à leur dernière publication
        for i in (sante.get(z["cle"]) or {}).get("indicateurs", []):
            if i.get("avant") and i["avant"] != i["niveau"]:
                out["seuils"].append({"nom": f"{z['nom']} · {i['nom']}", "avant": i["avant"], "apres": i["niveau"]})
    for z in ([{"cle": "monde", "nom": "Monde"}] if "monde" in sig else []) + zones:
        r = sig.get(z["cle"], {}).get("regimes")
        if r is not None and len(r) > 1 and r.iloc[-1] != r.iloc[-2]:
            out["regimes"].append({"nom": z["nom"], "avant": REGIMES[int(r.iloc[-2])], "apres": REGIMES[int(r.iloc[-1])],
                                   "mois": r.index[-1].strftime("%m/%Y")})
    cand = [("Or (€)", ctx.en_eur(ctx.s("matieres", "or_usd"), "USD") if ctx.s("matieres", "or_usd") is not None else None),
            ("Pétrole Brent", ctx.s("matieres", "brent_usd")), ("Cuivre", ctx.s("matieres", "cuivre_usd")),
            ("Dollar", ctx.s("matieres", "dollar_large")), ("VIX", ctx.s("cycle_us", "vix"))]
    cand += [(f"Bourse {z['nom']}", ctx.s("bourses", z["cle"])) for z in zones]
    cand += [(n, ctx.s("crypto", k)) for k, n in [("btc", "Bitcoin"), ("eth", "Ethereum"), ("sol", "Solana")]]
    for nom, s in cand:
        if s is None or len(s) < 10:
            continue
        p = s[s.index <= s.index[-1] - pd.Timedelta(days=7)]
        if len(p):
            out["variations"].append({"nom": nom, "v": round(float((s.iloc[-1] / p.iloc[-1] - 1) * 100), 1)})
    out["variations"] = sorted(out["variations"], key=lambda x: -abs(x["v"]))[:6]
    for d in (pf or {}).get("derive", []):
        e = d["actuel"] - d["objectif"]
        if abs(e) > 5:
            out["derive"].append({"nom": d["nom"], "ecart": round(e, 1)})
    return out


def construire(cfg: dict, donnees: dict, evals: list, demo: bool, genere: str) -> dict:
    ctx = Contexte(cfg, donnees, evals)
    b = cfg["reglages"]["boussole"]
    zones = [dict(z, region=r["nom"]) for r in cfg["zones"]["regions"] for z in r["zones"]]
    for i, z in enumerate(zones):
        z["couleur"] = COULEURS_ZONES[i % len(COULEURS_ZONES)]
    sig = {z["cle"]: zone_signaux(ctx, z) for z in zones}
    sig_monde = signaux_monde(ctx, zones)
    if sig_monde:
        sig["monde"] = sig_monde
    ctx.sig = sig

    # Boussole et frise
    pts_zones, absentes, frise = [], [], []
    if sig_monde:
        j = pd.concat([sig_monde["croissance"], sig_monde["inflation"]], axis=1, sort=True).dropna().tail(int(b["trace_mois"]))
        pts_zones.append({"nom": "Monde", "region": "Monde", "couleur": "#2c2c2c", "regime": REGIMES[int(sig_monde["regimes"].iloc[-1])],
                          "trace": [[round(float(x), 2), round(float(y), 2), d.strftime("%m/%Y")] for d, (x, y) in j.iterrows()],
                          "approximation": "indices mondiaux reconstitués à partir des pays suivis", **ctx.meta(sig_monde["cles"])})
        frise.append({"nom": "Monde", "data": [[d.strftime("%Y-%m"), int(v)] for d, v in sig_monde["regimes"].items()]})
    for z in zones:
        sg = sig[z["cle"]]
        if "regimes" not in sg:
            absentes.append({"nom": z["nom"], "pourquoi": z.get("pourquoi", "données insuffisantes")})
            continue
        j = pd.concat([sg["croissance"], sg["inflation"]], axis=1, sort=True).dropna().tail(int(b["trace_mois"]))
        cles = [("bourses", z["cle"]), ("matieres", "brent_usd"), ("matieres", "or_usd"), ctx.cle_oblig(z["cle"]),
                ("changes", z["devise"]) if z["devise"] != "eur" else ("changes", "usd")]
        pts_zones.append({"nom": z["nom"], "region": z.get("region"), "couleur": z["couleur"], "regime": REGIMES[int(sg["regimes"].iloc[-1])],
                          "trace": [[round(float(a), 2), round(float(c), 2), d.strftime("%m/%Y")]
                                    for d, (a, c) in j.iterrows()],
                          "approximation": z.get("approximation"), **ctx.meta(cles)})
        frise.append({"nom": z["nom"], "data": [[d.strftime("%Y-%m"), int(v)] for d, v in sg["regimes"].items()]})

    # Tuiles
    usd = ctx.s("changes", "usd")
    or_eur = ctx.en_eur(ctx.s("matieres", "or_usd"), "USD") if ctx.s("matieres", "or_usd") is not None else None
    T = lambda *a, **k: tuile(ctx, *a, **k)
    tuiles = [
        T("Or", or_eur, [("matieres", "or_usd"), ("changes", "usd")], "€ / once", 0),
        T("Pétrole Brent", ctx.s("matieres", "brent_usd"), [("matieres", "brent_usd")], "$ / baril", 1),
        T("Cuivre", ctx.s("matieres", "cuivre_usd"), [("matieres", "cuivre_usd")], "$ / livre", 2),
        T("Dollar, indice large", ctx.s("matieres", "dollar_large"), [("matieres", "dollar_large")], "", 1),
        T("Euro en dollars", usd, [("changes", "usd")], "$ pour 1 €", 3),
        T("Euro en yens", ctx.s("changes", "jpy"), [("changes", "jpy")], "JPY pour 1 €", 1),
        T("Euro en yuans", ctx.s("changes", "cny"), [("changes", "cny")], "CNY pour 1 €", 2),
        T("Taux 10 ans États-Unis", ctx.s("taux10", "us"), [("taux10", "us")], "%", 2, True),
        T("Taux 10 ans Japon", ctx.s("taux10", "jp"), [("taux10", "jp")], "%", 2, True),
        T("Inflation zone euro", ctx.s("inflation", "ez"), [("inflation", "ez")], "%", 1, True),
        T("Inflation États-Unis", ctx.s("inflation", "us"), [("inflation", "us")], "%", 1, True),
        T("Indice de peur (VIX)", ctx.s("cycle_us", "vix"), [("cycle_us", "vix")], "", 1, True),
        T("Écart 10 ans - 2 ans É.-U.", ctx.s("cycle_us", "courbe_10_2"), [("cycle_us", "courbe_10_2")], "pt", 2,
          True),
    ]

    # Performances boursières en euros, par zone
    perf = []
    for z in zones:
        eq = ctx.s("bourses", z["cle"])
        if eq is None:
            continue
        e = ctx.en_eur(eq, z["devise"])
        if e is None or len(e) < 300:
            continue
        d = e.index[-1]
        p = lambda ans: (e.iloc[-1] / e[e.index <= d - pd.Timedelta(days=int(365.25 * ans))].iloc[-1]) ** (1 / ans) - 1 \
            if (e.index[0] <= d - pd.Timedelta(days=int(365.25 * ans))) else None
        perf.append({"nom": z["nom"], "couleur": z["couleur"], "a1": p(1), "a5": p(5), "a10": p(10)})

    sante = {z["cle"]: bilan_sante(ctx, z, sig.get(z["cle"], {})) for z in zones}
    # Régions et zones
    regions = []
    # matières premières et dollar = prix mondiaux : sur la page Monde ; cycle américain : sur la fiche États-Unis
    mg = marches(ctx)
    globaux = [g for g in mg if g["id"] in ("petrole", "or", "cuivre", "cuivre_or", "dollar")]
    cycle_us = [g for g in mg if g not in globaux]
    if sig_monde:
        pm = page_monde(ctx, sig_monde)
        pm["graphiques"] += globaux
        pm["evolutions"] = evolutions_monde(ctx, sig_monde)
        regions.append({"nom": "Monde", "zones": [pm]})
    for r in cfg["zones"]["regions"]:
        rz = []
        for z in [zz for zz in zones if zz["region"] == r["nom"]]:
            pz = page_zone(ctx, z, sig[z["cle"]])
            pz["sante"] = sante[z["cle"]]
            if z["cle"] == "us":
                pz["graphiques"] += cycle_us
            rz.append(pz)
        regions.append({"nom": r["nom"], "zones": rz})

    pf = portefeuille(ctx)
    pf_h = None
    if not pf.get("erreur"):
        d0 = pf["graphiques"][0]["series"]
        rb = next(x for x in d0 if x["nom"] == "Portefeuille rééquilibré")["data"]
        pf_h = pd.Series([v for _, v in rb], index=pd.to_datetime([d for d, _ in rb]))
    out = {
        "meta": {"genere": genere, "demo": demo, "resume": None,
                 "releves_utc": ctx.cfg["reglages"].get("releves_utc", [])},
        "tuiles": tuiles,
        "boussole": {"zones": pts_zones, "absentes": absentes, "regimes": REGIMES,
                     "reglages": {"courte": b["moyenne_courte_mois"], "longue": b["moyenne_longue_mois"], "marge": b["marge_bascule"]}},
        "frise": frise,
        "carte": [{"cle": z["cle"], "nom": z["nom"], "pays": z.get("pays", []),
                   "regime": next((p["regime"] for p in pts_zones if p["nom"] == z["nom"]), None)} for z in zones],
        "perf": perf,
        "barres": vue_barres(ctx, zones),
        "crypto": crypto(ctx),
        "avance": test_avance(ctx, sig.get("us", {})),
        "regions": regions,
        "portefeuille": pf,
        "themes": themes(ctx, pf_h),
    }
    out["sante"] = sante_tableau(zones, sante)
    out["changements"] = changements(ctx, sig, zones, pf, sante)
    return out


def page_zone(ctx: Contexte, z: dict, sg: dict) -> dict:
    cle, dev = z["cle"], z["devise"]
    gs = []
    eq = ctx.s("bourses", cle)
    if eq is not None:
        series = [{"nom": "En monnaie locale", "data": pts(base100(hebdo(eq)))}]
        e = ctx.en_eur(eq, dev)
        if e is not None and dev != "eur":
            series.append({"nom": "En euros", "data": pts(base100(hebdo(e))), "style": "pointille"})
        cles = [("bourses", cle)] + ([("changes", dev)] if dev != "eur" else [])
        gs.append(graphique(f"{cle}_bourse", f"Bourse ({ctx.cfg['series']['bourses'][cle]['nom']}), base 100",
                            series, ctx, cles, log=True))
    bb = ctx.cfg["reglages"]["boussole"]
    t = f"moyenne sur {bb['moyenne_courte_mois'] // 12} an face à la moyenne sur {bb['moyenne_longue_mois'] // 12} ans"
    if "regle_croissance" in sg:
        gs.append(graphique(f"{cle}_rcroiss", "Règle croissance : actions ÷ énergie, écart à sa moyenne",
                            [{"nom": "Écart", "data": pts(sg["regle_croissance"], 3)}], ctx,
                            [("bourses", cle), ("matieres", "brent_usd")], unite="%", type_="regle",
                            refs=[{"valeur": 0, "nom": ""}],
                            lecture=f"au-dessus de zéro : les actions battent l'énergie, l'économie crée de la valeur ({t})"))
    if "regle_inflation" in sg:
        gs.append(graphique(f"{cle}_rinfl", "Règle inflation : or ÷ obligations, écart à sa moyenne",
                            [{"nom": "Écart", "data": pts(sg["regle_inflation"], 3)}], ctx,
                            [("matieres", "or_usd"), ctx.cle_oblig(cle)], unite="%", type_="regle", inverse=True,
                            refs=[{"valeur": 0, "nom": ""}],
                            lecture=f"au-dessus de zéro : l'or bat les obligations, régime inflationniste ({t})",
                            note_calcul="indice obligataire d'État publié (coupons réinvestis)" if ctx.cle_oblig(cle)[0] == "oblig_indice"
                            else "indice obligataire reconstitué à partir du taux d'État"))
    lignes, cles = [], []
    if ctx.s("inflation", cle) is not None:
        lignes.append({"nom": "Inflation sur un an", "data": pts(ctx.s("inflation", cle))})
        cles.append(("inflation", cle))
    if ctx.s("taux10", cle) is not None:
        lignes.append({"nom": "Taux à 10 ans", "data": pts(mensuel(ctx.s("taux10", cle)))})
        cles.append(("taux10", cle))
    if lignes:
        gs.append(graphique(f"{cle}_taux", "Inflation et taux à 10 ans", lignes, ctx, cles, unite="%",
                            refs=[{"valeur": 2, "nom": "cible 2 %"}] if ctx.s("inflation", cle) is not None else []))
    if dev == "eur" and ctx.s("changes", "usd") is not None:
        gs.append(graphique(f"{cle}_change", "Sa monnaie (l'euro) face au dollar, base 100 (monte = elle s'apprécie)",
                            [{"nom": "Face au dollar", "data": pts(base100(hebdo(ctx.s("changes", "usd"))))}], ctx, [("changes", "usd")]))
    if dev != "eur" and ctx.s("changes", dev) is not None:
        loc_eur = ctx.s("changes", dev)
        series = [{"nom": "Face à l'euro", "data": pts(base100(hebdo(1 / loc_eur)))}]
        lpu = ctx.local_par_usd(dev)
        if dev != "usd" and lpu is not None:
            series.append({"nom": "Face au dollar", "data": pts(base100(hebdo(1 / lpu))), "style": "pointille"})
        gs.append(graphique(f"{cle}_change", "Sa monnaie, base 100 (monte = elle s'apprécie)", series, ctx,
                            [("changes", dev), ("changes", "usd")]))
    bm = ctx.s("bigmac", cle)
    if bm is not None:
        gs.append(graphique(f"{cle}_bigmac", "Sa monnaie (l'euro) face au dollar, selon le prix du Big Mac" if dev == "eur"
                            else "Sa monnaie face à l'euro, selon le prix du Big Mac",
                            [{"nom": "Sur- ou sous-évaluation", "data": pts(bm, 3)}], ctx, [("bigmac", cle)],
                            unite="%", type_="regle", refs=[{"valeur": 0, "nom": ""}], marqueurs=True,
                            lecture="sous zéro : la monnaie est moins chère que ne le voudrait la parité de pouvoir d'achat"))
    pp = None
    tc = z.get("taux_court")
    if eq is not None and obligations(ctx, cle) is not None and tc and ctx.s("taux3m", tc) is not None \
            and ctx.s("matieres", "or_usd") is not None:
        lpu = ctx.local_par_usd(dev)
        if lpu is not None:
            oor = (mensuel(ctx.s("matieres", "or_usd")) * mensuel(lpu).reindex(mensuel(ctx.s("matieres", "or_usd")).index).ffill()).dropna()
            pp = portefeuille_permanent(eq, oor, obligations(ctx, cle), indice_liquidites(ctx.s("taux3m", tc)))
    if pp is not None:
        gs.append(graphique(f"{cle}_permanent", "Portefeuille permanent, en monnaie locale",
                            [{"nom": "Permanent", "data": pts(pp[0]), "aire": True},
                             {"nom": "Actions seules", "data": pts(pp[1]), "style": "pointille"}], ctx,
                            [("bourses", cle), ("matieres", "or_usd"), ctx.cle_oblig(cle), ("taux3m", tc)], log=True,
                            lecture="25 % actions, 25 % or, 25 % obligations à 10 ans, 25 % liquidités à 3 mois, rééquilibré chaque janvier",
                            note_calcul="actions hors dividendes, obligations reconstituées à partir du taux"))
    im = ctx.s("immobilier", cle)
    if im is not None:
        series = [{"nom": "Prix nominaux", "data": pts(im, 4)}]
        gs.append(graphique(f"{cle}_immo", "Prix de l'immobilier résidentiel (2010 = 100)", series, ctx, [("immobilier", cle)],
                            lecture="indice de la Banque des règlements internationaux ; utile pour repérer les marchés en surchauffe ou en baisse"))
    if ctx.s("avance", cle) is not None:
        gs.append(graphique(f"{cle}_avance", "Indicateur avancé de l'OCDE",
                            [{"nom": "Indicateur", "data": pts(ctx.s("avance", cle))}], ctx, [("avance", cle)],
                            refs=[{"valeur": 100, "nom": "tendance"}],
                            lecture="au-dessus de 100 et en hausse : activité qui accélère"))
    regime = REGIMES[int(sg["regimes"].iloc[-1])] if "regimes" in sg else None
    quadrant = None
    if "regimes" in sg:
        j = pd.concat([sg["croissance"], sg["inflation"]], axis=1, sort=True).dropna().tail(int(ctx.cfg["reglages"]["boussole"]["trace_mois"]))
        quadrant = {"trace": [[round(float(a), 2), round(float(c), 2), d.strftime("%m/%Y")] for d, (a, c) in j.iterrows()],
                    **ctx.meta([("bourses", cle), ("matieres", "brent_usd"), ("matieres", "or_usd"), ("taux10", cle)])}
    return {"cle": cle, "nom": z["nom"], "couleur": z["couleur"], "regime": regime, "quadrant": quadrant,
            "sans_boussole": z.get("pourquoi") if "regimes" not in sg else None,
            "graphiques": emplacements(ctx, z, gs), "evolutions": evolutions_pays(ctx, z)}


# --- disposition identique pour tous les pays ------------------------------------------------------
# (suffixe, titre, séries nécessaires) : toujours dans cet ordre ; une case vide dit pourquoi.
EMPLACEMENTS = [
    ("bourse", "Bourse", [("bourses",)]),
    ("rcroiss", "Règle croissance : actions ÷ énergie", [("bourses",), ("changes",)]),
    ("rinfl", "Règle inflation : or ÷ obligations", [("taux10", "oblig_indice"), ("changes",)]),
    ("taux", "Inflation et taux à 10 ans", [("inflation", "taux10")]),
    ("change", "Sa monnaie", [("changes",)]),
    ("bigmac", "Sa monnaie selon le prix du Big Mac", [("bigmac",)]),
    ("permanent", "Portefeuille permanent, en monnaie locale", [("bourses",), ("taux10", "oblig_indice"), ("taux3m",)]),
    ("immo", "Prix de l'immobilier résidentiel", [("immobilier",)]),
    ("avance", "Indicateur avancé de l'OCDE", [("avance",)]),
]


def _raison(ctx: Contexte, z: dict, besoins: list) -> str:
    """Pourquoi une case est vide : aucune source gratuite, ou source retirée par la règle de sécurité."""
    for options in besoins:
        cles = [(g, z.get("taux_court", z["cle"]) if g == "taux3m" else (z["devise"] if g == "changes" else z["cle"])) for g in options]
        if any(g == "changes" and k == "eur" for g, k in cles) or any(ctx.s(g, k) is not None for g, k in cles):
            continue
        connues = [(g, k) for g, k in cles if k in (ctx.cfg["series"].get(g) or {})]
        if not connues:
            return "aucune source gratuite et fiable pour ce pays"
        e = ctx.etat.get(connues[0], {})
        return f"source retirée par la règle de sécurité ({e.get('masquee') or 'pas de donnée à jour'})"
    return "pas assez d'historique pour ce calcul"


def emplacements(ctx: Contexte, z: dict, gs: list) -> list:
    par_id = {g["id"]: g for g in gs}
    out = [par_id.pop(f"{z['cle']}_{suf}", None) or {"id": f"{z['cle']}_{suf}", "titre": titre, "absent": _raison(ctx, z, besoins)}
           for suf, titre, besoins in EMPLACEMENTS]
    return out + list(par_id.values())     # graphiques propres à un pays (ex. cycle américain) à la fin


def _variation(s: pd.Series | None, jours: int, mode: str, quotidien: bool) -> float | None:
    if s is None or len(s.dropna()) < 2 or (jours <= 7 and not quotidien):
        return None
    s = s.dropna()
    d = s.index[-1]
    ref = s[s.index <= d - pd.Timedelta(days=jours)]
    if not len(ref) or (d - pd.Timedelta(days=jours) - ref.index[-1]).days > max(10, jours * 0.1):
        return None
    return float((s.iloc[-1] / ref.iloc[-1] - 1) * 100) if mode == "pct" else float(s.iloc[-1] - ref.iloc[-1])


PERIODES = [("s1", 7), ("m1", 30), ("a1", 365), ("a5", 1826)]


def tableau_evolutions(ctx: Contexte, lignes: list) -> dict:
    """lignes : (nom, série, mode 'pct' ou 'pt', unité, groupe/clé pour la fraîcheur, coloré ?)"""
    out = []
    for nom, s, mode, unite, cle, colore in lignes:
        quot = s is not None and len(s) > 30 and (s.index[-1] - s.index[-30]).days < 60
        l = {"nom": nom, "mode": mode, "unite": unite, "colore": colore,
             "valeur": None if s is None or not len(s.dropna()) else round(float(s.dropna().iloc[-1]), 4),
             "date": None if s is None or not len(s.dropna()) else s.dropna().index[-1].strftime("%Y-%m-%d"),
             **{k: (None if (v := _variation(s, j, mode, quot)) is None else round(v, 2)) for k, j in PERIODES}}
        if cle:
            m = ctx.meta([cle])
            l["statut"] = m["statut"] if s is not None else None
            l["rythme"] = m["rythme"]
        out.append(l)
    return {"colonnes": [["s1", "1 semaine"], ["m1", "1 mois"], ["a1", "1 an"], ["a5", "5 ans"]], "lignes": out}


def evolutions_pays(ctx: Contexte, z: dict) -> dict:
    cle, dev = z["cle"], z["devise"]
    eq = ctx.s("bourses", cle)
    oor, lpu = ctx.s("matieres", "or_usd"), ctx.local_par_usd(dev)
    or_loc = None if oor is None or lpu is None else (oor * lpu.reindex(oor.index, method="ffill")).dropna()
    if dev == "eur":
        mon, nom_mon, k_mon = ctx.s("changes", "usd"), "Sa monnaie (l'euro) face au dollar", ("changes", "usd")
    else:
        ch = ctx.s("changes", dev)
        mon, nom_mon, k_mon = (None if ch is None else 1 / ch), "Sa monnaie face à l'euro (€ pour 1 unité)", ("changes", dev)
    return tableau_evolutions(ctx, [
        ("Bourse, en monnaie locale", eq, "pct", "", ("bourses", cle), True),
        ("Bourse, en euros", None if eq is None else ctx.en_eur(eq, dev), "pct", "", ("bourses", cle), True),
        (nom_mon, mon, "pct", "", k_mon, True),
        ("Or, en monnaie locale", or_loc, "pct", "", ("matieres", "or_usd"), True),
        ("Taux à 10 ans", ctx.s("taux10", cle), "pt", "%", ("taux10", cle), False),
        ("Inflation", ctx.s("inflation", cle), "pt", "%", ("inflation", cle), False),
        ("Immobilier", ctx.s("immobilier", cle), "pct", "", ("immobilier", cle), True),
    ])


def evolutions_monde(ctx: Contexte, sg: dict) -> dict:
    return tableau_evolutions(ctx, [
        ("Bourse mondiale reconstituée ($)", sg.get("actions_usd"), "pct", "", None, True),
        ("Or ($ l'once)", ctx.s("matieres", "or_usd"), "pct", "", ("matieres", "or_usd"), True),
        ("Pétrole Brent ($ le baril)", ctx.s("matieres", "brent_usd"), "pct", "", ("matieres", "brent_usd"), True),
        ("Cuivre ($ la livre)", ctx.s("matieres", "cuivre_usd"), "pct", "", ("matieres", "cuivre_usd"), True),
        ("Dollar face aux grandes devises", ctx.s("matieres", "dollar_large"), "pct", "", ("matieres", "dollar_large"), True),
        ("Taux 10 ans américain", ctx.s("taux10", "us"), "pt", "%", ("taux10", "us"), False),
    ])


def marches(ctx: Contexte) -> list:
    gs = []
    b, w = ctx.s("matieres", "brent_usd"), ctx.s("matieres", "wti_usd")
    if b is not None:
        s = [{"nom": "Brent", "data": pts(hebdo(b))}]
        if w is not None:
            s.append({"nom": "WTI", "data": pts(hebdo(w)), "style": "pointille"})
        gs.append(graphique("petrole", "Pétrole", s, ctx, [("matieres", "brent_usd"), ("matieres", "wti_usd")],
                            unite="$ / baril"))
    o = ctx.s("matieres", "or_usd")
    if o is not None:
        s = [{"nom": "En dollars", "data": pts(hebdo(o))}]
        oe = ctx.en_eur(o, "USD")
        if oe is not None:
            s.append({"nom": "En euros", "data": pts(hebdo(oe)), "style": "pointille"})
        gs.append(graphique("or", "Or, par once", s, ctx, [("matieres", "or_usd"), ("changes", "usd")], log=True))
    c = ctx.s("matieres", "cuivre_usd")
    if c is not None:
        gs.append(graphique("cuivre", "Cuivre", [{"nom": "Cuivre", "data": pts(hebdo(c))}], ctx,
                            [("matieres", "cuivre_usd")], unite="$ / livre"))
        if o is not None:
            r = base100(hebdo((c / o).dropna()))
            gs.append(graphique("cuivre_or", "Cuivre ÷ or, base 100", [{"nom": "Ratio", "data": pts(r)},
                                {"nom": "Moyenne 1 an", "data": pts(r.rolling(52).mean()), "style": "pointille",
                                 "couleur": "gris"}], ctx, [("matieres", "cuivre_usd"), ("matieres", "or_usd")],
                                log=True, lecture="en hausse : l'industrie mondiale accélère"))
    dl = ctx.s("matieres", "dollar_large")
    if dl is not None:
        gs.append(graphique("dollar", "Dollar face aux grandes devises", [{"nom": "Indice", "data": pts(hebdo(dl))}],
                            ctx, [("matieres", "dollar_large")], lecture="en hausse : conditions financières plus dures pour l'Asie émergente"))
    cb = ctx.s("cycle_us", "courbe_10_2")
    if cb is not None:
        gs.append(graphique("courbe", "États-Unis : taux 10 ans moins taux 2 ans",
                            [{"nom": "Écart", "data": pts(hebdo(cb), 3), "aire": True}], ctx,
                            [("cycle_us", "courbe_10_2")], unite="pt", refs=[{"valeur": 0, "nom": "inversion"}],
                            lecture="sous zéro (courbe inversée) : signal historique de récession à venir"))
    vx = ctx.s("cycle_us", "vix")
    if vx is not None:
        gs.append(graphique("vix", "Indice de peur des marchés (VIX)", [{"nom": "VIX", "data": pts(hebdo(vx), 3)}], ctx,
                            [("cycle_us", "vix")], refs=[{"valeur": 20, "nom": "nervosité"}, {"valeur": 30, "nom": "panique"}],
                            lecture="volatilité attendue des actions américaines ; au-dessus de 30 : stress fort, souvent proche des points bas"))
    fed, ia, tr = ctx.s("cycle_us", "fed"), ctx.s("cycle_us", "inflation_anticipee"), ctx.s("cycle_us", "taux_reel")
    lignes = [x for x in [{"nom": "Taux directeur de la Fed", "data": pts(hebdo(fed), 3)} if fed is not None else None,
                          {"nom": "Inflation anticipée à 10 ans", "data": pts(hebdo(ia), 3), "style": "pointille"} if ia is not None else None,
                          {"nom": "Taux réel à 10 ans", "data": pts(hebdo(tr), 3)} if tr is not None else None] if x]
    if lignes:
        gs.append(graphique("us_monetaire", "États-Unis : taux directeur, inflation anticipée, taux réel", lignes, ctx,
                            [("cycle_us", "fed"), ("cycle_us", "inflation_anticipee"), ("cycle_us", "taux_reel")], unite="%",
                            refs=[{"valeur": 0, "nom": ""}],
                            lecture="taux réel élevé : argent cher, défavorable à l'or et aux actifs de long terme ; inflation anticipée : ce que le marché obligataire attend"))
    m2 = ctx.s("cycle_us", "m2")
    if m2 is not None:
        g = (m2 / m2.shift(12) - 1).dropna() * 100
        gs.append(graphique("m2", "Masse monétaire M2 américaine, sur un an", [{"nom": "Croissance sur un an", "data": pts(g, 3)}], ctx,
                            [("cycle_us", "m2")], unite="%", type_="regle", refs=[{"valeur": 0, "nom": ""}],
                            lecture="la liquidité mondiale part en grande partie du dollar : une M2 qui se contracte précède souvent un resserrement des marchés"))
    ch = ctx.s("cycle_us", "chomage")
    if ch is not None:
        gs.append(graphique("chomage", "Chômage aux États-Unis", [{"nom": "Taux", "data": pts(ch, 3)}], ctx,
                            [("cycle_us", "chomage")], unite="%"))
    return gs


# importé en dernier : sante.py utilise les fonctions de ce module
from .sante import bilan_sante, sante_tableau  # noqa: E402
