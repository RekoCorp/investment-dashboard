"""Données simulées : pour tester la page sans réseau. La page affiche alors un bandeau « données simulées »."""
from __future__ import annotations

import numpy as np
import pandas as pd

NIVEAUX = {
    "matieres": {"brent_usd": (25, 0.35, 0.03), "wti_usd": (23, 0.37, 0.03), "or_usd": (285, 0.16, 0.09),
                 "cuivre_usd": (0.85, 0.25, 0.05)},
    "changes": {"usd": (1.0, 0.08, 0), "jpy": (110, 0.10, 0.01), "cny": (8.2, 0.07, -0.005), "krw": (1150, 0.10, 0.004), "aud": (1.6, 0.10, -0.002),
                "inr": (45, 0.08, 0.035), "gbp": (0.62, 0.07, 0.01), "cad": (1.4, 0.07, 0.0), "brl": (2.0, 0.15, 0.04), "mxn": (9, 0.12, 0.03),
                "idr": (9000, 0.10, 0.03), "thb": (40, 0.07, -0.005), "myr": (3.6, 0.08, 0.01), "php": (48, 0.08, 0.01),
                "vnd": (17000, 0.06, 0.025), "bdt": (60, 0.06, 0.03), "rub": (25, 0.18, 0.06),
                "chf": (1.55, 0.06, -0.02), "twd": (32, 0.07, 0.0),
                "nok": (8.2, 0.08, 0.01), "sek": (9.0, 0.08, 0.008), "dkk": (7.45, 0.005, 0.0)},
    "bourses": {"jp": (18000, 0.21, 0.03), "cn": (1300, 0.26, 0.05), "hk": (16000, 0.23, 0.02),
                "kr": (900, 0.24, 0.05), "tw": (8000, 0.22, 0.06), "au": (3100, 0.15, 0.04),
                "in": (1500, 0.21, 0.11), "us": (1400, 0.17, 0.07), "ez": (4800, 0.20, 0.0),
                "fr": (5900, 0.20, 0.01), "de": (6900, 0.22, 0.04), "gb": (6200, 0.16, 0.01),
                "ch": (7500, 0.16, 0.02), "ca": (8400, 0.15, 0.04), "br": (17000, 0.28, 0.09),
                "it": (30000, 0.22, 0.0), "ru": (300, 0.32, 0.08), "mx": (6000, 0.22, 0.08), "id": (400, 0.24, 0.10),
                "th": (300, 0.22, 0.05), "my": (700, 0.17, 0.03), "ph": (1500, 0.22, 0.06), "vn": (20, 0.30, 0.02), "es": (9000, 0.22, 0.01),
                "no": (250, 0.20, 0.06), "se": (900, 0.19, 0.05), "fi": (3500, 0.21, 0.02), "dk": (300, 0.17, 0.08)},
}
TAUX = {"us": (6.0, 4.2), "jp": (1.7, 1.6), "kr": (8.0, 3.0), "au": (6.5, 4.4), "in": (11.0, 6.6), "ez": (5.5, 3.0),
        "fr": (5.4, 3.4), "de": (5.2, 2.7), "gb": (5.3, 4.5), "ch": (3.8, 0.4), "ca": (6.0, 3.3), "cn": (3.5, 1.7), "br": (12.0, 13.5),
        "it": (5.6, 3.5), "es": (5.5, 3.3), "tw": (2.5, 1.5), "mx": (9.0, 9.2), "id": (12.0, 6.6), "th": (5.0, 1.9), "my": (4.5, 3.4), "ph": (8.0, 6.3),
        "vn": (8.0, 3.2), "bd": (9.0, 12.0), "ru": (9.0, 14.0),
        "no": (5.5, 3.9), "se": (5.0, 2.6), "fi": (5.3, 3.1), "dk": (5.0, 2.5)}
COURT = {"us": (5.8, 3.9), "ez": (3.5, 2.0), "jp": (0.1, 0.7), "kr": (5.0, 2.6), "au": (5.5, 3.6), "in": (8.0, 5.8),
         "cn": (2.5, 1.6), "gb": (5.0, 3.9), "ca": (5.0, 2.4), "ch": (2.0, 0.2), "tw": (2.0, 2.0),
         "mx": (7.0, 7.5), "br": (11.0, 14.0), "id": (8.0, 5.5), "th": (2.5, 1.5), "my": (3.0, 2.75), "ph": (6.0, 5.0), "ru": (8.0, 16.5),
         "no": (5.5, 4.2), "se": (3.5, 2.0), "dk": (3.5, 2.0)}
BIGMAC = {"jp": -55, "cn": -45, "hk": -54, "kr": -46, "tw": -66, "au": -16, "in": -65, "us": -12, "ca": -18,
          "br": -34, "gb": 5, "mx": -30, "id": -50, "de": 12, "fr": 12, "it": 12, "es": 12, "ch": 40, "th": -40, "my": -60, "ph": -45, "vn": -50,
          "no": 15, "se": 2, "fi": 12, "dk": 8}
INFL = {"us": 2.6, "ez": 2.0, "jp": 0.4, "kr": 2.6, "au": 2.8, "cn": 1.8, "in": 5.5, "fr": 1.8, "de": 2.0, "gb": 2.8,
        "ca": 2.3, "br": 6.0, "it": 2.0, "es": 2.4, "ch": 0.4, "tw": 1.8, "mx": 4.5, "id": 5.0, "th": 1.8, "my": 2.0,
        "ph": 4.0, "vn": 5.0, "bd": 7.0, "ru": 8.0, "no": 3.0, "se": 1.5, "fi": 1.8, "dk": 1.9}


def _jours(debut, fin):
    return pd.bdate_range(debut, fin)


def _marche(rng, idx, s0, vol, drift, par_an):
    n = len(idx)
    r = rng.normal(drift / par_an - vol**2 / (2 * par_an), vol / np.sqrt(par_an), n)
    cyc = 0.6 * vol * np.sin(np.linspace(0, 6 * np.pi, n) + rng.uniform(0, 6)) / np.sqrt(par_an) * 3
    return pd.Series(s0 * np.exp(np.cumsum(r) + cyc - cyc[0]), index=idx)


def _ou(rng, idx, x0, cible, vitesse, vol, cible_fin=None):
    x, out = x0, []
    cibles = np.linspace(cible, cible_fin if cible_fin is not None else cible, len(idx))
    for c in cibles:
        x += vitesse * (c - x) + rng.normal(0, vol)
        out.append(x)
    return pd.Series(out, index=idx)


FIN = {"brent_usd": 72, "wti_usd": 68, "or_usd": 3900, "cuivre_usd": 4.6, "usd": 1.08,
       "jpy": 163, "cny": 7.8, "hkd": 8.4, "krw": 1520, "twd": 34, "aud": 1.66, "inr": 93, "gbp": 0.86,
       "cad": 1.58, "brl": 6.2, "mxn": 20.5, "idr": 18500,
       "thb": 37, "myr": 4.8, "php": 64, "vnd": 28500, "bdt": 132, "rub": 92, "chf": 0.94,
       "nok": 11.7, "sek": 11.0, "dkk": 7.46}
# bilan de santé (démonstration) : (niveau, amplitude) par pays ; "_" = valeur par défaut
FMI_DEMO = {
    "recettes": {"_": (33, 0.8), "fr": (51, 0.8), "it": (47, 0.8), "de": (47, 0.8), "gb": (39, 0.8), "jp": (37, 0.8), "us": (30, 0.8),
                 "cn": (26, 0.8), "in": (19, 0.8), "br": (40, 0.8), "mx": (24, 0.8), "kr": (24, 0.8)},
    "depenses": {"_": (35, 1.0), "fr": (57, 1.0), "it": (54, 1.0), "de": (49, 1.0), "gb": (45, 1.0), "jp": (42, 1.0), "us": (38, 1.0),
                 "cn": (33, 1.0), "in": (28, 1.0), "br": (46, 1.0), "mx": (27, 1.0), "kr": (25, 1.0)},
    "primaire": {"_": (-1.0, 1.0), "us": (-3.8, 1.0), "fr": (-3.0, 0.8), "it": (0.5, 1.0), "jp": (-2.5, 1.2), "de": (-1.0, 0.8),
                 "gb": (-1.8, 1.0), "br": (-1.0, 1.0), "in": (-2.5, 1.0), "cn": (-6.0, 1.0)},
    "croissance": {"_": (3.5, 1.5), "us": (2.2, 1.5), "jp": (0.8, 1.2), "de": (0.6, 1.5), "fr": (1.0, 1.2), "it": (0.7, 1.3), "gb": (1.2, 1.4),
                   "ca": (1.6, 1.4), "au": (2.2, 1.0), "kr": (2.3, 1.2), "cn": (5.0, 1.5), "in": (6.5, 1.5), "id": (5.0, 1.0), "vn": (6.2, 1.5),
                   "bd": (6.0, 1.2), "ph": (5.8, 1.5), "br": (2.0, 2.0), "mx": (1.5, 2.0), "ru": (1.5, 2.0), "th": (2.5, 1.5), "my": (4.5, 1.5)},
    "chomage": {"_": (4.5, 0.8), "fr": (7.4, 0.6), "it": (7.2, 1.5), "br": (7.5, 2.0), "de": (3.4, 0.4), "jp": (2.6, 0.3), "us": (4.1, 1.0),
                "ca": (6.3, 0.8), "gb": (4.4, 0.6), "kr": (3.0, 0.4), "au": (4.0, 0.6), "in": (7.8, 0.8), "ph": (4.3, 1.0), "th": (1.0, 0.3)},
    "dette": {"_": (50, 0), "jp": (235, 0), "us": (121, 0), "it": (137, 0), "fr": (114, 0), "gb": (102, 0), "ca": (108, 0), "de": (63, 0),
              "au": (51, 0), "kr": (54, 0), "cn": (96, 0), "in": (82, 0), "br": (90, 0), "mx": (58, 0), "id": (40, 0), "th": (63, 0),
              "my": (68, 0), "ph": (60, 0), "vn": (34, 0), "bd": (40, 0), "ru": (20, 0)},
    "solde": {"_": (-3.0, 1.0), "us": (-7.0, 1.0), "fr": (-5.4, 1.0), "it": (-3.6, 1.2), "jp": (-3.0, 1.5), "gb": (-4.5, 1.2), "de": (-2.2, 1.0),
              "cn": (-7.0, 1.0), "in": (-7.5, 1.0), "br": (-8.0, 1.0), "kr": (-1.0, 1.0), "ru": (-1.8, 1.0)},
    "courant": {"_": (0.5, 1.5), "us": (-3.5, 0.8), "gb": (-3.0, 1.0), "de": (6.0, 1.0), "jp": (4.0, 1.0), "cn": (1.8, 0.8), "kr": (4.5, 1.0),
                "fr": (-0.5, 0.6), "it": (1.0, 0.6), "au": (-1.5, 1.0), "in": (-1.2, 0.6), "br": (-2.8, 0.8), "mx": (-0.8, 0.6), "ru": (3.0, 2.0),
                "id": (-0.8, 0.8), "th": (2.0, 2.0), "my": (2.0, 1.0), "ph": (-3.5, 1.0), "vn": (4.0, 2.0), "bd": (-1.5, 1.0), "ca": (-0.8, 0.6)},
    "inflation": {"_": (3.0, 1.0)},
}
FIN_BOURSES = {"jp": 41000, "cn": 3950, "hk": 21500, "kr": 2700, "tw": 23000, "au": 8300, "in": 25000, "us": 6100,
               "ez": 5200, "fr": 7900, "de": 23500, "gb": 9300, "ca": 26500, "br": 158000,
               "it": 42000, "ru": 2700, "mx": 61000, "id": 7100, "th": 1300, "my": 1620, "ph": 6200, "vn": 16, "ch": 12500, "es": 16500,
               "no": 1650, "se": 2700, "fi": 12000, "dk": 1900}


def generer(cfg: dict, fin: pd.Timestamp | None = None, graine: int = 7) -> tuple[dict, list]:
    rng = np.random.default_rng(graine)
    fin = fin or pd.Timestamp.today().normalize() - pd.Timedelta(days=1)
    debut = str(cfg["reglages"]["historique_debut"])
    jd, mois = _jours(debut, fin), pd.date_range(debut, fin, freq="MS")
    trim = pd.date_range(debut, fin, freq="QS")
    donnees, etats = {}, []
    for groupe, items in cfg["series"].items():
        for cle, defn in items.items():
            f = defn.get("frequence", "D")
            if (groupe, cle) in (("matieres", "brent_mensuel"), ("matieres", "wti_mensuel")):   # moyennes mensuelles depuis 1987
                m87 = pd.date_range("1987-01-31", fin, freq="ME")
                s = pd.Series(np.exp(np.cumsum(rng.normal(0.003, 0.08, len(m87)))), index=m87)
                s = s / s.iloc[-1] * FIN["brent_usd" if cle == "brent_mensuel" else "wti_usd"]
            elif groupe == "comparaison":
                dj = pd.bdate_range(debut, fin)
                s = pd.Series(100 * np.exp(np.cumsum(rng.normal(0.0003, 0.011, len(dj)))), index=dj)
            elif groupe == "prix_indice":
                m99 = pd.date_range("1999-01-01", fin, freq="MS")
                s = pd.Series(80 * np.exp(np.arange(len(m99)) * 0.0016), index=m99)
            elif (groupe, cle) == ("cycle_us", "prix_conso"):
                m87 = pd.date_range("1987-01-31", fin, freq="ME")
                s = pd.Series(110 * np.exp(np.arange(len(m87)) * 0.0022), index=m87)
            elif groupe in NIVEAUX:
                s0, vol, dr = NIVEAUX[groupe][cle]
                s = _marche(rng, jd, s0, vol, dr, 252)
                cible = FIN_BOURSES[cle] if groupe == "bourses" else FIN[cle]
                s = s / s.iloc[-1] * cible
            elif groupe == "taux10":
                idx = jd if f == "D" else mois
                a, b = TAUX[cle]
                s = _ou(rng, idx, a, a, 0.02 if f == "M" else 0.001, 0.18 if f == "M" else 0.04, b).clip(lower=-0.3)
            elif groupe == "inflation":
                idx = trim if f == "Q" else mois
                c = INFL[cle]
                s = _ou(rng, idx, c, c, 0.08, 0.35)
                s[s.index >= "2021-06-01"] += np.clip(np.linspace(0, 5, (s.index >= "2021-06-01").sum()), 0, 5) * \
                    np.exp(-np.linspace(0, 3, (s.index >= "2021-06-01").sum()))
            elif groupe == "bm_dependance":
                idx = pd.date_range(debut, f"{fin.year - 1}-01-01", freq="YS")
                b = {"jp": 71, "fr": 62, "it": 57, "de": 56, "gb": 57, "us": 54, "ca": 52, "au": 53, "kr": 41, "cn": 44,
                     "in": 47, "br": 44, "mx": 48}.get(cle, 50)
                s = pd.Series(np.linspace(b - 7, b, len(idx)), index=idx)
            elif groupe == "bitcoin" and cle == "hauteur":
                s = pd.Series([980_000.0], index=[fin])
            elif groupe == "bitcoin":
                idx = pd.date_range("2014-01-01", fin, freq="D")
                s = {"mvrv": pd.Series(1.6 + 0.8 * np.sin(np.linspace(0, 8, len(idx))), index=idx),
                     "tech_us": pd.Series(40 * np.exp(np.cumsum(rng.normal(0.0006, 0.013, len(idx)))), index=idx)}[cle]
            elif groupe == "fmi_population":
                idx = pd.date_range(debut, f"{fin.year - 1}-01-01", freq="YS")
                s = pd.Series(60 * np.exp(np.cumsum(rng.normal(0.002, 0.002, len(idx)))), index=idx)
            elif groupe == "credit":
                s = _ou(rng, trim[:-2], {"cn": 8, "fr": 2, "jp": -5}.get(cle, 0), 8, 0.1, 1.5)
            elif groupe == "hongkong":
                s = pd.Series((2.5e6 if cle == "depots_usd" else 1.6e7) * np.exp(np.cumsum(rng.normal(0.004, 0.01, len(mois)))), index=mois)
            elif groupe == "energie":
                idx = pd.date_range(debut, f"{fin.year - 2}-01-01", freq="YS")
                b = {"jp": 15, "fr": 52, "it": 24, "de": 32, "gb": 60, "us": 105, "ca": 175, "au": 310, "kr": 17, "cn": 82,
                     "in": 60, "br": 108, "mx": 78}.get(cle, 60)
                s = pd.Series(b + rng.normal(0, 2, len(idx)), index=idx)
            elif groupe == "styles":
                s = _marche(rng, jd, 30 if cle == "efficacite" else 60, 0.22, 0.12 if cle == "efficacite" else 0.04, 252)
            elif groupe == "zone_euro":
                s = _ou(rng, mois, 5, 3, 0.05, 0.4) if cle == "m3" else pd.Series(1.2e6 * np.exp(np.cumsum(rng.normal(0.0012, 0.004, len(jd)))), index=jd)
            elif cle == "pib_nominal":
                s = pd.Series(10500 * np.exp(np.cumsum(rng.normal(0.011, 0.006, len(trim[:-1]))) ), index=trim[:-1])
            elif cle == "capi_actions":
                s = pd.Series(1.2e7 * np.exp(np.cumsum(rng.normal(0.02, 0.07, len(trim[:-1])))), index=trim[:-1])
            elif cle == "bilan_fed":
                s = pd.Series(7e5 * np.exp(np.cumsum(rng.normal(0.0004, 0.002, len(jd)))), index=jd)
            elif groupe.startswith("bm_"):
                idx = pd.date_range(debut, f"{fin.year - 1}-01-01", freq="YS")
                base = {"de": 0.6, "fr": 0.2, "it": 0.5, "us": 0.0, "gb": 0.4, "jp": 1.0, "ca": 0.9, "au": 0.9, "kr": 0.6,
                        "cn": -0.3, "in": -0.6, "br": -0.4, "mx": -0.7}.get(cle, 0.0)
                s = pd.Series(base + rng.normal(0, 0.1, len(idx)), index=idx)
            elif groupe.startswith("fmi_"):
                ind = groupe[4:]
                idx = pd.date_range(debut, f"{fin.year - 1}-01-01", freq="YS")
                c, d = FMI_DEMO[ind].get(cle, FMI_DEMO[ind]["_"])
                s = pd.Series(c + d * np.sin(np.arange(len(idx)) / 2.5) + rng.normal(0, abs(d) * 0.3 + 0.2, len(idx)), index=idx)
                if ind == "dette":
                    s = pd.Series(np.linspace(c * 0.7, c, len(idx)) + rng.normal(0, 1.5, len(idx)), index=idx)
            elif groupe == "france":
                if cle == "dette_pib":
                    idx = pd.date_range(debut, fin - pd.Timedelta(days=170), freq="QS")
                    s = pd.Series(np.linspace(58, 116, len(idx)) + rng.normal(0, 0.8, len(idx)), index=idx)
                elif cle == "solde_pib":
                    idx = pd.date_range(debut, fin - pd.Timedelta(days=330), freq="YS")
                    s = pd.Series(-3.2 + rng.normal(0, 0.7, len(idx)), index=idx)
                    s.iloc[-6] = -8.9
                    s.iloc[-1] = -5.4
                elif cle == "interets_pib":
                    idx = pd.date_range(debut, fin - pd.Timedelta(days=330), freq="YS")
                    s = pd.Series(np.r_[np.linspace(3.0, 1.4, len(idx) - 4), [1.6, 1.9, 2.1, 2.4]], index=idx)
                else:
                    s = pd.Series(np.select([jd < "2014-06-01", jd < "2022-07-27", jd < "2024-06-12", jd < "2025-06-11"],
                                            [1.0, -0.4, 4.0, 2.5], 2.0), index=jd)
            elif groupe == "taux3m":
                a, b = COURT[cle]
                s = _ou(rng, mois, a, a, 0.03, 0.12, b).clip(lower=-0.8)
            elif groupe == "bigmac":
                idx = pd.date_range(debut, fin, freq="6MS")
                s = _ou(rng, idx, BIGMAC[cle], BIGMAC[cle], 0.3, 4)
            elif groupe == "avance":
                s = _ou(rng, mois, 100, 100, 0.05, 0.45)
            elif cle == "fed":
                s = pd.Series(np.select([jd < "2008-12-16", jd < "2015-12-16", jd < "2022-03-16", jd < "2024-09-18"], [3.5, 0.1, 1.0, 5.3], 3.9), index=jd)
            elif cle == "inflation_anticipee":
                s = _ou(rng, jd, 2.2, 2.3, 0.01, 0.03)
            elif cle == "taux_reel":
                s = _ou(rng, jd, 2.5, 1.8, 0.002, 0.04)
            elif cle == "m2":
                s = pd.Series(4600 * np.exp(np.cumsum(rng.normal(0.0052, 0.004, len(mois)))), index=mois)
            elif groupe == "themes":
                dj = jd[jd >= "2012-01-01"]
                s = _marche(rng, dj, 20, 0.32, 0.09, 252)
            elif cle == "recession":
                s = pd.Series(((mois >= "2001-03-01") & (mois < "2001-12-01")) | ((mois >= "2008-01-01") & (mois < "2009-07-01"))
                              | ((mois >= "2020-03-01") & (mois < "2020-05-01")), index=mois).astype(float)
            elif groupe == "crypto" and cle == "capi_totale":
                dj = pd.date_range(fin - pd.Timedelta(days=20), fin, freq="D")
                s = pd.Series(3.2e12 * np.exp(np.cumsum(rng.normal(0, 0.02, len(dj)))), index=dj)
            elif groupe == "crypto":
                dj = pd.date_range(debut, fin, freq="D")
                dep = {"btc": "2014-01-01", "eth": "2016-03-01", "sol": "2020-06-01"}[cle]
                dj = dj[dj >= dep]
                fin_val = {"btc": 98000, "eth": 3600, "sol": 190}[cle]
                s = _marche(rng, dj, 1, 0.75, 0.6, 365)
                s = s / s.iloc[-1] * fin_val
            elif groupe == "oblig_indice":
                s = _marche(rng, jd, 100, 0.06, 0.07, 252)
            elif groupe == "immobilier":
                idx = pd.date_range(debut, fin - pd.Timedelta(days=200), freq="QS")
                s = pd.Series(70 * np.exp(np.cumsum(rng.normal(0.008, 0.012, len(idx)))), index=idx)
            elif cle == "vix":
                s = _ou(rng, jd, 18, 17, 0.03, 1.6).clip(lower=9)
            elif cle == "courbe_10_2":
                s = _ou(rng, jd, 1.5, 1.0, 0.002, 0.04)
            else:
                s = _ou(rng, mois, 4.5, 5.5, 0.05, 0.15)
            if (groupe, cle) == ("inflation", "cn"):
                s = s[s.index <= "2025-04-01"]  # simule une série arrêtée : la règle de sécurité doit la retirer
            donnees[(groupe, cle)] = s.astype(float)
            src = defn["sources"][0]
            from .sources import libelle
            etats.append({"groupe": groupe, "cle": cle, "nom": defn.get("nom", cle), "frequence": f,
                          "approximation": defn.get("approximation"), "messages": [], "source": libelle(src),
                          "secours": False, "cache": False, "infos": [],
                          "fraicheur_jours": defn.get("fraicheur_jours"), "masquer_jours": defn.get("masquer_jours"),
                          "escalier": str(defn.get("escalier")).lower() in ("oui", "true"), "variation": defn.get("variation")})
    devises = ["USD", "EUR", "USD", "EUR"]
    params = [(30, 0.15, 0.10), (20, 0.24, 0.06), (40, 0.18, 0.05), (110, 0.09, -0.01)]
    for p, dev, (s0, vol, dr) in zip(cfg["portefeuille"]["poches"], devises, params):
        s = _marche(rng, jd, s0, vol, dr, 252)
        donnees[("etf", p["isin"])] = s
        etats.append({"groupe": "etf", "cle": p["isin"], "nom": p["nom"], "frequence": "D", "approximation": None,
                      "messages": [], "source": f"Yahoo (simulé, {dev})", "devise": dev, "secours": False,
                      "cache": False})
    return donnees, etats
