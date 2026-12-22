"""Récupération de toutes les séries, avec secours, recoupement et réutilisation de la dernière donnée valide."""
from __future__ import annotations

import json
from datetime import datetime, timezone
from pathlib import Path

import numpy as np
import pandas as pd
import yaml

from . import sources as S

RACINE = Path(__file__).resolve().parents[2]
CONFIG = RACINE / "config"
DATA = RACINE / "data"
CACHE = DATA / "cache"


def charger_config() -> dict:
    lire = lambda n: yaml.safe_load((CONFIG / n).read_text(encoding="utf-8"))
    cfg = {
        "series": lire("series.yaml"),
        "zones": lire("zones.yaml"),
        "portefeuille": lire("portefeuille.yaml"),
        "reglages": lire("reglages.yaml"),
        "sante": lire("sante.yaml"),
        "regles": lire("regles.yaml") if (CONFIG / "regles.yaml").exists() else {"regles": []},
    }
    # séries annuelles du FMI pour le bilan de santé : une par indicateur et par pays (groupes fmi_*)
    for nom, code in cfg["sante"]["fmi"].items():
        cfg["series"][f"fmi_{nom}"] = {
            z["cle"]: {"nom": f"{({'population': 'Population', 'recettes': 'Recettes publiques'}.get(nom) or cfg['sante']['indicateurs'][nom]['nom'])} {z['nom']} (FMI)", "frequence": "A", "publication": "chaque année (chiffres du FMI révisés en avril et en octobre)",
                       # secours : l'API SDMX du FMI, dans imf_weo. La copie DBnomics (testée le 19/12/2026) est une
                       # édition ancienne (Japon : solde public 4 fois plus élevé, population en millions) : écartée.
                       "sources": [{"type": "imf_weo", "indicateur": code, "pays": z["iso3"]}]}
            for r in cfg["zones"]["regions"] for z in r["zones"] if z.get("iso3") and nom not in (z.get("fmi_sans") or [])}
    # indicateurs annuels de la Banque mondiale (groupes bm_*), même principe
    # la Banque mondiale ne publie pas tous les territoires (ex. Taïwan) : une zone peut s'en exclure (banque_mondiale: non)
    bm = lambda z: z.get("iso3") and z.get("banque_mondiale", True) not in (False, "non")
    tous = ";".join(z["iso3"] for r in cfg["zones"]["regions"] for z in r["zones"] if bm(z))
    libelles: dict = {}
    publications = {"stabilite": "chaque année (indicateurs de gouvernance publiés vers septembre)",
                    "dependance": "chaque année (démographie de l'ONU reprise par la Banque mondiale, vers juillet)"}
    for nom, code in (cfg["sante"].get("banque_mondiale") or {}).items():
        spec = code if isinstance(code, dict) else {"code": code}
        code = spec["code"]
        lib = libelles.get(nom) or spec.get("nom") or cfg["sante"]["indicateurs"][nom]["nom"]
        cfg["series"][f"bm_{nom}"] = {
            z["cle"]: {"nom": f"{lib} {z['nom']} (Banque mondiale)", "frequence": spec.get("frequence", "A"),
                       "publication": spec.get("publication") or publications.get(nom, "chaque année"),
                       # donnée annuelle publiée 6 à 18 mois après la fin de l'année : jugée sur ce calendrier
                       "fraicheur_jours": spec.get("fraicheur_jours", 1000), "masquer_jours": spec.get("masquer_jours", 1200),
                       "sources": [{"type": "banque_mondiale", "indicateur": code, "pays": z["iso3"], "groupe": tous, **({"source_bm": spec["source"]} if spec.get("source") else {})}]
                                  # secours : la même base de la Banque mondiale, recopiée chaque jour par DBnomics
                                  + ([] if code.endswith(".EST") else [{"type": "dbnomics", "fournisseur": "WB",
                                                                        "jeu": "PSD" if spec.get("source") == 20 else "WDI",
                                                                        "serie": f"{spec.get('frequence', 'A')}-{code}-{z['iso3']}"}])}
            for r in cfg["zones"]["regions"] for z in r["zones"] if bm(z)}
    # excès de crédit privé (BRI), même jeu de pays
    cfg["series"]["credit"] = {
        z["cle"]: {"nom": f"Écart du crédit privé à sa tendance {z['nom']}", "unite": "pt PIB", "frequence": "Q",
                   "publication": "chaque trimestre, environ 6 mois après sa fin (BRI)",
                   "sources": [{"type": "bis_credit", "pays": z["cle"].upper()}, {"type": "bis_credit_dbnomics", "pays": z["cle"].upper()}]}
        for r in cfg["zones"]["regions"] for z in r["zones"] if z.get("iso3") and z.get("bri_credit", True) not in (False, "non")}
    # autosuffisance énergétique (Energy Institute via Our World in Data), deux adresses de la même publication
    cfg["series"]["energie"] = {
        z["cle"]: {"nom": f"Autosuffisance énergétique {z['nom']}", "unite": "%", "frequence": "A",
                   "publication": "chaque année (Statistical Review of World Energy, publiée vers juin, reprise ensuite par Our World in Data)",
                   "fraicheur_jours": 1100, "masquer_jours": 1300,
                   "sources": [{"type": "owid_energie", "iso3": z["iso3"], "url": 0}, {"type": "owid_energie", "iso3": z["iso3"], "url": 1}]}
        for r in cfg["zones"]["regions"] for z in r["zones"] if z.get("iso3")}
    # suivi du portefeuille : ETF de comparaison et indice des prix du pays choisi (générés depuis portefeuille.yaml)
    pf = cfg["portefeuille"]
    cfg["series"]["comparaison"] = {
        _cle_ticker(c["ticker"]): {"nom": c["nom"], "frequence": "D", "devise": c.get("devise", "EUR"),
                                   "publication": "chaque jour ouvré (cours de clôture, dividendes réinvestis)",
                                   "completer_recent": True,     # Yahoo en retard : derniers jours repris de CNBC
                                   "sources": [{"type": "yahoo", "ticker": c["ticker"], "ajuste": True}]
                                   + ([{"type": "cnbc", "symbole": c["cnbc"]}] if c.get("cnbc") else [])}
        for c in pf.get("comparaison") or []}
    zp = next((z for r in cfg["zones"]["regions"] for z in r["zones"] if z["cle"] == pf.get("inflation_pays", "fr")), None)
    if zp and zp.get("iso3"):
        i3 = zp["iso3"]
        eurostat = [] if zp.get("devise") != "eur" and zp["cle"] != "ch" else [   # pays européens : Eurostat d'abord
            {"type": "eurostat", "geo": zp["cle"].upper(), "dataset": "prc_hicp_minr", "filtres": {"coicop18": "TOTAL", "unit": u}}
            for u in ("I25", "I15")] + [
            {"type": "eurostat", "geo": zp["cle"].upper(), "dataset": "prc_hicp_minr",
             "filtres": {"coicop18": "TOTAL", "unit": "RCH_M"}, "chainer_mensuel": True}]
        usa = [{"type": "fred", "id": "CPIAUCSL"}, {"type": "bls", "serie": "CUUR0000SA0"}] if zp["cle"] == "us" else []
        cfg["series"]["prix_indice"] = {zp["cle"]: {
            "nom": f"Indice des prix à la consommation {zp['nom']}", "unite": "indice", "frequence": "M", "debut": "1999-01-01",
            "publication": "chaque mois, vers le milieu du mois suivant (Eurostat pour les pays européens, sinon institut national ou OCDE)",
            # l'OCDE ne publie plus certains pays dans ce jeu (France et Suisse arrêtées en 12/2025, vérifié le 22/12/2026)
            "sources": eurostat + usa + [{"type": "oecd", "dataflow": "OECD.SDD.TPS,DSD_PRICES@DF_PRICES_ALL", "cle": f"{i3}.M.N.CPI.IX._T.N._Z"},
                        {"type": "dbnomics", "fournisseur": "OECD", "jeu": "DSD_PRICES@DF_PRICES_ALL", "serie": f"{i3}.M.N.CPI.IX._T.N._Z"},
                        {"type": "fred", "id": f"{i3}CPIALLMINMEI"}]}}
    return cfg


def _cle_ticker(t: str) -> str:
    return "".join(ch for ch in str(t).lower() if ch.isalnum())


def _oui(v) -> bool:
    return v is True or str(v).lower() in ("oui", "true", "yes", "1")


def _chemin(groupe: str, cle: str) -> Path:
    return CACHE / f"{groupe}__{cle}.csv"


def sauver(groupe: str, cle: str, s: pd.Series) -> None:
    CACHE.mkdir(parents=True, exist_ok=True)
    s.rename("valeur").to_frame().to_csv(_chemin(groupe, cle), index_label="date")


def lire(groupe: str, cle: str) -> pd.Series | None:
    p = _chemin(groupe, cle)
    if not p.exists():
        return None
    df = pd.read_csv(p, parse_dates=["date"], index_col="date")
    return df["valeur"].astype(float) if not df.empty else None


def _appliquer(src: dict, s: pd.Series) -> pd.Series:
    if "echelle" in src:
        s = s * float(src["echelle"])
    if _oui(src.get("glissement_annuel")):
        s = (s / s.shift(12) - 1) * 100
        s = s.dropna()
    if _oui(src.get("chainer_mensuel")):
        # variations mensuelles en % → indice (base 100 au premier mois) ; seul le rapport entre deux mois sert
        s = 100 * (1 + s.sort_index() / 100).cumprod()
    return s


def _ecart_median(a: pd.Series, b: pd.Series) -> float | None:
    j = pd.concat([a, b], axis=1, sort=True, join="inner").dropna().tail(60)
    if len(j) < 10:
        return None
    return float(np.median(np.abs(j.iloc[:, 0] / j.iloc[:, 1] - 1)))


def completer_recent(s: pd.Series, r: pd.Series, nom: str) -> tuple[pd.Series, str | None]:
    """La source principale a répondu mais s'arrête quelques jours trop tôt (ex. Yahoo et les ETF européens, figés
    du 18 au 22/12/2026) : on ajoute les jours manquants d'une seconde source, ramenés au niveau de la première.
    Seulement si les deux évoluent ensemble sur les 20 derniers jours communs (rapport stable à 0,5 % près) :
    sinon ce n'est pas le même produit, et on n'ajoute rien."""
    if r is None or not len(r) or not len(s) or r.index[-1] <= s.index[-1]:
        return s, None
    commun = pd.concat([s, r], axis=1, join="inner").dropna().tail(20)
    if len(commun) < 10:
        return s, None
    q = commun.iloc[:, 0] / commun.iloc[:, 1]
    if float(q.std() / q.mean()) > 0.005:
        return s, f"{nom} : jours récents non repris (évolution différente de la source principale)"
    neuf = r[r.index > s.index[-1]] * float(q.iloc[-5:].median())
    return pd.concat([s, neuf]), f"jours du {neuf.index[0]:%d/%m} au {neuf.index[-1]:%d/%m/%Y} complétés par {nom} (source principale en retard)"


def recuperer_serie(groupe: str, cle: str, defn: dict, debut: str, tolerance: float,
                    fraicheur: dict | None = None) -> tuple[pd.Series | None, dict]:
    """fraicheur : jours au-delà desquels une source « en retard » cède la place à la suivante (par fréquence)."""
    etat = {"groupe": groupe, "cle": cle, "nom": defn.get("nom", cle), "frequence": defn.get("frequence", "D"),
            "approximation": defn.get("approximation"), "publication": defn.get("publication"), "messages": [], "infos": [], "source": None, "secours": False,
            "cache": False, "fraicheur_jours": defn.get("fraicheur_jours"), "masquer_jours": defn.get("masquer_jours"),
            "escalier": _oui(defn.get("escalier")), "variation": defn.get("variation")}
    resultats = []
    for i, src in enumerate(defn.get("sources", [])):
        f = S.SOURCES.get(src["type"])
        if f is None:
            etat["messages"].append(f"type de source inconnu : {src['type']}")
            continue
        try:
            params = {k: v for k, v in src.items() if k not in ("type", "echelle", "glissement_annuel", "chainer_mensuel")}
            s = _appliquer(src, f(debut=debut, **params))
            seuil = defn.get("fraicheur_jours") or (fraicheur or {}).get(etat["frequence"])
            age = (pd.Timestamp.today().normalize() - s.index[-1]).days if len(s) else 10 ** 6
            en_retard = seuil is not None and age > int(seuil) and not _oui(defn.get("escalier"))
            resultats.append((i, src, s))
            if en_retard and i < len(defn.get("sources", [])) - 1:
                etat["infos"].append(f"{S.libelle(src)} : en retard (dernière donnée {s.index[-1]:%d/%m/%Y}), essai de la source suivante")
                continue
            if not _oui(defn.get("recoupement")) or len(resultats) >= 2:
                break
        except S.SourceNonConfiguree as e:
            etat["infos"].append(str(e))
        except Exception as e:
            # l'échec d'une source de recoupement, la principale ayant répondu, n'est pas une alerte
            cible = etat["infos"] if resultats else etat["messages"]
            cible.append(f"{S.libelle(src)} : échec ({str(e)[:160]})")
    if resultats:
        # la plus récente gagne quand la première source était en retard ; sinon la première (ordre de confiance)
        frais = max(resultats, key=lambda r: r[2].index[-1] if len(r[2]) else pd.Timestamp.min)
        if frais is not resultats[0] and len(resultats[0][2]) and frais[2].index[-1] > resultats[0][2].index[-1] \
                and not _oui(defn.get("recoupement")):
            resultats = [frais] + [r for r in resultats if r is not frais]
        i, src, s = resultats[0]
        etat["source"] = S.libelle(src)
        etat["secours"] = i > 0
        if _oui(defn.get("completer_recent")) and i == 0 and len(s) and \
                s.index[-1] < pd.Timestamp.today().normalize() - pd.offsets.BDay(1):
            for src2 in defn.get("sources", [])[1:]:
                try:
                    p2 = {k: v for k, v in src2.items() if k not in ("type", "echelle", "glissement_annuel", "chainer_mensuel")}
                    s, info = completer_recent(s, _appliquer(src2, S.SOURCES[src2["type"]](debut=debut, **p2)), S.libelle(src2))
                    if info:
                        etat["infos"].append(info)
                        break
                except Exception as e:
                    etat["infos"].append(f"{S.libelle(src2)} (complément) : échec ({str(e)[:100]})")
        if etat["secours"]:
            etat["messages"].append("source principale indisponible, source de secours utilisée")
        h = defn.get("historique")
        if h and len(s) and S.SOURCES.get(h.get("type")):
            # source récente et rapide, mais courte : on la complète vers le passé avec une série plus ancienne
            try:
                hp = {k: v for k, v in h.items() if k not in ("type", "echelle", "glissement_annuel", "chainer_mensuel")}
                ancien = _appliquer(h, S.SOURCES[h["type"]](debut=debut, **hp))
                ancien = ancien[ancien.index < s.index[0]]
                if len(ancien):
                    s = pd.concat([ancien, s])
                    etat["infos"].append(f"avant le {s.index[len(ancien)]:%d/%m/%Y} : historique {S.libelle(h)}")
            except Exception as e:
                etat["infos"].append(f"historique {S.libelle(h)} : échec ({str(e)[:120]})")
                # la source d'historique est en panne : on reprend l'historique de la dernière mise à jour réussie,
                # sinon la série raccourcirait à un an et les règles de long terme du pays disparaîtraient
                memo = lire(groupe, cle)
                if memo is not None and len(memo) and len(s) and memo.index[0] < s.index[0]:
                    avant = memo[memo.index < s.index[0]]
                    s = pd.concat([avant, s])
                    etat["infos"].append(f"historique avant le {s.index[len(avant)]:%d/%m/%Y} : dernière mise à jour réussie")
        depuis = defn.get("prolonger_memoire_depuis")
        if depuis and (not etat["secours"] or _oui(defn.get("prolonger_avec_secours"))) and len(s):
            # source principale à historique court (environ 1 an) : l'historique s'allonge de mise à jour en mise à jour,
            # sans jamais reprendre ce qui est antérieur à `depuis` (ex. ancienne série d'une autre nature)
            ancien = lire(groupe, cle)
            if ancien is not None and len(ancien):
                avant = ancien[(ancien.index >= pd.Timestamp(str(depuis))) & (ancien.index < s.index[0])]
                if len(avant):
                    s = pd.concat([avant, s])
                    etat["infos"].append(f"historique avant le {s.index[len(avant)]:%d/%m/%Y} : mises à jour précédentes")
        if len(resultats) >= 2 and _oui(defn.get("recoupement")):
            e = _ecart_median(resultats[0][2], resultats[1][2])
            etat["recoupement"] = {"avec": S.libelle(resultats[1][1]), "ecart": e}
            if e is not None and e > tolerance:
                etat["messages"].append(f"désaccord de {e:.1%} avec {S.libelle(resultats[1][1])}")
        if etat["secours"]:
            # la source principale a lâché : si la mise à jour précédente avait des données plus récentes, on les garde
            # plutôt qu'une source de secours plus ancienne (ex. taux quotidien officiel contre moyenne mensuelle)
            ancien = lire(groupe, cle)
            if ancien is not None and len(ancien) and ancien.index[-1] > s.index[-1]:
                etat["cache"] = True
                etat["source"] = f"{S.libelle(defn['sources'][0])} (dernière réponse conservée)"
                etat["messages"].append(f"source principale indisponible : ses dernières données ({ancien.index[-1]:%d/%m/%Y}) "
                                        f"sont gardées, plus récentes que la source de secours ({s.index[-1]:%d/%m/%Y})")
                return ancien, etat
            if ancien is not None and len(ancien) and len(s) and ancien.index[0] < s.index[0]:
                # secours à l'historique court (ex. cours du moment) : il prolonge la série en mémoire au lieu de la remplacer
                avant = ancien[ancien.index < s.index[0]]
                s = pd.concat([avant, s])
                etat["infos"].append(f"historique avant le {s.index[len(avant)]:%d/%m/%Y} : dernière mise à jour réussie")
        sauver(groupe, cle, s)
        return s, etat
    ancien = lire(groupe, cle)
    if ancien is not None:
        etat["cache"] = True
        etat["source"] = "dernière donnée valide conservée"
        if defn.get("frequence") == "A":
            # chiffre annuel : il ne change qu'une fois par an, garder celui de la veille n'est pas une anomalie
            # (la règle de fraîcheur, elle, continue de s'appliquer : trop vieux, il repasse en alerte)
            etat["infos"] += etat["messages"] + ["source momentanément injoignable : chiffres annuels de la dernière mise à jour"]
            etat["messages"] = []
        else:
            etat["messages"].append("toutes les sources ont échoué : données de la dernière mise à jour réussie")
        return ancien, etat
    etat["messages"].append("aucune donnée disponible")
    return None, etat


def recuperer_etf(poche: dict, debut: str) -> tuple[pd.Series | None, dict]:
    cle = poche["isin"]
    etat = {"groupe": "etf", "cle": cle, "nom": poche["nom"], "frequence": "D", "approximation": None,
            "messages": [], "source": None, "secours": False, "cache": False}
    try:
        s, devise, ticker = S.yahoo_etf(poche["isin"], poche.get("ticker"), debut)
        if poche.get("debut_cotation"):   # un code de cotation réutilisé peut porter l'historique d'un autre produit
            s = s[s.index >= pd.Timestamp(str(poche["debut_cotation"]))]
        etat["source"] = f"Yahoo {ticker} ({devise})"
        etat["devise"] = devise
        if poche.get("cnbc") and devise.upper() == "EUR" and len(s) and \
                s.index[-1] < pd.Timestamp.today().normalize() - pd.offsets.BDay(1):
            try:
                s, info = completer_recent(s, S.cnbc(poche["cnbc"], debut=debut), f"CNBC {poche['cnbc']}")
                if info:
                    etat.setdefault("infos", []).append(info)
            except Exception as e:
                etat.setdefault("infos", []).append(f"CNBC (complément) : échec ({str(e)[:100]})")
        sauver("etf", cle, s)
        (CACHE / f"etf__{cle}.devise").write_text(devise)
        return s, etat
    except Exception as e:
        etat["messages"].append(f"Yahoo : échec ({str(e)[:160]})")
    ancien = lire("etf", cle)
    d = CACHE / f"etf__{cle}.devise"
    if poche.get("cnbc"):
        # secours : même ETF, cotation en euros, environ 2 ans ; raccordé à l'historique en mémoire
        try:
            r = S.cnbc(poche["cnbc"], debut=debut)
            if ancien is not None and len(ancien) and ancien.index[-1] >= r.index[-1]:
                raise S.SourceError("pas plus récent que la mémoire")
            if ancien is not None and len(ancien):
                r = pd.concat([ancien[ancien.index < r.index[0]], r])
            etat.update(secours=True, source=f"CNBC {poche['cnbc']} (secours)", devise="EUR")
            etat["messages"].append("Yahoo indisponible : cours de secours CNBC")
            sauver("etf", cle, r)
            d.write_text("EUR")
            return r, etat
        except Exception as e:
            etat["messages"].append(f"CNBC : échec ({str(e)[:120]})")
    if ancien is not None:
        etat.update(cache=True, source="dernière donnée valide conservée", devise=d.read_text() if d.exists() else "EUR")
        etat["messages"].append("Yahoo indisponible : données de la dernière mise à jour réussie")
        return ancien, etat
    etat["messages"].append("aucune donnée disponible")
    return None, etat


def tout_recuperer(cfg: dict) -> tuple[dict, list]:
    debut = str(cfg["reglages"]["historique_debut"])
    tol = float(cfg["reglages"]["controles"]["recoupement_tolerance"])
    donnees, etats = {}, []
    S.oecd_preparer([(src["dataflow"], src["cle"]) for items in cfg["series"].values() for defn in items.values()
                     for src in defn.get("sources", []) if src["type"] == "oecd"])
    for groupe, items in cfg["series"].items():
        for cle, defn in items.items():
            s, e = recuperer_serie(groupe, cle, defn, str(defn.get("debut", debut)), tol,     # « debut » : historique plus long
                                   cfg["reglages"]["controles"].get("fraicheur_jours"))
            print(f"  {'ok ' if s is not None and not e['messages'] else '!! '}{groupe}/{cle} : {e['source']} {'; '.join(e['messages'])}")
            if s is not None:
                donnees[(groupe, cle)] = s
            etats.append(e)
    debut_pf = str(pd.Timestamp(cfg["portefeuille"]["debut"]) - pd.Timedelta(days=400))[:10]
    for p in cfg["portefeuille"]["poches"]:
        s, e = recuperer_etf(p, min(debut, debut_pf))
        print(f"  {'ok ' if s is not None and not e['messages'] else '!! '}etf/{p['isin']} : {e['source']} {'; '.join(e['messages'])}")
        if s is not None:
            donnees[("etf", p["isin"])] = s
        etats.append(e)
    DATA.mkdir(exist_ok=True)
    (DATA / "etat_recuperation.json").write_text(json.dumps(
        {"date": datetime.now(timezone.utc).isoformat(timespec="minutes"), "etats": etats},
        ensure_ascii=False, indent=1, default=str), encoding="utf-8")
    return donnees, etats


def prolonger_escaliers(donnees: dict, etats: list) -> dict:
    """Une série « en escalier » (ex. taux de dépôt de la BCE) ne publie qu'aux changements : sa dernière valeur reste en vigueur."""
    aujourd_hui = pd.Timestamp.today().normalize()
    out = dict(donnees)
    for e in etats:
        k = (e["groupe"], e["cle"])
        if e.get("escalier") and k in out and out[k].index.max() < aujourd_hui:
            s = out[k]
            out[k] = pd.concat([s, pd.Series([s.iloc[-1]], index=[aujourd_hui])])
    return out


def charger_depuis_cache(cfg: dict) -> tuple[dict, list]:
    """Recharge les données déjà récupérées (pour reconstruire la page sans réseau)."""
    donnees = {}
    for groupe, items in cfg["series"].items():
        for cle in items:
            s = lire(groupe, cle)
            if s is not None:
                donnees[(groupe, cle)] = s
    for p in cfg["portefeuille"]["poches"]:
        s = lire("etf", p["isin"])
        if s is not None:
            donnees[("etf", p["isin"])] = s
    f = DATA / "etat_recuperation.json"
    etats = json.loads(f.read_text(encoding="utf-8"))["etats"] if f.exists() else []
    return donnees, etats
