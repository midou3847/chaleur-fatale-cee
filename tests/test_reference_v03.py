"""Tests du cas v0.3 et des exemples des fiches YAML. Lancer : python -m pytest test_v03.py -q"""
import datetime, pathlib, yaml, pytest
import sys, pathlib
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent.parent / "reference"))
from calculs_v03 import calculer, cop_min_137

FICHES = pathlib.Path(__file__).resolve().parent.parent / "fiches"
def fiche(n): return yaml.safe_load((FICHES / f"{n}.yaml").read_text(encoding="utf-8"))

def cee_103(f, e):
    P = e["P_echangeur"] if e["avec_echangeur"] else e["P_compresseur"]
    alerte = e["avec_echangeur"] and e["P_echangeur"] > e["P_compresseur"]
    P = min(P, e["P_compresseur"])
    t = f["formule"]["forfaits_kWh_cumac_par_kW"][e["usage"]][e["mode_fonctionnement"]]
    if isinstance(t, dict): t = t[e["zone_climatique"]]
    return P, t * P, alerte

def eligible_statut(f, date=datetime.date(2026, 12, 22)):
    return f.get("statut") != "abrogee"

def test_fiches_abrogees_refusees():
    for n in ("IND-UT-104", "IND-UT-117"):
        assert not eligible_statut(fiche(n))
    for n in ("IND-UT-103", "IND-UT-137", "IND-UT-139"):
        assert eligible_statut(fiche(n))

def test_exemples_103():
    f = fiche("IND-UT-103")
    for ex in f["exemples_test"]:
        P, kwh, alerte = cee_103(f, ex["entrees"])
        assert P == ex["attendu"]["P"] and kwh == ex["attendu"]["kWh_cumac"]
        assert alerte == ("alerte" in ex["attendu"])

def test_exemples_137():
    f = fiche("IND-UT-137")
    for ex in f["exemples_test"]:
        e, a = ex["entrees"], ex["attendu"]
        if "t_entree_condenseur_min_c" in e:
            assert (e["t_entree_condenseur_min_c"] > e["t_moyenne_chaleur_fatale_c"]) == a["eligible"]
            continue
        cop = e["Q"] / e["E_elec"]
        ok = cop >= cop_min_137(e["delta_T_K"], e["t_sortie_condenseur_c"])
        assert ok == a["eligible"]
        if ok:
            assert 10.986 * (e["Q"] - e["E_elec"]) == pytest.approx(a["kWh_cumac"], rel=1e-6)

def test_table_cop_yaml_identique_au_code():
    t = fiche("IND-UT-137")["table_cop_min"]
    for dT, (c1, _) in t.items():
        assert cop_min_137(dT) == c1

def test_conservation_energie_besoins():
    r = calculer()
    assert r["Q_direct_MWh"] + r["Q_pac_MWh"] + r["Q_finition_MWh"] == pytest.approx(r["E_besoin_60_MWh"])

def test_condition_j_et_seuils():
    r = calculer(0.55)
    assert r["condition_j_ok"] and r["t_entree_cond_C"] > 35
    assert r["COP_min"] == 5.9 and r["eligible_137"]
    assert r["eta_min"] == pytest.approx(0.506, abs=1e-3)
    assert not calculer(0.50)["eligible_137"]          # marge négative à 0,50

def test_compresseur_couvre_appoint_et_cee_103():
    r = calculer()
    assert r["appoint_couvert"] and r["CEE_103_MWhc"] == 896

def test_non_additivite_economiseur():
    r = calculer()
    assert r["gaz_evite_eco_MWh"] < r["gaz_evite_eco_naif_MWh"]

def test_source_suffisante():
    r = calculer()
    assert r["P_evap_kW"] < 280                          # condenseur hors production
