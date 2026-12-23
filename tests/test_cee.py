"""Module 4 : applicabilité des fiches, conditions, kWh cumac et non-cumul."""
import copy
import datetime as dt
import pathlib
import shutil
import sys

import pytest
import yaml

from chaleurfatale.appariement import verifier
from chaleurfatale.cee import charger_fiche, evaluer
from chaleurfatale.cee.moteur import SURDIMENSIONNEMENT, cop_minimal
from chaleurfatale.inventaire import inventorier
from chaleurfatale.registre import Hypothese, charger_registre
from chaleurfatale.site import DonneesInvalides, valider_site

RACINE = pathlib.Path(__file__).resolve().parent.parent
CAS = RACINE / "cas" / "laiterie_du_val"
sys.path.insert(0, str(RACINE / "reference"))
from calculs_v03 import CAS_ACTUEL, calculer  # noqa: E402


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
    evs, ref = lancer(brut), calculer(0.55, **CAS_ACTUEL)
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
    evs = lancer(brut, lambda d, g: d["conception"][0].update(fiche_cee="IND-UT-999"))
    assert evs["S1"].verdict == "non modélisée" and evs["S1"].kWh_cumac is None
    assert evs["S2"].kWh_cumac.v == 896000                                       # les autres solutions restent évaluées


# ------------------------------------------------------------ IND-UT-137 : chaque condition peut refuser

@pytest.mark.parametrize("modifier, nom", [
    (lambda d, g: g(pac(d), "rendement_carnot", 0.43), "COP annuel"),
    (lambda d, g: g(pac(d), "auxiliaires", 2.95), "COP annuel"),
    (lambda d, g: g(pac(d), "recirculation", 0), "condition II.3 j"),
    (lambda d, g: g(pac(d), "prg_fluide", 150.0), "PRG du fluide"),
    (lambda d, g: (g(d["calendrier"], "semaines_fermeture", 34), g(d["equipements"][0], "charge_hors_production", 0)),
     "source ≥ 25 °C"),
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
    s2 = lancer(brut, lambda d, g: g(d["conception"][1], "usage_cee", "chauffage_ou_ecs"))["S2"]
    assert s2.kWh_cumac.v == 15000 * 35 and "H01" in s2.kWh_cumac.hypotheses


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


# ------------------------------------------------------------ corrections après la relecture indépendante du module 4

def statut(ev, nom):
    return next(c for c in ev.conditions if c.nom == nom)


def test_103_deux_echangeurs_sur_le_meme_compresseur(brut):
    def m(d, g):
        b2, s2b = copy.deepcopy(d["besoins"][2]), copy.deepcopy(d["conception"][1])
        b2["id"], s2b["id"], s2b["besoin"] = "appoint_bis", "S2b", "appoint_bis"
        for s in (d["conception"][1], s2b):                          # 2 x 12 kW : la source suffit physiquement
            g(s, "P_echangeur", 12)
        d["besoins"].append(b2)
        d["conception"].insert(2, s2b)
    evs = lancer(brut, m)
    for i in ("S2", "S2b"):
        assert refus(evs[i]) == {"fiche utilisée une seule fois"} and evs[i].kWh_cumac is None


@pytest.mark.parametrize("mode, extrait", [("3x8h_sans_arret_weekend", "16 h/jour"), ("1x8h", "différent de H03")])
def test_mode_cee_coherent_avec_les_horaires_et_le_registre(brut, mode, extrait):
    with pytest.raises(DonneesInvalides, match=extrait):
        lancer(brut, lambda d, g: d["calendrier"].update(mode_cee=mode))


def test_103_refusee_si_rien_n_est_recupere(brut):
    s2 = lancer(brut, lambda d, g: g(d["equipements"][2], "retour_condensats", 100))["S2"]
    assert "montage physiquement valide" in refus(s2) and s2.kWh_cumac is None


def test_137_marge_si_pompe_au_prorata(brut):
    """COP 6,147 pour 5,9 : la marge qui reste si l'administration compte la pompe existante au prorata est affichée."""
    alerte, = [a for a in lancer(brut)["S1"].alertes if "en entier" in a]
    assert "COP 3.08 pour 5.9 exigé" in alerte and "Comptée au prorata du débit, COP 6.15 : la marge n'est plus que de 4 %" in alerte


def test_103_surdimensionnement_a_justifier(brut):
    nom = "dimensionnement de l'échangeur"
    assert statut(lancer(brut, lambda d, g: g(d["conception"][1], "P_echangeur", 75))["S2"], nom).statut == "a_justifier"
    s2 = lancer(brut, lambda d, g: g(d["conception"][1], "P_echangeur", 29))["S2"]
    assert nom not in {c.nom for c in s2.conditions}


def test_103_couverture_partielle_acceptee(brut):
    assert lancer(brut, lambda d, g: g(d["conception"][1], "P_echangeur", 20))["S2"].kWh_cumac.v == 25600 * 20


def test_103_usage_procede_sans_zone(brut):
    assert lancer(brut, lambda d, g: g(d["meta"], "zone_climatique_cee", "H2b"))["S2"].kWh_cumac.v == 896000


def test_103_usage_chauffage_zone_inconnue(brut):
    def m(d, g):
        g(d["meta"], "zone_climatique_cee", "H2b")
        g(d["conception"][1], "usage_cee", "chauffage_ou_ecs")
    assert refus(lancer(brut, m)["S2"]) == {"zone climatique"}


def test_usage_cee_obligatoire(brut):
    with pytest.raises(DonneesInvalides, match="usage_cee"):
        lancer(brut, lambda d, g: d["conception"][1].pop("usage_cee"))


@pytest.mark.parametrize("raccordement", ["decouple", "piquage_direct"])
def test_137_pompe_existante_toujours_signalee(brut, raccordement):
    s1 = lancer(brut, lambda d, g: g(pac(d), "raccordement_source", raccordement))["S1"]
    detail = statut(s1, "pompe existante de la boucle").detail
    assert "COP 6.15, au-dessus" in detail and "COP 3.08, EN DESSOUS" in detail


def test_137_jours_a_25_degres_hors_production(brut):
    """82 jours de production, mais la boucle reste chaude toute l'année : la condition des 90 jours est tenue."""
    s1 = lancer(brut, lambda d, g: g(d["calendrier"], "semaines_fermeture", 34))["S1"]
    assert statut(s1, "source ≥ 25 °C").statut == "ok"


def test_137_prg_borne_haute(brut):
    assert "PRG du fluide" not in refus(lancer(brut, lambda d, g: g(pac(d), "prg_fluide", "<150"))["S1"])
    assert "PRG du fluide" in refus(lancer(brut, lambda d, g: g(pac(d), "prg_fluide", "<151"))["S1"])


def test_un_refus_ne_s_affiche_pas_comme_vrai(brut):
    s1 = lancer(brut, lambda d, g: g(pac(d), "rendement_carnot", 0.43))["S1"]
    assert statut(s1, "COP annuel").detail.startswith("non tenu : il faut 5.89")


def test_cp_de_l_eau_trace(brut):
    s1 = lancer(brut)["S1"]
    assert "H09" in s1.kWh_cumac.hypotheses and "H09" in s1.calculs["rendement_min"].hypotheses


@pytest.mark.parametrize("modifier", [
    lambda d, g: d["conception"][0].update(besoins=[]),
    lambda d, g: g(d["equipements"][0], "EER", 0),
])
def test_donnees_impossibles_refusees_au_chargement(brut, modifier):
    with pytest.raises(DonneesInvalides):
        lancer(brut, modifier)


def test_chaudiere_a_l_arret_ne_plante_pas(brut):
    assert lancer(brut, lambda d, g: g(d["equipements"][2], "charge_production", 0))["S2"].kWh_cumac is None


def test_regle_de_dimensionnement_egale_au_registre(brut):
    assert float(brut[1]["H45"].valeur) == SURDIMENSIONNEMENT


def test_137_source_sans_pompe_decrite(brut):
    """PAC sur l'huile du compresseur : aucune pompe côté source au modèle, le moteur doit le dire."""
    s1 = lancer(brut, lambda d, g: d["conception"][0].update(source="compresseur_air.huile"))["S1"]
    assert statut(s1, "pompe existante côté source").statut == "a_justifier"


def test_137_deux_pac_non_modelisees(brut):
    def m(d, g):
        p1 = pac(d)
        p2 = copy.deepcopy(p1)
        g(p1, "T_sortie", 40)
        d["conception"][0]["etages"].insert(2, p2)
    s1 = lancer(brut, m)["S1"]
    assert s1.verdict == "non modélisée" and s1.kWh_cumac is None
