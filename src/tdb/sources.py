"""Connecteurs vers les sources gratuites.

Chaque fonction renvoie une pd.Series (index = dates, valeurs = float), triée, sans trous.
Si une source change de format, c'est ici qu'on répare : une fonction par source.
"""
from __future__ import annotations

import io
import re
import time

import pandas as pd
import requests

HEADERS = {"User-Agent": "tableau-de-bord-personnel/1.0 (usage personnel, non commercial)"}
TIMEOUT = (10, 40)   # 10 s pour se connecter, 40 s pour recevoir

# Disjoncteur : un site qui ne répond pas (délai dépassé, connexion refusée) deux fois de suite est ignoré
# jusqu'à la fin de la mise à jour. Sans lui, un seul site muet bloquerait la mise à jour pendant des heures.
_echecs_site: dict[str, int] = {}
SEUIL_DISJONCTEUR = 2


def _site(url: str) -> str:
    from urllib.parse import urlparse
    return urlparse(url).netloc


class SourceError(Exception):
    pass


# --- compteur de requêtes réseau (affiché dans le journal de chaque mise à jour) ---------------------------
import collections as _collections
from urllib.parse import urlparse as _urlparse

COMPTEUR: "_collections.Counter[str]" = _collections.Counter()
_requete_origine = requests.Session.request


def _requete_comptee(self, method, url, *a, **k):
    COMPTEUR[_urlparse(str(url)).netloc] += 1
    return _requete_origine(self, method, url, *a, **k)


requests.Session.request = _requete_comptee


def _get(url: str, params: dict | None = None, headers: dict | None = None, lent: bool = False) -> requests.Response:
    site = _site(url)
    if _echecs_site.get(site, 0) >= SEUIL_DISJONCTEUR:
        raise SourceError(f"{site} : ne répond pas pendant cette mise à jour (ignoré)")
    last = None
    for attempt in range(3):
        try:
            r = requests.get(url, params=params, headers={**HEADERS, **(headers or {})}, timeout=(10, 120) if lent else TIMEOUT)
            _echecs_site[site] = 0
            if r.status_code == 200 and r.content:
                return r
            last = f"HTTP {r.status_code}"
            if 400 <= r.status_code < 500 and r.status_code not in (408, 429):
                break                      # erreur définitive (adresse ou clé fausse, accès refusé) : inutile d'insister
        except (requests.Timeout, requests.ConnectionError) as e:
            last = str(e)[:200]
            _echecs_site[site] = _echecs_site.get(site, 0) + 1
            if _echecs_site[site] >= SEUIL_DISJONCTEUR:
                break
        except requests.RequestException as e:
            last = str(e)[:200]
        time.sleep(2 * (attempt + 1))
    raise SourceError(f"{url} : {last}")


def _clean(s: pd.Series) -> pd.Series:
    s = pd.to_numeric(s, errors="coerce").dropna()
    s.index = pd.to_datetime(s.index).tz_localize(None) if getattr(s.index, "tz", None) else pd.to_datetime(s.index)
    s = s[~s.index.duplicated(keep="last")].sort_index()
    if s.empty:
        raise SourceError("série vide")
    return s.astype(float)


def _period_to_date(p: str) -> pd.Timestamp:
    p = str(p).strip()
    if re.fullmatch(r"\d{4}-W\d{2}", p):          # semaine ISO (BCE, données hebdomadaires) : datée du vendredi
        return pd.Timestamp.fromisocalendar(int(p[:4]), int(p[6:]), 5)
    if "-Q" in p or "Q" in p and len(p) <= 7:
        y, q = p.replace("-", "").split("Q")
        return pd.Timestamp(int(y), 3 * int(q) - 2, 1)
    if re.fullmatch(r"\d{4}-?M\d{2}", p):          # 2025M04 ou 2025-M04
        return pd.Timestamp(int(p[:4]), int(p[-2:]), 1)
    return pd.Timestamp(p)


# --- FRED : fichiers CSV publics, sans clé -------------------------------------------------------
def fred(id: str, debut: str = "2000-01-01", **_) -> pd.Series:
    import os
    cle = os.environ.get("FRED_API_KEY", "").strip()
    if cle:   # API officielle (clé gratuite) : bien plus fiable depuis les serveurs de GitHub
        r = _get("https://api.stlouisfed.org/fred/series/observations",
                 params={"series_id": id, "api_key": cle, "file_type": "json", "observation_start": debut[:10]})
        try:
            obs = r.json()["observations"]
        except (KeyError, ValueError) as e:
            raise SourceError(f"FRED {id} : format inattendu ({e})")
        return _clean(pd.Series({o["date"]: (None if o["value"] == "." else o["value"]) for o in obs}))
    r = _get("https://fred.stlouisfed.org/graph/fredgraph.csv", params={"id": id, "cosd": debut}, lent=True)
    df = pd.read_csv(io.StringIO(r.text), na_values=[".", ""])
    if df.shape[1] < 2:
        raise SourceError(f"FRED {id} : format inattendu")
    return _clean(df.set_index(df.columns[0])[df.columns[1]])


def fred_cross(id: str, invert: bool = False, debut: str = "2000-01-01", **_) -> pd.Series:
    """Monnaie locale pour 1 euro, reconstituée via le dollar."""
    loc_par_usd = fred(id, debut)
    if invert:
        loc_par_usd = 1 / loc_par_usd
    usd_par_eur = fred("DEXUSEU", debut)
    out = (loc_par_usd * usd_par_eur).dropna()
    return _clean(out)


# --- BCE : taux de référence --------------------------------------------------------------------
def ecb(devise: str, debut: str = "2000-01-01", **_) -> pd.Series:
    url = f"https://data-api.ecb.europa.eu/service/data/EXR/D.{devise}.EUR.SP00.A"
    r = _get(url, params={"format": "csvdata", "startPeriod": debut})
    df = pd.read_csv(io.StringIO(r.text))
    if "TIME_PERIOD" not in df or "OBS_VALUE" not in df:
        raise SourceError(f"BCE {devise} : format inattendu")
    return _clean(df.set_index("TIME_PERIOD")["OBS_VALUE"])


# --- Eurostat : API JSON-stat ------------------------------------------------------------------------
def eurostat(geo: str, dataset: str = "prc_hicp_minr", filtres: dict | None = None, debut: str = "2000-01-01", **_) -> pd.Series:
    """Par défaut : inflation harmonisée sur un an. Sinon, n'importe quel jeu Eurostat avec ses filtres."""
    url = f"https://ec.europa.eu/eurostat/api/dissemination/statistics/1.0/data/{dataset}"
    params = {"format": "JSON", "lang": "EN", "geo": geo}
    # IPCH : depuis janvier 2026, nouvelle classification (ECOICOP 2) ; l'ancien jeu prc_hicp_manr s'arrête en décembre 2025
    params.update(filtres if filtres is not None else {"coicop18": "TOTAL", "unit": "RCH_A"})
    js = _get(url, params=params).json()
    try:
        vals, dims = js["value"], js["dimension"]
        ids, tailles = js.get("id", ["time"]), js.get("size", [len(dims["time"]["category"]["index"])])
    except KeyError as e:
        raise SourceError(f"Eurostat {dataset} {geo} : format inattendu ({e})")
    # décodage des positions : on garde la première modalité de chaque dimension autre que le temps
    pas = [1] * len(ids)
    for k in range(len(ids) - 2, -1, -1):
        pas[k] = pas[k + 1] * tailles[k + 1]
    t = ids.index("time")
    temps = {v: k for k, v in dims["time"]["category"]["index"].items()}
    data = {}
    for pos, v in vals.items():
        pos = int(pos)
        coords = [(pos // pas[k]) % tailles[k] for k in range(len(ids))]
        if any(c != 0 for k, c in enumerate(coords) if k != t):
            continue
        data[_period_to_date(temps[coords[t]])] = v
    s = _clean(pd.Series(data))
    return s[s.index >= debut]


# --- BCE : n'importe quelle série de l'entrepôt de données ---------------------------------------------
def ecb_serie(flux: str, cle: str, debut: str = "2000-01-01", **_) -> pd.Series:
    r = _get(f"https://data-api.ecb.europa.eu/service/data/{flux}/{cle}", params={"format": "csvdata", "startPeriod": debut})
    df = pd.read_csv(io.StringIO(r.text))
    if "TIME_PERIOD" not in df or "OBS_VALUE" not in df:
        raise SourceError(f"BCE {flux}/{cle} : format inattendu")
    return _clean(df.set_index(df["TIME_PERIOD"].map(_period_to_date))["OBS_VALUE"])


# --- OCDE : API SDMX ----------------------------------------------------------------------------
_oecd_lots: dict = {}      # (dataflow, suite de clé) -> zones à demander ensemble
_oecd_cache: dict = {}


def oecd_preparer(liste: list[tuple[str, str]]) -> None:
    """Enregistre toutes les séries OCDE du registre pour les demander en une seule requête par jeu."""
    for dataflow, cle in liste:
        zone, suite = cle.split(".", 1)
        _oecd_lots.setdefault((dataflow, suite), set()).add(zone)


def _oecd_csv(dataflow: str, cle: str, debut: str) -> pd.DataFrame:
    r = _get(f"https://sdmx.oecd.org/public/rest/data/{dataflow}/{cle}", params={"startPeriod": debut[:4], "format": "csvfile"},
             headers={"Accept": "application/vnd.sdmx.data+csv; charset=utf-8"})
    df = pd.read_csv(io.StringIO(r.text))
    if "TIME_PERIOD" not in df or "OBS_VALUE" not in df:
        raise SourceError(f"OCDE {cle} : format inattendu")
    return df


def oecd(dataflow: str, cle: str, debut: str = "2000-01-01", **_) -> pd.Series:
    zone, suite = cle.split(".", 1)
    lot = (dataflow, suite)
    if lot in _oecd_lots and len(_oecd_lots[lot]) > 1:
        if lot not in _oecd_cache:
            try:
                _oecd_cache[lot] = _oecd_csv(dataflow, "+".join(sorted(_oecd_lots[lot])) + "." + suite, debut)
            except SourceError as e:
                _oecd_cache[lot] = e
            time.sleep(1)
        df = _oecd_cache[lot]
        if isinstance(df, Exception):
            df = _oecd_csv(dataflow, cle, debut)  # nouvel essai, seul
        elif "REF_AREA" in df:
            df = df[df["REF_AREA"] == zone]
    else:
        df = _oecd_csv(dataflow, cle, debut)
    if df.empty:
        raise SourceError(f"OCDE {cle} : aucune donnée")
    dims = [c for c in df.columns if c not in ("TIME_PERIOD", "OBS_VALUE") and df[c].nunique() > 1]
    if dims:  # plusieurs séries renvoyées : on garde la plus longue
        best = df.groupby(dims).size().idxmax()
        best = best if isinstance(best, tuple) else (best,)
        for c, v in zip(dims, best):
            df = df[df[c] == v]
    return _clean(df.set_index(df["TIME_PERIOD"].map(_period_to_date))["OBS_VALUE"])


# --- DBnomics : miroir public (OCDE, FMI, BCE...), utilisé en secours ------------------------------
def dbnomics(fournisseur: str, jeu: str, serie: str, debut: str = "2000-01-01", **_) -> pd.Series:
    r = _get(f"https://api.db.nomics.world/v22/series/{fournisseur}/{jeu}/{serie}", params={"observations": "1", "format": "json"})
    try:
        doc = r.json()["series"]["docs"][0]
        s = pd.Series(doc["value"], index=[_period_to_date(p) for p in doc["period"]])
    except (KeyError, IndexError, ValueError) as e:
        raise SourceError(f"DBnomics {serie} : format inattendu ({e})")
    s = _clean(s.replace("NA", None))
    return s[s.index >= debut]


# --- Yahoo Finance : non officiel, utilisé pour les indices et les ETF ----------------------------
def yahoo(ticker: str, debut: str = "2000-01-01", ajuste: bool = False, **_) -> pd.Series:
    """ajuste=True : cours corrigés des dividendes versés (indispensable pour un ETF distribuant)."""
    try:
        import yfinance as yf
    except ImportError as e:
        raise SourceError("yfinance non installé") from e
    if _echecs_site.get("yahoo", 0) >= 3:
        raise SourceError("Yahoo : bloqué pendant cette mise à jour (3 cotations de suite sans réponse)")
    h, derniere, tk = None, "", None
    for attente in (0, 8, 25):  # Yahoo limite parfois les appels depuis les serveurs : on patiente et on réessaie
        time.sleep(attente + 0.5)
        try:
            COMPTEUR["Yahoo Finance (yfinance)"] += 1
            tk = yf.Ticker(ticker)
            h = tk.history(start=debut, auto_adjust=ajuste, actions=False)
            if h is not None and not h.empty:
                break
        except Exception as e:  # yfinance lève des erreurs variées
            derniere = str(e)
    if h is None or h.empty or "Close" not in h:
        _echecs_site["yahoo"] = _echecs_site.get("yahoo", 0) + 1
        raise SourceError(f"Yahoo {ticker} : aucune donnée {derniere}".strip())
    _echecs_site["yahoo"] = 0
    s = h["Close"]
    if not ticker.upper().endswith(("-USD", "-EUR")):       # la crypto cote en continu : son dernier cours reste
        s = _sans_seance_en_cours(s, tk)
    s.index = s.index.tz_localize(None).normalize()
    return _clean(s)


def _sans_seance_en_cours(s: pd.Series, tk) -> pd.Series:
    """Ne garder que des cours de clôture, à jour.
    - Séance en cours : Yahoo ajoute un cours provisoire du jour, on le retire.
    - Séance finie mais ligne du jour vide ou absente (Europe, Asie le soir) : Yahoo donne déjà la clôture dans les
      informations de séance (regularMarketPrice), on l'ajoute.
    - Contrats à terme (séance déclarée sur 24 h) : la journée est close à 17 h, heure de la Bourse, comme au CME et à l'ICE."""
    s = s.dropna()
    if not len(s):
        return s
    try:
        meta = getattr(tk, "history_metadata", None) or tk.get_history_metadata() or {}
        reg = (meta.get("currentTradingPeriod") or {}).get("regular") or {}
        debut_s, fin_s = reg.get("start"), reg.get("end")
        if not (debut_s and fin_s):
            return s
        maintenant = pd.Timestamp.now(tz="UTC")
        def instant(x):          # yfinance donne une date avec fuseau ; l'API brute de Yahoo, des secondes
            x = pd.Timestamp(int(x), unit="s", tz="UTC") if isinstance(x, (int, float)) else pd.Timestamp(x)
            return x.tz_localize("UTC") if x.tzinfo is None else x.tz_convert("UTC")
        ouverture, cloture = instant(debut_s), instant(fin_s)
        tz = s.index.tz or "UTC"
        jour = lambda x: (x.tz_convert(tz) if x.tzinfo else x).normalize()
        if cloture - ouverture >= pd.Timedelta(hours=20):
            cloture = (ouverture.tz_convert(tz).normalize() + pd.Timedelta(hours=17)).tz_convert("UTC")
        en_cours = ouverture <= maintenant < cloture
        jour_seance = jour(ouverture)
        if en_cours and jour(s.index[-1]) >= jour_seance:
            s = s.iloc[:-1]
        prix, quand = meta.get("regularMarketPrice"), meta.get("regularMarketTime")
        if prix and quand is not None and len(s):
            q = instant(quand)
            jq = jour(q)
            if q <= maintenant and jq > jour(s.index[-1]) and not (en_cours and jq >= jour_seance):
                s = pd.concat([s, pd.Series([float(prix)], index=pd.DatetimeIndex([jq]))])
    except Exception:            # métadonnées absentes ou changées : on garde l'historique tel quel
        pass
    return s


def yahoo_etf(isin: str, ticker: str | None = None, debut: str = "2000-01-01") -> tuple[pd.Series, str, str]:
    """Cours d'un ETF : renvoie (série, devise, ticker utilisé). Les cours en pence sont ramenés en livres."""
    import yfinance as yf
    from yfinance import utils as yfu

    t = ticker
    if not t:
        try:
            COMPTEUR["Yahoo Finance (yfinance)"] += 1
            t = yfu.get_ticker_by_isin(isin)
        except Exception as e:
            raise SourceError(f"ISIN {isin} introuvable sur Yahoo : {e}")
        if not t:
            raise SourceError(f"ISIN {isin} introuvable sur Yahoo")
    tk = yf.Ticker(t)
    COMPTEUR["Yahoo Finance (yfinance)"] += 1
    try:
        devise = (tk.fast_info.get("currency") or "").strip()
    except Exception:
        devise = ""
    s = yahoo(t, debut, ajuste=True)
    if devise in ("GBp", "GBX"):
        s, devise = s / 100, "GBP"
    if not devise:
        raise SourceError(f"{t} : devise inconnue")
    return s, devise.upper(), t


# --- Indice Big Mac : The Economist, fichier CSV public sur GitHub ------------------------------------
BIGMAC_URL = "https://raw.githubusercontent.com/TheEconomist/big-mac-data/master/output-data/big-mac-full-index.csv"
_bigmac_cache: dict = {}


def bigmac(iso: str, debut: str = "2000-01-01", base: str = "EUR", **_) -> pd.Series:
    """Sur- (+) ou sous-évaluation (−) de la monnaie face à une autre (l'euro par défaut ; le dollar pour l'euro), en %."""
    if "df" not in _bigmac_cache:
        _bigmac_cache["df"] = pd.read_csv(io.StringIO(_get(BIGMAC_URL).text))
    df = _bigmac_cache["df"]
    col = f"{base.upper()}_raw"
    if not {"iso_a3", "date", col} <= set(df.columns):
        raise SourceError("Big Mac : format inattendu")
    d = df[df["iso_a3"] == iso]
    if d.empty:
        raise SourceError(f"Big Mac : pays {iso} absent")
    return _clean(d.set_index("date")[col] * 100)


# --- Coinbase : cours publics de la plateforme, sans clé (journaliers) ---------------------------------
def coinbase(produit: str, debut: str = "2000-01-01", **_) -> pd.Series:
    """Cours de clôture journaliers d'une paire (ex. SOL-USD). L'API renvoie au plus 300 jours par appel."""
    fin = pd.Timestamp.now("UTC").tz_localize(None).normalize()
    t = max(pd.Timestamp(debut), pd.Timestamp("2015-01-01"))
    morceaux = []
    while t < fin:
        t2 = min(t + pd.Timedelta(days=299), fin)
        r = _get(f"https://api.exchange.coinbase.com/products/{produit}/candles",
                 params={"granularity": 86400, "start": t.isoformat(), "end": t2.isoformat()})
        lignes = r.json()
        if isinstance(lignes, dict):
            raise SourceError(f"Coinbase {produit} : {lignes.get('message', 'réponse inattendue')}")
        morceaux += [(pd.Timestamp(x[0], unit="s"), x[4]) for x in lignes]
        t = t2 + pd.Timedelta(days=1)
        time.sleep(0.4)
    if not morceaux:
        raise SourceError(f"Coinbase {produit} : aucune donnée")
    return _clean(pd.Series(dict(morceaux)))


# --- FMI : API SDMX 3.0 publique, sans clé (inflation, rendements d'État des pays hors OCDE) -------------
def _sdmx_json(doc: dict) -> pd.Series:
    """Lit une réponse SDMX-JSON à une seule série."""
    d = doc.get("data", doc)
    temps = d["structure"]["dimensions"]["observation"][0]["values"]
    series = d["dataSets"][0]["series"]
    if not series:
        raise SourceError("aucune série")
    obs = next(iter(series.values()))["observations"]
    return pd.Series({_period_to_date(temps[int(k)]["id"].replace("-M", "-")): v[0] for k, v in obs.items()})


def _imf_brut(agence: str, flux: str, cle: str):
    url = f"https://api.imf.org/external/sdmx/3.0/data/dataflow/{agence}/{flux}/+/{cle}"
    import os
    cle_api = os.environ.get("IMF_SDMX_KEY", "").strip()   # facultatif : clé gratuite du portail du FMI, si le FMI l'exige
    auth = {"Ocp-Apim-Subscription-Key": cle_api} if cle_api else {}
    try:  # CSV d'abord, puis SDMX-JSON si le serveur refuse ce format
        r = _get(url, headers={"Accept": "application/vnd.sdmx.data+csv;version=2.0.0", **auth})
    except SourceError:
        r = _get(url, headers={"Accept": "application/vnd.sdmx.data+json;version=2.0.0", **auth})
    return r


def imf(flux: str, cle: str, debut: str = "2000-01-01", agence: str = "IMF.STA", **_) -> pd.Series:
    r = _imf_brut(agence, flux, cle)
    texte = r.text.lstrip()
    if texte.startswith("{"):
        s = _sdmx_json(r.json())
    else:
        df = pd.read_csv(io.StringIO(texte))
        if "TIME_PERIOD" not in df or "OBS_VALUE" not in df:
            raise SourceError(f"FMI {flux} {cle} : format inattendu")
        s = pd.Series(df["OBS_VALUE"].values, index=[_period_to_date(str(p).replace("-M", "-")) for p in df["TIME_PERIOD"]])
    return _clean(s[s.index >= pd.Timestamp(debut)])


# --- BRI (Banque des règlements internationaux) : changes contre dollar, taux directeurs ----------------
def _bis_csv(flux: str, cle: str, debut: str) -> pd.Series:
    """BRI : l'API v2 (SDMX 3.0, celle que la BRI demande d'utiliser), puis l'ancienne v1 (en panne du 22 au 24/12/2026)."""
    essais = [(f"https://stats.bis.org/api/v2/data/dataflow/BIS/{flux}/~/{cle}", None,
               {"Accept": "application/vnd.sdmx.data+csv;version=2.0.0, text/csv"}),
              (f"https://stats.bis.org/api/v1/data/{flux}/{cle}/all", {"format": "csv", "startPeriod": debut[:10]}, None)]
    erreurs = []
    for url, params, entetes in essais:
        try:
            r = _get(url, params=params, headers=entetes)
            df = pd.read_csv(io.StringIO(r.text))
        except (SourceError, ValueError) as e:
            erreurs.append(str(e)[:160])
            continue
        if "TIME_PERIOD" not in df or "OBS_VALUE" not in df:
            erreurs.append(f"BRI {flux} {cle} : format inattendu ({url.split('/api/')[1][:2]})")
            continue
        s = _clean(df.set_index("TIME_PERIOD")["OBS_VALUE"])
        return s[s.index >= pd.Timestamp(debut)]
    raise SourceError(" ; ".join(erreurs))


def _usd_par_eur(debut: str) -> pd.Series:
    try:
        return ecb("USD", debut)
    except SourceError:
        return fred("DEXUSEU", debut)


def bis_change(pays: str, devise: str, debut: str = "2000-01-01", **_) -> pd.Series:
    """Monnaie locale pour 1 euro, à partir du cours contre dollar publié par la BRI."""
    try:
        par_usd = _bis_csv("WS_XRU", f"D.{pays}.{devise}.A", debut)
    except SourceError:
        par_usd = _bis_csv("WS_XRU", f"M.{pays}.{devise}.A", debut)
    eur = _usd_par_eur(debut)
    j = pd.concat([par_usd, eur], axis=1, sort=True).ffill().dropna()
    return _clean(j.iloc[:, 0] * j.iloc[:, 1])


def bis_immo(pays: str, debut: str = "2000-01-01", **_) -> pd.Series:
    """Prix de l'immobilier résidentiel, nominaux, indice 2010 = 100 (BRI, trimestriel)."""
    return _bis_csv("WS_SPP", f"Q.{pays}.N.628", debut)


def bis_credit(pays: str, debut: str = "2000-01-01", **_) -> pd.Series:
    """Écart du crédit au secteur privé non financier à sa tendance, en points de PIB (BRI, trimestriel) :
    l'indicateur d'alerte de Bâle III, la trace du surinvestissement à crédit d'un cycle de Juglar."""
    return _bis_csv("WS_CREDIT_GAP", f"Q.{pays}.P.A.C", debut)


def hkma(chemin: str, champ: str, debut: str = "2000-01-01", **_) -> pd.Series:
    """Autorité monétaire de Hong Kong, API publique (sans clé), bulletin statistique mensuel."""
    obs, offset = {}, 0
    for _ in range(20):
        r = _get(f"https://api.hkma.gov.hk/public/market-data-and-statistics/{chemin}", params={"offset": offset, "pagesize": 500})
        try:
            js = r.json()
            recs = js["result"]["records"]
        except (KeyError, ValueError) as e:
            raise SourceError(f"HKMA {chemin} : format inattendu ({e})")
        for x in recs:
            if x.get(champ) is not None and x.get("end_of_month"):
                obs[_period_to_date(x["end_of_month"])] = x[champ]
        if len(recs) < 500:
            break
        offset += len(recs)
    s = _clean(pd.Series(obs))
    if not len(s):
        raise SourceError(f"HKMA {chemin} : aucun « {champ} »")
    return s[s.index >= pd.Timestamp(debut)]


def bis_taux(pays: str, debut: str = "2000-01-01", **_) -> pd.Series:
    """Taux directeur de la banque centrale (moyenne mensuelle)."""
    return _bis_csv("WS_CBPOL", f"M.{pays}", debut)






# --- FMI DataMapper (Perspectives de l'économie mondiale) : annuel, gratuit, sans clé -----------------------
_WEO: dict = {}


def _annee_limite() -> int:
    """Dernière année que l'on accepte comme « passée » (jamais une prévision).
    Le FMI publie en avril et en octobre ; avant mai, l'année écoulée n'est souvent encore qu'une prévision."""
    now = pd.Timestamp.now("UTC")
    lim = now.year - 1 if now.month >= 5 else now.year - 2
    try:  # l'API v2 indique la première année de prévision de chaque indicateur
        info = _get("https://www.imf.org/external/datamapper/api/v2/indicators").json().get("indicators", {})
        an = [int(v["projection-year"]) for v in info.values() if isinstance(v, dict) and v.get("projection-year")]
        if an:
            lim = min(lim, max(set(an), key=an.count) - 1)
    except (SourceError, ValueError, KeyError, TypeError):
        pass
    return lim


def _weo_sdmx(indicateur: str) -> dict:
    """Même base (Perspectives de l'économie mondiale) par l'API SDMX du FMI : {pays: {année: valeur}}."""
    r = _imf_brut("IMF.RES", "WEO", f"*.{indicateur}.A")
    texte = r.text.lstrip()
    if texte.startswith("{"):
        d = r.json().get("data", r.json())
        dims = d["structure"]["dimensions"]
        pays_vals = dims["series"][0]["values"]
        temps = dims["observation"][0]["values"]
        out = {}
        for k, se in d["dataSets"][0]["series"].items():
            iso = pays_vals[int(k.split(":")[0])]["id"]
            out[iso] = {temps[int(i)]["id"][:4]: v[0] for i, v in se["observations"].items() if v and v[0] is not None}
        return out
    df = pd.read_csv(io.StringIO(texte))
    col = next((c for c in ("COUNTRY", "REF_AREA") if c in df), None)
    if col is None or "TIME_PERIOD" not in df or "OBS_VALUE" not in df:
        raise SourceError(f"FMI WEO {indicateur} : format inattendu")
    out = {}
    for iso, g in df.groupby(col):
        out[iso] = {str(tp)[:4]: v for tp, v in zip(g["TIME_PERIOD"], g["OBS_VALUE"]) if pd.notna(v)}
    return out


def imf_weo(indicateur: str, pays: str, debut: str = "2000-01-01", **_) -> pd.Series:
    if indicateur not in _WEO:   # une seule requête par indicateur pour tous les pays
        try:
            r = _get(f"https://www.imf.org/external/datamapper/api/v1/{indicateur}")
            _WEO[indicateur] = r.json()["values"][indicateur]
        except (SourceError, KeyError, ValueError):
            try:      # le DataMapper refuse parfois les serveurs (HTTP 403) : même base par l'API SDMX
                _WEO[indicateur] = _weo_sdmx(indicateur)
            except (SourceError, KeyError, ValueError, IndexError) as e:
                _WEO[indicateur] = {}
                raise SourceError(f"FMI {indicateur} : DataMapper et API SDMX indisponibles ({str(e)[:120]})")
        _WEO.setdefault("_limite", _annee_limite())
    val = _WEO[indicateur].get(pays)
    if not val:
        raise SourceError(f"FMI {indicateur} : pas de donnée pour {pays}")
    s = pd.Series({pd.Timestamp(f"{int(a)}-01-01"): v for a, v in val.items() if int(a) <= _WEO["_limite"]})
    return _clean(s[s.index >= pd.Timestamp(debut)])



def imf_weo_dbnomics(indicateur: str, pays: str, debut: str = "2000-01-01", **_) -> pd.Series:
    """Secours du FMI : la même base (Perspectives de l'économie mondiale), recopiée par DBnomics à chaque édition.
    Les projections sont écartées comme pour la source principale."""
    import json as _json
    r = _get("https://api.db.nomics.world/v22/series/IMF/WEO:latest",
             params={"dimensions": _json.dumps({"weo-country": [pays], "weo-subject": [indicateur]}), "observations": "1", "format": "json"})
    try:
        docs = [d for d in r.json()["series"]["docs"] if any(v not in (None, "NA") for v in d["value"])]
        doc = docs[0]
    except (KeyError, IndexError, ValueError) as e:
        raise SourceError(f"DBnomics FMI {indicateur} {pays} : aucune série ({str(e)[:80]})")
    limite = _annee_limite()
    s = pd.Series({pd.Timestamp(f"{int(str(p)[:4])}-01-01"): v for p, v in zip(doc["period"], doc["value"])
                   if v not in (None, "NA") and int(str(p)[:4]) <= limite})
    return _clean(s[s.index >= pd.Timestamp(debut)])


def bis_credit_dbnomics(pays: str, debut: str = "2000-01-01", **_) -> pd.Series:
    """Secours de la BRI : le même écart crédit/PIB, recopié par DBnomics."""
    return dbnomics("BIS", "WS_CREDIT_GAP", f"Q.{pays}.P.A.C", debut)


class SourceNonConfiguree(SourceError):
    """Source facultative sans clé : ignorée sans alerte."""


# --- Stooq : secours facultatif des indices boursiers (clé gratuite à demander une fois, voir README) ------
def stooq(symbole: str, debut: str = "2000-01-01", **_) -> pd.Series:
    import os
    cle = os.environ.get("STOOQ_APIKEY", "").strip()
    if not cle:
        raise SourceNonConfiguree("Stooq : clé STOOQ_APIKEY non renseignée (secours facultatif)")
    r = _get("https://stooq.com/q/d/l/", params={"s": symbole, "i": "d", "d1": debut.replace("-", "")[:8], "apikey": cle})
    if not r.text.lstrip().lower().startswith("date"):
        raise SourceError(f"Stooq {symbole} : réponse inattendue ({r.text[:60]!r})")
    df = pd.read_csv(io.StringIO(r.text))
    return _clean(df.set_index("Date")["Close"])

# --- Trésor américain : courbe des taux officielle (la source que FRED recopie), un fichier par année ------
_tresor: dict = {}


def _tresor_annees(type_courbe: str, debut: str) -> pd.DataFrame:
    if type_courbe not in _tresor:
        morceaux = []
        for an in range(max(int(debut[:4]), 1990), pd.Timestamp.now("UTC").year + 1):
            url = (f"https://home.treasury.gov/resource-center/data-chart-center/interest-rates/daily-treasury-rates.csv/{an}/all")
            try:
                r = _get(url, params={"type": type_courbe, "field_tdr_date_value": an, "page": "", "_format": "csv"})
            except SourceError:
                maintenant = pd.Timestamp.now("UTC")
                # l'année en cours est indispensable (sinon données périmées), sauf les premiers jours de janvier : le
                # fichier de la nouvelle année n'existe qu'après la première séance (404 le 1er janvier 2027)
                if an == maintenant.year and not (maintenant.month == 1 and maintenant.day <= 10):
                    raise
                continue
            df = pd.read_csv(io.StringIO(r.text))
            if "Date" in df:
                morceaux.append(df)
        if not morceaux:
            raise SourceError("Trésor américain : aucune donnée")
        df = pd.concat(morceaux, ignore_index=True)
        df.columns = [str(c).strip().upper() for c in df.columns]
        df["DATE"] = pd.to_datetime(df["DATE"], format="mixed")
        _tresor[type_courbe] = df.set_index("DATE").sort_index()
    return _tresor[type_courbe]


def tresor_us(echeance: str, type_courbe: str = "daily_treasury_yield_curve", moins: str | None = None,
              moins_type: str | None = None, debut: str = "2000-01-01", **_) -> pd.Series:
    """Taux du Trésor américain pour une échéance ('10 YR', '2 YR', '3 MO'…) ; « moins » : écart avec une autre."""
    df = _tresor_annees(type_courbe, debut)
    col = echeance.upper()
    if col not in df:
        raise SourceError(f"Trésor américain : colonne {echeance} absente")
    s = pd.to_numeric(df[col], errors="coerce")
    if moins:
        d2 = _tresor_annees(moins_type or type_courbe, debut)
        s = (s - pd.to_numeric(d2[moins.upper()], errors="coerce").reindex(s.index)).dropna()
    return _clean(s[s.index >= pd.Timestamp(debut)])


# --- BLS (statistiques du travail américaines) : API publique v1, sans clé -------------------------------
def bls(serie: str, debut: str = "2000-01-01", **_) -> pd.Series:
    import json as _json
    fin = pd.Timestamp.now("UTC").year
    out = {}
    an = int(debut[:4])
    while an <= fin:   # la version sans clé donne 10 ans par requête
        a2 = min(an + 9, fin)
        r = requests.post("https://api.bls.gov/publicAPI/v1/timeseries/data/", timeout=TIMEOUT,
                          data=_json.dumps({"seriesid": [serie], "startyear": str(an), "endyear": str(a2)}),
                          headers={**HEADERS, "Content-type": "application/json"})
        try:
            js = r.json()
            for o in js["Results"]["series"][0]["data"]:
                if o["period"].startswith("M") and o["period"] != "M13" and o["value"] not in ("-", ""):
                    out[pd.Timestamp(int(o["year"]), int(o["period"][1:]), 1)] = float(o["value"])   # « - » : mois non publié
        except (KeyError, ValueError, IndexError) as e:
            raise SourceError(f"BLS {serie} : {str(e)[:100]} {str(r.text)[:120]}")
        an = a2 + 1
    return _clean(pd.Series(out))


# --- Réserve fédérale de New York : taux des fonds fédéraux, quotidien, officiel, sans clé ------------------
def nyfed(debut: str = "2000-01-01", **_) -> pd.Series:
    """Milieu de la fourchette cible de la Fed (taux effectif à défaut), chaque jour ouvré."""
    fin = pd.Timestamp.now("UTC").strftime("%Y-%m-%d")
    r = _get("https://markets.newyorkfed.org/api/rates/unsecured/effr/search.json",
             params={"startDate": max(debut[:10], "2000-07-03"), "endDate": fin})
    try:
        out = {}
        for o in r.json()["refRates"]:
            a, b = o.get("targetRateFrom"), o.get("targetRateTo")
            v = (float(a) + float(b)) / 2 if a is not None and b is not None else o.get("percentRate")
            if v is not None:
                out[pd.Timestamp(o["effectiveDate"])] = float(v)
    except (KeyError, ValueError, TypeError) as e:
        raise SourceError(f"Fed de New York : format inattendu ({str(e)[:80]})")
    return _clean(pd.Series(out))


# =====================================================================================================
# Sources officielles nationales, publiées plus vite que les bases internationales (OCDE, FMI)
# =====================================================================================================
def _csv_lignes(r) -> list[str]:
    return r.content.decode("utf-8-sig", "replace").replace("\r", "").splitlines()


def mof_japon(echeance: str = "10Y", debut: str = "2000-01-01", **_) -> pd.Series:
    """Ministère des Finances du Japon : taux des emprunts d'État, chaque jour (historique depuis 1974 + mois en cours)."""
    base = "https://www.mof.go.jp/english/policy/jgbs/reference/interest_rate/"
    morceaux = []
    for f in ("historical/jgbcme_all.csv", "jgbcme.csv"):
        try:
            df = pd.read_csv(io.StringIO("\n".join(_csv_lignes(_get(base + f, lent=True))[1:])), na_values=["-"])
            df = df[pd.to_datetime(df["Date"], format="%Y/%m/%d", errors="coerce").notna()]
            morceaux.append(pd.Series(df[echeance].values, index=pd.to_datetime(df["Date"], format="%Y/%m/%d")))
        except (SourceError, KeyError, ValueError) as e:
            if f == "jgbcme.csv" and morceaux:
                continue                    # le mois en cours peut manquer en tout début de mois
            raise SourceError(f"MoF Japon {f} : {str(e)[:120]}")
    s = _clean(pd.concat(morceaux))
    return s[s.index >= pd.Timestamp(debut)]


def bundesbank(cle: str, flux: str = "BBSIS", debut: str = "2000-01-01", **_) -> pd.Series:
    """Bundesbank (API SDMX publique) : ex. taux allemand à 10 ans, chaque jour."""
    r = _get(f"https://api.statistiken.bundesbank.de/rest/data/{flux}/{cle}",
             params={"format": "csv", "lang": "en", "startPeriod": debut[:10]}, lent=True)
    out = {}
    for l in _csv_lignes(r):
        c = l.split(",")
        if len(c) >= 2 and re.fullmatch(r"\d{4}-\d{2}(-\d{2})?", c[0].strip('"')):
            out[c[0].strip('"')] = c[1]                       # « . » = pas de valeur (week-end) : écarté par _clean
    return _clean(pd.Series(out))


def banque_canada(serie: str, debut: str = "2000-01-01", **_) -> pd.Series:
    """Banque du Canada (API Valet) : ex. rendement de l'obligation de référence à 10 ans, chaque jour."""
    js = _get(f"https://www.bankofcanada.ca/valet/observations/{serie}/json", params={"start_date": debut[:10]}, lent=True).json()
    try:
        return _clean(pd.Series({o["d"]: (o.get(serie) or {}).get("v") for o in js["observations"]}))
    except (KeyError, TypeError) as e:
        raise SourceError(f"Banque du Canada {serie} : format inattendu ({e})")


def rba(table: str, serie: str, debut: str = "2000-01-01", **_) -> pd.Series:
    """Banque de réserve d'Australie : tableaux statistiques CSV (ex. F2, taux d'État chaque jour)."""
    lignes = _csv_lignes(_get(f"https://www.rba.gov.au/statistics/tables/csv/{table}-data.csv", lent=True))
    ids = next((l.split(",") for l in lignes if l.startswith("Series ID")), None)
    if not ids or serie not in ids:
        raise SourceError(f"RBA {table} : série {serie} introuvable")
    j, out = ids.index(serie), {}
    for l in lignes:
        c = l.split(",")
        d = pd.to_datetime(c[0], format="%d-%b-%Y", errors="coerce")
        if pd.notna(d) and len(c) > j:
            out[d] = c[j]
    s = _clean(pd.Series(out))
    return s[s.index >= pd.Timestamp(debut)]


def banque_angleterre(serie: str, debut: str = "2000-01-01", **_) -> pd.Series:
    """Banque d'Angleterre (base IADB) : ex. IUDMNPY, rendement au pair des emprunts d'État à 10 ans, chaque jour."""
    r = _get("https://www.bankofengland.co.uk/boeapps/database/_iadb-fromshowcolumns.asp", lent=True,
             params={"csv.x": "yes", "Datefrom": pd.Timestamp(debut).strftime("%d/%b/%Y"), "Dateto": "now", "SeriesCodes": serie,
                     "CSVF": "TN", "UsingCodes": "Y", "VPD": "Y", "VFD": "N"})
    try:
        df = pd.read_csv(io.StringIO(r.text))
        return _clean(pd.Series(df[serie].values, index=pd.to_datetime(df["DATE"], format="%d %b %Y")))
    except (KeyError, ValueError) as e:
        raise SourceError(f"Banque d'Angleterre {serie} : format inattendu ({str(e)[:80]})")


def ons(cdid: str, jeu: str, chemin: str = "economy/inflationandpriceindices", debut: str = "2000-01-01", **_) -> pd.Series:
    """Office national des statistiques britannique : ex. D7G7, inflation annuelle (IPC), publiée le jour même."""
    js = _get(f"https://www.ons.gov.uk/{chemin}/timeseries/{cdid.lower()}/{jeu.lower()}/data").json()
    try:
        s = _clean(pd.Series({pd.to_datetime(o["date"], format="%Y %b"): o["value"] for o in js["months"]}))
    except (KeyError, ValueError) as e:
        raise SourceError(f"ONS {cdid} : format inattendu ({str(e)[:80]})")
    return s[s.index >= pd.Timestamp(debut)]


def abs_aus(flux: str, cle: str, debut: str = "2000-01-01", **_) -> pd.Series:
    """Bureau australien des statistiques (API SDMX) : ex. inflation mensuelle sur un an."""
    r = _get(f"https://data.api.abs.gov.au/rest/data/{flux}/{cle}", params={"startPeriod": debut[:7], "format": "csvfile"}, lent=True)
    df = pd.read_csv(io.StringIO(r.text))
    if "TIME_PERIOD" not in df or "OBS_VALUE" not in df:
        raise SourceError(f"ABS {flux} : format inattendu")
    return _clean(pd.Series(df["OBS_VALUE"].values, index=[_period_to_date(p) for p in df["TIME_PERIOD"]]))


def statcan(vecteur: int, periodes: int = 400, **_) -> pd.Series:
    """Statistique Canada (service web WDS) : ex. vecteur 41690973, indice des prix à la consommation."""
    site = _site("https://www150.statcan.gc.ca")
    if _echecs_site.get(site, 0) >= SEUIL_DISJONCTEUR:
        raise SourceError(f"{site} : ne répond pas pendant cette mise à jour (ignoré)")
    try:
        r = requests.post("https://www150.statcan.gc.ca/t1/wds/rest/getDataFromVectorsAndLatestNPeriods",
                          json=[{"vectorId": int(vecteur), "latestN": int(periodes)}], headers=HEADERS, timeout=(10, 120))
        pts = r.json()[0]["object"]["vectorDataPoint"]
    except (requests.Timeout, requests.ConnectionError) as e:
        _echecs_site[site] = _echecs_site.get(site, 0) + 1
        raise SourceError(f"Statistique Canada : {str(e)[:120]}")
    except (requests.RequestException, ValueError, KeyError, IndexError, TypeError) as e:
        raise SourceError(f"Statistique Canada {vecteur} : {str(e)[:120]}")
    return _clean(pd.Series({p["refPer"]: p["value"] for p in pts}))


def estat_japon(region: str = "全国", feuille: str = "A00101", mesure: str = "glissement", debut: str = "2000-01-01", **_) -> pd.Series:
    """Bureau des statistiques du Japon (e-Stat) : indice des prix «総合 » (ensemble), séries longues officielles, mensuel.
    L'identifiant du fichier est relu à chaque fois sur la page de liste, au cas où il changerait."""
    liste = ("https://www.e-stat.go.jp/stat-search/files?tstat=000001243876&toukei=00200573&cycle=0"
             "&tclass1=000001243880&tclass2=000001243882&layout=datalist&page=1&tclass3val=0")
    page = _get(liste, lent=True).text
    ids = re.findall(r"statInfId=(\d+)&(?:amp;)?fileKind=0", page)
    if not ids:
        raise SourceError("e-Stat : liste des fichiers illisible")
    r = _get("https://www.e-stat.go.jp/stat-search/file-download", params={"statInfId": ids[0], "fileKind": 0}, lent=True)
    try:
        df = pd.read_excel(io.BytesIO(r.content), sheet_name=feuille, header=None)
    except Exception as e:
        raise SourceError(f"e-Stat : fichier illisible ({str(e)[:100]})")
    texte = df.map(lambda v: "" if pd.isna(v) else str(v).strip())
    if not texte.apply(lambda c: c.str.contains(region)).any().any():
        raise SourceError(f"e-Stat : la feuille {feuille} ne concerne pas « {region} »")
    ligne_annees = next(i for i in range(len(df)) if texte.iloc[i].str.fullmatch(r"\d{4}年").sum() > 10)
    annees = {j: int(v[:4]) for j, v in texte.iloc[ligne_annees].items() if re.fullmatch(r"\d{4}年", v)}
    blocs, courant = [], {}
    for i in range(ligne_annees + 1, len(df)):         # la feuille empile plusieurs tableaux de 12 mois
        m = next((re.fullmatch(r"(\d{1,2})月", v) for v in texte.iloc[i] if re.fullmatch(r"\d{1,2}月", v)), None)
        if not m:
            continue
        if int(m.group(1)) == 1 and courant:
            blocs.append(courant); courant = {}
        for j, an in annees.items():
            courant[pd.Timestamp(an, int(m.group(1)), 1)] = df.iat[i, j]
    if courant:
        blocs.append(courant)
    series = []
    for bl in blocs:
        try:
            series.append(_clean(pd.Series(bl)))
        except SourceError:
            pass
    if not series:
        raise SourceError("e-Stat : aucun tableau mensuel lisible")
    indice = series[0]
    if mesure == "indice":
        s = indice
    else:
        # la variation sur un an officielle (calculée sur l'indice non arrondi) est le tableau qui colle au glissement de l'indice
        approx = (indice / indice.shift(12) - 1).dropna() * 100
        def ecart(x):
            j = pd.concat([x, approx], axis=1, join="inner").dropna().tail(60)
            return float((j.iloc[:, 0] - j.iloc[:, 1]).abs().median()) if len(j) >= 24 else 9e9
        cand = sorted(series[1:], key=ecart)
        if not cand or ecart(cand[0]) > 0.15:
            raise SourceError("e-Stat : variation sur un an officielle introuvable dans le fichier")
        s = cand[0]
    return s[s.index >= pd.Timestamp(debut)]


def cboe(indice: str = "VIX", debut: str = "2000-01-01", **_) -> pd.Series:
    """CBOE (officiel, sans clé) : historique quotidien de clôture d'un indice de volatilité, depuis 1990."""
    r = _get(f"https://cdn.cboe.com/api/global/us_indices/daily_prices/{indice.upper()}_History.csv", lent=True)
    try:
        df = pd.read_csv(io.StringIO(r.text))
        s = pd.Series(df["CLOSE"].values, index=pd.to_datetime(df["DATE"], format="%m/%d/%Y"))
    except (KeyError, ValueError) as e:
        raise SourceError(f"CBOE {indice} : format inattendu ({str(e)[:80]})")
    s = _clean(s)
    return s[s.index >= pd.Timestamp(debut)]


def eia(serie: str = "RBRTEd", debut: str = "2000-01-01", **_) -> pd.Series:
    """Agence américaine de l'énergie (officiel, sans clé) : ex. RBRTEd, Brent au comptant, chaque jour depuis 1987."""
    r = _get(f"https://www.eia.gov/dnav/pet/hist_xls/{serie}.xls", lent=True)
    try:
        df = pd.read_excel(io.BytesIO(r.content), sheet_name="Data 1", header=None, skiprows=3)
        s = pd.Series(pd.to_numeric(df[1], errors="coerce").values, index=pd.to_datetime(df[0], errors="coerce"))
        s = s[s.index.notna()]
    except Exception as e:
        raise SourceError(f"EIA {serie} : fichier illisible ({str(e)[:80]})")
    s = _clean(s)
    return s[s.index >= pd.Timestamp(debut)]


def gold_api(symbole: str = "XAU", **_) -> pd.Series:
    """gold-api.com (gratuit, sans clé) : cours du moment seulement. Sert de secours : il prolonge l'historique déjà en mémoire."""
    js = _get(f"https://api.gold-api.com/price/{symbole}").json()
    try:
        jour = pd.Timestamp(js["updatedAt"]).tz_convert("UTC").tz_localize(None).normalize()
        return _clean(pd.Series({jour: float(js["price"])}))
    except (KeyError, ValueError, TypeError) as e:
        raise SourceError(f"gold-api {symbole} : format inattendu ({e})")


_BM: dict = {}


def banque_mondiale(indicateur: str, pays: str, groupe: str = "", debut: str = "2000-01-01", source_bm: int | None = None, **_) -> pd.Series:
    """Banque mondiale (API publique, sans clé), annuel : PV.EST (stabilité politique, gouvernance), SP.POP.DPND
    (dépendants pour 100 actifs), NY.GDP.MKTP.CN (PIB nominal en monnaie locale).
    Une seule requête par indicateur pour tous les pays (l'API est lente) ; depuis 2024 le code est GOV_WGI_… (source 3)."""
    if _BM.get(indicateur, 0) is None:
        raise SourceError(f"Banque mondiale {indicateur} : déjà en échec pendant cette mise à jour")
    if indicateur not in _BM:
        liste = groupe or pays                     # nos pays seulement (« all » est trop lourd pour l'API)
        gouvernance = indicateur.endswith(".EST") or indicateur.startswith("GOV_WGI_")
        codes = ([f"GOV_WGI_{indicateur}"] if gouvernance and not indicateur.startswith("GOV_WGI_") else []) + [indicateur]
        if source_bm:                   # autre base de la Banque mondiale (ex. 20 : dette publique trimestrielle)
            an = pd.Timestamp.now().year       # 6 ans suffisent (dernière valeur et la précédente) ; plus, l'API répond 502
            params = {"format": "json", "per_page": 2000, "date": f"{an - 6}Q1:{an}Q4", "source": source_bm}
        elif gouvernance:               # indicateurs de gouvernance (base 3)
            params = {"format": "json", "per_page": 2000, "date": "2000:2035", "source": 3}
        else:                           # démographie, PIB : base par défaut (WDI), les 30 dernières années de chaque pays
            params = {"format": "json", "per_page": 2000, "mrv": 30}
        vus = []
        for code in codes:
            try:
                js = _get(f"https://api.worldbank.org/v2/country/{liste}/indicator/{code}", lent=True, params=params).json()
            except (SourceError, ValueError) as e:
                vus.append(f"{code} : {str(e).rsplit(' : ', 1)[-1][:200]}")     # la raison, sans la longue adresse
                if not source_bm or ";" not in liste:
                    continue
                lignes = []                    # requête trop lourde pour l'API : un pays à la fois
                for iso in liste.split(";"):
                    try:
                        r = _get(f"https://api.worldbank.org/v2/country/{iso}/indicator/{code}", lent=True, params=params).json()
                        if isinstance(r, list) and len(r) > 1 and r[1]:
                            lignes += r[1]
                    except (SourceError, ValueError):
                        continue
                if not lignes:
                    continue
                js = [{}, lignes]
            if not (isinstance(js, list) and len(js) > 1 and js[1]):
                vus.append(f"{code} : {str(js)[:80]}")
                continue
            par_pays: dict = {}
            for o in js[1]:
                iso = o.get("countryiso3code") or (o.get("country") or {}).get("id")
                d = str(o.get("date", ""))
                if iso and o.get("value") is not None and (d.isdigit() or re.fullmatch(r"\d{4}Q[1-4]", d)):
                    date = pd.Timestamp(int(d), 1, 1) if d.isdigit() else pd.Timestamp(int(d[:4]), 3 * int(d[-1]) - 2, 1)
                    par_pays.setdefault(iso, {})[date] = o["value"]
            _BM[indicateur] = par_pays
            break
        else:
            _BM[indicateur] = None
            raise SourceError(f"Banque mondiale {indicateur} : aucune donnée ({' ; '.join(vus)[-400:]})")
    d = _BM[indicateur].get(pays)
    if not d:
        raise SourceError(f"Banque mondiale {indicateur} : pas de valeur pour {pays}")
    s = _clean(pd.Series(d))
    return s[s.index >= pd.Timestamp(debut)]


def cnbc(symbole: str, debut: str = "2000-01-01", taux: bool = False, **_) -> pd.Series:
    """CNBC (gratuit, sans clé) : environ 2 ans de clôtures quotidiennes. Secours de Yahoo : raccordé à l'historique en
    mémoire. La séance du jour (date UTC) est toujours écartée : en secours, mieux vaut un jour de retard qu'un cours provisoire."""
    import time as _time
    js = {}
    for essai in range(2):      # CNBC renvoie parfois une réponse vide (sans « barData ») ou une erreur 503 : un second essai suffit
        try:
            js = _get("https://ts-api.cnbc.com/harmony/app/charts/1Y.json", params={"symbol": symbole}).json()
        except (SourceError, ValueError):
            if essai:
                raise
            js = {}
        if isinstance(js, dict) and js.get("barData"):
            break
        _time.sleep(3)
    try:
        barres = js["barData"]["priceBars"]
        s = pd.Series({pd.Timestamp(b["tradeTime"][:8]): float(b["close"]) for b in barres if float(b["close"]) > 0})
    except (KeyError, TypeError, ValueError) as e:
        raise SourceError(f"CNBC {symbole} : format inattendu ({str(e)[:80]})")
    s = _clean(s)
    s = s[s.index < pd.Timestamp.now(tz="UTC").tz_localize(None).normalize()]
    if not len(s):
        raise SourceError(f"CNBC {symbole} : aucune clôture")
    if taux and not (-2 < float(s.median()) < 30):     # un rendement, jamais un prix d'obligation
        raise SourceError(f"CNBC {symbole} : valeurs hors d'un rendement plausible (médiane {s.median():.2f})")
    return s[s.index >= pd.Timestamp(debut)]


_FED_H6: dict = {}


def fed_h6(serie: str = "M2.M", debut: str = "2000-01-01", **_) -> pd.Series:
    """Réserve fédérale, publication H.6 (officiel, sans clé) : masse monétaire. Archive complète depuis 1959,
    téléchargée une fois par mise à jour. M2.M = M2 désaisonnalisée, mensuelle, en milliards de dollars."""
    if "xml" not in _FED_H6:
        import zipfile
        r = _get("https://www.federalreserve.gov/datadownload/Output.aspx", params={"rel": "H6", "filetype": "zip"}, lent=True)
        try:
            _FED_H6["xml"] = zipfile.ZipFile(io.BytesIO(r.content)).read("H6_data.xml").decode("utf-8", "replace")
        except Exception as e:
            raise SourceError(f"Fed H.6 : archive illisible ({str(e)[:80]})")
    x = _FED_H6["xml"]
    m = re.search(r'<[\w:]*Series\b[^>]*SERIES_NAME="' + re.escape(serie) + r'"[^>]*>(.*?)</[\w:]*Series>', x, re.S)
    if not m:
        raise SourceError(f"Fed H.6 : série {serie} introuvable")
    obs = {}
    for o in re.finditer(r"<[\w:]*Obs\b([^>]*)/?>", m.group(1)):
        a = dict(re.findall(r'(\w+)="([^"]*)"', o.group(1)))
        if "TIME_PERIOD" in a and a.get("OBS_VALUE") not in (None, "", "ND"):
            obs[_period_to_date(a["TIME_PERIOD"][:7])] = a["OBS_VALUE"]
    s = _clean(pd.Series(obs))
    return s[s.index >= pd.Timestamp(debut)]


_OWID: dict = {}
OWID_URLS = ["https://raw.githubusercontent.com/owid/energy-data/master/owid-energy-data.csv",
             "https://owid-public.owid.io/data/energy/owid-energy-data.csv"]


def owid_energie(iso3: str, url: int = 0, debut: str = "2000-01-01", **_) -> pd.Series:
    """Autosuffisance énergétique, en % : production d'énergie primaire du pays ÷ sa consommation (Energy Institute,
    Statistical Review of World Energy, repris par Our World in Data, gratuit, annuel).
    Production = charbon + gaz + pétrole extraits + nucléaire + renouvelables (produits sur place par nature).
    L'Energy Institute ne détaille plus la production des petits producteurs : quand elle s'arrête alors qu'elle valait
    moins de 3 % de la consommation, elle est comptée comme nulle ; au-delà, l'année est écartée (jamais inventée)."""
    if url not in _OWID:
        try:
            r = _get(OWID_URLS[url], lent=True)
            _OWID[url] = pd.read_csv(io.StringIO(r.text), usecols=["iso_code", "year", "primary_energy_consumption", "coal_production",
                                                                 "gas_production", "oil_production", "nuclear_consumption", "renewables_consumption"])
        except (SourceError, ValueError) as e:
            _OWID[url] = None
            raise SourceError(f"Our World in Data (énergie) : {str(e)[:100]}")
    if _OWID[url] is None:
        raise SourceError("Our World in Data (énergie) : déjà en échec pendant cette mise à jour")
    x = _OWID[url][_OWID[url].iso_code == iso3].set_index("year").sort_index()
    pc = x["primary_energy_consumption"].dropna()
    if not len(pc):
        raise SourceError(f"Our World in Data (énergie) : pas de consommation pour {iso3}")
    tot = x["nuclear_consumption"].fillna(0) + x["renewables_consumption"].fillna(0)
    for c in ("coal_production", "gas_production", "oil_production"):
        s = x[c].copy()
        lv = s.last_valid_index()
        if lv is None:
            s = s.fillna(0)                                   # jamais producteur
        elif lv < pc.index.max() and lv in pc.index and s[lv] / pc[lv] < 0.03:
            s.loc[s.index > lv] = s.loc[s.index > lv].fillna(0)
        tot = tot + s
    r = (tot / pc * 100).dropna()
    r.index = [pd.Timestamp(int(a), 1, 1) for a in r.index]
    r = _clean(r)
    return r[r.index >= pd.Timestamp(debut)]


_FED_DDP: dict = {}


def fed_ddp(rel: str, description: str, debut: str = "2000-01-01", **_) -> pd.Series:
    """Réserve fédérale, portail de téléchargement (officiel, sans clé) : publication `rel` (ex. H41, bilan hebdomadaire),
    série choisie par sa description officielle (expression régulière), pas par un code deviné.
    Si plusieurs séries conviennent, la plus courte description l'emporte ; si aucune, l'erreur liste les plus proches."""
    if rel not in _FED_DDP:
        import zipfile
        r = _get("https://www.federalreserve.gov/datadownload/Output.aspx", params={"rel": rel, "filetype": "zip"}, lent=True)
        try:
            z = zipfile.ZipFile(io.BytesIO(r.content))
            nom = next(n for n in z.namelist() if n.lower().endswith("_data.xml"))
            _FED_DDP[rel] = z.read(nom).decode("utf-8", "replace")
        except Exception as e:
            raise SourceError(f"Fed {rel} : archive illisible ({str(e)[:80]})")
    x = _FED_DDP[rel]
    motif = re.compile(description, re.I)
    blocs = []
    for m in re.finditer(r"<[\w:]*Series\b([^>]*)>(.*?)</[\w:]*Series>", x, re.S):
        tete = m.group(2).split("<frb:Obs", 1)[0].split("<Obs", 1)[0]
        textes = " ".join(re.findall(r"<[\w:]*AnnotationText[^>]*>(.*?)</[\w:]*AnnotationText>", tete, re.S)) or m.group(1)
        blocs.append((textes, m.group(2)))
    bons = sorted([b for b in blocs if motif.search(b[0])], key=lambda b: len(b[0]))
    if not bons:
        proches = [b[0][:90] for b in blocs if "total" in b[0].lower()][:4]
        raise SourceError(f"Fed {rel} : aucune série « {description} » (exemples : {' | '.join(proches)})")
    obs = {}
    for o in re.finditer(r"<[\w:]*Obs\b([^>]*)/?>", bons[0][1]):
        a = dict(re.findall(r'(\w+)="([^"]*)"', o.group(1)))
        if "TIME_PERIOD" in a and a.get("OBS_VALUE") not in (None, "", "ND"):
            obs[_period_to_date(a["TIME_PERIOD"])] = a["OBS_VALUE"]
    s = _clean(pd.Series(obs))
    if not len(s):
        raise SourceError(f"Fed {rel} : série vide")
    return s[s.index >= pd.Timestamp(debut)]


def coinmetrics(metrique: str, actif: str = "btc", diviser_par: str = "", debut: str = "2010-01-01", **_) -> pd.Series:
    """Coin Metrics, API communautaire (gratuite, sans clé, licence Creative Commons) : données de la chaîne du bitcoin.
    `diviser_par` : seconde mesure du même jour (ex. capitalisation réalisée ÷ offre = prix réalisé)."""
    mesures = metrique + ("," + diviser_par if diviser_par else "")
    url = "https://community-api.coinmetrics.io/v4/timeseries/asset-metrics"
    params = {"assets": actif, "metrics": mesures, "frequency": "1d", "start_time": debut[:10], "page_size": 10000}
    lignes = []
    for _ in range(10):
        js = _get(url, params=params, lent=True).json()
        lignes += js.get("data", [])
        url, params = js.get("next_page_url"), None
        if not url:
            break
    obs = {}
    for x in lignes:
        try:
            v = float(x[metrique])
            if diviser_par:
                v /= float(x[diviser_par])
            obs[pd.Timestamp(x["time"][:10])] = v
        except (KeyError, TypeError, ValueError, ZeroDivisionError):
            continue
    s = _clean(pd.Series(obs))
    if not len(s):
        raise SourceError(f"Coin Metrics {mesures} : aucune donnée")
    return s


def bgeometrics(metrique: str, debut: str = "2010-01-01", **_) -> pd.Series:
    """BGeometrics (bitcoin-data.com), offre gratuite sans clé : données de la chaîne du bitcoin, 4 dernières années.
    Limite : 15 requêtes par jour ; une seule par relevé. L'historique s'allonge ensuite en mémoire."""
    js = _get(f"https://bitcoin-data.com/v1/{metrique}", lent=True).json()
    if isinstance(js, dict):
        js = js.get("data") or js.get("values") or []
    champ = metrique.replace("-", "_")
    obs = {}
    for x in js:
        if not isinstance(x, dict):
            continue
        d = x.get("d") or x.get("date") or x.get("day")
        v = x.get(metrique, x.get(champ))
        if v is None:      # sinon : le seul champ numérique autre que la date
            nums = [w for k, w in x.items() if k not in ("d", "date", "day", "unixTs") and isinstance(w, (int, float, str))]
            v = nums[0] if len(nums) == 1 else None
        try:
            obs[pd.Timestamp(str(d)[:10])] = float(v)
        except (TypeError, ValueError):
            continue
    s = _clean(pd.Series(obs))
    if not len(s):
        raise SourceError(f"BGeometrics {metrique} : aucune donnée")
    return s[s.index >= pd.Timestamp(debut)]


def hauteur_bitcoin(**_) -> pd.Series:
    """Nombre de blocs de la chaîne du bitcoin aujourd'hui (Blockchain.com, puis mempool.space en secours)."""
    for url in ("https://blockchain.info/q/getblockcount", "https://mempool.space/api/blocks/tip/height"):
        try:
            h = int(_get(url).text.strip())
            if h > 800_000:
                return pd.Series([float(h)], index=[pd.Timestamp.now("UTC").tz_localize(None).normalize()])
        except (SourceError, ValueError):
            continue
    raise SourceError("hauteur de la chaîne du bitcoin indisponible")


def _point_du_jour(v, nom: str) -> pd.Series:
    if v is None or not float(v) > 0:
        raise SourceError(f"{nom} : valeur absente")
    return pd.Series({pd.Timestamp.now(tz="UTC").tz_localize(None).normalize(): float(v)})


def coingecko_global(**_) -> pd.Series:
    """CoinGecko (gratuit, sans clé) : capitalisation totale de toutes les cryptomonnaies suivies, en dollars, calculée sur
    les jetons en circulation (pas ceux qui restent à émettre). Une valeur par relevé ; l'historique s'allonge en mémoire."""
    js = _get("https://api.coingecko.com/api/v3/global").json()
    try:
        return _point_du_jour(js["data"]["total_market_cap"]["usd"], "CoinGecko")
    except (KeyError, TypeError) as e:
        raise SourceError(f"CoinGecko global : format inattendu ({str(e)[:80]})")


def coinpaprika_global(**_) -> pd.Series:
    """CoinPaprika (gratuit, sans clé) : même mesure, calculée sur sa propre liste de cryptomonnaies."""
    js = _get("https://api.coinpaprika.com/v1/global").json()
    try:
        return _point_du_jour(js["market_cap_usd"], "CoinPaprika")
    except (KeyError, TypeError) as e:
        raise SourceError(f"CoinPaprika global : format inattendu ({str(e)[:80]})")


def blockchain_info(graphique: str, debut: str = "2010-01-01", **_) -> pd.Series:
    """Blockchain.com, graphiques publics (gratuits, sans clé) : ex. hash-rate, mvrv."""
    # « all » donne l'historique (points espacés) ; « 1year » donne l'année récente, jour par jour, jusqu'à la veille
    obs = {}
    for duree in ("all", "1year"):
        js = _get(f"https://api.blockchain.info/charts/{graphique}", params={"timespan": duree, "format": "json", "sampled": "false"}, lent=True).json()
        obs.update({pd.Timestamp(int(p["x"]), unit="s").normalize(): p["y"] for p in js.get("values", [])})
    s = _clean(pd.Series(obs))
    if not len(s):
        raise SourceError(f"Blockchain.com {graphique} : aucune donnée")
    return s[s.index >= pd.Timestamp(debut)]


# --- NBER : dates officielles des récessions américaines (liste courte, mise à jour à la main) ---------------
def nber(recessions: list, debut: str = "2000-01-01", **_) -> pd.Series:
    """1 pendant une récession (du mois suivant le pic jusqu'au creux inclus, convention du NBER), 0 sinon."""
    mois = pd.date_range(debut, pd.Timestamp.today().normalize(), freq="MS")
    s = pd.Series(0.0, index=mois)
    for r in recessions:
        s[(s.index > pd.Timestamp(str(r["pic"]))) & (s.index <= pd.Timestamp(str(r["creux"])))] = 1.0
    return s


def bis_eer(pays: str, debut: str = "2000-01-01", **_) -> pd.Series:
    """Taux de change effectif nominal large (BRI), indice : la monnaie face à un large panier de devises."""
    try:
        return _bis_csv("WS_EER", f"D.N.B.{pays}", debut)
    except SourceError:
        return _bis_csv("WS_EER", f"M.N.B.{pays}", debut)


SOURCES = {"fred": fred, "coinbase": coinbase, "bigmac": bigmac, "ecb_serie": ecb_serie, "dbnomics": dbnomics, "fred_cross": fred_cross, "ecb": ecb, "eurostat": eurostat, "oecd": oecd, "yahoo": yahoo, "imf": imf, "bis_change": bis_change, "bis_taux": bis_taux, "imf_weo": imf_weo, "stooq": stooq, "bis_immo": bis_immo, "tresor_us": tresor_us, "bls": bls, "nber": nber, "bis_eer": bis_eer, "nyfed": nyfed, "mof_japon": mof_japon, "bundesbank": bundesbank, "banque_canada": banque_canada, "rba": rba, "banque_angleterre": banque_angleterre, "ons": ons, "abs_aus": abs_aus, "statcan": statcan, "estat_japon": estat_japon, "cboe": cboe, "eia": eia, "gold_api": gold_api, "banque_mondiale": banque_mondiale, "cnbc": cnbc, "fed_h6": fed_h6, "owid_energie": owid_energie, "fed_ddp": fed_ddp, "bis_credit": bis_credit, "hkma": hkma, "coinmetrics": coinmetrics, "blockchain_info": blockchain_info, "bgeometrics": bgeometrics, "hauteur_bitcoin": hauteur_bitcoin, "coingecko_global": coingecko_global, "coinpaprika_global": coinpaprika_global, "imf_weo_dbnomics": imf_weo_dbnomics, "bis_credit_dbnomics": bis_credit_dbnomics}


def libelle(src: dict) -> str:
    t = src["type"]
    return {
        "fred": f"FRED {src.get('id')}",
        "fred_cross": f"FRED {src.get('id')} (via dollar)",
        "ecb": f"BCE {src.get('devise')}",
        "eurostat": f"Eurostat {src.get('dataset', '')} {src.get('geo')}".replace("  ", " "),
        "ecb_serie": f"BCE {src.get('flux')}",
        "oecd": "OCDE",
        "bigmac": "The Economist (Big Mac)",
        "dbnomics": f"DBnomics ({src.get('fournisseur', 'OCDE')})",
        "coinbase": f"Coinbase {src.get('produit')}",
        "yahoo": f"Yahoo {src.get('ticker')}",
        "imf": f"FMI {src.get('flux')}",
        "bis_change": "BRI (changes)",
        "bis_taux": "BRI (taux directeurs)",
        "imf_weo": f"FMI (WEO) {src.get('indicateur')}",
        "imf_weo_dbnomics": f"FMI (WEO) {src.get('indicateur')} via DBnomics",
        "bis_credit_dbnomics": "BRI (crédit) via DBnomics",
        "coingecko_global": "CoinGecko",
        "coinpaprika_global": "CoinPaprika",
        "stooq": f"Stooq {src.get('symbole')}",
        "bis_immo": "BRI (immobilier)",
        "tresor_us": "Trésor américain",
        "bls": "BLS (statistiques du travail)",
        "nber": "NBER (dates officielles)",
        "bis_eer": "BRI (change effectif)",
        "nyfed": "Fed de New York (officiel)",
        "mof_japon": "Ministère des Finances du Japon (officiel)",
        "bundesbank": "Bundesbank (officiel)",
        "banque_canada": "Banque du Canada (officiel)",
        "rba": "Banque de réserve d'Australie (officiel)",
        "banque_angleterre": "Banque d'Angleterre (officiel)",
        "ons": "ONS britannique (officiel)",
        "abs_aus": "Bureau australien des statistiques (officiel)",
        "statcan": "Statistique Canada (officiel)",
        "estat_japon": "Bureau des statistiques du Japon (officiel)",
        "cboe": "CBOE (officiel)",
        "eia": "Agence américaine de l'énergie, EIA (officiel)",
        "gold_api": "gold-api.com (cours du moment)",
        "banque_mondiale": "Banque mondiale (officiel)",
        "cnbc": "CNBC (secours)",
        "fed_h6": "Réserve fédérale, H.6 (officiel)",
        "bis_credit": "BRI (officiel)",
        "coinmetrics": "Coin Metrics (communautaire)",
        "blockchain_info": "Blockchain.com",
        "bgeometrics": "BGeometrics (offre gratuite)",
        "hauteur_bitcoin": "Blockchain.com / mempool.space",
        "hkma": "Autorité monétaire de Hong Kong (officiel)",
        "fed_ddp": f"Réserve fédérale, {src.get('rel')} (officiel)",
        "owid_energie": "Energy Institute via Our World in Data" + (" (miroir)" if src.get("url") else ""),
    }.get(t, t)
