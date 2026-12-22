"""Module 3 : criblage, contrôles des montages et non-régression exacte contre la référence v0.3."""
import copy
import pathlib
import sys

import pytest
import yaml

from chaleurfatale.appariement import cribler, verifier
from chaleurfatale.inventaire import inventorier
from chaleurfatale.registre import charger_registre
from chaleurfatale.site import valider_site

RACINE = pathlib.Path(__file__).resolve().parent.parent
CAS = RACINE / "cas" / "laiterie_du_val"
sys.path.insert(0, str(RACINE / "reference"))
from calculs_v03 import calculer  # noqa: E402


@pytest.fixture(scope="module")
def brut():
    return yaml.safe_load((CAS / "site.yaml").read_text(encoding="utf-8")), charger_registre(CAS / "hypotheses.csv")


def resultats(donnees, registre):
    site, _ = valider_site(donnees, registre)
    inv = inventorier(site)
    return {r.id: r for r in verifier(site, inv)}, inv


@pytest.fixture(scope="module")
def res(brut):
    return resultats(*brut)[0]


@pytest.fixture(scope="module")
def ref():
    return calculer(0.55)


# ------------------------------------------------------------ non-régression

def test_s1_identique_a_la_reference(res, ref):
    s1 = res["S1"]
    paires = {"etage1.Q": "Q_direct_MWh", "etage2.Q": "Q_pac_MWh", "etage3.Q": "Q_finition_MWh",
              "etage2.P_moyenne": "P_pac_moy_kW", "etage2.T_entree_condenseur": "t_entree_cond_C",
              "etage2.COP_carnot": "COP_carnot", "etage2.dT": "dT_K", "etage2.COP_compresseur": "COP_comp",
              "etage2.E_aux": "E_aux_MWh", "etage2.E_elec": "E_elec_pac_MWh", "etage2.COP_systeme": "COP_systeme",
              "etage2.P_evaporateur": "P_evap_kW"}
    for cle, cle_ref in paires.items():
        assert s1[cle].v == pytest.approx(ref[cle_ref], rel=1e-12), cle
    assert s1.donnees["etage2.PRG"] == "<1"


def test_tracabilite_des_etages(res):
    s1 = res["S1"]
    assert {"H41", "H68"} <= s1["etage1.Q"].hypotheses                   # entrée 10 °C, sortie 30 °C
    assert {"H68", "H65"} <= s1["etage2.Q"].hypotheses                   # entrée = sortie de l'étage 1
    assert {"H62", "H63", "H57"} <= s1["etage2.E_elec"].hypotheses | s1["etage2.P_moyenne"].hypotheses


def test_s2_identique_a_la_reference(res, ref):
    s2 = res["S2"]
    assert s2["debit_appoint"].v == pytest.approx(ref["appoint_m3_h_apres"], rel=1e-12)
    assert s2["P_besoin"].v == pytest.approx(ref["P_appoint_kW"], rel=1e-12)
    assert s2["Q_remplace_vapeur"].v == pytest.approx(ref["E_appoint_MWh"], rel=1e-12)


def test_s3_identique_a_la_reference(res, ref):
    assert res["S3"]["gaz_evite"].v == pytest.approx(ref["gaz_evite_eco_MWh"], rel=1e-12)


def test_tous_les_controles_passent(res):
    for r in res.values():
        assert r.ok, [c for c in r.controles if not c.ok]


def test_ordre_d_application(brut):
    """Non-additivité : l'économiseur appliqué seul gagne plus qu'après S1 et S2."""
    d, reg = copy.deepcopy(brut[0]), brut[1]
    d["conception"] = [x for x in d["conception"] if x["id"] == "S3"]
    seul = resultats(d, reg)[0]["S3"]["gaz_evite"].v
    assert seul == pytest.approx(calculer()["gaz_evite_eco_naif_MWh"])
    assert seul > 201.75


# ------------------------------------------------------------ contrôles qui doivent échouer

def echecs(brut, modifier):
    d, reg = copy.deepcopy(brut[0]), dict(brut[1])
    modifier(d, reg)
    res, _ = resultats(d, reg)
    return {c.nom for r in res.values() for c in r.controles if not c.ok}


def _hyp(reg, h, v, u):
    from chaleurfatale.registre import Hypothese
    reg[h] = Hypothese(h, "test", str(v), u, "C", "test")


def test_pincement_direct_viole(brut):
    def m(d, reg):
        d["conception"][0]["etages"][0]["T_sortie"] = {"v": 32, "u": "°C", "h": "H90"}
        _hyp(reg, "H90", 32.0, "°C")
    assert "étage 1 pincement" in echecs(brut, m)


def test_cible_non_atteinte_sans_finition(brut):
    def m(d, reg):
        d["conception"][0]["etages"].pop()                          # plus de finition vapeur
    assert {"cible atteinte", "conservation de l'énergie"} <= echecs(brut, m)


def test_echangeur_compresseur_trop_petit(brut):
    def m(d, reg):
        d["conception"][1]["P_echangeur"] = {"v": 20, "u": "kW", "h": "H90"}
        _hyp(reg, "H90", 20.0, "kW")
    assert "besoin couvert" in echecs(brut, m)


def test_economiseur_condensant_refuse(brut):
    def m(d, reg):
        d["conception"][2]["T_fumees_apres"] = {"v": 50, "u": "°C", "h": "H90"}
        _hyp(reg, "H90", 50.0, "°C")
    assert "pas de condensation" in echecs(brut, m)


# ------------------------------------------------------------ criblage

def test_criblage(brut):
    _, inv = resultats(*brut)
    pistes = {(p.source, p.besoin): p for p in cribler(inv)}
    p = pistes[("groupe_froid.condenseur", "eau_nettoyage")]
    assert p.verdict == "direct puis PAC" and p.part_directe == pytest.approx(0.4)   # 10 -> 30 sur 10 -> 60
    p = pistes[("compresseur_air.huile", "appoint_chaudiere")]
    assert p.verdict == "direct" and p.ratio_puissance > 1
    p = pistes[("compresseur_air.huile", "eau_nettoyage")]
    assert "ne couvre que" in p.motif                               # 39 kW pour 145 kW
