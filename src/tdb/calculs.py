"""Tous les calculs : conversions, boussole des cadrans, ratios, portefeuille.
Produit un dictionnaire prêt à afficher (la page ne fait aucun calcul financier)."""
from __future__ import annotations

import math

import numpy as np
import pandas as pd

REGIMES = ["Boom déflationniste", "Boom inflationniste", "Récession inflationniste", "Récession déflationniste"]
COULEURS_CRYPTO = {"btc": "#f7931a", "eth": "#2f6fdf", "sol": "#8e44ec"}     # bitcoin orange, ethereum bleu, solana violet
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
        # date affichée = données les plus récentes ; date_min = série la plus lente (mensuelle, annuelle), dite à part
        return {"statut": statut, "sources": sources, "date": max(dates) if dates else None, "date_min": min(dates) if dates else None,
                "notes": list(dict.fromkeys(notes)), "rythme": " / ".join(rythmes)}


RYTHME_CADRANS = "un point par mois, recalculé à chaque relevé avec les cours du jour"


def graphique(id, titre, series, ctx: Contexte, cles, unite="", log=False, refs=None, type_="ligne", **kw):
    if ("_rcroiss" in id or "_rinfl" in id) and "rythme" not in kw:
        kw["rythme"] = RYTHME_CADRANS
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
    """Règle des cadrans : moyenne du ratio sur `courte` mois rapportée à sa moyenne sur `longue` mois, moins 1, en %.
    Positif = croissance (actions ÷ énergie) ou inflation (or ÷ obligations)."""
    m = ratio.resample("ME").last().dropna()
    return ((m.rolling(courte, min_periods=courte).mean() / m.rolling(longue, min_periods=longue).mean() - 1) * 100).dropna()


LIMITE_BOUSSOLE = 5   # bord de l'affichage, en écarts habituels ; n'agit jamais sur le cadran (le signe de l'écart)


def signal(ecart: pd.Series, norm: int, limite: float = LIMITE_BOUSSOLE) -> pd.Series:
    """Position dans la boussole : l'écart des moyennes rapporté à sa variabilité habituelle (même signe que l'écart)."""
    sd = ecart.rolling(norm, min_periods=24).std()
    return (ecart / sd).clip(-limite, limite).dropna()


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
    out = {"actions_usd": actions, "oblig_usd": oblig, "cles": cles}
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


def ratio_moyennes(id, titre, r: pd.Series, courte: int, longue: int, ctx, cles, **kw) -> dict:
    """Ratio mensuel avec ses moyennes sur `courte` et `longue` mois : seul le croisement des deux moyennes compte."""
    m = r.resample("ME").last().dropna()
    return graphique(id, titre, [{"nom": "Ratio", "data": pts(m, 4)},
                                 {"nom": f"Moyenne {courte // 12} an", "data": pts(m.rolling(courte, min_periods=courte).mean(), 4)},
                                 {"nom": f"Moyenne {longue // 12} ans", "data": pts(m.rolling(longue, min_periods=longue).mean(), 4),
                                  "style": "pointille", "couleur": "gris"}], ctx, cles, log=True, rythme=RYTHME_CADRANS, **kw)


def page_monde(ctx: Contexte, sg: dict) -> dict:
    cles = sg["cles"]
    bb = ctx.cfg["reglages"]["boussole"]
    t = f"moyenne sur {bb['moyenne_courte_mois'] // 12} an face à la moyenne sur {bb['moyenne_longue_mois'] // 12} ans"
    gs = [graphique("monde_rcroiss", "Règle croissance : actions mondiales ÷ pétrole", [{"nom": "Écart", "data": pts(sg["regle_croissance"], 3)}],
                    ctx, cles, unite="%", type_="regle", refs=[{"valeur": 0, "nom": ""}],
                    lecture=f"au-dessus de zéro : les actions mondiales battent l'énergie, le monde est en croissance ({t})"),
          graphique("monde_rinfl", "Règle inflation : or ÷ obligations d'État mondiales", [{"nom": "Écart", "data": pts(sg["regle_inflation"], 3)}],
                    ctx, cles, unite="%", type_="regle", inverse=True, refs=[{"valeur": 0, "nom": ""}],
                    lecture=f"au-dessus de zéro : l'or bat les obligations, régime inflationniste mondial ({t})",
                    note_calcul="obligations reconstituées à partir des taux à 10 ans, pondérées par la taille des marchés")]
    # même filtre anti-bruit que la règle des cadrans : moyenne sur 1 an face à la moyenne sur 7 ans
    c, lg = bb["moyenne_courte_mois"], bb["moyenne_longue_mois"]
    gold = ctx.s("matieres", "or_usd")
    if gold is not None:
        r = (sg["actions_usd"] / mensuel(gold).reindex(sg["actions_usd"].index, method="ffill")).dropna()
        gs.append(ratio_moyennes("actions_or", "Actions mondiales en onces d'or", r, c, lg, ctx, cles + [("matieres", "or_usd")],
                                 lecture="au-dessus de sa moyenne sur 7 ans : les entreprises créent de la vraie richesse ; "
                                         "en dessous : la hausse de la bourse n'est qu'une illusion monétaire, l'or protège mieux",
                                 note_calcul="actions mondiales dividendes réinvestis, en dollars, divisées par le prix de l'once"))
    ef, ra = ctx.s("styles", "efficacite"), ctx.s("styles", "rarete")
    if ef is not None and ra is not None:
        r = (mensuel(ef) / mensuel(ra)).dropna()
        gs.append(ratio_moyennes("efficacite_rarete", "Valeurs d'efficacité ÷ valeurs de rareté", r, c, lg, ctx,
                                 [("styles", "efficacite"), ("styles", "rarete")],
                                 lecture="au-dessus de sa moyenne sur 7 ans : la technologie bat l'énergie, privilégier les entreprises qui "
                                         "transforment la ressource (croissance, désinflation) ; en dessous : celles qui la possèdent (inflation)",
                                 note_calcul="ETF technologie (XLK) divisé par ETF énergie (XLE), américains, en dollars"))
    return {"cle": "monde", "nom": "Monde", "couleur": "#2c2c2c", "regime": REGIMES[int(sg["regimes"].iloc[-1])],
            "quadrant": None, "sans_boussole": None, "graphiques": gs}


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
    """Simulation base 100 au rythme des cours fournis (quotidiens). Rééquilibrage le premier jour de cotation qui suit le 1er des mois indiqués."""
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


def stats(v: pd.Series, periodes_par_an: int = 52) -> dict:
    r = np.log(v).diff().dropna()
    if len(r) < 2:                                    # premiers jours de l'année : pas encore de volatilité mesurable
        return {"perf": (v.iloc[-1] / v.iloc[0] - 1) * 100, "par_an": None, "vol": None, "perte_max": None, "perte_max_periode": "–"}
    ans = (v.index[-1] - v.index[0]).days / 365.25
    dd = v / v.cummax() - 1
    fin_dd = dd.idxmin()
    debut_dd = v[:fin_dd].idxmax()
    return {"perf": (v.iloc[-1] / v.iloc[0] - 1) * 100,
            "par_an": ((v.iloc[-1] / v.iloc[0]) ** (1 / ans) - 1) * 100 if ans > 0.5 else None,
            "vol": float(r.std() * math.sqrt(periodes_par_an) * 100), "perte_max": float(dd.min() * 100),
            "perte_max_periode": f"{debut_dd:%m/%Y} – {fin_dd:%m/%Y}"}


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
            cols[p["nom"]] = s_eur
    if len(cols) < len(poches):
        manquantes = [p["nom"] for p in poches if p["nom"] not in cols]
        return {"erreur": "Poches sans données : " + ", ".join(manquantes)}
    # cours quotidiens (jours ouvrés) : une seule simulation sert au graphique, aux statistiques et au suivi annuel
    prix_tout = pd.DataFrame(cols).sort_index().ffill().dropna()
    prix = prix_tout[prix_tout.index >= debut]
    if len(prix) < 20:
        return {"erreur": "Pas encore assez d'historique depuis la date de départ."}
    poids = np.array([p["part"] for p in poches], float) / 100
    mois = list(pf.get("reequilibrage_mois", [4, 10]))
    v, w = simuler(prix, poids, mois, True)
    meta_cles = cles + [("changes", "usd")]
    derive = [{"nom": p["nom"], "objectif": p["part"], "actuel": round(float(w[p["nom"]].iloc[-1] * 100), 1)}
              for p in poches]
    us = getattr(ctx, "sig", {}).get("us", {})
    # ── année en cours : base 100 à la clôture du 31 décembre (ou au départ du portefeuille s'il a commencé cette année) ;
    # tout repart de 100 chaque 1er janvier, sans rien toucher. « Jamais rééquilibré » : les mêmes positions qu'au
    # 31 décembre, gardées sans les rééquilibrages de l'année (avril et octobre) : l'écart mesure leur effet.
    fin = prix.index[-1]
    avant = prix.index[prix.index <= pd.Timestamp(fin.year - 1, 12, 31)]
    base = avant[-1] if len(avant) else prix.index[0]
    pa = prix[prix.index >= base]
    v_an = v[v.index >= base] / float(v.loc[base]) * 100
    w_base = w.loc[base].values                                   # poids réels au 31 décembre (dérive depuis octobre comprise)
    v_bh_an, _ = simuler(pa, w_base, mois, False)
    an = fin.year
    lignes = [{"nom": n, "data": pts(base100(pa[n]))} for n in pa.columns]
    lignes.append({"nom": "Portefeuille rééquilibré", "data": pts(v_an), "epais": True, "couleur": "texte"})
    lignes.append({"nom": "Jamais rééquilibré cette année", "data": pts(v_bh_an), "style": "pointille", "couleur": "gris"})
    g_perf = graphique("pf_perf", f"Année {an} : le portefeuille et ses poches, base 100", lignes, ctx, meta_cles,
                       refs=[{"valeur": 100, "nom": f"31/12/{an - 1}" if base.year < an else "départ"}],
                       lecture=f"base 100 à la clôture du {base:%d/%m/%Y} ; remis à 100 automatiquement chaque 1er janvier")
    tableau = []
    if len(pa) >= 3:
        tableau = [{"nom": "Rééquilibré", **stats(v_an, 252)}, {"nom": "Jamais rééquilibré cette année", **stats(v_bh_an, 252)}] + \
                  [{"nom": n, **stats(pa[n], 252)} for n in pa.columns]
        for l in tableau:
            l.pop("par_an", None)
    suivi = suivi_portefeuille(ctx, v, debut)          # année par année, année en cours : la même simulation quotidienne
    return {"graphiques": [g_perf], "derive": derive, "tableau": tableau, "suivi": suivi,
            "debut_config": debut.strftime("%Y-%m-%d"), "reequilibrage_mois": mois,
            "noms": list(prix.columns),
            "debut": base.strftime("%d/%m/%Y"), "fin": fin.strftime("%d/%m/%Y"), "annee": an,
            "effet_reequilibrage": round(float(v_an.iloc[-1] - v_bh_an.iloc[-1]), 1),
            "regles": verifier_regles(ctx, derive, mois),
            "regime_actuel": REGIMES[int(us["regimes"].iloc[-1])] if "regimes" in us else None}


def _valeur_au(s: pd.Series, d: pd.Timestamp, ouverture: bool = False) -> tuple[float, pd.Timestamp] | None:
    """Dernière valeur connue au plus tard à la date d (clôture du dernier jour ouvré).
    ouverture=True (début de période) : si la série commence juste après d (départ un jour férié, ex. 1er janvier),
    on prend sa première valeur, à condition qu'elle tombe dans les 10 jours."""
    w = s[s.index <= d]
    if len(w):
        return float(w.iloc[-1]), w.index[-1]
    if ouverture and len(s) and s.index[0] <= d + pd.Timedelta(days=10):
        return float(s.iloc[0]), s.index[0]
    return None


def suivi_portefeuille(ctx: Contexte, v: pd.Series, debut: pd.Timestamp) -> dict:
    """Suivi année par année du portefeuille rééquilibré (série quotidienne v), sans aucune saisie :
    - une ligne par année civile depuis le départ (la première commence au départ), l'année en cours « depuis le 1er janvier »,
      et une ligne « depuis le début » ; une nouvelle année s'ajoute seule le 1er janvier ;
    - nominal en euros, hors inflation (indice des prix du pays choisi, du dernier mois connu avant la période au dernier
      mois publié de la période), en or (once en euros), et les ETF de comparaison sur la même période.
    Les années passées se recalculent à l'identique à chaque relevé : les cours passés ne changent pas."""
    pf = ctx.cfg["portefeuille"]
    pays = pf.get("inflation_pays", "fr")
    ipc = ctx.s("prix_indice", pays)
    ipc = ipc.dropna() if ipc is not None else None
    oor = ctx.s("matieres", "or_usd")
    or_eur = ctx.en_eur(oor.dropna(), "USD") if oor is not None else None
    refs = []
    for c in pf.get("comparaison") or []:
        k = "".join(ch for ch in str(c["ticker"]).lower() if ch.isalnum())
        s = ctx.s("comparaison", k)
        if s is not None and len(s.dropna()):
            se = ctx.en_eur(s.dropna(), c.get("devise", "EUR"))
            if se is not None and len(se):
                refs.append({"nom": c["nom"], "cle": k, "s": se})
    fin = v.index[-1]

    def perf(s, a, b):
        x, y = _valeur_au(s, a, ouverture=True), _valeur_au(s, b)
        if x is None or y is None or x[1] < a - pd.Timedelta(days=10):      # la série doit exister au début de la période
            return None
        return (y[0] / x[0] - 1) * 100

    def inflation(a, b):
        if ipc is None or not len(ipc):
            return None, None
        m0 = (a - pd.Timedelta(days=1)).to_period("M").to_timestamp()      # dernier mois complet avant la période
        x = ipc[ipc.index <= m0]
        y = ipc[ipc.index <= b.to_period("M").to_timestamp()]
        if not len(x) or not len(y) or x.index[-1] < m0 - pd.DateOffset(months=2):
            return None, None
        return (float(y.iloc[-1]) / float(x.iloc[-1]) - 1) * 100, f"{x.index[-1]:%m/%Y} → {y.index[-1]:%m/%Y}"

    def ligne(nom, a, b, en_cours=False):
        n = perf(v, a, b)
        i, per = inflation(a, b)
        o = perf(or_eur, a, b) if or_eur is not None else None
        l = {"nom": nom, "du": a.strftime("%Y-%m-%d"), "au": min(b, fin).strftime("%Y-%m-%d"), "en_cours": en_cours,
             "perf": None if n is None else round(n, 4), "inflation": None if i is None else round(i, 4), "periode_inflation": per,
             "reel": None if n is None or i is None else round(((1 + n / 100) / (1 + i / 100) - 1) * 100, 4),
             "en_or": None if n is None or o is None else round(((1 + n / 100) / (1 + o / 100) - 1) * 100, 4),
             "refs": {r["cle"]: (None if (x := perf(r["s"], a, b)) is None else round(x, 4)) for r in refs}}
        return l

    lignes = []
    for an in range(debut.year, fin.year + 1):
        a = debut if an == debut.year else pd.Timestamp(an - 1, 12, 31)
        b = pd.Timestamp(an, 12, 31)
        nom = (f"{an} (depuis le 1er janvier)" if an == fin.year else str(an)) if an > debut.year or debut <= pd.Timestamp(an, 1, 5) \
            else f"{an} (depuis le {debut:%d/%m})"
        lignes.append(ligne(nom, a, b, en_cours=an == fin.year))
    total = ligne(f"Depuis le début ({debut:%d/%m/%Y})", debut, fin)
    ans = (fin - debut).days / 365.25
    if ans >= 1 and total["perf"] is not None:
        total["par_an"] = round(((1 + total["perf"] / 100) ** (1 / ans) - 1) * 100, 4)
        if total["reel"] is not None:
            total["reel_par_an"] = round(((1 + total["reel"] / 100) ** (1 / ans) - 1) * 100, 4)
    # graphique de l'année en cours : tout repart de 0 % à la clôture du 31 décembre (ou au départ du portefeuille)
    a = max(debut, pd.Timestamp(fin.year - 1, 12, 31))
    series = []
    for nom, s, extra in [("Mon portefeuille (rééquilibré)", v, {"epais": True, "couleur": "texte"})] + \
                         [(r["nom"], r["s"], {}) for r in refs]:
        x = _valeur_au(s, a, ouverture=True)
        if x is None:
            continue
        w = s[s.index >= x[1]]
        series.append({"nom": nom, "data": pts(w / x[0] * 100), **extra})
    cles = [("prix_indice", pays), ("matieres", "or_usd"), ("changes", "usd")] + [("comparaison", r["cle"]) for r in refs]
    nom_pays = next((z["nom"] for r in ctx.cfg["zones"]["regions"] for z in r["zones"] if z["cle"] == pays), pays)
    g_an = graphique("pf_annee", f"Année {fin.year} : mon portefeuille face aux ETF les plus détenus au monde, base 100", series, ctx,
                     cles, refs=[{"valeur": 100, "nom": f"31/12/{fin.year - 1}" if a.year < fin.year else "départ"}],
                     lecture=f"base 100 à la clôture du {a:%d/%m/%Y}, remis à 100 chaque 1er janvier ; en euros, dividendes réinvestis ; "
                             "les ETF américains sont convertis en euros au cours de la BCE")
    return {"lignes": lignes, "total": total, "refs": [{"nom": r["nom"], "cle": r["cle"]} for r in refs],
            "pays_inflation": nom_pays, "graphique_annee": g_an, **ctx.meta(cles)}


def _pc(x: float) -> str:
    return f"{x:+.1f} %".replace(".", ",")


def bitcoins_emis(hauteur: int) -> float:
    """Nombre de bitcoins créés jusqu'au bloc `hauteur` inclus, d'après la règle du protocole : 50 BTC par bloc au départ,
    divisés par deux tous les 210 000 blocs (en satoshis entiers, comme le protocole). Le bloc 0 est compté, comme le font
    les explorateurs : c'est la quantité en circulation, au millième de pour cent près (quelques pièces jamais réclamées)."""
    n, total, recompense = int(hauteur) + 1, 0, 50 * 100_000_000
    while n > 0 and recompense > 0:
        b = min(n, 210_000)
        total += b * recompense
        n -= b
        recompense //= 2
    return total / 100_000_000


def cycles_crypto(ctx: Contexte, prix: dict) -> dict | None:
    """Cycles de 4 ans rythmés par les halvings du bitcoin.
    Faits : halvings, et pour chaque actif le sommet et le creux de chaque cycle, lus dans les cours.
    Hypothèse (seulement si le cycle se répète) : fenêtres du prochain creux et du prochain sommet, bornées par les durées
    observées aux cycles complets du bitcoin. Rien de plus n'est extrapolé, et surtout pas un prix."""
    halv = [pd.Timestamp(str(d)) for d in ctx.cfg["reglages"].get("halvings_bitcoin", [])]
    btc = prix.get("btc")
    if len(halv) < 2 or btc is None:
        return None
    h = ctx.s("bitcoin", "hauteur")
    # halvings postérieurs à la liste (2028, 2032…) : datés seuls, au premier relevé où la chaîne a franchi le bloc 210 000 × n
    if h is not None and len(h.dropna()):
        hd = h.dropna()
        for n in range(len(halv) + 1, int(hd.max()) // 210_000 + 1):
            passe = hd[hd >= 210_000 * n]
            if len(passe) and passe.index[0] > halv[-1] + pd.Timedelta(days=1000):
                halv.append(passe.index[0].normalize())
    # prochain halving : blocs restants × 10 minutes ; à défaut, durée moyenne des cycles passés
    if h is not None and len(h):
        prochain_bloc = 210_000 * (int(h.iloc[-1]) // 210_000 + 1)
        prochain = h.index[-1] + pd.Timedelta(minutes=10 * (prochain_bloc - int(h.iloc[-1])))
        base_prochain = "hauteur de la chaîne, un bloc toutes les 10 minutes"
    else:
        prochain = halv[-1] + pd.Timedelta(days=int(np.mean(np.diff([x.value for x in halv])) / 86400e9))
        base_prochain = "durée moyenne des cycles passés"
    bornes = halv + [prochain]
    evenements = {}
    for k, s in prix.items():
        s = s.dropna()
        ev = []
        for a, b in zip(bornes[:-1], bornes[1:]):
            w = s[(s.index >= a) & (s.index < b)]
            if len(w) < 200 or w.index[0] > a + pd.Timedelta(days=120):     # cycle couvert en entier seulement
                continue
            # sommet : dans les 60 premiers % du cycle (sinon la reprise qui précède le halving suivant passerait pour le sommet)
            fen = w[w.index <= a + (b - a) * 0.6]
            ds, vs = fen.idxmax(), float(fen.max())
            apres = w[w.index > ds]
            complet = b <= s.index[-1]
            e = {"halving": a.strftime("%Y-%m-%d"), "sommet": ds.strftime("%Y-%m-%d"), "v_sommet": vs, "complet": bool(complet)}
            if len(apres) and (complet or apres.idxmin() < s.index[-1] - pd.Timedelta(days=60)):
                dc = apres.idxmin()
                e.update({"creux": dc.strftime("%Y-%m-%d"), "v_creux": float(apres.min()), "baisse": float(apres.min() / vs - 1) * 100})
            ev.append(e)
        evenements[k] = ev
    complets = [e for e in evenements.get("btc", []) if e["complet"] and "creux" in e]
    hyp = None
    if complets:
        j = lambda a, b: (pd.Timestamp(b) - pd.Timestamp(a)).days
        h_s = [j(e["halving"], e["sommet"]) for e in complets]
        s_c = [j(e["sommet"], e["creux"]) for e in complets]
        cour = [e for e in evenements["btc"] if not e["complet"]]
        hyp = {"cycles_mesures": len(complets), "jours_halving_sommet": [min(h_s), max(h_s)], "jours_sommet_creux": [min(s_c), max(s_c)],
               "baisses": [round(min(e["baisse"] for e in complets), 0), round(max(e["baisse"] for e in complets), 0)],
               "prochain_halving": prochain.strftime("%Y-%m-%d"), "base_prochain_halving": base_prochain}
        if cour:
            som = pd.Timestamp(cour[-1]["sommet"])
            hyp["fenetre_creux"] = [(som + pd.Timedelta(days=min(s_c))).strftime("%Y-%m-%d"), (som + pd.Timedelta(days=max(s_c))).strftime("%Y-%m-%d")]
        hyp["fenetre_sommet"] = [(prochain + pd.Timedelta(days=min(h_s))).strftime("%Y-%m-%d"), (prochain + pd.Timedelta(days=max(h_s))).strftime("%Y-%m-%d")]
    return {"halvings": [x.strftime("%Y-%m-%d") for x in halv], "evenements": evenements, "hypothese": hyp}


def variations_courtes(s: pd.Series) -> dict:
    """Variation sur 7 jours (s1) et sur 30 jours (m1), en % : pour suivre chaque semaine des valeurs choisies."""
    s = s.dropna()
    out = {}
    for k, j in (("s1", 7), ("m1", 30)):
        ref = s[s.index <= s.index[-1] - pd.Timedelta(days=j)]
        if len(ref) and (s.index[-1] - ref.index[-1]).days < j + 10:
            out[k] = float((s.iloc[-1] / ref.iloc[-1] - 1) * 100)
    return out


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
    noms = {"a1": "1 an", "a3": "3 ans, par an", "a5": "5 ans, par an", "a10": "10 ans, par an", "v": "Dernière valeur",
            "us": "Avec le 10 ans américain", "cn": "Avec le 10 ans chinois"}
    pers = []
    for p in periodes:
        vs = [{"nom": v["nom"], "v": round(float(v[p]), 2)} for v in valeurs if v.get(p) is not None]
        if vs:
            pers.append({"nom": noms.get(p, p), "valeurs": sorted(vs, key=lambda x: x["v"])})
    return {"id": id, "titre": titre, "type": "barres", "unite": unite, "periodes": pers, **ctx.meta(cles), **kw}


def crypto(ctx: Contexte) -> dict:
    noms = {"btc": "Bitcoin", "eth": "Ethereum", "sol": "Solana"}
    eur = {}        # (nom historique de la variable) : cours en dollars, la monnaie de cotation de la crypto
    for k in noms:
        s = ctx.s("crypto", k)
        if s is not None and len(s):
            eur[k] = s
    if not eur:
        return {}
    cles = [("crypto", k) for k in eur]
    tuiles = [tuile(ctx, noms[k], s, [("crypto", k)], "$", 0 if s.iloc[-1] > 100 else 2) for k, s in eur.items()]
    gs = [graphique("cr_prix", "Cours en dollars", [{"nom": noms[k], "data": pts(hebdo(s)), "couleur": COULEURS_CRYPTO[k]}
                                                    for k, s in eur.items()], ctx, cles, log=True)]
    h, btc = ctx.s("bitcoin", "hauteur"), ctx.s("crypto", "btc")
    if h is not None and len(h.dropna()) and btc is not None and len(btc.dropna()):
        hd, bd = h.dropna(), btc.dropna()
        emis = bitcoins_emis(int(hd.iloc[-1]))
        t_btc = tuile(ctx, "Capitalisation du bitcoin", pd.Series(emis * bd.values / 1e9, index=bd.index),
                      [("crypto", "btc"), ("bitcoin", "hauteur")], "Md$", 0)
        t_btc.update(emis=round(emis), hauteur=int(hd.iloc[-1]), date_hauteur=hd.index[-1].strftime("%Y-%m-%d"),
                     calcul="bitcoins minés (règle du protocole appliquée à la hauteur de la chaîne) × dernier cours ; "
                            "variations sur 1 mois et 1 an au nombre de bitcoins actuel")
        tuiles.insert(0, t_btc)
    capi = ctx.s("crypto", "capi_totale")
    if capi is not None and len(capi):
        tuiles.insert(sum(1 for x in tuiles if x.get("emis")), tuile(ctx, "Capitalisation totale crypto", capi / 1e9, [("crypto", "capi_totale")],
                               "Md$", 0))
    btc_usd = ctx.s("crypto", "btc")
    m2 = ctx.s("cycle_us", "m2")
    if btc_usd is not None and m2 is not None:
        j = pd.concat([hebdo(btc_usd), hebdo(m2).reindex(hebdo(btc_usd).index, method="ffill")], axis=1, sort=True).dropna()
        if len(j) > 10:
            gs.append(graphique("cr_m2", "Bitcoin face à la masse monétaire américaine (M2)",
                                [{"nom": "Bitcoin ($)", "data": pts(j.iloc[:, 0]), "couleur": COULEURS_CRYPTO["btc"]},
                                 {"nom": "M2 américaine (milliers de milliards $)", "data": pts(j.iloc[:, 1] / 1000, 3), "axe": 2,
                                  "style": "pointille", "couleur": "texte"}],
                                ctx, [("crypto", "btc"), ("cycle_us", "m2")], log=True, unite2="k Md$",
                                lecture="bitcoin à gauche (échelle logarithmique), M2 à droite : quand la quantité de dollars "
                                        "en circulation accélère, les actifs rares comme le bitcoin ont tendance à suivre"))
    # ce que suivent les investisseurs de long terme : coût moyen du marché, plancher des cycles, sécurité du réseau
    mv = ctx.s("bitcoin", "mvrv")
    # prix réalisé = cours ÷ MVRV (MVRV = capitalisation ÷ capitalisation réalisée, même nombre de bitcoins)
    pr = None
    if btc_usd is not None and mv is not None:
        pr = (btc_usd / mv.reindex(btc_usd.index, method="ffill", limit=3)).dropna()
    if btc_usd is not None:
        h = hebdo(btc_usd)
        mm200 = h.rolling(200, min_periods=200).mean()
        lignes = [{"nom": "Bitcoin", "data": pts(h), "couleur": COULEURS_CRYPTO["btc"]},
                  {"nom": "Moyenne sur 200 semaines", "data": pts(mm200), "style": "pointille", "couleur": "gris"}]
        cl = [("crypto", "btc")]
        if pr is not None:
            lignes.append({"nom": "Prix réalisé (coût moyen)", "data": pts(hebdo(pr)), "couleur": "texte"})
            cl.append(("bitcoin", "mvrv"))
        if mm200.notna().any():
            gs.append(graphique("cr_planchers", "Bitcoin face à ses deux planchers de long terme", lignes, ctx, cl, log=True, unite="$",
                                lecture="la moyenne sur 200 semaines a servi de plancher à chaque cycle ; le prix réalisé est le prix "
                                        "d'achat moyen de tous les bitcoins : en dessous, le marché entier est en perte, zone historique d'accumulation"))
    if mv is not None:
        gs.append(graphique("cr_mvrv", "MVRV : le marché en gain ou en perte", [{"nom": "MVRV", "data": pts(hebdo(mv), 3)}], ctx,
                            [("bitcoin", "mvrv")], log=True,
                            refs=[{"valeur": 1, "nom": "coût moyen"}, {"valeur": 3.5, "nom": "excès"}],
                            lecture="valeur de marché ÷ valeur réalisée : sous 1, les détenteurs sont en moyenne en perte (creux "
                                    "historiques) ; au-dessus de 3,5, gains latents extrêmes (sommets historiques)"))
    hr = ctx.s("bitcoin", "hashrate")
    if hr is not None:
        hh = hebdo(hr) / 1e6
        gs.append(graphique("cr_hashrate", "Puissance de calcul du réseau", [{"nom": "Puissance", "data": pts(hh, 3)},
                            {"nom": "Moyenne 1 an", "data": pts(hh.rolling(52).mean(), 3), "style": "pointille", "couleur": "gris"}],
                            ctx, [("bitcoin", "hashrate")], log=True, unite="EH/s",
                            lecture="l'argent investi par les mineurs pour sécuriser le réseau : une puissance qui monte est un "
                                    "engagement de long terme ; une chute durable signale des mineurs en difficulté"))
    cyc = cycles_crypto(ctx, eur)
    if cyc:
        H = cyc["hypothese"]
        lignes_x = [{"date": d, "nom": "halving"} for d in cyc["halvings"]]
        zones_x = []
        if H:
            lignes_x.append({"date": H["prochain_halving"], "nom": "halving estimé", "pointille": True})
            if H.get("fenetre_creux"):
                zones_x.append({"debut": H["fenetre_creux"][0], "fin": H["fenetre_creux"][1], "nom": "creux ?", "position": "insideBottom"})
            zones_x.append({"debut": H["fenetre_sommet"][0], "fin": H["fenetre_sommet"][1], "nom": "sommet ?", "position": "insideTop"})
        series = []
        for k, s in eur.items():
            pts_ev = []
            for e in cyc["evenements"].get(k, []):
                pts_ev.append({"date": e["sommet"], "valeur": e["v_sommet"], "nom": "sommet"})
                if "creux" in e:
                    pts_ev.append({"date": e["creux"], "valeur": e["v_creux"], "nom": f"creux {e['baisse']:.0f} %"})
            series.append({"nom": noms[k], "data": pts(hebdo(s)), "points": pts_ev, "couleur": COULEURS_CRYPTO[k]})
        lect = "lignes verticales : halvings du bitcoin ; ▲ sommet et ▼ creux de chaque cycle, lus dans les cours"
        if H:
            lect += (f" ; zones grisées : fenêtres du prochain creux et du prochain sommet si le cycle de 4 ans se répète, bornées par les "
                     f"{H['cycles_mesures']} cycle(s) complet(s) mesuré(s) du bitcoin (sommet {H['jours_halving_sommet'][0]} à "
                     f"{H['jours_halving_sommet'][1]} jours après le halving, creux {H['jours_sommet_creux'][0]} à {H['jours_sommet_creux'][1]} "
                     f"jours après le sommet, baisses de {H['baisses'][0]:.0f} à {H['baisses'][1]:.0f} %). C'est une hypothèse, pas une prévision")
        gs.insert(1, graphique("cr_cycles", "Les cycles de 4 ans : passés et prochain, si le cycle se répète", series, ctx,
                               cles + [("bitcoin", "hauteur")], log=True, unite="$", lignes_x=lignes_x, zones_x=zones_x,
                               cycles=cyc, lecture=lect, note_calcul=f"prochain halving : {H['base_prochain_halving']}" if H else None))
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
        tab.append({"nom": nom, **variations_courtes(s), **perf_periodes(s, (1, 3, 5)), "recul": float((s.iloc[-1] / s.max() - 1) * 100),
                    "vol": float(r.tail(52).std() * math.sqrt(52) * 100), "correlation": corr, "date": s.index[-1].strftime("%Y-%m-%d")})
    cu_eur = ctx.en_eur(ctx.s("matieres", "cuivre_usd"), "USD") if ctx.s("matieres", "cuivre_usd") is not None else None
    if cu_eur is not None and len(cu_eur) > 260:     # le cuivre suivi au même rythme que les secteurs
        r = np.log(hebdo(cu_eur)).diff().dropna()
        tab.append({"nom": "Cuivre", **variations_courtes(cu_eur), **perf_periodes(cu_eur, (1, 3, 5)),
                    "vol": float(r.tail(52).std() * math.sqrt(52) * 100), "correlation": None, "date": cu_eur.index[-1].strftime("%Y-%m-%d")})
    gs = [barres("th_perf", "Les 8 secteurs : performance en euros", [{"nom": t["nom"], **{k: t.get(k) for k in ("a1", "a3", "a5")}} for t in tab],
                 ctx, cles, periodes=("a1", "a3", "a5"), note_calcul="ETF américains représentatifs, convertis au taux BCE")]
    cu = ctx.s("matieres", "cuivre_usd")      # le cuivre, métal de l'électrification : il a sa place avec les secteurs d'hypercroissance
    if cu is not None:
        gs.append(graphique("cuivre", "Cuivre, en dollars la livre", [{"nom": "Cuivre", "data": pts(hebdo(cu))}], ctx,
                            [("matieres", "cuivre_usd")], unite="$ / livre",
                            lecture="métal des réseaux électriques, des moteurs et des centres de données : sa demande suit l'électrification"))
    return {"tableau": tab, "graphiques": gs}


# --- test de l'avance de la boussole ---------------------------------------------------------------
def decision(ctx: Contexte, sig: dict, zones: list, mon: dict | None = None, geres: list | None = None) -> dict:
    """Carte « Décision » : le cadran de chaque zone, ce que chaque cadran favorise historiquement, les poches concernées.
    Rien n'est prédit : c'est le cadran mesuré aujourd'hui, mis en face de faits de long terme."""
    def duree(r):       # mois consécutifs dans le cadran actuel
        n = 0
        for v in reversed(list(r)):
            if v != r.iloc[-1]:
                break
            n += 1
        return n
    out = {"cadrans": [], "monde": None, "poches": []}
    rm = sig.get("monde", {}).get("regimes")
    if rm is not None and len(rm):
        out["monde"] = {"regime": REGIMES[int(rm.iloc[-1])], "mois": duree(rm), "depuis": rm.index[-duree(rm)].strftime("%m/%Y")}
    actifs = ctx.cfg["reglages"].get("cadrans_actifs", {})
    for i, nom in enumerate(REGIMES):
        pays = [z["nom"] for z in zones if "regimes" in sig.get(z["cle"], {}) and int(sig[z["cle"]]["regimes"].iloc[-1]) == i]
        auto = []      # lignes calculées à chaque relevé à partir des classements (monnaies, pays les mieux gérés)
        ml = [l for l in (mon or {}).get("lignes", []) if l.get("score") is not None]
        if nom == "Récession inflationniste" and ml:
            auto.append(f"Monnaie la plus robuste aujourd'hui : {ml[0]['nom']}" + (f", puis {ml[1]['nom']}" if len(ml) > 1 else ""))
        if nom == "Récession déflationniste" and geres:
            tete = geres[:3]
            auto.append("États les mieux gérés aujourd'hui : " + ", ".join(f"{g['nom']} ({g['note']}/100)" for g in tete))
            dev = {z["nom"]: z["devise"] for z in zones}
            bm = {l["devise"]: l.get("bigmac") for l in (mon or {}).get("lignes", [])}
            sous = [g["nom"] for g in geres[:5] if (bm.get(dev.get(g["nom"])) or 0) < -10]
            if sous:
                auto.append("Parmi les 5 mieux gérés, monnaie sous-évaluée (indice Big Mac) : " + ", ".join(sous))
        out["cadrans"].append({"nom": nom, "actifs": actifs.get(nom, []), "auto": auto, "pays": pays})
    for p in ctx.cfg["portefeuille"].get("poches", []):
        zr = sig.get(p.get("zone"), {}).get("regimes")
        ref, cad = ("zone", REGIMES[int(zr.iloc[-1])]) if zr is not None and len(zr) else ("monde", out["monde"]["regime"] if out["monde"] else None)
        out["poches"].append({"nom": p["nom"], "cadrans": p.get("cadrans", []), "reference": ref, "cadran_actuel": cad,
                              "favorisee": cad in p.get("cadrans", []) if cad else None})
    return out


ZONES_ENERGIE = [(25, "Bon marché", "vert"), (75, "Dans la normale", "texte"), (90, "Cher", "orange"), (101, "Très cher", "rouge")]


def barometre_energie(ctx: Contexte) -> dict | None:
    """Le pétrole est-il cher ? Prix du Brent du jour situé dans son histoire depuis 1987.
    - en dollars d'aujourd'hui : moyennes mensuelles corrigées de l'inflation américaine (indice des prix), comparées au
      dernier cours ; rang centile = part des mois où le baril était moins cher qu'aujourd'hui ;
    - en or (barils pour une once) : même rang, sans passer par l'inflation (mesure indépendante, depuis 2000).
    Zones : sous le 25e centile bon marché, jusqu'au 75e dans la normale, jusqu'au 90e cher, au-delà très cher."""
    bm, cpi, bj = ctx.s("matieres", "brent_mensuel"), ctx.s("cycle_us", "prix_conso"), ctx.s("matieres", "brent_usd")
    if bm is None or cpi is None or bj is None or not len(bm.dropna()) or not len(bj.dropna()):
        return None
    bm, cpi, bj = mensuel(bm.dropna()), mensuel(cpi.dropna()), bj.dropna()
    cpi = cpi.reindex(bm.index.union(cpi.index)).ffill()           # derniers mois pas encore publiés : dernier indice connu
    reel = (bm * float(cpi.iloc[-1]) / cpi.reindex(bm.index)).dropna()
    if len(reel) < 240:
        return None
    jour, date = float(bj.iloc[-1]), bj.index[-1]
    rang = float((reel < jour).mean() * 100)
    zone = next((z for z in ZONES_ENERGIE if rang < z[0]), ZONES_ENERGIE[-1])
    seuils = {q: float(np.percentile(reel, q)) for q in (25, 75, 90)}
    out = {"prix": round(jour, 2), "date": date.strftime("%Y-%m-%d"), "rang": round(rang), "zone": zone[1], "niveau": zone[2],
           "seuils": {str(q): round(v, 1) for q, v in seuils.items()}, "depuis": reel.index[0].strftime("%Y"),
           "moyenne": round(float(reel.mean()), 1), "max": round(float(reel.max()), 1), "date_max": reel.idxmax().strftime("%m/%Y"),
           "min": round(float(reel.min()), 1), "date_min": reel.idxmin().strftime("%m/%Y"),
           }
    m = ctx.meta([("matieres", "brent_usd"), ("matieres", "brent_mensuel"), ("cycle_us", "prix_conso")])
    # fiabilité et sources des 3 séries, mais la date affichée reste celle du cours du jour (pas celle de l'indice
    # des prix, mensuel, qui l'écrasait : « au 01/11/2026 » au lieu du dernier jour de cotation)
    out.update({k: v for k, v in m.items() if k not in ("date", "date_min")}, date_calcul=m.get("date_min"))
    oor = ctx.s("matieres", "or_usd")
    if oor is not None and len(oor.dropna()):
        om = mensuel(oor.dropna())
        bo = (mensuel(bj) / om).dropna()                            # once d'or par baril
        if len(bo) >= 120:
            ojour = jour / float(oor.dropna().iloc[-1])
            out["or"] = {"barils_par_once": round(1 / ojour, 1), "rang": round(float((bo < ojour).mean() * 100)),
                         "depuis": bo.index[0].strftime("%Y"), "moyenne_barils": round(float((1 / bo).mean()), 1)}
    lignes = [{"nom": "Brent (mer du Nord)", "couleur": "texte", "epais": True, "data": pts(pd.concat([reel[reel.index < date], pd.Series([jour], index=[date])]).sort_index())}]
    cles_g = [("matieres", "brent_mensuel"), ("cycle_us", "prix_conso"), ("matieres", "brent_usd")]
    # WTI (pétrole américain), même traitement : moyennes mensuelles en dollars d'aujourd'hui, dernier point = cours du jour
    wm, wj = ctx.s("matieres", "wti_mensuel"), ctx.s("matieres", "wti_usd")
    if wm is not None and len(wm.dropna()):
        wm = mensuel(wm.dropna())
        w_reel = (wm * float(cpi.iloc[-1]) / cpi.reindex(wm.index)).dropna()
        if wj is not None and len(wj.dropna()):
            wjd = wj.dropna()
            w_reel = pd.concat([w_reel[w_reel.index < wjd.index[-1]], pd.Series([float(wjd.iloc[-1])], index=[wjd.index[-1]])]).sort_index()
            out["wti"] = {"prix": round(float(wjd.iloc[-1]), 2), "date": wjd.index[-1].strftime("%Y-%m-%d"),
                          "ecart": round(jour - float(wjd.iloc[-1]), 2)}
        lignes.append({"nom": "WTI (États-Unis)", "data": pts(w_reel), "couleur": "#2f6fdf"})
        cles_g += [("matieres", "wti_mensuel"), ("matieres", "wti_usd")]
    out["graphique"] = graphique(
        "energie_histoire", "Pétrole depuis 1987 : Brent et WTI, en dollars d'aujourd'hui", lignes,
        ctx, cles_g, unite="$",
        refs=[{"valeur": round(seuils[25], 1), "nom": "bon marché"}, {"valeur": round(seuils[75], 1), "nom": "cher"},
              {"valeur": round(seuils[90], 1), "nom": "très cher"}],
        lecture="moyennes mensuelles corrigées de l'inflation américaine, dernier point : cours du jour ; lignes : 25e, 75e et "
                "90e centiles du Brent depuis 1987 ; le Brent sert de référence mondiale, le WTI est le pétrole américain")
    return out


NOMS_DEVISES = {"usd": "Dollar américain", "eur": "Euro", "jpy": "Yen", "cny": "Yuan", "inr": "Roupie indienne",
                "krw": "Won coréen", "aud": "Dollar australien", "cad": "Dollar canadien", "mxn": "Peso mexicain",
                "chf": "Franc suisse", "gbp": "Livre sterling"}


def monnaies(ctx: Contexte, zones: list, sante: dict) -> dict:
    """Classement des monnaies, entièrement calculé à partir des données relevées (rien de saisi à la main).
    Quatre critères, chacun classé de la meilleure à la moins bonne monnaie ; le rang final est la moyenne des rangs :
      - pouvoir d'achat en or sur 10 ans (l'étalon que la dette ne peut pas déprécier) ;
      - inflation actuelle ; taux réel (taux à 10 ans moins inflation) ; balance courante (% du PIB).
    L'indice Big Mac est affiché en information (sous-évaluée = monnaie bon marché), sans compter."""
    oor = ctx.s("matieres", "or_usd")
    par_dev: dict = {}
    for z in zones:
        par_dev.setdefault(z["devise"], []).append(z)
    lignes = []
    for dev, zs in par_dev.items():
        info = {}      # pour chaque critère : fiabilité (pastille), période et sources des chiffres utilisés

        def moy(cle_ind):
            vs, st, per, src, ry = [], [], [], set(), []
            for z in zs:
                i = next((x for x in (sante.get(z["cle"]) or {}).get("indicateurs", []) if x["cle"] == cle_ind), None)
                if i and i.get("valeur") is not None:
                    vs.append(float(i["valeur"])); st.append(i.get("statut", "vert")); per.append(i.get("periode", ""))
                    src |= set(i.get("sources") or []); ry.append(i.get("rythme") or "")
            if vs:
                info[cle_ind] = {"statut": max(st, key=lambda x: ORDRE_STATUT[x]), "periode": " · ".join(dict.fromkeys(per)),
                                 "sources": sorted(src), "rythme": " / ".join(x for x in dict.fromkeys(ry) if x)}
            return sum(vs) / len(vs) if vs else None
        l = {"devise": dev, "nom": NOMS_DEVISES.get(dev, dev.upper()), "pays": [z["nom"] for z in zs],
             "inflation": moy("inflation"), "taux_reel": moy("taux_reel"), "courant": moy("courant"), "or10": None, "bigmac": None,
             "info": info}
        lpu = ctx.local_par_usd(dev)
        if oor is not None and lpu is not None:
            o = (mensuel(oor) * mensuel(lpu).reindex(mensuel(oor).index, method="ffill")).dropna()   # once d'or en monnaie locale
            if len(o) and o.index[0] <= o.index[-1] - pd.DateOffset(years=10):
                debut = o[o.index <= o.index[-1] - pd.DateOffset(years=10)].iloc[-1]
                l["or10"] = round(float(((debut / o.iloc[-1]) ** (1 / 10) - 1) * 100), 1)   # % par an, en or
                m = ctx.meta([("matieres", "or_usd"), ("changes", "usd")] + ([("changes", dev)] if dev not in ("usd", "eur") else []))
                info["or10"] = {"statut": m["statut"], "periode": f"{o.index[-1] - pd.DateOffset(years=10):%m/%Y} → {o.index[-1]:%m/%Y}"
                                + (f" (dernier cours au {pd.Timestamp(m['date']):%d/%m/%Y})" if m.get("date") else ""), "sources": m["sources"],
                                "rythme": m.get("rythme", "")}
        bm = ctx.s("bigmac", zs[0]["cle"])
        if bm is not None and len(bm.dropna()):
            l["bigmac"] = round(float(bm.dropna().iloc[-1]), 0)
            m = ctx.meta([("bigmac", zs[0]["cle"])])
            info["bigmac"] = {"statut": m["statut"], "periode": f"{bm.dropna().index[-1]:%m/%Y}", "sources": m["sources"],
                              "rythme": m.get("rythme", "")}
        lignes.append(l)
    # le pouvoir d'achat en or (or10) reste calculé et contrôlé, mais n'est plus affiché ni compté (choix du 22/12/2026)
    criteres = [("inflation", False), ("taux_reel", True), ("courant", True)]
    for cle, haut in criteres:
        vals = sorted([l[cle] for l in lignes if l[cle] is not None], reverse=haut)
        for l in lignes:
            if l[cle] is not None:
                l[f"rang_{cle}"] = vals.index(l[cle]) + 1
    for l in lignes:
        rangs = [l[f"rang_{c}"] for c, _ in criteres if f"rang_{c}" in l]
        l["score"] = round(sum(rangs) / len(rangs), 2) if len(rangs) >= 2 else None    # au moins 2 critères sur 3
    lignes.sort(key=lambda l: (l["score"] is None, l["score"] or 0))
    return {"lignes": lignes, "criteres": [c for c, _ in criteres],
            "sources": sorted({s for x in [ctx.meta([("matieres", "or_usd"), ("changes", "usd")])] for s in x.get("sources", [])})}


def mieux_geres(ctx: Contexte, sante_tab: dict) -> list:
    """Pays classés par note de santé (même calcul que les bilans de chaque pays), avec leur taux d'État à 10 ans du jour."""
    out = []
    for l in sante_tab["lignes"]:
        if l["note"] is None:
            continue
        t10 = ctx.s("taux10", l["cle"])
        t10 = t10.dropna() if t10 is not None else None
        m = ctx.meta([("taux10", l["cle"])]) if t10 is not None and len(t10) else {}
        out.append({"nom": l["nom"], "cle": l["cle"], "note": l["note"], "etat": l["etat"], "niveau": l["niveau"],
                    "taux10": round(float(t10.iloc[-1]), 2) if m and m.get("statut") != "rouge" else None,
                    "taux10_date": t10.index[-1].strftime("%Y-%m-%d") if m and m.get("statut") != "rouge" else None,
                    "taux10_statut": m.get("statut"), "taux10_sources": m.get("sources", [])})
    return out


SEUIL_VARIATION = 5.0     # en % : en dessous, une variation n'est pas affichée


def actifs_suivis(ctx: Contexte) -> list:
    """Les actifs dont on suit les fortes variations, en euros : chaque poche du portefeuille, puis `suivre_aussi`."""
    pf = ctx.cfg["portefeuille"]
    out = []
    for p in pf.get("poches", []):
        s = ctx.s("etf", p["isin"])
        e = ctx.etat.get(("etf", p["isin"]), {})
        out.append((p["nom"], ctx.en_eur(s.dropna(), e.get("devise", "EUR")) if s is not None else None, ("etf", p["isin"])))
    for a in pf.get("suivre_aussi", []):
        s = ctx.s(a["groupe"], a["cle"])
        out.append((a["nom"], ctx.en_eur(s.dropna(), a.get("devise", "EUR")) if s is not None else None, (a["groupe"], a["cle"])))
    return out


def changements(ctx: Contexte, sig: dict, zones: list, pf: dict, sante: dict) -> dict:
    """Ce qui a changé : cadrans sur le dernier mois (les règles sont mensuelles) ; fortes variations (plus de 5 %) sur 1 mois
    et sur 1 an des actifs suivis : les poches du portefeuille et le bitcoin (config/portefeuille.yaml, `suivre_aussi`)."""
    out = {"regimes": [], "variations_mois": [], "variations_an": [], "seuil": SEUIL_VARIATION,
           "actifs": [nom for nom, _, _ in actifs_suivis(ctx)]}
    for z in ([{"cle": "monde", "nom": "Monde"}] if "monde" in sig else []) + zones:
        r = sig.get(z["cle"], {}).get("regimes")
        if r is not None and len(r) > 1 and r.iloc[-1] != r.iloc[-2]:
            out["regimes"].append({"nom": z["nom"], "avant": REGIMES[int(r.iloc[-2])], "apres": REGIMES[int(r.iloc[-1])],
                                   "mois": r.index[-1].strftime("%m/%Y")})
    for cle, jours in (("variations_mois", 30), ("variations_an", 365)):
        for nom, s, k in actifs_suivis(ctx):
            if s is None or len(s) < 10:
                continue
            p = s[s.index <= s.index[-1] - pd.Timedelta(days=jours)]
            if len(p):
                v = round(float((s.iloc[-1] / p.iloc[-1] - 1) * 100), 1)
                if abs(v) <= SEUIL_VARIATION:     # seules les fortes variations sont montrées
                    continue
                m = ctx.meta([k])          # chaque ligne garde la pastille et la date de sa propre série
                out[cle].append({"nom": nom, "v": v, "depuis": p.index[-1].strftime("%Y-%m-%d"),
                                 "statut": m.get("statut", "vert"), "date": s.index[-1].strftime("%Y-%m-%d"), "sources": m.get("sources", []),
                                 "rythme": m.get("rythme", "")})
        out[cle] = sorted(out[cle], key=lambda x: -abs(x["v"]))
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
    if sig_monde:
        pm = page_monde(ctx, sig_monde)
        # pages des pays : seulement les 4 graphiques des règles ; M2, vélocité, M3 et Hong Kong retirés (19/12/2026)
        regions.append({"nom": "Monde", "zones": [pm]})
    for r in cfg["zones"]["regions"]:
        rz = []
        for z in [zz for zz in zones if zz["region"] == r["nom"]]:
            pz = page_zone(ctx, z, sig[z["cle"]])
            pz["sante"] = sante[z["cle"]]
            rz.append(pz)
        regions.append({"nom": r["nom"], "zones": rz})

    mon = monnaies(ctx, zones, sante)
    geres = mieux_geres(ctx, sante_tableau(zones, sante))
    pf = portefeuille(ctx)
    pf_h = None
    if not pf.get("erreur"):
        d0 = pf["graphiques"][0]["series"]
        rb = next(x for x in d0 if x["nom"] == "Portefeuille rééquilibré")["data"]
        pf_h = pd.Series([v for _, v in rb], index=pd.to_datetime([d for d, _ in rb]))
    out = {
        "meta": {"genere": genere, "demo": demo, "resume": None,
                 "releves_paris": ctx.cfg["reglages"].get("releves_paris", [])},
        "boussole": {"zones": pts_zones, "absentes": absentes, "regimes": REGIMES,
                     "reglages": {"courte": b["moyenne_courte_mois"], "longue": b["moyenne_longue_mois"], "marge": b["marge_bascule"],
                                  "limite": LIMITE_BOUSSOLE}},
        "frise": frise,
        "decision": decision(ctx, sig, zones, mon, geres),
        "energie": barometre_energie(ctx),
        "monnaies": mon,
        "portefeuille_nom": cfg["portefeuille"].get("nom"),
        "mieux_geres": geres,
        "carte": [{"cle": z["cle"], "nom": z["nom"], "pays": z.get("pays", []),
                   "regime": next((p["regime"] for p in pts_zones if p["nom"] == z["nom"]), None),
                   "pourquoi": next((a["pourquoi"] for a in absentes if a["nom"] == z["nom"]), None)} for z in zones],
        "perf": perf,
        "crypto": crypto(ctx),
        "regions": regions,
        "portefeuille": pf,
        "themes": themes(ctx, pf_h),
    }
    out["sante"] = sante_tableau(zones, sante)
    out["changements"] = changements(ctx, sig, zones, pf, sante)
    # pastilles des blocs qui n'ont pas de graphique à eux : l'état réel des séries qu'ils utilisent, jamais un vert fixe
    def etat(cles):
        m = ctx.meta([k for k in cles if k in ctx.etat])
        return {k: m.get(k) for k in ("statut", "sources", "date", "date_min", "rythme")} if m else {"statut": "rouge", "sources": [], "date": None, "rythme": ""}
    grp = lambda g: [(g, k) for k in (cfg["series"].get(g) or {})]
    regles = [(g["id"], g) for r in regions for z in r["zones"] for g in z["graphiques"] if g["id"].endswith(("_rcroiss", "_rinfl"))]
    pire = max((g.get("statut", "vert") for _, g in regles), key=lambda s: ORDRE_STATUT[s], default="rouge")
    out["etats"] = {
        "cadrans": {"statut": pire, "sources": sorted({s for _, g in regles for s in g.get("sources", [])}),
                    "date": max((g.get("date") for _, g in regles if g.get("date")), default=None), "rythme": RYTHME_CADRANS},
        "perf": etat(grp("bourses") + [("changes", "usd")]),
        "variations": etat([("etf", p_["isin"]) for p_ in cfg["portefeuille"]["poches"]]
                           + [(a["groupe"], a["cle"]) for a in cfg["portefeuille"].get("suivre_aussi", [])] + [("changes", "usd")]),
        "themes": etat(grp("themes") + [("matieres", "cuivre_usd")]),
        "crypto": etat(grp("crypto") + grp("bitcoin")),
        "portefeuille": etat([("etf", p_["isin"]) for p_ in cfg["portefeuille"]["poches"]] + [("changes", "usd")]),
        "classement": etat(grp("taux10")),
    }
    return out


def page_zone(ctx: Contexte, z: dict, sg: dict) -> dict:
    cle = z["cle"]
    gs = []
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
    eq, oor, lpu = ctx.s("bourses", cle), ctx.s("matieres", "or_usd"), ctx.local_par_usd(z["devise"])
    if eq is not None and oor is not None and lpu is not None:
        or_loc = (mensuel(oor) * mensuel(lpu).reindex(mensuel(oor).index, method="ffill")).dropna()
        r = (mensuel(eq) / or_loc.reindex(mensuel(eq).index, method="ffill")).dropna()
        if len(r) > bb["moyenne_longue_mois"]:
            gs.append(ratio_moyennes(f"{cle}_bourse_or", "La bourse en onces d'or", r, bb["moyenne_courte_mois"],
                                     bb["moyenne_longue_mois"], ctx, [("bourses", cle), ("matieres", "or_usd")],
                                     lecture="la création de richesse réelle, mesurée avec un étalon que la dette ne peut pas déprécier : "
                                             "sous sa moyenne sur 7 ans, la hausse en monnaie n'est qu'une illusion monétaire",
                                     note_calcul="indice boursier ÷ prix de l'once d'or, tous deux en monnaie locale"))
    ob = obligations(ctx, cle)
    if eq is not None and ob is not None:
        r = (mensuel(eq) / mensuel(ob)).dropna()
        if len(r) > bb["moyenne_longue_mois"]:
            gs.append(ratio_moyennes(f"{cle}_actions_oblig", "Actions ÷ obligations d'État", r, bb["moyenne_courte_mois"],
                                     bb["moyenne_longue_mois"], ctx, [("bourses", cle), ctx.cle_oblig(cle)],
                                     lecture="au plus haut : les investisseurs fuient la dette de l'État ; au plus bas, loin sous sa moyenne "
                                             "sur 7 ans : actions historiquement bon marché face aux obligations, opportunité de long terme",
                                     note_calcul="indice boursier (hors dividendes) ÷ indice obligataire d'État coupons réinvestis, en monnaie locale"))
    regime = REGIMES[int(sg["regimes"].iloc[-1])] if "regimes" in sg else None
    return {"cle": cle, "nom": z["nom"], "couleur": z["couleur"], "regime": regime, "quadrant": None,
            "sans_boussole": z.get("pourquoi") if "regimes" not in sg else None,
            "graphiques": emplacements(ctx, z, gs)}


# --- disposition identique pour tous les pays ------------------------------------------------------
# (suffixe, titre, séries nécessaires) : toujours dans cet ordre ; une case vide dit pourquoi.
EMPLACEMENTS = [
    ("rcroiss", "Règle croissance : actions ÷ énergie", [("bourses",), ("changes",)]),
    ("rinfl", "Règle inflation : or ÷ obligations", [("taux10", "oblig_indice"), ("changes",)]),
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


# importé en dernier : sante.py utilise les fonctions de ce module
from .sante import bilan_sante, sante_tableau  # noqa: E402
