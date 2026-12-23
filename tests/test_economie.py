"""Module 5 : gaz évité, euros, CO₂, primes, et non-régression contre la référence."""
import copy
import pathlib
import sys

import pytest
import yaml

from chaleurfatale.__main__ import main
from chaleurfatale.appariement import verifier
from chaleurfatale.cee import evaluer
from chaleurfatale.economie import chiffrer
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


def lancer(brut, modifier=lambda d, g: None):
    d, reg = copy.deepcopy(brut[0]), dict(brut[1])
    n = iter(range(80, 99))

    def g(bloc, champ, valeur):
        h = f"H{next(n)}"
        bloc[champ] = {**bloc[champ], "v": valeur, "h": h}
        reg[h] = Hypothese(h, "test", valeur if isinstance(valeur, str) else str(float(valeur)), bloc[champ]["u"], "C", "test")
    modifier(d, g)
    site, _ = valider_site(d, reg)
    inv = inventorier(site)
    res = verifier(site, inv)
    return chiffrer(site, inv, res, evaluer(site, inv, res)), inv


@pytest.fixture(scope="module")
def eco(brut):
    return lancer(brut)[0]


# ------------------------------------------------------------ non-régression

def test_identique_a_la_reference(eco):
    ref = calculer(0.55, **CAS_ACTUEL)
    for sol, suffixe in (("S1", "pac"), ("S2", "comp"), ("S3", "eco")):
        c = eco[sol]
        assert c.gaz_evite.v == pytest.approx(ref[f"gaz_evite_{suffixe}_MWh"], rel=1e-12)
        assert c.economie.v == pytest.approx(ref[f"eco_{suffixe}_EUR"], rel=1e-12)
        assert c.co2_evite.v == pytest.approx(ref[f"CO2_{suffixe}_t"], rel=1e-12)
    assert eco["S1"].prime.v == pytest.approx(ref["prime_137_EUR"], rel=1e-12)
    assert eco["S2"].prime.v == pytest.approx(ref["prime_103_EUR"], rel=1e-12)
    assert eco["S1"].details["etage1.economie"].v == pytest.approx(ref["eco_direct_seul_EUR"], rel=1e-12)


def test_totaux_de_la_note_v06(eco):
    t = eco.totaux
    assert t["gaz_evite"].v == pytest.approx(727.9, abs=0.05) and t["part_gaz"].v == pytest.approx(13.8, abs=0.05)
    assert t["economie"].v == pytest.approx(48309, abs=1) and t["prime"].v == pytest.approx(22562, abs=1)
    assert t["co2_evite"].v == pytest.approx(172.7, abs=0.05)


def test_totaux_de_la_note_v05(brut):
    """Avec l'ancienne eau de réseau (10 °C) et son appoint (15 °C), on retrouve la v0.5."""
    def m(d, g):
        for b, v in zip(d["besoins"], (10, 10, 15), strict=True):
            g(b, "T_entree", v)
    t = lancer(brut, m)[0].totaux
    assert t["gaz_evite"].v == pytest.approx(772.6, abs=0.05) and t["part_gaz"].v == pytest.approx(14.7, abs=0.05)
    assert t["economie"].v == pytest.approx(51500, abs=10) and t["prime"].v == pytest.approx(22560, abs=5)
    assert t["co2_evite"].v == pytest.approx(183.4, abs=0.05)


# ------------------------------------------------------------ bilans

def test_somme_des_etages_egale_la_solution(eco):
    assert sum(c.v for c in eco["S1"].details.values()) == pytest.approx(eco["S1"].economie.v, rel=1e-12)


def _economiseur_en_premier(d, g):
    d["conception"].insert(0, d["conception"].pop())


@pytest.mark.parametrize("modifier", [lambda d, g: None, _economiseur_en_premier])
def test_bilan_de_gaz_ferme_quel_que_soit_l_ordre(brut, modifier):
    """Gaz avant - gaz après = somme des gaz évités : 0,88 avant, 0,92 après, même charge finale dans les deux ordres."""
    eco, inv = lancer(brut, modifier)
    E0 = inv.chaudieres["chaudiere"].energie_utile_an.v
    E1 = E0 - sum(0.92 * c.gaz_evite.v if modifier is _economiseur_en_premier else 0.88 * c.gaz_evite.v
                  for c in eco.solutions if c.solution != "S3")
    assert eco.totaux["gaz_evite"].v == pytest.approx(E0 / 0.88 - E1 / 0.92, rel=1e-12)
    assert eco.totaux["gaz_evite"].v == pytest.approx(lancer(brut)[0].totaux["gaz_evite"].v, rel=1e-12)


def test_ordre_change_le_partage_entre_solutions(brut, eco):
    autre = lancer(brut, _economiseur_en_premier)[0]
    assert autre["S3"].gaz_evite.v > eco["S3"].gaz_evite.v and autre["S1"].gaz_evite.v < eco["S1"].gaz_evite.v


# ------------------------------------------------------------ électricité et primes

def test_pompe_existante_comptee_par_la_fiche_mais_pas_en_euros(brut, eco):
    piquage = lancer(brut, lambda d, g: g(d["conception"][0]["etages"][1], "raccordement_source", "piquage_direct"))[0]
    assert piquage["S1"].economie.v == pytest.approx(eco["S1"].economie.v, rel=1e-12)
    assert piquage["S1"].prime.v < eco["S1"].prime.v


def test_fiche_refusee_pas_de_prime_mais_economie(eco):
    assert eco["S3"].prime is None and "refusée" in eco["S3"].motif_prime and eco["S3"].economie.v > 0


def test_solution_sans_fiche(brut):
    s2 = lancer(brut, lambda d, g: d["conception"][1].pop("fiche_cee"))[0]["S2"]
    assert s2.prime is None and s2.motif_prime == "aucune fiche CEE visée" and s2.economie.v > 0


def test_economie_negative_signalee(brut):
    eco = lancer(brut, lambda d, g: g(d["energie"], "prix_electricite", 2000))[0]
    assert eco["S1"].economie.v < 0 and any("S1 économie annuelle négative" in a for a in eco.alertes)


# ------------------------------------------------------------ refus

def test_montage_en_echec_rien_n_est_chiffre(brut):
    eco = lancer(brut, lambda d, g: g(d["conception"][0]["etages"][0], "T_sortie", 32))[0]
    assert "S1" in eco.refus and not eco.solutions and not eco.totaux


def test_deux_economiseurs_refuses(brut):
    with pytest.raises(DonneesInvalides, match="plusieurs économiseurs"):
        lancer(brut, lambda d, g: d["conception"].append({**d["conception"][2], "id": "S4"}))


@pytest.mark.parametrize("bloc, champ", [(lambda d: d["conception"][1], "usage_cee"),
                                         (lambda d: d["conception"][0]["etages"][1], "raccordement_source")])
def test_choix_hors_liste_refuse(brut, bloc, champ):
    with pytest.raises(DonneesInvalides, match="attendu l'un de"):
        lancer(brut, lambda d, g: g(bloc(d), champ, "autre"))


# ------------------------------------------------------------ traçabilité et ligne de commande

def test_tracabilite(brut, eco):
    for c in [*eco.totaux.values(), *(x for s in eco.solutions for x in s.calculs())]:
        assert c.hypotheses and c.hypotheses <= set(brut[1]), c.nom
    assert {"H31", "H50", "H51", "H53", "H62"} <= eco["S1"].economie.hypotheses
    assert {"H52", "H75"} <= eco["S1"].prime.hypotheses and {"H52", "H74"} <= eco["S2"].prime.hypotheses


@pytest.mark.parametrize("fiche", ["IND-UT-137", "IND-UT-139", "IND-UT-999"])
def test_ligne_de_commande(tmp_path, capsys, fiche):
    """Une fiche sans calcul ou sans YAML est annoncée « non modélisée », sans arrêter l'affichage."""
    texte = (CAS / "site.yaml").read_text(encoding="utf-8").replace("fiche_cee: IND-UT-137", f"fiche_cee: {fiche}")
    (tmp_path / "site.yaml").write_text(texte, encoding="utf-8")
    (tmp_path / "hypotheses.csv").write_text((CAS / "hypotheses.csv").read_text(encoding="utf-8"), encoding="utf-8")
    assert main([str(tmp_path / "site.yaml")]) == 0
    sortie = capsys.readouterr().out
    assert "total économie annuelle" in sortie and ("NON MODÉLISÉ" in sortie) == (fiche != "IND-UT-137")


# ------------------------------------------------------------ corrections après la relecture indépendante du module 5

def test_recuperation_d_appoint_avant_la_chaine_refusee(brut):
    """S2 avant S1 garderait un appoint de 25,6 kW alors que S1 le ramène à 23,6 : total surévalué de 591 €/an."""
    with pytest.raises(DonneesInvalides, match="S2.*à placer après S1"):
        lancer(brut, lambda d, g: d["conception"].insert(0, d["conception"].pop(1)))


@pytest.mark.parametrize("modifier, extrait", [
    (lambda d, g: g(d["equipements"][2], "rendement_pci", 0), "nulle est impossible"),
    (lambda d, g: g(d["conception"][2], "rendement_apres", 0), "nulle est impossible"),
    (lambda d, g: g(d["besoins"][0], "volume", 0), "minimum physique"),
    (lambda d, g: g(d["conception"][0]["etages"][1], "T_sortie", 25), "la PAC condense"),
    (lambda d, g: d["equipements"][2].update(marche_hors_production=True), "non modélisée"),
    (lambda d, g: d["conception"][2].update(id="bilan"), "réservé"),
])
def test_saisies_impossibles_refusees_au_chargement(brut, modifier, extrait):
    with pytest.raises(DonneesInvalides, match=extrait):
        lancer(brut, modifier)


def test_condensation_maintenue_signalee(eco):
    assert [a for a in eco.alertes if "HP flottante" in a and "38 °C [H14]" in a]


def test_alerte_co2(brut):
    eco = lancer(brut, lambda d, g: g(d["energie"], "co2_electricite", 5))[0]
    assert eco["S1"].co2_evite.v < 0 and any("S1 augmente les émissions" in a for a in eco.alertes)


def test_alerte_par_etage(brut):
    """La PAC perd de l'argent, mais l'échangeur direct le cache dans le total de S1."""
    eco = lancer(brut, lambda d, g: g(d["energie"], "prix_electricite", 700))[0]
    assert eco["S1"].economie.v > 0 and any("étage 2 (PAC)" in a for a in eco.alertes)


def test_deux_chaudieres(brut):
    """L'économiseur d'une chaudière ne change pas le rendement de l'autre ; la part de gaz porte sur les deux."""
    def m(d, g):
        d["equipements"].append({**copy.deepcopy(d["equipements"][2]), "id": "chaudiere_2"})
        s3 = d["conception"].pop()
        d["conception"].insert(0, {**s3, "chaudiere": "chaudiere_2"})
    eco, inv = lancer(brut, m)
    E = inv.chaudieres["chaudiere_2"].energie_utile_an.v
    assert eco["S3"].gaz_evite.v == pytest.approx(E / 0.88 - E / 0.92, rel=1e-12)
    assert eco["S1"].gaz_evite.v == pytest.approx(371.196 / 0.88, rel=1e-4)
    assert eco.totaux["part_gaz"].v == pytest.approx(100 * eco.totaux["gaz_evite"].v / (2 * E / 0.88), rel=1e-12)


def test_deux_pac_electricites_additionnees(brut):
    def m(d, g):
        p1 = d["conception"][0]["etages"][1]
        p2 = copy.deepcopy(p1)
        g(p1, "T_sortie", 40)
        d["conception"][0]["etages"].insert(2, p2)
    s1 = lancer(brut, m)[0]["S1"]
    assert s1.prime is None and sum(c.v for c in s1.details.values()) == pytest.approx(s1.economie.v, rel=1e-12)
    # PAC 30 -> 40 puis 40 -> 45, avec chacune 1,5 kW d'auxiliaires pendant 3 712 h
    q = 43 * 4.186 / 3.6 * 232 / 1000
    cop = lambda t: 0.55 * (t + 3 + 273.15) / (t - 32 + 6)                    # noqa: E731
    assert s1.elec_ajoutee.v == pytest.approx(q * 10 / cop(40) + q * 5 / cop(45) + 2 * 1.5 * 3712 / 1000, rel=1e-9)


def test_formules_affichees_redonnent_la_valeur(eco):
    """La formule écrite dans la note doit donner le chiffre affiché, aux arrondis près."""
    for c in [*eco.totaux.values(), *(x for s in eco.solutions for x in s.calculs())]:
        assert eval(c.formule.replace(" x ", " * "), {"__builtins__": {}}) == pytest.approx(c.v, rel=1e-3), c.nom


def test_renvois_du_co2_et_de_la_vapeur(eco):
    assert {"H54", "H55", "H56"} <= eco["S1"].co2_evite.hypotheses and "H54" in eco["S2"].co2_evite.hypotheses


@pytest.mark.parametrize("contenu, extrait", [(None, "illisible"), ("a: [1", "YAML valide"), ("meta: 3", "meta")])
def test_ligne_de_commande_fichier_illisible(tmp_path, capsys, contenu, extrait):
    if contenu:
        (tmp_path / "site.yaml").write_text(contenu, encoding="utf-8")
        (tmp_path / "hypotheses.csv").write_text((CAS / "hypotheses.csv").read_text(encoding="utf-8"), encoding="utf-8")
    assert main([str(tmp_path / "site.yaml")]) == 1
    assert extrait in capsys.readouterr().out


def test_ligne_de_commande_montage_en_echec(tmp_path, capsys):
    for nom in ("site.yaml", "hypotheses.csv"):
        t = (CAS / nom).read_text(encoding="utf-8")
        t = t.replace("{v: 30, u: °C, h: H68}", "{v: 32, u: °C, h: H68}").replace("H68,T sortie échangeur direct (préchauffage),30", "H68,T sortie échangeur direct (préchauffage),32")
        (tmp_path / nom).write_text(t, encoding="utf-8")
    assert main([str(tmp_path / "site.yaml")]) == 0
    assert "rien n'est chiffré" in capsys.readouterr().out
