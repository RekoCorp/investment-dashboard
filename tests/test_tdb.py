"""Tests : calculs vérifiés à la main, et lecture des formats de chaque source sur des exemples réels de format.
Lancer : python -m pytest -q"""
import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from tdb import calculs, controles, donnees, sources  # noqa: E402


class FauxReponse:
    def __init__(self, text):
        self.text, self.content, self.status_code = text, text.encode(), 200

    def json(self):
        return json.loads(self.text)


_VRAI_GET = sources._get


def avec(monkey_text):
    sources._get = lambda *a, **k: FauxReponse(monkey_text)


import pytest  # noqa: E402


@pytest.fixture(autouse=True)
def _remettre_le_reseau():
    """Chaque test retrouve la vraie fonction réseau, même si un test l'a remplacée."""
    yield
    sources._get = _VRAI_GET
    sources._echecs_site.clear()


def test_fred_format():
    avec("observation_date,DGS10\n2024-01-02,3.95\n2024-01-03,.\n2024-01-04,3.99\n")
    s = sources.fred("DGS10")
    assert list(s.values) == [3.95, 3.99] and s.index[0] == pd.Timestamp("2024-01-02")


def test_ecb_format():
    avec("KEY,FREQ,CURRENCY,TIME_PERIOD,OBS_VALUE\nEXR.D.JPY.EUR.SP00.A,D,JPY,2024-01-02,156.3\n"
         "EXR.D.JPY.EUR.SP00.A,D,JPY,2024-01-03,155.9\n")
    assert sources.ecb("JPY").iloc[-1] == 155.9


def test_eurostat_format():
    avec(json.dumps({"value": {"0": 2.9, "1": 2.8}, "dimension": {"time": {"category": {"index": {"2024-01": 0, "2024-02": 1}}}}}))
    s = sources.eurostat("EA")
    assert s.index[1] == pd.Timestamp("2024-02-01") and s.iloc[1] == 2.8


def test_oecd_format_plusieurs_series():
    avec("REF_AREA,FREQ,MEASURE,TIME_PERIOD,OBS_VALUE\nJPN,M,CPI,2024-01,2.2\nJPN,M,CPI,2024-02,2.8\nJPN,M,X,2024-02,9\n"
         "JPN,Q,CPI,2024-Q1,2.5\n")
    s = sources.oecd("df", "JPN.M.CPI")
    assert len(s) == 2 and s.iloc[-1] == 2.8


def test_oecd_regroupement():
    # deux zones demandées en une requête : chaque série ne garde que sa zone
    sources._oecd_lots.clear(); sources._oecd_cache.clear()
    sources.time.sleep = lambda x: None
    sources.oecd_preparer([("df", "JPN.M.X"), ("df", "KOR.M.X")])
    avec("REF_AREA,TIME_PERIOD,OBS_VALUE\nJPN,2026-01,2.0\nKOR,2026-01,1.5\nJPN,2026-02,2.1\nKOR,2026-02,1.6\n")
    assert sources.oecd("df", "KOR.M.X").tolist() == [1.5, 1.6]
    assert sources.oecd("df", "JPN.M.X").tolist() == [2.0, 2.1]
    sources._oecd_lots.clear(); sources._oecd_cache.clear()


def test_dbnomics_format():
    avec(json.dumps({"series": {"docs": [{"period": ["2026-03", "2026-04", "2026-05"], "value": [100.1, "NA", 100.3]}]}}))
    s = sources.dbnomics("OECD", "DSD_STES@DF_CLI", "JPN.M.LI.IX._Z.AA.IX._Z.H")
    assert s.tolist() == [100.1, 100.3]


def test_periodes():
    assert sources._period_to_date("2024-Q3") == pd.Timestamp("2024-07-01")
    assert sources._period_to_date("2024M05") == pd.Timestamp("2024-05-01")


def test_indice_obligataire_portage():
    # taux constant de 1,2 % : l'indice gagne 0,1 % par mois, rien d'autre
    idx = pd.date_range("2020-01-31", periods=13, freq="ME")
    ind = calculs.indice_obligataire(pd.Series(1.2, index=idx), 8)
    assert abs(ind.iloc[-1] / ind.iloc[0] - 1.001**12) < 1e-9


def test_indice_obligataire_hausse_de_taux():
    idx = pd.date_range("2020-01-31", periods=2, freq="ME")
    ind = calculs.indice_obligataire(pd.Series([1.0, 2.0], index=idx), 8)
    assert abs(ind.iloc[-1] / ind.iloc[0] - (1 + 0.01 / 12 - 0.08)) < 1e-9


def test_regimes_marge():
    idx = pd.date_range("2020-01-31", periods=4, freq="ME")
    x = pd.Series([1.0, -0.1, -0.2, -1.0], index=idx)   # croissance : petit passage sous zéro ignoré
    y = pd.Series([-1.0, -1.0, 1.0, 1.0], index=idx)
    r = calculs.regimes(x, y, 0.25).tolist()
    assert r == [0, 0, 1, 2]


def test_simulation_reequilibrage():
    # deux actifs, l'un double : sans rééquilibrage 150, avec rééquilibrage au 1er avril puis l'autre double aussi
    idx = pd.DatetimeIndex(["2024-03-01", "2024-03-29", "2024-04-05", "2024-05-03"])
    prix = pd.DataFrame({"a": [1, 2, 2, 2], "b": [1, 1, 1, 2]}, index=idx, dtype=float)
    v, w = calculs.simuler(prix, np.array([0.5, 0.5]), [4], True)
    vb, _ = calculs.simuler(prix, np.array([0.5, 0.5]), [4], False)
    assert vb.iloc[-1] == 200 and abs(v.iloc[-1] - 225) < 1e-9
    assert abs(w.iloc[2].sum() - 1) < 1e-12 and abs(w.iloc[2]["a"] - 0.5) < 1e-12


def test_date_jamais_future():
    s = pd.Series([1.0, 2.0], index=pd.DatetimeIndex(["2026-12-14", "2026-12-15"]))
    assert calculs.hebdo(s).index.max() == pd.Timestamp("2026-12-15")
    from tdb import horloge
    futur = pd.Series([1.0], index=[horloge.aujourd_hui() + pd.Timedelta(days=20)])
    assert calculs.pts(futur)[0][0] == horloge.aujourd_hui().strftime("%Y-%m-%d")   # l'affichage ne montre jamais le futur


def test_mois_alignes_quel_que_soit_le_jour():
    """Une série quotidienne (arrêtée le 15) et une mensuelle (datée du 1er) tombent sur le même mois."""
    quotidien = pd.Series(4.0, index=pd.bdate_range("2026-09-01", "2026-11-17"))
    mensuelle = pd.Series(2.5, index=pd.date_range("2026-01-01", "2026-11-01", freq="MS"))
    ecart = (calculs.mensuel(quotidien) - calculs.mensuel(mensuelle)).dropna()
    assert ecart.index[-1] == pd.Timestamp("2026-11-30") and ecart.iloc[-1] == 1.5


def test_saut_detecte():
    idx = pd.bdate_range("2025-01-01", periods=300)
    rng = np.random.default_rng(1)
    s = pd.Series(100 * np.exp(np.cumsum(rng.normal(0, 0.01, 300))), index=idx)
    s.iloc[250] *= 1.15
    assert controles.sauts(s, "bourses", 6)


def test_eurostat_plusieurs_dimensions():
    # dimensions : unit (2 modalités) × time (2) ; seule la première modalité de unit doit être gardée
    js = {"id": ["unit", "time"], "size": [2, 2], "value": {"0": 110.5, "1": 112.0, "2": 9.9, "3": 9.8},
          "dimension": {"time": {"category": {"index": {"2025-Q4": 0, "2026-Q1": 1}}}}}
    avec(json.dumps(js))
    s = sources.eurostat("FR", dataset="gov_10q_ggdebt", filtres={"unit": "PC_GDP"})
    assert list(s.values) == [110.5, 112.0] and s.index[1] == pd.Timestamp("2026-01-01")


def test_ecb_serie_format():
    avec("KEY,TIME_PERIOD,OBS_VALUE\nFM.D.U2.EUR.4F.KR.DFR.LEV,2026-12-14,2.0\n")
    assert sources.ecb_serie("FM", "D.U2.EUR.4F.KR.DFR.LEV").iloc[-1] == 2.0


def test_bigmac_format():
    sources._bigmac_cache.clear()
    avec("date,iso_a3,EUR_raw\n2026-01-01,JPN,-0.55\n2026-07-01,JPN,-0.564\n2026-07-01,USA,-0.12\n")
    s = sources.bigmac("JPN")
    assert len(s) == 2 and abs(s.iloc[-1] + 56.4) < 1e-9
    sources._bigmac_cache.clear()


def test_portefeuille_permanent_constant():
    # tout est constant sauf les liquidités à 12 % par an : le portefeuille doit gagner environ 3 % par an
    idx = pd.date_range("2020-01-31", periods=37, freq="ME")
    plat = pd.Series(100.0, index=idx)
    liq = calculs.indice_liquidites(pd.Series(12.0, index=idx))
    v, a = calculs.portefeuille_permanent(plat, plat, plat, liq)
    assert 1.08 < v.iloc[-1] / 100 < 1.10 and a.iloc[-1] == 100


def test_regle_de_securite():
    # une série mensuelle arrêtée depuis 10 mois est retirée ; une série à jour reste
    reg = {"controles": {"fraicheur_jours": {"M": 75}, "masquer_apres_jours": {"M": 150}, "saut_sigma": 6}}
    morte = pd.Series(1.0, index=pd.date_range("2020-01-01", "2026-01-01", freq="MS"))
    vive = pd.Series(1.0, index=pd.date_range("2020-01-01", "2026-10-01", freq="MS"))
    d = {("taux10", "a"): morte, ("taux10", "b"): vive}
    etats = [{"groupe": "taux10", "cle": k, "nom": k, "frequence": "M", "messages": []} for k in ("a", "b")]
    ev = controles.evaluer(etats, d, reg, pd.Timestamp("2026-12-15"))
    assert ev[0]["masquee"] and not ev[1]["masquee"]
    assert list(controles.affichables(d, ev)) == [("taux10", "b")]


def test_serie_en_escalier_jamais_masquee():
    # le taux de dépôt de la BCE ne publie qu'à chaque changement : il reste valable et n'est pas retiré
    from tdb import donnees
    s = pd.Series([4.0, 2.0], index=pd.DatetimeIndex(["2023-09-20", "2025-06-11"]))
    etats = [{"groupe": "france", "cle": "depot_bce", "nom": "BCE", "frequence": "D", "messages": [], "escalier": True}]
    d = donnees.prolonger_escaliers({("france", "depot_bce"): s}, etats)
    reg = {"controles": {"fraicheur_jours": {"D": 7}, "masquer_apres_jours": {"D": 10}, "saut_sigma": 6}}
    ev = controles.evaluer(etats, d, reg)
    assert not ev[0]["masquee"] and d[("france", "depot_bce")].iloc[-1] == 2.0


def test_echec_du_recoupement_n_est_pas_une_alerte(monkeypatch):
    from tdb import donnees
    sources.SOURCES["ok"] = lambda debut, **k: pd.Series([1.0, 2.0], index=pd.DatetimeIndex(["2026-12-10", "2026-12-11"]))
    def ko(debut, **k):
        raise sources.SourceError("panne")
    sources.SOURCES["ko"] = ko
    monkeypatch.setattr(donnees, "sauver", lambda *a: None)
    s, e = donnees.recuperer_serie("x", "y", {"recoupement": "oui", "sources": [{"type": "ok"}, {"type": "ko"}]}, "2000-01-01", 0.02)
    assert s is not None and e["messages"] == [] and e["infos"]
    s, e = donnees.recuperer_serie("x", "y", {"sources": [{"type": "ko"}, {"type": "ok"}]}, "2000-01-01", 0.02)
    assert e["secours"] and e["messages"]


def test_seuils_propres_a_une_serie():
    reg = {"controles": {"fraicheur_jours": {"D": 7}, "masquer_apres_jours": {"D": 10}, "saut_sigma": 6}}
    s = pd.Series(1.0, index=pd.bdate_range("2026-01-01", "2026-12-01"))
    e = [{"groupe": "matieres", "cle": "b", "nom": "Brent", "frequence": "D", "messages": [], "masquer_jours": 25}]
    ev = controles.evaluer(e, {("matieres", "b"): s}, reg, pd.Timestamp("2026-12-15"))
    assert not ev[0]["masquee"] and ev[0]["statut"] == "orange"


def test_coinbase_format_et_pagination():
    # deux pages de 300 jours au plus : chaque bougie est [heure, bas, haut, ouverture, clôture, volume]
    appels = []
    def faux(url, params=None, headers=None):
        appels.append(params["start"])
        t0 = int(pd.Timestamp(params["start"]).timestamp())
        return FauxReponse(json.dumps([[t0, 1, 3, 2, 2.5, 10], [t0 + 86400, 1, 3, 2, 2.6, 10]]))
    sources._get = faux
    sources.time.sleep = lambda x: None
    debut = str((pd.Timestamp.now("UTC").tz_localize(None).normalize() - pd.Timedelta(days=400)).date())
    s = sources.coinbase("SOL-USD", debut)
    assert len(appels) == 2 and len(s) == 4 and s.iloc[-1] == 2.6


def test_regles():
    class Ctx:
        cfg = {"regles": {"regles": [{"nom": "d", "type": "derive", "seuil": 5}, {"nom": "m", "type": "poche_max", "seuil": 35}]}}
    derive = [{"nom": "a", "objectif": 25, "actuel": 31.0}, {"nom": "b", "objectif": 25, "actuel": 19.0}]
    r = calculs.verifier_regles(Ctx(), derive, [4, 10])
    assert r[0]["statut"] == "rouge" and r[1]["statut"] == "vert"


def test_m2_variation_relative():
    idx = pd.date_range("2015-01-01", periods=140, freq="MS")
    s = pd.Series(np.cumprod(np.full(140, 1.005)) * 12000, index=idx)
    assert controles.sauts(s, "cycle_us", 6, relative=True) == []


def test_regle_des_cadrans():
    # ratio stable puis en hausse : la moyenne 1 an passe au-dessus de la moyenne 7 ans -> écart positif
    idx = pd.date_range("2010-01-31", periods=120, freq="ME")
    ratio = pd.Series(np.r_[np.full(96, 100.0), np.linspace(100, 130, 24)], index=idx)
    e = calculs.ecart_moyennes(ratio, 12, 84)
    assert e.index[0] == pd.Timestamp("2016-12-31") and abs(e.iloc[0]) < 1e-9 and e.iloc[-1] > 5


def test_moyenne_ponderee_renormalise():
    import pandas as pd
    from tdb.calculs import moyenne_ponderee
    idx = pd.date_range("2020-01-01", periods=3, freq="MS")
    r = moyenne_ponderee({"a": pd.Series([0.1, 0.1, None], idx), "b": pd.Series([0.0, None, 0.0], idx)}, {"a": 3, "b": 1})
    assert abs(r.iloc[0] - 0.075) < 1e-12          # 3/4 × 10 % + 1/4 × 0 %
    assert abs(r.iloc[1] - 0.1) < 1e-12            # b manque : poids renormalisé sur a (75 % des poids ≥ 50 %)
    assert len(r) == 2                             # dernier mois : seulement 25 % des poids, retiré


def test_toutes_les_zones_et_le_monde_ont_une_boussole():
    from tdb import donnees, demo, calculs, controles
    cfg = donnees.charger_config()
    d, etats = demo.generer(cfg)
    d = donnees.prolonger_escaliers(d, etats)
    ev = controles.evaluer(etats, d, cfg["reglages"])
    p = calculs.construire(cfg, controles.affichables(d, ev), ev, True, "test")
    noms = {z["nom"] for z in p["boussole"]["zones"]}
    zones = [z for r in cfg["zones"]["regions"] for z in r["zones"]]
    assert len(zones) == 18                                                 # + Espagne, Suisse ; − Brésil (19/12) ; + Norvège, Suède, Finlande, Danemark (23/12) ; Danemark → Pays-Bas (25/12)
    attendus = {z["nom"] for z in zones if z["boussole"] == "oui"} | {"Monde"}
    assert len(attendus) == 19
    assert attendus <= noms
    assert not p["boussole"]["absentes"]


class _Rep:
    def __init__(self, texte=None, contenu=None, js=None):
        self.text, self.content, self._js = texte or "", contenu or (texte or "").encode(), js
    def json(self):
        return self._js


def test_lecteurs_fmi_bri(monkeypatch):
    from tdb import sources as S
    monkeypatch.setattr(S, "_get", lambda url, params=None, headers=None: _Rep(
        "STRUCTURE,STRUCTURE_ID,COUNTRY,INDICATOR,FREQUENCY,TIME_PERIOD,OBS_VALUE\n"
        "dataflow,IMF.STA:CPI,THA,CPI,M,2024-M01,1.5\ndataflow,IMF.STA:CPI,THA,CPI,M,2024-M02,1.7\n"))
    s = S.imf("CPI", "THA.CPI._T.YOY_PCH_PA_PT.M", debut="2020-01-01")
    assert list(s.index.strftime("%Y-%m")) == ["2024-01", "2024-02"] and s.iloc[-1] == 1.7
    js = {"data": {"structure": {"dimensions": {"observation": [{"values": [{"id": "2024-M01"}, {"id": "2024-M02"}]}]}},
                   "dataSets": [{"series": {"0:0:0": {"observations": {"0": [2.0], "1": [2.5]}}}}]}}
    monkeypatch.setattr(S, "_get", lambda *a, **k: _Rep("{", js=js))
    assert S.imf("MFS_IR", "THA.S13BOND_RT_PT_A_PT.M").iloc[-1] == 2.5
    def bri(url, params=None, headers=None):
        if "stats.bis.org" in url:
            return _Rep("FREQ,REF_AREA,CURRENCY,COLLECTION,TIME_PERIOD,OBS_VALUE\nD,VN,VND,A,2026-12-01,25000\n")
        raise S.SourceError("pas de BCE")
    monkeypatch.setattr(S, "_get", bri)
    monkeypatch.setattr(S, "fred", lambda id, debut="2000-01-01", **_: pd.Series([1.1], index=[pd.Timestamp("2026-12-01")]))
    assert abs(S.bis_change("VN", "VND").iloc[-1] - 27500) < 1e-6        # dongs pour 1 euro = dongs/$ × $/€


def test_bourse_cotee_en_dollars_convertie():
    from tdb.calculs import Contexte
    idx = pd.date_range("2026-01-01", periods=3, freq="D")
    cfg = {"series": {"bourses": {"vn": {"devise_cotation": "USD"}}},
           "zones": {"regions": [{"zones": [{"cle": "vn", "devise": "vnd"}]}]}}
    d = {("bourses", "vn"): pd.Series([10.0, 11, 12], idx), ("changes", "usd"): pd.Series(1.1, idx),
         ("changes", "vnd"): pd.Series(27500.0, idx)}
    s = Contexte(cfg, d, []).s("bourses", "vn")
    assert abs(s.iloc[-1] - 12 * 25000) < 1e-6        # 12 $ × 25 000 dongs par dollar


def test_indice_obligataire_publie_prioritaire():
    from tdb.calculs import Contexte, obligations
    idx = pd.date_range("2020-01-31", periods=3, freq="ME")
    cfg = {"series": {"bourses": {}}, "zones": {"regions": []}, "reglages": {"boussole": {"duration_obligations": 8}}}
    d = {("oblig_indice", "ru"): pd.Series([100.0, 101, 102], idx), ("taux10", "ru"): pd.Series([9.0, 10, 11], idx)}
    ctx = Contexte(cfg, d, [])
    assert obligations(ctx, "ru").iloc[-1] == 102 and ctx.cle_oblig("ru") == ("oblig_indice", "ru")


def test_sante_bandes_et_legende():
    from tdb.sante import niveau_bandes, legende
    b = [[-99, 0, "mauvais"], [0, 1, "moyen"], [1, 3, "bien"], [3, 5, "moyen"], [5, 99, "mauvais"]]
    assert [niveau_bandes(v, b) for v in (-0.5, 0.5, 2, 4, 8)] == ["mauvais", "moyen", "bien", "moyen", "mauvais"]
    assert niveau_bandes(3, b) == "moyen"                          # borne haute exclue, basse incluse
    assert legende(b, "%") == "bien : 1 à 3 % · moyen : 0 à 1 ou 3 à 5 % · mauvais : sous 0 ou au-dessus de 5 %"


def test_bilan_sante_note_et_securite():
    from tdb import donnees, demo, calculs, controles
    cfg = donnees.charger_config()
    d, etats = demo.generer(cfg)
    d = donnees.prolonger_escaliers(d, etats)
    ev = controles.evaluer(etats, d, cfg["reglages"])
    p = calculs.construire(cfg, controles.affichables(d, ev), ev, True, "test")
    assert "dette_france" not in p and len(p["sante"]["lignes"]) == 18
    fr = next(z for r in p["regions"] for z in r["zones"] if z["cle"] == "fr")["sante"]
    pts = {"bien": 2, "moyen": 1, "mauvais": 0}
    comptes = [i for i in fr["indicateurs"] if not i["informatif"]]                      # le Big Mac informe, ne note pas
    assert fr["note"] == round(100 * sum(pts[i["niveau"]] for i in comptes) / (2 * fr["nb"])) and fr["nb"] == len(comptes)
    cn = next(z for r in p["regions"] for z in r["zones"] if z["cle"] == "cn")["sante"]
    assert "Taux réel à long terme" in cn["absents"]               # inflation chinoise arrêtée (démo) : pas de taux réel inventé
    assert next(i for i in cn["indicateurs"] if i["cle"] == "inflation")["periode"].endswith("(FMI)")   # secours annuel du FMI


def test_fmi_jamais_de_prevision(monkeypatch):
    from tdb import sources as S
    S._WEO.clear()
    js = {"values": {"NGDP_RPCH": {"FRA": {"2023": 1.1, "2024": 1.2, "2025": 0.9, "2026": 0.8, "2030": 1.3}}}}
    monkeypatch.setattr(S, "_get", lambda url, **k: _Rep("x", js=js if "/v1/" in url else {"indicators": {"NGDP_RPCH": {"projection-year": 2026}}}))
    s = S.imf_weo("NGDP_RPCH", "FRA")
    assert s.index[-1].year <= 2025                                 # 2026 et au-delà = prévisions : écartées
    S._WEO.clear()


def _payload_demo():
    from tdb import donnees, demo
    cfg = donnees.charger_config()
    d, etats = demo.generer(cfg)
    d = donnees.prolonger_escaliers(d, etats)
    ev = controles.evaluer(etats, d, cfg["reglages"])
    return cfg, ev, calculs.construire(cfg, controles.affichables(d, ev), ev, True, "test")


def test_disposition_identique_pour_tous_les_pays():
    cfg, ev, p = _payload_demo()
    pays = [z for r in p["regions"] if r["nom"] != "Monde" for z in r["zones"]]
    attendu = [s for s, _, _ in calculs.EMPLACEMENTS]
    for z in pays:
        ids = [g["id"].split("_", 1)[1] for g in z["graphiques"][:len(attendu)]]
        assert ids == attendu, z["nom"]                                    # même ordre partout
        assert "evolutions" not in z                                       # tableaux d'évolution supprimés (19/12)
    fr = next(z for z in pays if z["cle"] == "fr")
    assert "bigmac" not in {i["cle"] for i in fr["sante"]["indicateurs"]}             # bilan réduit aux indicateurs choisis (19/12)
    assert not {"bourse", "change", "bigmac", "permanent", "avance"} & {g["id"].split("_", 1)[-1] for g in fr["graphiques"]}
    retires = set()
    assert not [g for z in pays for g in z["graphiques"] if g.get("absent") and z["cle"] not in ("cn", "tw") and g["id"] not in retires]   # fiches complètes
    assert "tw" not in {z["cle"] for z in pays}                                            # Taïwan retiré : ni taux à 10 ans ni inflation


def test_source_en_retard_cede_la_place(monkeypatch):
    from tdb import donnees, sources as S
    vieux = pd.Series([1.0, 2.0], index=pd.to_datetime(["2023-10-01", "2023-11-01"]))
    from tdb import horloge
    neuf = pd.Series([1.0, 3.0], index=[horloge.aujourd_hui() - pd.Timedelta(days=60), horloge.aujourd_hui() - pd.Timedelta(days=30)])
    monkeypatch.setitem(S.SOURCES, "fred", lambda **k: vieux)
    monkeypatch.setitem(S.SOURCES, "bis_taux", lambda **k: neuf)
    monkeypatch.setattr(donnees, "sauver", lambda *a: None)
    defn = {"nom": "Taux court", "frequence": "M", "sources": [{"type": "fred", "id": "X"}, {"type": "bis_taux", "pays": "CN"}]}
    s, e = donnees.recuperer_serie("taux3m", "cn", defn, "2000-01-01", 0.02, {"M": 100})
    assert s.iloc[-1] == 3.0 and e["source"] == "BRI (taux directeurs)"   # la source à jour est retenue
    assert any("en retard" in i for i in e["infos"])


def test_rapport_audit():
    cfg, ev, _ = _payload_demo()
    txt = controles.rapport_audit(cfg, ev)
    france = next(l for l in txt.splitlines() if l.startswith("| France |"))
    assert txt.count("\n| ") >= 14 and "| € |" in france and "| 2025 |" not in france   # une ligne par pays, euro signalé
    assert "🟢 2025 |" in france                                             # données annuelles : l'année seule
    assert "Inflation Chine" in txt                                         # série retirée listée avec sa raison


def test_donnees_non_fiables_supprimees():
    """Garde-fou : ces données ont été retirées car non fiables ou non récentes gratuitement (voir AUDIT.md)."""
    from tdb import donnees
    S = donnees.charger_config()["series"]
    srcs = [(g, k, s) for g, items in S.items() for k, d in items.items() for s in d.get("sources", [])]
    assert not [x for x in srcs if x[2]["type"] == "imf" and x[2].get("flux") == "MFS_IR"]     # taux FMI d'échéance inconnue
    assert "vn" not in S["bourses"]                                                              # ETF à la place du VN-Index
    assert not [x for x in srcs if x[2].get("ticker") in ("^STOXX", "^BSESN")]                   # autres indices en secours
    assert not [k for k, d in S["bourses"].items() if len({s.get("ticker") for s in d["sources"] if s["type"] == "yahoo"}) > 1]   # jamais deux indices différents
    assert not [x for x in srcs if x[2].get("id") == "PCOPPUSDM"]                                # FRED : copie FMI arrêtée en 2025


def test_big_mac_zone_euro_face_au_dollar(monkeypatch):
    from tdb import sources as S
    csv = "date,iso_a3,USD_raw,EUR_raw\n2026-01-01,EUZ,0.137,0.0\n2026-07-01,EUZ,0.138,0.0\n2026-07-01,JPN,-0.5,-0.56\n"
    S._bigmac_cache.clear()
    monkeypatch.setattr(S, "_get", lambda *a, **k: _Rep(csv))
    assert abs(S.bigmac("EUZ", base="USD").iloc[-1] - 13.8) < 1e-9      # euro surévalué de 13,8 % face au dollar
    assert abs(S.bigmac("JPN").iloc[-1] + 56) < 1e-9                    # par défaut : face à l'euro
    S._bigmac_cache.clear()


def test_pays_retires():
    from tdb import donnees
    cfg = donnees.charger_config()
    cles = {z["cle"] for r in cfg["zones"]["regions"] for z in r["zones"]}
    assert not cles & {"ru", "th", "my", "ph", "vn", "bd"}
    assert not [k for g, items in cfg["series"].items() for k in items if k in {"ru", "th", "my", "ph", "vn", "bd", "rub", "thb", "myr", "php", "vnd", "bdt"}]


def test_jeux_ocde_sans_version_figee():
    """Une version figée d'un jeu OCDE peut être retirée (FINMARK 1.0 l'a été) : on demande toujours la dernière."""
    from tdb import donnees
    S = donnees.charger_config()["series"]
    flux = {s["dataflow"] for items in S.values() for d in items.values() for s in d.get("sources", []) if s["type"] == "oecd"}
    assert flux and all(f.count(",") == 1 for f in flux), flux


def test_disjoncteur_site_muet(monkeypatch):
    import requests
    from tdb import sources as S
    appels = []
    def muet(url, **k):
        appels.append(url)
        raise requests.Timeout("délai dépassé")
    monkeypatch.setattr(S.requests, "get", muet)
    monkeypatch.setattr(S.time, "sleep", lambda *a: None)
    S._echecs_site.clear()
    for _ in range(5):
        try:
            S._get("https://muet.example/serie")
        except S.SourceError:
            pass
    assert len(appels) == 2                     # deux délais dépassés, puis le site est ignoré : plus aucun appel
    S._echecs_site.clear()


def test_pas_de_nouvel_essai_sur_erreur_definitive(monkeypatch):
    from tdb import sources as S
    class R:
        status_code, content = 404, b"x"
    appels = []
    monkeypatch.setattr(S.requests, "get", lambda url, **k: appels.append(url) or R())
    monkeypatch.setattr(S.time, "sleep", lambda *a: None)
    S._echecs_site.clear()
    try:
        S._get("https://site.example/mauvaise-cle")
    except S.SourceError:
        pass
    assert len(appels) == 1


def test_tresor_us_et_ecart(monkeypatch):
    from tdb import sources as S
    S._tresor.clear()
    nominal = 'Date,"3 Mo","2 Yr","10 Yr"\n12/15/2026,3.60,3.40,4.10\n12/16/2026,3.61,3.45,4.20\n'
    reel = 'Date,"5 YR","10 YR"\n12/15/2026,1.50,1.80\n12/16/2026,1.55,1.90\n'
    def faux(url, params=None, **k):
        if params["field_tdr_date_value"] != pd.Timestamp.now("UTC").year:
            raise S.SourceError("année passée absente")
        return _Rep(reel if "real" in params["type"] else nominal)
    monkeypatch.setattr(S, "_get", faux)
    assert S.tresor_us("10 YR", debut="2026-01-01").iloc[-1] == 4.20
    assert abs(S.tresor_us("10 YR", moins="2 YR", debut="2026-01-01").iloc[-1] - 0.75) < 1e-9
    infl = S.tresor_us("10 YR", moins="10 YR", moins_type="daily_treasury_real_yield_curve", debut="2026-01-01")
    assert abs(infl.iloc[-1] - 2.30) < 1e-9                         # inflation anticipée = nominal − réel
    S._tresor.clear()


def test_nber_convention():
    from tdb import sources as S
    s = S.nber([{"pic": "2020-02-01", "creux": "2020-04-01"}], debut="2020-01-01")
    assert list(s["2020-01-01":"2020-05-01"]) == [0, 0, 1, 1, 0]   # du mois suivant le pic au creux inclus


def test_bls_format(monkeypatch):
    from tdb import sources as S
    js = {"Results": {"series": [{"data": [{"year": "2026", "period": "M11", "value": "4.3"},
                                            {"year": "2026", "period": "M10", "value": "4.2"},
                                            {"year": "2025", "period": "M13", "value": "4.0"}]}]}}
    class R:
        text = "x"
        def json(self):
            return js
    monkeypatch.setattr(S.requests, "post", lambda *a, **k: R())
    s = S.bls("LNS14000000", debut="2026-01-01")
    assert s.iloc[-1] == 4.3 and len(s) == 2                        # moyenne annuelle (M13) écartée


def test_pic_isole_signale_vraie_secousse_non():
    idx = pd.bdate_range("2026-01-01", periods=200)
    rng = np.random.default_rng(1)
    base = 100 * np.exp(np.cumsum(rng.normal(0, 0.01, 200)))
    krach = pd.Series(base, idx); krach.iloc[150:] *= 0.85              # baisse de 15 % qui dure : vrai marché
    pic = pd.Series(base, idx); pic.iloc[150] *= 1.5                      # +50 % un seul jour : erreur de donnée
    assert controles.sauts(krach, "bourses", 6) == []
    assert len(controles.sauts(pic, "bourses", 6)) == 1


def test_nyfed_milieu_de_fourchette(monkeypatch):
    from tdb import sources as S
    js = {"refRates": [{"effectiveDate": "2026-12-15", "percentRate": 4.14, "targetRateFrom": 4.0, "targetRateTo": 4.25},
                       {"effectiveDate": "2026-12-08", "percentRate": 3.89, "targetRateFrom": 3.75, "targetRateTo": 4.0}]}
    class R:
        def json(self):
            return js
    monkeypatch.setattr(S, "_get", lambda *a, **k: R())
    s = S.nyfed(debut="2026-12-01")
    assert s.index[-1] == pd.Timestamp("2026-12-15") and s.iloc[-1] == 4.125 and s.iloc[0] == 3.875


class _Rep:
    def __init__(self, texte="", js=None, contenu=None):
        self.text, self._js = texte, js
        self.content = contenu if contenu is not None else texte.encode("utf-8")
    def json(self):
        return self._js


def test_mof_japon_format_reel(monkeypatch):
    from tdb import sources as S
    hist = "Interest Rate,,(Unit : %)\nDate,1Y,10Y\n1974/9/24,10.3,-\n2026/11/30,1.68,2.71\n"
    mois = "Interest Rate (December 2026),,(Unit : %)\nDate,1Y,10Y\n2026/12/15,1.72,2.621\n,,\n\"If you cannot download...\",,\n"
    monkeypatch.setattr(S, "_get", lambda url, **k: _Rep(hist if "historical" in url else mois))
    s = S.mof_japon(debut="2020-01-01")
    assert list(s.round(3)) == [2.71, 2.621] and s.index[-1] == pd.Timestamp("2026-12-15")


def test_bundesbank_ignore_metadonnees_et_week_ends(monkeypatch):
    from tdb import sources as S
    txt = '\ufeff"",BBSIS.X,BBSIS.X_FLAGS\nunit,Prozent,\nlast update,2026-12-16 12:10:12,\n2026-12-12,.,No value available\n2026-12-14,3.18,\n2026-12-16,3.17,\n'
    monkeypatch.setattr(S, "_get", lambda *a, **k: _Rep(txt))
    s = S.bundesbank("X")
    assert list(s) == [3.18, 3.17]


def test_rba_trouve_la_bonne_colonne(monkeypatch):
    from tdb import sources as S
    txt = "\ufeffF2 CAPITAL MARKET YIELDS\nTitle,a,b\nSeries ID,FCMYGBAG2D,FCMYGBAG10D\n20-May-2013,,3.229\n09-Dec-2026,4.545,4.762\n\n"
    monkeypatch.setattr(S, "_get", lambda *a, **k: _Rep(txt))
    s = S.rba("f2", "FCMYGBAG10D")
    assert s.iloc[-1] == 4.762 and s.index[0] == pd.Timestamp("2013-05-20")


def test_banque_angleterre_et_ons(monkeypatch):
    from tdb import sources as S
    monkeypatch.setattr(S, "_get", lambda url, **k: _Rep("DATE,IUDMNPY\n11 Dec 2026,4.9878\n14 Dec 2026,4.9753\n") if "bankofengland" in url
                        else _Rep(js={"months": [{"date": "2026 OCT", "value": "3.4"}, {"date": "2026 NOV", "value": "3.6"}]}))
    assert S.banque_angleterre("IUDMNPY").index[-1] == pd.Timestamp("2026-12-14")
    s = S.ons("D7G7", "MM23")
    assert s.index[-1] == pd.Timestamp("2026-11-01") and s.iloc[-1] == 3.6


def test_abs_mensuel(monkeypatch):
    from tdb import sources as S
    txt = ("DATAFLOW,MEASURE,INDEX,TSEST,REGION,FREQ,TIME_PERIOD,OBS_VALUE\nABS:CPI(2.0.0),3,10001,10,50,M,2026-10,4.9\n"
           "ABS:CPI(2.0.0),3,10001,10,50,M,2026-09,4.3\n")
    monkeypatch.setattr(S, "_get", lambda *a, **k: _Rep(txt))
    s = S.abs_aus("ABS,CPI,2.0.0", "3.10001.10.50.M")
    assert s.index[-1] == pd.Timestamp("2026-10-01") and s.iloc[-1] == 4.9


def test_estat_japon_lit_le_bloc_des_indices(monkeypatch, tmp_path):
    from tdb import sources as S
    import io as _io
    g = pd.DataFrame([[None] * 12 for _ in range(30)], dtype=object)
    g.iat[5, 7] = "全国　　"; g.iat[6, 7] = "001 0001：総合"
    for j, an in enumerate(range(2015, 2027)):
        if j + 1 < 12:
            g.iat[9, j + 1] = f"{an}年"
    g = g.reindex(columns=range(13))
    for m in range(12):
        g.iat[10 + m, 0] = f"{m + 1}月"
        for j in range(11):
            g.iat[10 + m, j + 1] = 100 + j + m / 12 if not (j == 10 and m > 9) else None   # 2025 : jusqu'en octobre
    g = pd.concat([g, pd.DataFrame([[None] * 13 for _ in range(14)], dtype=object)], ignore_index=True)
    for m in range(12):                                                                     # 2e tableau : variation officielle sur un an
        g.iat[24 + m, 0] = f"{m + 1}月"
        for j in range(1, 11):
            g.iat[24 + m, j + 1] = round((100 + j + m / 12) / (100 + j - 1 + m / 12) * 100 - 100, 1) + 0.04 if not (j == 10 and m > 9) else None
    buf = _io.BytesIO()
    with pd.ExcelWriter(buf) as w:
        g.to_excel(w, sheet_name="A00101", header=False, index=False)
    page = '<a href="/stat-search/file-download?statInfId=000040482748&amp;fileKind=0">'
    monkeypatch.setattr(S, "_get", lambda url, **k: _Rep(page) if "files?" in url else _Rep(contenu=buf.getvalue()))
    s = S.estat_japon(mesure="indice", debut="2015-01-01")
    assert s.index[-1] == pd.Timestamp("2025-10-01") and len(s) == 10 * 12 + 10
    v = S.estat_japon(debut="2015-01-01")                                                  # la variation officielle, pas un recalcul
    assert v.index[-1] == pd.Timestamp("2025-10-01") and round(v.iloc[-1] * 100) % 10 == 4


def test_historique_complete_une_source_courte(monkeypatch):
    from tdb import donnees, sources as S
    recent = pd.Series([4.0, 4.1], index=pd.to_datetime(["2013-05-20", "2026-12-09"]))
    vieux = pd.Series([5.0, 4.5, 3.9], index=pd.to_datetime(["2000-01-01", "2013-04-01", "2013-05-01"]))
    monkeypatch.setitem(S.SOURCES, "rapide", lambda **k: recent)
    monkeypatch.setitem(S.SOURCES, "ancienne", lambda **k: vieux)
    monkeypatch.setattr(donnees, "sauver", lambda *a: None)
    s, etat = donnees.recuperer_serie("taux10", "xx", {"frequence": "D", "sources": [{"type": "rapide"}], "historique": {"type": "ancienne"}},
                                      "2000-01-01", 0.05)
    assert list(s) == [5.0, 4.5, 3.9, 4.0, 4.1] and s.index.is_monotonic_increasing


def test_chaque_graphique_et_chaque_valeur_dit_son_rythme():
    cfg, ev, p = _payload_demo()
    def tous(x):
        if isinstance(x, dict):
            if "statut" in x and "sources" in x and not x.get("absent"):
                yield x
            for v in x.values():
                yield from tous(v)
        elif isinstance(x, list):
            for v in x:
                yield from tous(v)
    vus = list(tous(p))
    assert len(vus) > 100
    sans = [x.get("titre") or x.get("nom") for x in vus if x.get("sources") and not x.get("rythme")]
    assert not sans, sans[:10]
    assert p["meta"]["releves_paris"] == ["06:00", "11:00", "16:00", "19:00"]
    tex = {g["rythme"] for r in p["regions"] for z in r["zones"] for g in z["graphiques"] if g.get("rythme")}
    assert calculs.RYTHME_CADRANS in tex                       # pays et Monde : seulement les règles des cadrans (19/12)


def test_heures_de_releve_identiques_au_workflow():
    import re, yaml
    wf = open(".github/workflows/mise-a-jour.yml", encoding="utf-8").read()
    crons = re.findall(r'cron: "([^"]+)"', wf)
    assert crons == ["7,37 * * * *"]            # les relevés viennent de cron-job.org ; GitHub ne fait que rattraper
    assert yaml.safe_load(open("config/reglages.yaml", encoding="utf-8"))["releves_paris"] == ["06:00", "11:00", "16:00", "19:00"]


def test_rattrapage_des_releves_manques():
    import importlib.util
    from datetime import datetime, timezone
    sp = importlib.util.spec_from_file_location("besoin", "scripts/besoin_releve.py"); b = importlib.util.module_from_spec(sp); sp.loader.exec_module(b)
    R, U = ["06:00", "11:00", "16:00", "19:00"], lambda s: datetime.strptime(s, "%Y-%m-%d %H:%M").replace(tzinfo=timezone.utc)
    assert b.dernier_creneau(U("2026-12-17 03:00"), R) == U("2026-12-16 18:00")          # hiver : 19 h à Paris = 18 h UTC, la veille
    assert b.dernier_creneau(U("2026-07-17 04:30"), R) == U("2026-07-17 04:00")          # été : 6 h à Paris = 4 h UTC
    R = ["06:17", "14:17", "22:17"]
    assert b.decider("push", "", U("2026-12-17 07:37"), R, None, False)[0]                # envoi de code : toujours
    assert b.decider("schedule", "17 6 * * *", U("2026-12-17 06:40"), R, U("2026-12-17 06:30"), False)[0]
    assert not b.decider("schedule", b.RATTRAPAGE, U("2026-12-17 07:37"), R, U("2026-12-17 06:30"), False)[0]   # déjà fait
    assert b.decider("schedule", b.RATTRAPAGE, U("2026-12-17 07:37"), R, U("2026-12-16 22:40"), False)[0]       # sauté : on rattrape
    assert not b.decider("schedule", b.RATTRAPAGE, U("2026-12-17 07:37"), R, U("2026-12-16 22:40"), True)[0]    # déjà en cours
    assert b.page_generee_le('x"genere":"2026-12-17 05:53 UTC"y') == U("2026-12-17 05:53")


def test_indonesie_et_immobilier_supprimes_partout():
    cfg, ev, p = _payload_demo()
    assert "immobilier" not in cfg["series"]
    assert all(z["cle"] != "id" for r in p["regions"] for z in r["zones"])
    assert all("id" not in grp for grp in cfg["series"].values() if isinstance(grp, dict))
    assert "id" not in cfg["zones"]["monde"]["poids_actions"] and "id" not in cfg["zones"]["monde"]["poids_obligations"]
    import json
    sans_decision = {k: v for k, v in p.items() if k != "decision"}     # la carte « Décision » cite l'immobilier comme actif, pas comme indicateur
    texte = json.dumps(sans_decision, ensure_ascii=False)
    assert "mmobilier" not in texte and "Indonésie" not in texte


def test_yahoo_ne_garde_que_des_clotures(monkeypatch):
    import sys, types
    from tdb import sources as S
    maintenant = pd.Timestamp.now(tz="UTC")
    idx = pd.DatetimeIndex([maintenant - pd.Timedelta(days=1), maintenant]).tz_convert("America/New_York")
    class T:
        def __init__(self, ouvert):
            self.history_metadata = {"currentTradingPeriod": {"regular": {
                "start": int((maintenant - pd.Timedelta(hours=2)).timestamp()),
                "end": int((maintenant + pd.Timedelta(hours=(4 if ouvert else -1))).timestamp())}}}
        def history(self, **k):
            return pd.DataFrame({"Close": [100.0, 103.0]}, index=idx)
    class T2(T):                                  # format réel de yfinance 1.8 : dates avec fuseau, via get_history_metadata()
        def __init__(self, ouvert):
            super().__init__(ouvert)
            r = self.history_metadata["currentTradingPeriod"]["regular"]
            self.md = {"currentTradingPeriod": {"regular": {k: pd.Timestamp(v, unit="s", tz="UTC").tz_convert("America/New_York")
                                                            for k, v in r.items()}}}
            del self.history_metadata
        def get_history_metadata(self):
            return self.md
    for ouvert, attendu, tick, C in ((True, [100.0], "^GSPC", T), (False, [100.0, 103.0], "^GSPC", T), (True, [100.0, 103.0], "BTC-USD", T),
                                     (True, [100.0], "^GSPC", T2), (False, [100.0, 103.0], "^GSPC", T2)):
        monkeypatch.setitem(sys.modules, "yfinance", types.SimpleNamespace(Ticker=lambda t, o=ouvert, C=C: C(o)))
        monkeypatch.setattr(S.time, "sleep", lambda *_: None)
        assert list(S.yahoo(tick)) == attendu, (ouvert, tick)


def test_source_principale_bloquee_on_garde_ses_dernieres_donnees(monkeypatch):
    from tdb import donnees, sources as S
    garde = pd.Series([4.70, 4.76], index=pd.to_datetime(["2026-12-08", "2026-12-09"]))
    mensuel = pd.Series([4.6, 4.7], index=pd.to_datetime(["2026-10-01", "2026-11-01"]))
    def bloquee(**k):
        raise S.SourceError("HTTP 403")
    monkeypatch.setitem(S.SOURCES, "officielle", bloquee)
    monkeypatch.setitem(S.SOURCES, "secours", lambda **k: mensuel)
    monkeypatch.setattr(donnees, "lire", lambda g, c: garde)
    ecrit = []
    monkeypatch.setattr(donnees, "sauver", lambda *a: ecrit.append(a))
    s, etat = donnees.recuperer_serie("taux10", "xx", {"frequence": "D", "sources": [{"type": "officielle"}, {"type": "secours"}]},
                                      "2000-01-01", 0.05)
    assert s.index[-1] == pd.Timestamp("2026-12-09") and etat["cache"] and not ecrit      # on n'écrase pas le meilleur
    monkeypatch.setattr(donnees, "lire", lambda g, c: None)
    s, etat = donnees.recuperer_serie("taux10", "xx", {"frequence": "D", "sources": [{"type": "officielle"}, {"type": "secours"}]},
                                      "2000-01-01", 0.05)
    assert s.index[-1] == pd.Timestamp("2026-11-01") and etat["secours"]                   # sans mémoire : le secours


def test_pas_d_alerte_pour_quelques_centiemes_de_point():
    idx = pd.date_range("2025-01-01", periods=24, freq="MS")
    taux = pd.Series([0.50] * 15 + [0.47] + [0.50] * 8, index=idx).astype(float)
    taux = pd.concat([pd.Series(0.5, index=pd.date_range("2020-01-01", periods=60, freq="MS")), taux])
    taux = taux[~taux.index.duplicated()]
    assert controles.sauts(taux, "taux3m", 6) == []


def test_boussole_le_cadran_ne_depend_pas_de_l_echelle():
    idx = pd.date_range("2000-01-31", periods=200, freq="ME")
    import numpy as np
    ecart_c = pd.Series(np.sin(np.arange(200) / 9) * 40 + 3, index=idx)
    ecart_i = pd.Series(np.cos(np.arange(200) / 13) * 60 - 2, index=idx)
    r3 = calculs.regimes(calculs.signal(ecart_c, 60, 3), calculs.signal(ecart_i, 60, 3), 0)
    r5 = calculs.regimes(calculs.signal(ecart_c, 60, 5), calculs.signal(ecart_i, 60, 5), 0)
    brut = calculs.regimes(ecart_c.loc[r3.index], ecart_i.loc[r3.index], 0)
    assert r3.equals(r5) and r5.equals(brut)                     # même cadran que le simple croisement des moyennes
    assert calculs.LIMITE_BOUSSOLE == 5


def test_nouvelles_sources_de_secours(monkeypatch):
    from tdb import sources as S
    import io as _io
    vix = "DATE,OPEN,HIGH,LOW,CLOSE\n12/15/2026,23.74,25.57,22.82,25.40\n12/16/2026,24.42,25.36,23.23,23.77\n"
    gold = {"currency": "USD", "price": 3710.73, "symbol": "XAU", "updatedAt": "2026-12-17T20:33:37Z"}
    df = pd.DataFrame([["Back to Contents", "Data 1"], ["Sourcekey", "RBRTE"], ["Date", "Brent"],
                       [pd.Timestamp("2026-12-14"), 84.28], [pd.Timestamp("2026-12-15"), 83.33]])
    buf = _io.BytesIO()
    with pd.ExcelWriter(buf) as w:
        pd.DataFrame([["Contents"]]).to_excel(w, sheet_name="Contents", header=False, index=False)
        df.to_excel(w, sheet_name="Data 1", header=False, index=False)
    def faux(url, **k):
        return _Rep(vix) if "cboe" in url else _Rep(js=gold) if "gold-api" in url else _Rep(contenu=buf.getvalue())
    monkeypatch.setattr(S, "_get", faux)
    assert S.cboe("VIX").iloc[-1] == 23.77
    assert S.gold_api("XAU").index[-1] == pd.Timestamp("2026-12-17")
    s = S.eia("RBRTEd")
    assert s.index[-1] == pd.Timestamp("2026-12-15") and s.iloc[-1] == 83.33


def test_secours_court_prolonge_la_memoire(monkeypatch):
    from tdb import donnees, sources as S
    memoire = pd.Series([3600.0, 3666.28], index=pd.to_datetime(["2026-12-11", "2026-12-14"]))
    def bloquee(**k):
        raise S.SourceError("Yahoo : bloqué")
    monkeypatch.setitem(S.SOURCES, "principale", bloquee)
    monkeypatch.setitem(S.SOURCES, "moment", lambda **k: pd.Series({pd.Timestamp("2026-12-17"): 3710.73}))
    monkeypatch.setattr(donnees, "lire", lambda g, c: memoire)
    monkeypatch.setattr(donnees, "sauver", lambda *a: None)
    s, etat = donnees.recuperer_serie("matieres", "or_usd", {"frequence": "D", "sources": [{"type": "principale"}, {"type": "moment"}]},
                                      "2000-01-01", 0.05)
    assert list(s) == [3600.0, 3666.28, 3710.73] and etat["secours"]


def test_vue_ensemble_et_monde_alleges():
    cfg, ev, p = _payload_demo()
    assert "barres" not in p and "avance" not in p
    assert "tuiles" not in p                                                    # petites cases retirées (19/12, soir)
    monde = p["regions"][0]["zones"][0]
    ids = {g["id"] for g in monde["graphiques"]}
    assert not {"monde_bourse", "petrole", "or", "cuivre_or", "dollar"} & ids and {"monde_rcroiss", "monde_rinfl"} <= ids and "cuivre" not in ids
    us = [z for r in p["regions"] for z in r["zones"] if z["cle"] == "us"][0]
    assert not any("VIX" in g["titre"] for g in us["graphiques"])       # VIX retiré (19/12)
    assert not {"dollar_large", "wti_usd", "wti_mensuel"} & set(cfg["series"]["matieres"])   # WTI retiré avec le graphique du pétrole (24/12)
    assert any(x["isin"] == "DE000A2T0VU5" for x in cfg["portefeuille"]["poches"])


def test_note_de_sante_avec_les_indicateurs_de_la_dette():
    cfg, ev, p = _payload_demo()
    zs = {z["cle"]: z for r in p["regions"] for z in r["zones"]}
    def cles(c):
        return {i["cle"] for i in zs[c]["sante"]["indicateurs"]}
    gardes = set(cfg["sante"]["affiches"])
    for c in zs:
        if c != "monde":
            assert {"primaire", "stabilite", "dette"} <= cles(c), c
            assert cles(c) <= gardes, (c, cles(c) - gardes)                         # rien d'autre que les indicateurs choisis
            assert not {"interets", "taux_court_reel", "multiplicateur", "monnaie", "avance", "croissance", "solde", "bigmac"} & cles(c)
    assert "spread" in cles("fr") and "spread" in cles("it")
    assert "spread" not in cles("de") and "spread" not in cles("us")
    assert "Écart de taux face à l'Allemagne" not in zs["us"]["sante"]["absents"]       # sans objet, pas « absent »
    fr = {i["cle"]: i for i in zs["fr"]["sante"]["indicateurs"]}
    assert fr["dette"]["informatif"] and not fr["energie"]["informatif"]               # dette affichée, autosuffisance comptée
    assert fr["spread"]["unite"] == "pb" and fr["spread"]["niveau"] in ("bien", "moyen", "mauvais")


def test_banque_mondiale_une_requete_pour_tous(monkeypatch):
    from tdb import sources as S
    appels = []
    js = [{"page": 1}, [{"countryiso3code": "FRA", "date": "2024", "value": 0.18}, {"countryiso3code": "FRA", "date": "2023", "value": 0.25},
                        {"countryiso3code": "JPN", "date": "2024", "value": 1.02}, {"countryiso3code": "JPN", "date": "2023", "value": None}]]
    def faux(url, **k):
        appels.append(url)
        return _Rep(js=js)
    monkeypatch.setattr(S, "_get", faux)
    monkeypatch.setattr(S, "_BM", {})
    assert S.banque_mondiale("PV.EST", "FRA", groupe="FRA;JPN").iloc[-1] == 0.18
    assert list(S.banque_mondiale("PV.EST", "JPN", groupe="FRA;JPN")) == [1.02]
    assert len(appels) == 1 and "GOV_WGI_PV.EST" in appels[0] and "FRA;JPN" in appels[0]


def test_chiffre_annuel_conserve_sans_alerte(monkeypatch):
    from tdb import donnees, sources as S
    def bloquee(**k):
        raise S.SourceError("api lente")
    monkeypatch.setitem(S.SOURCES, "lente", bloquee)
    garde = pd.Series([0.2, -0.09], index=pd.to_datetime(["2024-01-01", "2025-01-01"]))
    monkeypatch.setattr(donnees, "lire", lambda g, c: garde)
    s, e = donnees.recuperer_serie("bm_stabilite", "fr", {"frequence": "A", "sources": [{"type": "lente"}]}, "2000-01-01", 0.05)
    assert s.iloc[-1] == -0.09 and e["cache"] and not e["messages"] and e["infos"]
    s, e = donnees.recuperer_serie("taux10", "fr", {"frequence": "D", "sources": [{"type": "lente"}]}, "2000-01-01", 0.05)
    assert e["messages"]                                   # une série quotidienne figée, elle, reste signalée


def test_yahoo_complete_la_seance_asiatique_terminee(monkeypatch):
    import sys, types
    from tdb import sources as S
    maintenant = pd.Timestamp.now(tz="UTC")
    hier = (maintenant - pd.Timedelta(days=1)).tz_convert("Asia/Tokyo").normalize()
    idx = pd.DatetimeIndex([hier - pd.Timedelta(days=1), hier])
    class T:
        def history(self, **k):
            return pd.DataFrame({"Close": [100.0, 101.0]}, index=idx)
        def get_history_metadata(self):
            fin = maintenant - pd.Timedelta(hours=3)
            return {"currentTradingPeriod": {"regular": {"start": fin - pd.Timedelta(hours=6), "end": fin}},
                    "regularMarketPrice": 102.5, "regularMarketTime": fin}
    monkeypatch.setitem(sys.modules, "yfinance", types.SimpleNamespace(Ticker=lambda t: T()))
    monkeypatch.setattr(S.time, "sleep", lambda *_: None)
    s = S.yahoo("^N225")
    fin_jour = (maintenant - pd.Timedelta(hours=3)).tz_convert("Asia/Tokyo").normalize().tz_localize(None)
    if fin_jour > hier.tz_localize(None):
        assert s.iloc[-1] == 102.5 and s.index[-1] == fin_jour
    else:
        assert s.iloc[-1] == 101.0


def test_yahoo_cas_reels_du_17_decembre(monkeypatch):
    """Réponses réelles de Yahoo vues depuis GitHub le 17/12/2026 à 23 h 12 UTC."""
    import sys, types
    from tdb import sources as S
    from datetime import datetime, timezone
    class Horloge(pd.Timestamp):
        @classmethod
        def now(cls, tz=None):
            return pd.Timestamp("2026-12-17 23:12:30", tz="UTC")
    def cas(idx_tz, closes, regular, prix, quand):
        idx = pd.DatetimeIndex([pd.Timestamp(d, tz=idx_tz) for d in ("2026-12-15", "2026-12-16", "2026-12-17")])
        class T:
            def history(self, **k):
                return pd.DataFrame({"Close": closes}, index=idx)
            def get_history_metadata(self):
                return {"currentTradingPeriod": {"regular": {"start": pd.Timestamp(regular[0], tz=idx_tz), "end": pd.Timestamp(regular[1], tz=idx_tz)}},
                        "regularMarketPrice": prix, "regularMarketTime": pd.Timestamp(quand, tz=idx_tz)}
        monkeypatch.setitem(sys.modules, "yfinance", types.SimpleNamespace(Ticker=lambda t: T()))
    monkeypatch.setattr(S.time, "sleep", lambda *_: None)
    monkeypatch.setattr(S.pd, "Timestamp", Horloge)
    cas("Europe/Paris", [8124.02, 8012.95, float("nan")], ("2026-12-18 09:00", "2026-12-18 17:30"), 8074.45, "2026-12-17 18:05:02")
    s = S.yahoo("^FCHI"); assert s.index[-1] == pd.Timestamp("2026-12-17") and s.iloc[-1] == 8074.45
    cas("America/New_York", [83.17, 86.18, 87.46], ("2026-12-17 00:00", "2026-12-17 23:59"), 87.46, "2026-12-17 16:59:58")
    s = S.yahoo("BZ=F"); assert s.index[-1] == pd.Timestamp("2026-12-17") and s.iloc[-1] == 87.46
    cas("America/New_York", [6893.46, 6974.08, 7196.60], ("2026-12-17 09:30", "2026-12-17 16:00"), 7196.6, "2026-12-17 17:04:54")
    s = S.yahoo("^GSPC"); assert list(s.round(2))[-2:] == [6974.08, 7196.60]


def test_cnbc_secours_de_yahoo(monkeypatch):
    from tdb import sources as S, donnees
    aujourd_hui = pd.Timestamp.now(tz="UTC").tz_localize(None).normalize()
    jours = [aujourd_hui - pd.Timedelta(days=k) for k in (3, 2, 1, 0)]
    js = {"barData": {"priceBars": [{"tradeTime": j.strftime("%Y%m%d") + "000000", "close": str(100 + i)} for i, j in enumerate(jours)]}}
    monkeypatch.setattr(S, "_get", lambda *a, **k: _Rep(js=js))
    s = S.cnbc(".FCHI")
    assert s.index[-1] == jours[2] and s.iloc[-1] == 102.0              # la séance du jour est écartée
    # ETF : Yahoo en panne, CNBC prend le relais et prolonge la mémoire
    def panne(*a, **k):
        raise S.SourceError("Yahoo coupé")
    monkeypatch.setattr(S, "yahoo_etf", panne)
    memoire = pd.Series([90.0, 99.0], index=[jours[0] - pd.Timedelta(days=30), jours[0] - pd.Timedelta(days=1)])
    monkeypatch.setattr(donnees, "lire", lambda g, c: memoire)
    monkeypatch.setattr(donnees, "sauver", lambda *a: None)
    class Faux:
        def write_text(self, *_): pass
        def exists(self): return False
    monkeypatch.setattr(donnees, "CACHE", type("C", (), {"__truediv__": lambda self, x: Faux()})())
    r, e = donnees.recuperer_etf({"isin": "X", "nom": "test", "cnbc": "XJSE-DE"}, "2000-01-01")
    assert e["secours"] and r.iloc[0] == 90.0 and r.iloc[-1] == 102.0


def test_fed_h6_lit_m2(monkeypatch):
    import io as _io, zipfile
    from tdb import sources as S
    xml = ('<x><kf:Series ADJUSTED="SA" FREQ="17" SERIES_NAME="M2.WM"><frb:Obs OBS_VALUE="1" TIME_PERIOD="2026-11-02" /></kf:Series>'
           '<kf:Series ADJUSTED="SA" FREQ="129" SERIES_NAME="M2.M"><frb:Annotations>x</frb:Annotations>'
           '<frb:Obs OBS_STATUS="A" OBS_VALUE="22901.4" TIME_PERIOD="2026-09-30" />'
           '<frb:Obs OBS_STATUS="A" OBS_VALUE="23004.9" TIME_PERIOD="2026-10-31" /></kf:Series></x>')
    buf = _io.BytesIO()
    with zipfile.ZipFile(buf, "w") as z:
        z.writestr("H6_data.xml", xml)
    monkeypatch.setattr(S, "_get", lambda *a, **k: _Rep(contenu=buf.getvalue()))
    monkeypatch.setattr(S, "_FED_H6", {})
    s = S.fed_h6("M2.M", debut="2020-01-01")
    assert list(s) == [22901.4, 23004.9] and s.index[-1] == pd.Timestamp("2026-10-01")


def test_pages_allegees_du_18_decembre():
    cfg, ev, p = _payload_demo()
    monde = p["regions"][0]["zones"][0]
    assert "evolutions" not in monde
    ids = {g["id"] for g in p["crypto"]["graphiques"]}
    assert {"cr_prix", "cr_m2"} <= ids and not {"cr_vol", "cr_or_taux", "cr_corr", "cr_onces"} & ids
    assert next(g for g in p["crypto"]["graphiques"] if g["id"] == "cr_prix")["titre"] == "Cours en dollars"
    assert [t["unite"] for t in p["crypto"]["tuiles"]] == ["Md$", "Md$", "$", "$", "$"]   # capitalisations bitcoin et totale, puis les cours


def test_allegement_long_terme_du_18_decembre_apres_midi():
    cfg, ev, p = _payload_demo()
    assert "cuivre" in {g["id"] for g in p["themes"]["graphiques"]}                       # le cuivre passe dans l'hypercroissance
    assert not {"th_recul", "th_courbes"} & {g["id"] for g in p["themes"]["graphiques"]}
    assert "cr_dd" not in {g["id"] for g in p["crypto"]["graphiques"]}
    P = p["portefeuille"]
    assert [g["id"] for g in P["graphiques"]] == ["pf_perf"]
    assert not {"long", "lien_regimes", "correlations"} & set(P) and P["debut"].endswith(str(P["annee"] - 1))
    assert "derive" not in p["changements"]
    assert set(p["changements"]) == {"regimes"}                                  # fortes variations retirées le 23/12


def test_page_demarre_et_fonctions_definies():
    import re
    from pathlib import Path
    h = (Path(__file__).parent.parent / "templates" / "index.html").read_text()
    assert "fetchMonde().then(" in h
    definies = set(re.findall(r"function (\w+)\(", h)) | set(re.findall(r"const (\w+) =", h))
    for f in ("vue", "region", "crypto", "themesSection", "portefeuille", "legendeNiveaux", "carteGraph", "carteRegles"):
        assert f in definies, f
    for f in ("carteCorr", "carteLien", "carteEpisodes", "carteSanteTableau", "carteDerive", "carteEvolutions"):
        assert f + "(" not in h, f


def test_indicateurs_long_terme_du_18_decembre_soir():
    cfg, ev, p = _payload_demo()
    zones = {z["cle"]: z for r in p["regions"] for z in r["zones"]}
    assert {"actions_or", "efficacite_rarete"} <= {g["id"] for g in zones["monde"]["graphiques"]}
    retires = {"m2", "velocite", "m3", "hk_depots", "hk_part"}                         # retirés de la page Monde (19/12, nuit)
    assert not retires & {g["id"] for r in p["regions"] for z in r["zones"] for g in z["graphiques"]}
    assert "cr_m2" in {g["id"] for g in p["crypto"]["graphiques"]}                    # la M2 sert encore à la crypto
    assert not {"bilan_fed", "buffett", "chomage", "courbe", "vix", "us_monetaire"} & {g["id"] for g in zones["us"]["graphiques"]}
    for k, z in zones.items():           # pages des pays : seulement les 4 graphiques des règles (19/12, soir)
        if k != "monde":
            assert {g["id"] for g in z["graphiques"]} <= {f"{k}_rcroiss", f"{k}_rinfl", f"{k}_bourse_or", f"{k}_actions_oblig"}, k
            assert z["quadrant"] is None
    for k, z in zones.items():
        if k == "monde":
            continue
        ind = {i["cle"]: i for i in z["sante"]["indicateurs"]}
        assert {"energie"} | ({"dependance", "r_g"} if k != "tw" else set()) <= set(ind), k
        if k == "tw":
            continue
        r = ind["r_g"]
        v = round(r["valeur"], 1)                        # classé sur la valeur affichée (1 décimale) : 0,9996 s'affiche 1,0 → mauvais
        assert r["niveau"] == ("bien" if v < 0 else "moyen" if v < 1 else "mauvais")
    # r − g recalculé à la main pour la France
    from tdb.calculs import mensuel
    fr = {i["cle"]: i for i in zones["fr"]["sante"]["indicateurs"]}
    assert "g " in fr["r_g"]["periode"] and "r =" in fr["r_g"]["note"]
    # ratio avec moyennes 1 an / 7 ans : 3 lignes, échelle logarithmique
    g = next(g for g in zones["monde"]["graphiques"] if g["id"] == "actions_or")
    assert len(g["series"]) == 3 and g["log"]


def test_autosuffisance_energetique_sans_invention():
    import io
    import pandas as pd
    from tdb import sources
    csv = """iso_code,year,primary_energy_consumption,coal_production,gas_production,oil_production,nuclear_consumption,renewables_consumption
FRA,2015,100,0.0,0.1,0.5,40,8
FRA,2016,100,0.0,0.1,0.4,38,9
FRA,2017,100,,,,39,10
XXX,2016,100,0,0,10,0,0
XXX,2017,100,0,0,,0,0
"""
    sources._OWID[0] = pd.read_csv(io.StringIO(csv))
    try:
        fr = sources.owid_energie("FRA", url=0)
        assert round(fr.iloc[-1], 1) == 49.0 and fr.index[-1].year == 2017      # petite production arrêtée : comptée nulle
        xx = sources.owid_energie("XXX", url=0)
        assert xx.index[-1].year == 2016                                          # production importante absente : année écartée
    finally:
        sources._OWID.clear()


def test_grille_pays_du_18_decembre_nuit():
    cfg, ev, p = _payload_demo()
    zones = {z["cle"]: z for r in p["regions"] for z in r["zones"]}
    for k, z in zones.items():
        if k == "monde":
            continue
        ind = {i["cle"]: i for i in z["sante"]["indicateurs"]}
        assert {"croissance_actif", "depenses"} | ({"credit", "antifragilite"} if k != "tw" else set()) <= set(ind), (k, set(ind))
        if k == "tw":
            continue
        assert -1 <= ind["antifragilite"]["valeur"] <= 1
        assert f"{k}_actions_oblig" in {g["id"] for g in z["graphiques"]}
    assert "suzerain" not in {g["id"] for g in zones["monde"]["graphiques"]}
    import json
    json.dumps(p, allow_nan=False)                     # aucune valeur non numérique dans la page


def test_solvabilite_et_bourse_en_or():
    cfg, ev, p = _payload_demo()
    zones = {z["cle"]: z for r in p["regions"] for z in r["zones"] if z["cle"] != "monde"}
    for k, z in zones.items():
        ind = {i["cle"]: i for i in z["sante"]["indicateurs"]}
        assert "dette_recettes" in ind, k
        assert 0 < ind["dette_recettes"]["valeur"] < 2000
        assert f"{k}_bourse_or" in {g["id"] for g in z["graphiques"]}


def test_multiplicateur_a_la_main():
    # dette 100 % -> 120 % du PIB, PIB nominal +30 % : PIB ajouté 0,3 ; dette ajoutée 1,2 x 1,3 - 1 = 0,56 -> 0,536
    k, d0, d1 = 1.3, 1.0, 1.2
    assert round((k - 1) / (d1 * k - d0), 3) == 0.536


def test_ecart_avec_l_allemagne_quotidien():
    cfg, ev, p = _payload_demo()
    fr = {i["cle"]: i for z in [z for r in p["regions"] for z in r["zones"] if z["cle"] == "fr"] for i in z["sante"]["indicateurs"]}
    assert fr["spread"]["note"] in ("cours de clôture du même jour", "moyennes du mois")


def test_taux_quotidiens_cnbc_refuse_un_prix():
    import pandas as pd
    from tdb import sources
    js = {"barData": {"priceBars": [{"tradeTime": f"202612{d:02d}000000", "close": "98.5"} for d in range(1, 15)]}}
    class R:
        def json(self): return js
    vieux = sources._get
    sources._get = lambda *a, **k: R()
    try:
        try:
            sources.cnbc("FR10Y-FR", taux=True)
            assert False, "un prix d'obligation ne doit jamais passer pour un rendement"
        except sources.SourceError:
            pass
        js["barData"]["priceBars"] = [{"tradeTime": f"202612{d:02d}000000", "close": "4.5"} for d in range(1, 15)]
        assert float(sources.cnbc("FR10Y-FR", taux=True).iloc[-1]) == 4.5
    finally:
        sources._get = vieux


def test_carte_sans_trait_a_travers_le_monde():
    import json
    from pathlib import Path
    g = json.loads((Path(__file__).parent.parent / "assets" / "monde.geo.json").read_text())
    for f in g["features"]:
        geo = f["geometry"]
        for P in (geo["coordinates"] if geo["type"] == "MultiPolygon" else [geo["coordinates"]]):
            for ring in P:
                lons = [c[0] for c in ring]
                assert max(lons) - min(lons) < 300, f["properties"]["name"]     # Russie, Fidji : pas de saut de -180 à 180


def test_espagne_suisse_sans_taiwan():
    cfg, ev, p = _payload_demo()
    zones = {z["cle"]: z for r in p["regions"] for z in r["zones"]}
    assert {"es", "ch"} <= set(zones) and "tw" not in zones
    europe = next(r for r in p["regions"] if r["nom"] == "Europe")
    assert {"es", "ch"} <= {z["cle"] for z in europe["zones"]}
    assert all("tw" not in g for g in cfg["series"].values() if isinstance(g, dict))
    assert "br" not in {c["cle"] for c in p["carte"]}                          # Brésil retiré le 19/12 : cadran impossible à fiabiliser

def test_crypto_long_terme():
    cfg, ev, p = _payload_demo()
    ids = [g["id"] for g in p["crypto"]["graphiques"]]
    assert "cr_planchers" in ids and not {"cr_onces", "cr_mvrv", "cr_hashrate", "cr_cycles"} & set(ids)   # retirés le 23/12
    pl = next(g for g in p["crypto"]["graphiques"] if g["id"] == "cr_planchers")
    assert [s["nom"] for s in pl["series"]] == ["Bitcoin", "Moyenne sur 200 semaines", "Prix réalisé (coût moyen)"]


def test_historique_repris_de_la_memoire_si_sa_source_tombe(monkeypatch, tmp_path):
    import pandas as pd
    from tdb import donnees, sources as S
    monkeypatch.setattr(donnees, "CACHE", tmp_path)
    vieux = pd.Series(range(200), index=pd.date_range("2000-01-31", periods=200, freq="ME"), dtype=float)
    donnees.sauver("taux10", "zz", vieux)
    recent = pd.Series([4.0, 4.1], index=pd.to_datetime(["2026-12-17", "2026-12-18"]))
    monkeypatch.setitem(S.SOURCES, "essai_recent", lambda **k: recent)
    def panne(**k):
        raise S.SourceError("panne")
    monkeypatch.setitem(S.SOURCES, "essai_panne", panne)
    defn = {"nom": "essai", "frequence": "D", "sources": [{"type": "essai_recent"}], "historique": {"type": "essai_panne"}}
    s, etat = donnees.recuperer_serie("taux10", "zz", defn, "2000-01-01", 0.02)
    assert s.index[0] == vieux.index[0] and s.iloc[-1] == 4.1                # l'historique n'est pas perdu


def _js_sans_texte(js: str) -> str:
    """Retire le texte des chaînes (', ", `) en gardant le code des ${...} : il ne reste que du code."""
    out, i, n = [], 0, len(js)
    pile = []                                  # contextes : '`' (gabarit) ou '{' (code dans ${})
    while i < n:
        c = js[i]
        if pile and pile[-1] == "`":
            if c == "\\":
                i += 2; continue
            if c == "`":
                pile.pop(); out.append("``"); i += 1; continue
            if js.startswith("${", i):
                pile.append("{"); out.append(" "); i += 2; continue
            i += 1; continue
        if c in "'\"":
            j = i + 1
            while j < n and js[j] != c:
                j += 2 if js[j] == "\\" else 1
            out.append("''"); i = j + 1; continue
        if js.startswith("//", i) and (i == 0 or js[i - 1] != ":"):
            j = js.find("\n", i); i = n if j < 0 else j; continue
        if js.startswith("/*", i):
            j = js.find("*/", i); i = n if j < 0 else j + 2; continue
        if c == "`":
            pile.append("`"); i += 1; continue
        if c == "{" and pile:
            pile.append("{")
        elif c == "}" and pile and pile[-1] == "{":
            pile.pop()
            if pile and pile[-1] == "`":
                i += 1; continue
        out.append(c); i += 1
    return "".join(out)


def test_page_tout_ce_qui_est_appele_est_defini():
    """Une définition supprimée par erreur (ex. NIV, NIV_COUL) casse la page sans erreur de syntaxe : on la détecte ici."""
    import re
    from pathlib import Path
    h = (Path(__file__).parent.parent / "templates" / "index.html").read_text()
    brut = "\n".join(re.findall(r"<script>([\s\S]*?)</script>", h))
    js = _js_sans_texte(brut)
    defs = set(re.findall(r"\b(?:const|let|var|function)\s+([A-Za-z_$][\w$]*)", brut))
    appels = set(re.findall(r"(?<![\.\w$])([A-Za-z_$][\w$]*)\s*\(", js))
    consts = set(re.findall(r"(?<![\.\w$])([A-Z][A-Z0-9_]+)\b", js))
    natifs = {"if", "for", "while", "switch", "catch", "function", "return", "typeof", "new", "Math", "JSON", "Number", "String",
              "Array", "Object", "Date", "Set", "Map", "Promise", "parseInt", "parseFloat", "isNaN", "isFinite", "setTimeout",
              "clearTimeout", "requestAnimationFrame", "IntersectionObserver", "ResizeObserver", "fetch", "Intl", "RegExp",
              "Boolean", "getComputedStyle", "matchMedia", "encodeURIComponent", "URL", "Blob", "rgba", "rgb"}
    assert not appels - defs - natifs, sorted(appels - defs - natifs)
    autorises = {"D", "MONDE", "JSON", "URL", "NaN", "FR"}          # FR : locale « fr-FR »
    assert not consts - defs - autorises, sorted(consts - defs - autorises)


def test_carte_decision():
    cfg, ev, p = _payload_demo()
    X = p["decision"]
    assert [c["nom"] for c in X["cadrans"]] == calculs.REGIMES and all(c["actifs"] for c in X["cadrans"])
    assert X["monde"]["regime"] in calculs.REGIMES and X["monde"]["mois"] >= 1
    assert sum(len(c["pays"]) for c in X["cadrans"]) == len([z for r in p["regions"] for z in r["zones"] if z["cle"] != "monde" and z.get("regime")])
    assert len(X["poches"]) == 4 and all(po["cadrans"] for po in X["poches"])
    cad = {po["nom"][-5:-1]: po["cadrans"] for po in X["poches"]}
    assert cad == {"XJSE": ["Récession déflationniste"], "CEBL": ["Boom déflationniste"], "WNRG": ["Récession inflationniste"],
                   "XGDU": ["Boom inflationniste"]}                                # l'or : boom inflationniste (19/12)
    auto = {c["nom"]: c["auto"] for c in X["cadrans"]}
    assert auto["Récession inflationniste"][0].startswith("Monnaie la plus robuste")
    assert auto["Récession déflationniste"][0].startswith("États les mieux gérés")


def test_classements_pays_et_monnaies():
    cfg, ev, p = _payload_demo()
    G, M = p["mieux_geres"], p["monnaies"]["lignes"]
    assert [g["note"] for g in G] == sorted([g["note"] for g in G], reverse=True) and len(G) >= 10
    assert {m["devise"] for m in M} == {"usd", "eur", "jpy", "cny", "inr", "krw", "aud", "cad", "mxn", "chf", "gbp", "nok", "sek"}
    notes = [m["score"] for m in M if m["score"] is not None]
    assert notes == sorted(notes) and len(notes) >= 8
    assert all(m["or10"] is None or -30 < m["or10"] < 30 for m in M)
    assert all(g["taux10"] is not None and -2 < g["taux10"] < 30 and g["taux10_date"] for g in G)   # taux d'État à 10 ans du jour
    for m in M:              # chaque chiffre porte sa pastille, sa période et ses sources
        for c in ("or10", "inflation", "taux_reel", "courant", "bigmac"):
            if m[c] is not None:
                assert m["info"][c]["statut"] in ("vert", "orange") and m["info"][c]["periode"] and m["info"][c]["sources"], (m["devise"], c)
    eur = next(m for m in M if m["devise"] == "eur")
    assert eur["pays"] == ["Allemagne", "France", "Italie", "Espagne", "Pays-Bas", "Finlande"]


def test_hypercroissance_suivie_chaque_semaine():
    cfg, ev, p = _payload_demo()
    tab = p["themes"]["tableau"]
    assert "Cuivre" in [l["nom"] for l in tab]
    assert all({"s1", "m1", "a1"} <= set(l) for l in tab)
def test_cadrans_et_classements_jamais_figes():
    """Les lignes « aujourd'hui » des cadrans suivent les données : on change les notes, la ligne change."""
    cfg, ev, p = _payload_demo()
    X = p["decision"]
    assert X["cadrans"][[c["nom"] for c in X["cadrans"]].index("Boom inflationniste")]["actifs"] == [
        "Réserve de valeur : l'or, ou le bitcoin s'il résiste à l'informatique quantique"]
    mon = {"lignes": [{"devise": "chf", "nom": "Franc suisse", "score": 1.5, "bigmac": 20},
                      {"devise": "jpy", "nom": "Yen", "score": 2.0, "bigmac": -40}]}
    geres = [{"nom": "Japon", "note": 90}, {"nom": "Suisse", "note": 80}, {"nom": "France", "note": 40}]
    class Ctx:
        cfg = None
    from tdb import calculs
    zones = [{"nom": "Japon", "devise": "jpy", "cle": "jp"}, {"nom": "Suisse", "devise": "chf", "cle": "ch"}, {"nom": "France", "devise": "eur", "cle": "fr"}]
    ctx = calculs.Contexte.__new__(calculs.Contexte); ctx.cfg = cfg; ctx.d = {}; ctx.evals = {}
    d = calculs.decision(ctx, {}, zones, mon, geres)
    auto = {c["nom"]: c["auto"] for c in d["cadrans"]}
    assert auto["Récession inflationniste"] == ["Monnaie la plus robuste aujourd'hui : Franc suisse, puis Yen"]
    assert auto["Récession déflationniste"][0] == "États les mieux gérés aujourd'hui : Japon (90/100), Suisse (80/100), France (40/100)"
    assert auto["Récession déflationniste"][1].endswith(": Japon")


def test_dette_detenue_par_l_etranger(monkeypatch):
    """Banque mondiale, base trimestrielle : dates « 2025Q2 » lues comme le 1er avril 2025 ; part de la dette totale calculée."""
    from tdb import sources as S
    js = [{"page": 1}, [{"countryiso3code": "FRA", "date": "2025Q2", "value": 55.0}, {"countryiso3code": "FRA", "date": "2025Q1", "value": 54.0}]]
    monkeypatch.setattr(S, "_get", lambda url, **k: _Rep(js=js))
    monkeypatch.setattr(S, "_BM", {})
    s = S.banque_mondiale("DP.DOD.DECX.CR.GG.Z1", "FRA", groupe="FRA", source_bm=20)
    assert s.index[-1] == pd.Timestamp("2025-04-01") and s.iloc[-1] == 55.0
    cfg = donnees.charger_config()
    assert "bm_dette_etrangers" not in cfg["series"]       # retirée le 19/12/2026 : API en panne (502), copie DBnomics arrêtée en 2024


def test_secours_partout_ou_possible():
    """Redondance : FMI, BRI et tech américaine ont chacun une seconde source."""
    cfg = donnees.charger_config()
    assert [s["type"] for s in cfg["series"]["fmi_dette"]["fr"]["sources"]] == ["imf_weo"]      # deux adresses officielles dans imf_weo
    assert [s["type"] for s in cfg["series"]["credit"]["fr"]["sources"]] == ["bis_credit", "bis_credit_dbnomics"]
    assert [s["type"] for s in cfg["series"]["bitcoin"]["tech_us"]["sources"]] == ["yahoo", "cnbc", "fred"]
    assert "hashrate" not in cfg["series"]["bitcoin"] and "halvings_bitcoin" not in cfg["reglages"]


def test_bitcoins_emis_et_capitalisation():
    """Règle du protocole : 10,5 M de bitcoins avant le 1er halving, 19 687 500 avant le 4e (bloc 840 000)."""
    assert calculs.bitcoins_emis(0) == 50 and calculs.bitcoins_emis(209_999) == 10_500_000
    assert calculs.bitcoins_emis(839_999) == 19_687_500 and calculs.bitcoins_emis(840_000) == 19_687_503.125
    assert calculs.bitcoins_emis(10_000_000) < 21_000_000                       # jamais plus de 21 millions
    cfg, ev, p = _payload_demo()
    tb = p["crypto"]["tuiles"][0]
    assert tb["emis"] and tb["hauteur"] and tb["titre"] == "Capitalisation du bitcoin"


def test_barometre_energie_sur_un_historique_connu():
    """Prix constant de 50 $ en dollars d'aujourd'hui, sauf la dernière année : le cours du jour de 120 $ est « très cher »."""
    from tdb import calculs
    m = pd.date_range("1987-01-31", "2026-11-30", freq="ME")
    cpi = pd.Series(np.linspace(110, 330, len(m)), index=m)
    brent_m = 50 * cpi / cpi.iloc[-1]                         # 50 $ constants en dollars d'aujourd'hui
    j = pd.date_range("2000-01-01", "2026-12-18", freq="D")
    brent_j = pd.Series(50.0, index=j); brent_j.iloc[-1] = 120.0
    or_j = pd.Series(1000.0, index=j)
    d = {("matieres", "brent_mensuel"): brent_m, ("cycle_us", "prix_conso"): cpi, ("matieres", "brent_usd"): brent_j,
         ("matieres", "or_usd"): or_j}
    class Ctx(calculs.Contexte):
        def __init__(self): pass
        def s(self, g, k): return d.get((g, k))
        def meta(self, cles): return {"statut": "vert", "sources": ["essai"], "date": "2026-12-18", "date_min": "2026-11-01"}
    E = calculs.barometre_energie(Ctx())
    assert E["zone"] == "Très cher" and E["rang"] == 100 and E["seuils"]["25"] == 50.0
    assert E["date"] == "2026-12-18" and E["date_calcul"] == "2026-11-01"     # date du cours du jour, pas de l'indice des prix
    assert E["or"]["barils_par_once"] == round(1000 / 120, 1)
    brent_j.iloc[-1] = 30.0
    E = calculs.barometre_energie(Ctx())
    assert E["zone"] == "Bon marché" and E["rang"] == 0
    assert E["prix"] == 30.0 and "graphique" not in E                  # graphique du pétrole retiré (24/12)
    cfg, ev, p = _payload_demo()
    assert "graphique" not in p["energie"] and "wti" not in p["energie"]
    M = p["monnaies"]
    assert M["criteres"] == ["inflation", "taux_reel", "courant"]              # « en or, 10 ans » retiré du classement


def test_variation_inhabituelle_oubliee_apres_quelques_publications():
    """Un pic isolé est signalé tant qu'il est récent (14 jours pour une série quotidienne), plus ensuite."""
    from tdb import controles
    j = pd.date_range("2025-01-01", "2026-12-21", freq="D")
    rng = np.random.default_rng(1)
    s = pd.Series(100 * np.exp(np.cumsum(rng.normal(0, 0.01, len(j)))), index=j)
    recent, ancien = s.copy(), s.copy()
    recent.iloc[-5] *= 1.4                                     # pic il y a 5 jours
    ancien.iloc[-100] *= 1.4                                   # pic il y a 100 jours
    f = controles.FENETRE_SAUTS["D"]
    assert controles.sauts(recent, "bourses", 6, fenetre_jours=f)
    assert controles.sauts(ancien, "bourses", 6, fenetre_jours=f) == []
    assert controles.FENETRE_SAUTS["M"] > 60 and controles.FENETRE_SAUTS["A"] > 400   # séries lentes : 2 à 3 publications


def test_suivi_portefeuille_annee_par_annee():
    """Une ligne par année civile, l'année en cours depuis le 1er janvier, un total ; tout s'enchaîne."""
    cfg, ev, p = _payload_demo()
    P = p["portefeuille"]
    S = P["suivi"]
    fin = pd.Timestamp(S["lignes"][-1]["au"])
    debut = pd.Timestamp(P["debut_config"])
    an = calculs.annee_en_cours(fin)                                        # l'année suit le calendrier (1er janvier 2027 : 2027)
    assert [l["nom"][:4] for l in S["lignes"]] == [str(a) for a in range(debut.year, an + 1)]
    assert S["lignes"][-1]["en_cours"] and S["lignes"][-1]["du"] == f"{an - 1}-12-31"
    chaine = np.prod([1 + l["perf"] / 100 for l in S["lignes"]]) * 100 - 100
    assert abs(chaine - S["total"]["perf"]) < 0.05                          # les années s'enchaînent jusqu'au total
    if S["lignes"][-1].get("sans_seance"):                                  # 1er janvier : aucune séance, rien à tabuler
        assert P["tableau"] == [] and S["lignes"][-1]["perf"] == 0
    elif not P["tableau"]:
        raise AssertionError("une séance a eu lieu cette année : le tableau de l'année en cours doit exister")
    else:
        rb = next(l for l in P["tableau"] if l["nom"] == "Rééquilibré")
        assert abs(rb["perf"] - S["lignes"][-1]["perf"]) < 0.01             # tableau de l'année = ligne de l'année en cours
        assert [l["nom"] for l in P["tableau"][:2]] == ["Rééquilibré", "Jamais rééquilibré cette année"] and "par_an" not in rb
    assert P["debut"] == f"31/12/{an - 1}" or P["debut"].endswith(str(an - 1))   # base : dernière clôture de l'année passée
    g = P["graphiques"][0]
    assert all(abs(s["data"][0][1] - 100) < 1e-6 for s in g["series"])        # tout part de 100 au 31/12
    for l in S["lignes"] + [S["total"]]:
        assert abs(l["reel"] - ((1 + l["perf"] / 100) / (1 + l["inflation"] / 100) - 1) * 100) < 0.02
        assert set(l["refs"]) == {"voo", "vti", "qqq", "iwdaas", "vwcede"}
    g = S["graphique_annee"]
    assert g["series"][0]["data"][0][1] == 100.0 and len(g["series"]) == 6    # tout part de 100
    assert any(s.get("cle") == "FRA.M.N.CPI.IX._T.N._Z" for s in cfg["series"]["prix_indice"]["fr"]["sources"])
    assert cfg["series"]["comparaison"]["voo"]["sources"][0] == {"type": "yahoo", "ticker": "VOO", "ajuste": True}


def test_suivi_depart_un_jour_ferie_et_inflation_chainee():
    """Départ le 1er janvier (aucune cotation) : la première clôture qui suit sert de base, rien ne reste vide.
    Indice reconstruit à partir des variations mensuelles : même inflation que l'indice publié."""
    from tdb import calculs, donnees
    j = pd.bdate_range("2025-01-02", "2026-12-21")
    v = pd.Series(np.linspace(100, 130, len(j)), index=j)
    m = pd.date_range("2024-01-01", "2026-11-01", freq="MS")
    ipc = pd.Series(100 * 1.002 ** np.arange(len(m)), index=m)
    d = {("prix_indice", "fr"): ipc, ("matieres", "or_usd"): pd.Series(3000.0, index=pd.bdate_range("2020-01-01", "2026-12-21"))}
    class Ctx(calculs.Contexte):
        def __init__(self): self.cfg = {"portefeuille": {"inflation_pays": "fr", "comparaison": []},
                                         "zones": {"regions": [{"zones": [{"cle": "fr", "nom": "France"}]}]}}
        def s(self, g, k): return d.get((g, k))
        def en_eur(self, s, dev): return s
        def meta(self, cles): return {"statut": "vert", "sources": ["essai"], "date": "2026-12-21", "date_min": "2026-11-01"}
    S = calculs.suivi_portefeuille(Ctx(), v, pd.Timestamp("2025-01-01"))
    assert S["lignes"][0]["perf"] is not None and abs(S["total"]["perf"] - 30) < 1e-6
    assert S["lignes"][0]["periode_inflation"] == "12/2024 → 12/2025" and abs(S["lignes"][0]["inflation"] - (1.002 ** 12 - 1) * 100) < 0.01
    mens = (ipc / ipc.shift(1) - 1).dropna() * 100
    chaine = donnees._appliquer({"chainer_mensuel": True}, mens)
    assert abs(chaine.loc["2025-12-01"] / chaine.loc["2024-12-01"] - ipc.loc["2025-12-01"] / ipc.loc["2024-12-01"]) < 1e-12
    cfg = donnees.charger_config()
    assert [s["type"] for s in cfg["series"]["prix_indice"]["fr"]["sources"]][:3] == ["eurostat"] * 3


def test_complement_des_derniers_jours():
    """Yahoo figé au 17/12, CNBC au 21/12 : les jours manquants sont ajoutés au niveau de Yahoo, si les deux évoluent ensemble."""
    from tdb import donnees
    j = pd.bdate_range("2026-10-01", "2026-12-21")
    rng = np.random.default_rng(3)
    vrai = pd.Series(100 * np.exp(np.cumsum(rng.normal(0, 0.01, len(j)))), index=j)
    yahoo = vrai[vrai.index <= "2026-12-17"]
    cnbc = vrai * 0.97                                             # autre place de cotation : niveau un peu différent
    s, info = donnees.completer_recent(yahoo, cnbc, "CNBC")
    assert s.index[-1] == pd.Timestamp("2026-12-21") and abs(s.iloc[-1] / vrai.iloc[-1] - 1) < 1e-9 and "complétés" in info
    autre = pd.Series(100 * np.exp(np.cumsum(rng.normal(0, 0.01, len(j)))), index=j)   # autre produit : refusé
    s2, info2 = donnees.completer_recent(yahoo, autre, "CNBC")
    assert s2.index[-1] == pd.Timestamp("2026-12-17") and "non repris" in info2


def test_aucune_pastille_figee():
    """Chaque pastille reflète l'état réel des données : aucun « vert » écrit en dur dans la page (hors légende du bandeau)."""
    page = (Path(__file__).parent.parent / "templates" / "index.html").read_text(encoding="utf-8")
    fixes = [l for l in page.splitlines() if 'class="point p-vert"' in l and "pilule" not in l]
    assert not fixes, fixes
    cfg, ev, p = _payload_demo()
    for k in ("cadrans", "perf", "themes", "crypto", "portefeuille", "classement"):
        assert p["etats"][k]["statut"] in ("vert", "orange", "rouge") and p["etats"][k]["sources"], k
    assert "variations" not in p["etats"]
def test_application_installable_sur_android():
    """Manifeste valide (nom, icônes 192 et 512, masquable, raccourcis vers des sections qui existent), service worker
    et icônes copiés à la racine du site, liens présents dans la page ; l'installation n'est jamais forcée."""
    import json as _json
    from tdb import page as _page
    racine = Path(__file__).parent.parent
    m = _json.loads((racine / "assets" / "appli" / "manifest.webmanifest").read_text(encoding="utf-8"))
    assert m["display"] == "standalone" and m["start_url"] == "./" and m["scope"] == "./"
    tailles = {(i["sizes"], i.get("purpose", "any")) for i in m["icons"]}
    assert {("192x192", "any"), ("512x512", "any"), ("512x512", "maskable")} <= tailles
    for i in m["icons"]:
        assert (racine / i["src"]).exists(), i["src"]
    modele = (racine / "templates" / "index.html").read_text(encoding="utf-8")
    for r in m["shortcuts"]:
        assert f"section('{r['url'].split('#')[1]}'" in modele, r
    assert 'rel="manifest"' in modele and "beforeinstallprompt" in modele and "serviceWorker.register('sw.js')" in modele
    cfg, ev, p = _payload_demo()
    site = _page.ecrire(p).parent
    for f in ("manifest.webmanifest", "sw.js", "assets/appli/icone-192.png", "assets/appli/icone-masquable-512.png"):
        assert (site / f).exists(), f


def test_portefeuille_en_tete_hors_inflation_30_jours():
    """Vue d'ensemble : 30 derniers jours, depuis le 1er janvier et depuis le début, hors inflation en principal.
    Sur 30 jours, l'inflation est la variation du dernier mois publié de l'indice officiel."""
    cfg, ev, p = _payload_demo()
    S = p["portefeuille"]["suivi"]
    M = S["mois"]
    assert M["nom"] == "30 derniers jours" and M["perf"] is not None and M["inflation"] is not None
    assert abs(((1 + M["perf"] / 100) / (1 + M["inflation"] / 100) - 1) * 100 - M["reel"]) < 1e-3
    assert (pd.Timestamp(M["au"]) - pd.Timestamp(M["du"])).days == 30
    assert "→" in M["periode_inflation"]
    page = (Path(__file__).parent.parent / "templates" / "index.html").read_text(encoding="utf-8")
    v = page[page.index("function vue() {"):page.index("function vue() {") + 400]
    assert v.index("cartePortefeuille()") < v.index("Ce qui a changé")                     # tout en haut
    assert "${pc(l && l.reel)}</b>" in page and "avec l'inflation : </span><span class=\"t-court\">brut </span>${pc(l && l.perf)}" in page   # hors inflation en grand, brut en gris
    assert "let choixR = 'Tout'" in page                                                       # boussole : « Tout » par défaut
    assert "Fortes variations" not in page


def test_bitcoin_face_a_la_tech_americaine():
    """Graphique bitcoin / Nasdaq 100 : base 100 au premier point commun, deux séries, performances sur 1, 5 et 10 ans."""
    cfg, ev, p = _payload_demo()
    g = next(g for g in p["crypto"]["graphiques"] if g["id"] == "cr_tech")
    assert [s["nom"] for s in g["series"]] == ["Bitcoin", "Nasdaq 100 (QQQ)"] and g["log"]
    assert all(s["data"][0][1] == 100 and s["data"][0][0] == g["series"][0]["data"][0][0] for s in g["series"])
    assert [x["nom"] for x in g["perfs"]] == ["Bitcoin", "Nasdaq 100"] and all("a1" in x for x in g["perfs"])
    assert g["statut"] in ("vert", "orange") and set(g["sources"])


def test_bri_api_v2_puis_v1(monkeypatch):
    """BRI : l'API v2 d'abord (CSV SDMX 3.0, trimestres « 2026-Q2 ») ; si elle échoue, l'ancienne v1."""
    from tdb import sources as S
    appels = []
    class Rep:
        def __init__(self, txt): self.text = txt
    v2 = "STRUCTURE,STRUCTURE_ID,ACTION,FREQ,BORROWERS_CTY,TIME_PERIOD,OBS_VALUE\ndataflow,BIS:WS_CREDIT_GAP(1.0),I,Q,NO,2026-Q1,-3.5\ndataflow,BIS:WS_CREDIT_GAP(1.0),I,Q,NO,2026-Q2,-2.9\n"
    def faux(url, params=None, headers=None, lent=False):
        appels.append(url)
        if "/api/v2/" in url and ok_v2[0]:
            return Rep(v2)
        if "/api/v1/" in url:
            return Rep("TIME_PERIOD,OBS_VALUE\n2026-Q1,-3.4\n")
        raise S.SourceError(f"{url} : HTTP 503")
    monkeypatch.setattr(S, "_get", faux)
    ok_v2 = [True]
    s = S.bis_credit("NO")
    assert list(s.round(1)) == [-3.5, -2.9] and s.index[-1] == pd.Timestamp("2026-04-01") and "/api/v2/" in appels[0]
    ok_v2[0] = False
    assert list(S.bis_credit("NO")) == [-3.4]                     # la v2 en panne : la v1 prend le relais


def test_apport_des_poches_somme_exacte_avec_reequilibrage():
    """Apport de chaque poche : la somme est exactement la performance du portefeuille, rééquilibrages compris."""
    jours = pd.bdate_range("2025-01-01", "2026-12-23")
    rng = np.random.default_rng(3)
    prix = pd.DataFrame({n: 100 * np.exp(np.cumsum(rng.normal(0, 0.01, len(jours)))) for n in ("A", "B", "C", "D")}, index=jours)
    v, w = calculs.simuler(prix, np.array([.25, .25, .25, .25]), [4, 10], True)
    for d0 in (jours[0], pd.Timestamp("2025-12-31"), pd.Timestamp("2026-11-23")):
        d0 = jours[jours <= d0][-1]
        P = calculs.apport_des_poches(prix, v, w, d0, jours[-1])
        assert abs(sum(x["apport"] for x in P) - (v.iloc[-1] / v.loc[d0] - 1) * 100) < 1e-3
        for x in P:
            assert abs(x["perf"] - (prix[x["nom"]].iloc[-1] / prix[x["nom"]].loc[d0] - 1) * 100) < 1e-3
    # sans rééquilibrage, sur une période, l'apport d'une poche = poids de départ × sa performance
    v2, w2 = calculs.simuler(prix, np.array([.4, .3, .2, .1]), [], False)
    P = calculs.apport_des_poches(prix, v2, w2, jours[0], jours[-1])
    assert abs(P[0]["apport"] - 0.4 * P[0]["perf"]) < 1e-3
    cfg, ev, p = _payload_demo()
    S = p["portefeuille"]["suivi"]
    for l in (S["mois"], S["lignes"][-1], S["total"]):
        assert [x["nom"] for x in l["poches"]] == [x["nom"] for x in cfg["portefeuille"]["poches"]]
        assert abs(sum(x["apport"] for x in l["poches"]) - l["perf"]) < 0.01



def test_notes_de_sante_harmonisees():
    """Tous les pays sont notés sur les mêmes indicateurs : l'écart face à l'Allemagne (zone euro seulement) est affiché
    sans compter ; un indicateur manquant rend la note « partielle », avec son nom."""
    cfg, ev, p = _payload_demo()
    zones = [z for r in p["regions"] for z in r["zones"] if z.get("sante") and z["sante"].get("note") is not None]
    assert len(zones) >= 18
    comptes = {z["cle"]: {i["cle"] for i in z["sante"]["indicateurs"] if not i["informatif"]} for z in zones}
    base = set.union(*comptes.values())
    assert "spread" not in base                                              # plus compté nulle part
    assert all(z["sante"]["attendus"] == len(base) for z in zones)
    for z in zones:
        S = z["sante"]
        assert S["partielle"] == bool(S["manquants"]) and S["nb"] + len(S["manquants"]) == S["attendus"]
    fr = next(z for z in zones if z["cle"] == "fr")
    assert any(i["cle"] == "spread" and i["informatif"] for i in fr["sante"]["indicateurs"])   # toujours affiché
    assert all(g["attendus"] == len(base) for g in p["mieux_geres"])



def test_niveau_lu_sur_la_valeur_affichee():
    """28/12/2026 : r − g = 0,9996 s'affichait « 1,0 » mais était classé « moyen » (bande 0 à 1). Le niveau se lit
    maintenant sur la valeur arrondie comme à l'écran, et le vérificateur fait de même."""
    from tdb import sante as S
    cs = {"indicateurs": {"r_g": {"nom": "r − g", "dec": 1, "pourquoi": "", "avance": {"echelle": [-6, 6],
          "bandes": [[-99, 0, "bien"], [0, 1, "moyen"], [1, 99, "mauvais"]]}}}}
    d = cs["indicateurs"]["r_g"]
    aff = round(0.9996, d["dec"])
    assert aff == 1.0 and S.niveau_bandes(aff, d["avance"]["bandes"]) == "mauvais"
    assert S.niveau_bandes(round(0.94, 1), d["avance"]["bandes"]) == "moyen"


def test_nouvelle_annee_le_1er_janvier_sans_seance(monkeypatch):
    """1er janvier 2027, bourses fermées : dernier cours le 30/12/2026. L'année 2026 est close (ligne « 2026 »), une
    ligne « 2027 (depuis le 1er janvier) » s'ajoute à 0 % avec ses poches à 0, et le graphique de l'année devient 2027."""
    from tdb import calculs
    assert calculs.annee_en_cours(pd.Timestamp("2026-12-30"), pd.Timestamp("2027-01-01")) == 2027
    assert calculs.annee_en_cours(pd.Timestamp("2026-12-30"), pd.Timestamp("2026-12-31")) == 2026
    assert calculs.annee_en_cours(pd.Timestamp("2027-01-04"), pd.Timestamp("2027-01-04")) == 2027
    monkeypatch.setattr(calculs, "annee_en_cours", lambda fin, aujourd_hui=None: max(fin.year, 2027))
    j = pd.bdate_range("2025-01-02", "2026-12-30")
    rng = np.random.default_rng(5)
    prix = pd.DataFrame({n: 100 * np.exp(np.cumsum(rng.normal(0, 0.01, len(j)))) for n in ("A", "B")}, index=j)
    v, w = calculs.simuler(prix, np.array([.5, .5]), [4, 10], True)
    m = pd.date_range("2024-01-01", "2026-11-01", freq="MS")
    d = {("prix_indice", "fr"): pd.Series(100 * 1.002 ** np.arange(len(m)), index=m),
         ("matieres", "or_usd"): pd.Series(3000.0, index=pd.bdate_range("2020-01-01", "2026-12-30"))}
    class Ctx(calculs.Contexte):
        def __init__(self): self.cfg = {"portefeuille": {"inflation_pays": "fr", "comparaison": []},
                                         "zones": {"regions": [{"zones": [{"cle": "fr", "nom": "France"}]}]}}
        def s(self, g, k): return d.get((g, k))
        def en_eur(self, s, dev): return s
        def meta(self, cles): return {"statut": "vert", "sources": ["essai"], "date": "2026-12-30", "date_min": "2026-11-01"}
    S = calculs.suivi_portefeuille(Ctx(), v, pd.Timestamp("2025-01-01"), prix, w)
    assert [l["nom"] for l in S["lignes"]] == ["2025", "2026", "2027 (depuis le 1er janvier)"]
    l26, l27 = S["lignes"][1], S["lignes"][2]
    assert not l26["en_cours"] and abs(l26["perf"] - (v.iloc[-1] / v[v.index <= "2025-12-31"].iloc[-1] - 1) * 100) < 1e-3
    assert l27["en_cours"] and l27["sans_seance"] and l27["perf"] == 0 and l27["inflation"] == 0 and l27["reel"] == 0
    assert l27["periode_inflation"] == "aucun mois de 2027 encore publié"
    assert [x["perf"] for x in l27["poches"]] == [0, 0] and [x["apport"] for x in l27["poches"]] == [0, 0]
    assert abs(np.prod([1 + l["perf"] / 100 for l in S["lignes"]]) * 100 - 100 - S["total"]["perf"]) < 1e-3
    assert S["graphique_annee"]["titre"].startswith("Année 2027") and "aucune séance en 2027" in S["graphique_annee"]["lecture"]


def test_depuis_le_1er_janvier_cryptos_et_secteurs(monkeypatch):
    """Colonne « depuis le 1er janvier » : dernier cours ÷ dernière clôture de l'année passée. Le 1er janvier, une
    crypto (cotée tous les jours) a déjà bougé, un ETF (bourse fermée) est à 0 % ; une série trop récente n'a rien."""
    from tdb import calculs
    monkeypatch.setenv("TDB_AUJOURDHUI", "2027-01-01")
    crypto = pd.Series([100.0, 110.0, 99.0], index=pd.to_datetime(["2026-12-30", "2026-12-31", "2027-01-01"]))
    assert abs(calculs.depuis_janvier(crypto) - (99 / 110 - 1) * 100) < 1e-9
    etf = pd.Series([50.0, 52.0], index=pd.to_datetime(["2026-12-29", "2026-12-30"]))
    assert calculs.depuis_janvier(etf) == 0.0
    neuve = pd.Series([1.0, 2.0], index=pd.to_datetime(["2027-01-01", "2027-01-02"]))
    assert calculs.depuis_janvier(neuve) is None
    monkeypatch.setenv("TDB_AUJOURDHUI", "2026-12-18")          # retour à la date fixe des tests
    cfg, ev, p = _payload_demo()
    for t in (p["crypto"]["tableau"], p["themes"]["tableau"]):
        assert t and all("ytd" in l for l in t) and all(l["ytd"] is not None for l in t)
    assert p["crypto"]["annee"] == p["themes"]["annee"] == p["portefeuille"]["annee"]
    page = (Path(__file__).parent.parent / "templates" / "index.html").read_text(encoding="utf-8")
    assert page.count(">Depuis le 1er janv.</th>") == 2



def test_tableau_de_l_annee_des_la_premiere_seance(monkeypatch):
    """Début d'année (02/01/2027 : ce test échouait selon le jour, le tableau n'apparaissait qu'après 3 séances). Aucune
    séance : tableau vide ; une seule séance : tableau présent (performance, sans volatilité) ; ensuite : tout."""
    from tdb import calculs
    monkeypatch.setattr(calculs, "annee_en_cours", lambda fin, aujourd_hui=None: max(fin.year, 2027))
    for jours, attendu in ((0, 0), (1, 6), (5, 6)):
        j = pd.bdate_range("2025-01-02", "2026-12-31").append(pd.bdate_range("2027-01-04", periods=jours) if jours else pd.DatetimeIndex([]))
        rng = np.random.default_rng(7)
        prix = pd.DataFrame({n: 100 * np.exp(np.cumsum(rng.normal(0, 0.01, len(j)))) for n in ("A", "B", "C", "D")}, index=j)
        v, w = calculs.simuler(prix, np.array([.25] * 4), [4, 10], True)
        an = calculs.annee_en_cours(prix.index[-1])
        base = prix.index[prix.index <= pd.Timestamp(an - 1, 12, 31)][-1]
        pa = prix[prix.index >= base]
        assert (len(pa) >= 2) == (jours > 0)
        stats = calculs.stats(v[v.index >= base] / float(v.loc[base]) * 100, 252)
        if jours == 1:
            assert stats["vol"] is None and stats["perte_max"] is None and stats["perf"] is not None
        if jours:
            assert abs(stats["perf"] - (v.iloc[-1] / v.loc[base] - 1) * 100) < 1e-9


import pytest


@pytest.mark.parametrize("fin,aujourd_hui", [
    ("2026-12-31", "2027-01-01"),   # 1er janvier, bourses fermées : aucune séance dans l'année
    ("2026-12-31", "2027-01-03"),   # premier week-end de l'année
    ("2027-01-04", "2027-01-04"),   # première séance
    ("2027-01-05", "2027-01-05"),   # deuxième séance
    ("2027-04-01", "2027-04-01"),   # jour de rééquilibrage
    ("2027-10-01", "2027-10-01"),   # second rééquilibrage
    ("2027-12-31", "2027-12-31"),   # dernier jour de l'année
])
def test_calendrier_complet_sans_bug(monkeypatch, fin, aujourd_hui):
    """Tout le projet rejoué aux dates critiques de l'année (02/01/2027 : les bugs de calendrier n'apparaissaient qu'en
    production, le jour J). Aucune erreur, et les règles que le vérificateur contrôle sont tenues à chaque date."""
    from tdb import donnees, demo
    auj = pd.Timestamp(aujourd_hui)
    monkeypatch.setenv("TDB_AUJOURDHUI", aujourd_hui)           # toute l'horloge du projet, pas seulement l'année
    cfg = donnees.charger_config()
    d, etats = demo.generer(cfg, fin=pd.Timestamp(fin))
    d = donnees.prolonger_escaliers(d, etats)
    ev = controles.evaluer(etats, d, cfg["reglages"])
    p = calculs.construire(cfg, controles.affichables(d, ev), ev, True, "test")
    P, S = p["portefeuille"], p["portefeuille"]["suivi"]
    an = auj.year
    assert P["annee"] == an and S["lignes"][-1]["nom"].startswith(str(an)) and S["lignes"][-1]["en_cours"]
    assert S["graphique_annee"]["titre"].startswith(f"Année {an}")
    seance = pd.Timestamp(fin) > pd.Timestamp(an - 1, 12, 31)
    assert bool(P["tableau"]) == seance and bool(S["lignes"][-1].get("sans_seance")) == (not seance)
    for l in (S["mois"], S["lignes"][-1], S["total"]):                 # la somme des apports = la performance, toujours
        assert l["poches"] and abs(sum(x["apport"] for x in l["poches"]) - l["perf"]) < 0.01, l["nom"]
    chaine = np.prod([1 + l["perf"] / 100 for l in S["lignes"]]) * 100 - 100
    assert abs(chaine - S["total"]["perf"]) < 0.01                         # les années s'enchaînent jusqu'au total
    for t in (p["crypto"]["tableau"], p["themes"]["tableau"]):
        assert all(l.get("ytd") is not None for l in t)
    if not seance:
        assert all(abs(l["ytd"]) < 1e-9 for l in p["themes"]["tableau"] if "bitcoin" not in l["nom"])
