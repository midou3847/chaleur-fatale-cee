"""Module 4 : applicabilité des fiches, conditions, kWh cumac et non-cumul."""
import copy
import datetime as dt
import pathlib
import shutil
import sys

import pytest
import yaml

from chaleurfatale.appariement import verifier
from chaleurfatale.cee import FicheInconnue, charger_fiche, evaluer
from chaleurfatale.cee.moteur import cop_minimal
from chaleurfatale.inventaire import inventorier
from chaleurfatale.registre import Hypothese, charger_registre
from chaleurfatale.site import valider_site

RACINE = pathlib.Path(__file__).resolve().parent.parent
CAS = RACINE / "cas" / "laiterie_du_val"
sys.path.insert(0, str(RACINE / "reference"))
from calculs_v03 import calculer  # noqa: E402


@pytest.fixture(scope="module")
def brut():
    return yaml.safe_load((CAS / "site.yaml").read_text(encoding="utf-8")), charger_registre(CAS / "hypotheses.csv")


def lancer(brut, modifier=lambda d, g: None, **kw):
    """Évalue le cas après modification. g(bloc, champ, valeur) change une grandeur et le registre avec elle."""
    d, reg = copy.deepcopy(brut[0]), dict(brut[1])
    n = iter(range(80, 99))

    def g(bloc, champ, valeur):
        h = f"H{next(n)}"
        bloc[champ] = {**bloc[champ], "v": valeur, "h": h}
        texte = valeur if isinstance(valeur, str) else str(float(valeur))
        reg[h] = Hypothese(h, "test", texte, bloc[champ]["u"], "C", "test")
    modifier(d, g)
    site, _ = valider_site(d, reg)
    inv = inventorier(site)
    return {e.solution: e for e in evaluer(site, inv, verifier(site, inv), **kw)}


def refus(ev):
    return {c.nom for c in ev.conditions if c.statut == "refus"}


def pac(d):
    return d["conception"][0]["etages"][1]


# ------------------------------------------------------------ cas de référence

def test_kwh_cumac_identiques_a_la_reference(brut):
    evs, ref = lancer(brut), calculer(0.55, t_pac=45)
    assert evs["S1"].kWh_cumac.v == pytest.approx(ref["CEE_137_MWhc"] * 1000, rel=1e-12)
    assert evs["S1"].calculs["rendement_min"].v == pytest.approx(ref["eta_min"], rel=1e-12)
    assert evs["S2"].kWh_cumac.v == ref["CEE_103_MWhc"] * 1000 == 896000       # 35 kW plaqués, pas 25 kW couverts
    assert evs["S1"].verdict == evs["S2"].verdict == "éligible sous réserve"


def test_fiche_abrogee_refusee_sans_calcul(brut):
    s3 = lancer(brut)["S3"]
    assert s3.verdict == "refusée" and s3.kWh_cumac is None
    assert "29/10/2026" in s3.conditions[0].detail


def test_tracabilite(brut):
    evs = lancer(brut)
    for ev in evs.values():
        for c in [*ev.calculs.values(), *([ev.kWh_cumac] if ev.kWh_cumac else [])]:
            assert c.hypotheses and c.hypotheses <= set(brut[1]), c.nom
    assert {"H62", "H63", "H65"} <= evs["S1"].kWh_cumac.hypotheses


# ------------------------------------------------------------ dates

@pytest.mark.parametrize("fiche, date, attendu", [
    ("IND-UT-104", dt.date(2026, 10, 28), True), ("IND-UT-104", dt.date(2026, 10, 29), False),
    ("IND-UT-117", dt.date(2025, 7, 31), True), ("IND-UT-117", dt.date(2025, 8, 1), False),
    ("IND-UT-137", dt.date(2026, 5, 24), False), ("IND-UT-137", dt.date(2026, 5, 25), True),
    ("IND-UT-137", dt.date(2030, 12, 31), True), ("IND-UT-137", dt.date(2031, 1, 1), False),
])
def test_applicabilite_a_la_date_pres(fiche, date, attendu):
    assert charger_fiche(fiche).applicabilite(date)[0] is attendu


def test_104_calculee_avant_son_abrogation(brut):
    s3 = lancer(brut, lambda d, g: d["meta"].update(date_projet=dt.date(2026, 10, 1)))["S3"]
    assert s3.kWh_cumac.v == 720 * 2500
    assert any("17/11/2026" in c.detail for c in s3.conditions)                  # délai de recensement signalé


def test_fiche_inconnue(brut):
    with pytest.raises(FicheInconnue, match="IND-UT-999"):
        lancer(brut, lambda d, g: d["conception"][0].update(fiche_cee="IND-UT-999"))


# ------------------------------------------------------------ IND-UT-137 : chaque condition peut refuser

@pytest.mark.parametrize("modifier, nom", [
    (lambda d, g: g(pac(d), "rendement_carnot", 0.43), "COP annuel"),
    (lambda d, g: g(pac(d), "auxiliaires", 2.95), "COP annuel"),
    (lambda d, g: g(pac(d), "recirculation", 0), "condition II.3 j"),
    (lambda d, g: g(pac(d), "prg_fluide", 150.0), "PRG du fluide"),
    (lambda d, g: g(d["calendrier"], "semaines_fermeture", 34), "source ≥ 25 °C"),
])
def test_137_refusee(brut, modifier, nom):
    s1 = lancer(brut, modifier)["S1"]
    assert refus(s1) == {nom} and s1.kWh_cumac is None


@pytest.mark.parametrize("eta, attendu", [(0.4302, "refusée"), (0.4304, "éligible sous réserve")])
def test_137_seuil_de_rendement(brut, eta, attendu):
    assert lancer(brut, lambda d, g: g(pac(d), "rendement_carnot", eta))["S1"].verdict == attendu


def test_montage_faux_refuse(brut):
    s1 = lancer(brut, lambda d, g: g(d["conception"][0]["etages"][0], "T_sortie", 32))["S1"]
    assert "montage physiquement valide" in refus(s1) and s1.kWh_cumac is None


def test_table_cop_arrondi_severe():
    f = charger_fiche("IND-UT-137")
    assert cop_minimal(f, 13, 45) == cop_minimal(f, 30, 45) == 5.9
    assert cop_minimal(f, 30.9, 45) == 5.9 and cop_minimal(f, 31, 45) == 5.7
    assert cop_minimal(f, 90, 45) == 2.5 and cop_minimal(f, 40, 100.1) == 3.4


# ------------------------------------------------------------ IND-UT-103

def test_103_plafond_et_alerte(brut):
    s2 = lancer(brut, lambda d, g: g(d["conception"][1], "P_echangeur", 90))["S2"]
    assert s2.kWh_cumac.v == 25600 * 75 and any("non conforme" in a for a in s2.alertes)


def test_103_usage_chauffage(brut):
    s2 = lancer(brut, lambda d, g: d["conception"][1].update(usage_cee="chauffage_ou_ecs"))["S2"]
    assert s2.kWh_cumac.v == 15000 * 35 and "H01" in s2.kWh_cumac.hypotheses


def test_103_zone_inconnue(brut):
    s2 = lancer(brut, lambda d, g: g(d["meta"], "zone_climatique_cee", "H9"))["S2"]
    assert "zone climatique" in refus(s2)


def test_fiche_inadaptee(brut):
    s2 = lancer(brut, lambda d, g: d["conception"][1].update(fiche_cee="IND-UT-137"))["S2"]
    assert "fiche adaptée à la solution" in refus(s2)


# ------------------------------------------------------------ non-cumul et cohérence des YAML

def test_non_cumul_portee_totale(brut, tmp_path):
    """Avec une clause sans restriction de source, les deux fiches sont refusées tant qu'on n'a pas choisi."""
    dossier = tmp_path / "fiches"
    shutil.copytree(RACINE / "fiches", dossier)
    p = dossier / "IND-UT-137.yaml"
    p.write_text(p.read_text(encoding="utf-8").replace("portee: meme_source", "portee: toute_source"), encoding="utf-8")
    evs = lancer(brut, dossier=dossier)
    assert refus(evs["S1"]) == refus(evs["S2"]) == {"non-cumul"}
    assert evs["S1"].kWh_cumac is None and evs["S2"].kWh_cumac is None


def test_sources_differentes_cumulables(brut):
    assert not any(c.nom == "non-cumul" for ev in lancer(brut).values() for c in ev.conditions)


def test_coefficient_egal_a_l_expression():
    formule = charger_fiche("IND-UT-137").donnees["formule"]
    assert formule["expression"].startswith(f"{formule['coefficient']} *")
