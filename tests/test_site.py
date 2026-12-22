"""Module 1 : le site de référence se charge, et chaque type d'erreur est bien refusé."""
import copy
import pathlib

import pytest
import yaml

from chaleurfatale.registre import Hypothese, RegistreInvalide, charger_registre
from chaleurfatale.site import DonneesInvalides, charger_site, valider_site

CAS = pathlib.Path(__file__).resolve().parent.parent / "cas" / "laiterie_du_val"


@pytest.fixture(scope="module")
def base():
    donnees = yaml.safe_load((CAS / "site.yaml").read_text(encoding="utf-8"))
    return donnees, charger_registre(CAS / "hypotheses.csv")


def erreurs(donnees, registre):
    with pytest.raises(DonneesInvalides) as e:
        valider_site(donnees, registre)
    return " | ".join(e.value.erreurs)


def groupe_froid(d):
    return next(e for e in d["equipements"] if e["id"] == "groupe_froid")


# ------------------------------------------------------------ cas de référence

def test_laiterie_se_charge():
    site, registre, avert = charger_site(CAS / "site.yaml")
    assert site.equipement("groupe_froid").P_froid.v == 600
    assert len(list(site.grandeurs())) == 56
    # les hypothèses de méthode citées par le code ne sont pas signalées comme inutilisées
    assert not any(a.startswith(("H48", "H56", "H57")) for a in avert)
    assert any(a.startswith("H02") for a in avert)                       # effectif : réellement inutilisé
    assert len(site.conception) == 3


def test_chaque_grandeur_renvoie_au_registre():
    site, registre, _ = charger_site(CAS / "site.yaml")
    for chemin, g in site.grandeurs():
        assert g.h in registre, chemin


# ------------------------------------------------------------ erreurs refusées

def test_champ_inconnu_refuse(base):
    d, r = copy.deepcopy(base[0]), base[1]
    groupe_froid(d)["P_froid_kw"] = groupe_froid(d).pop("P_froid")      # faute de frappe
    msg = erreurs(d, r)
    assert "P_froid_kw" in msg and "P_froid" in msg


def test_unite_differente_refusee_sans_conversion(base):
    d, r = copy.deepcopy(base[0]), base[1]
    groupe_froid(d)["P_froid"] = {"v": 0.6, "u": "MW", "h": "H11"}
    assert "unité attendue « kW », trouvée « MW »" in erreurs(d, r)


def test_renvoi_inconnu_refuse(base):
    d, r = copy.deepcopy(base[0]), base[1]
    groupe_froid(d)["EER"]["h"] = "H99"
    assert "H99 absent du registre" in erreurs(d, r)


def test_renvoi_manquant_refuse(base):
    d, r = copy.deepcopy(base[0]), base[1]
    del groupe_froid(d)["EER"]["h"]
    assert "EER.h" in erreurs(d, r)


def test_divergence_site_registre_refusee(base):
    d, r = copy.deepcopy(base[0]), base[1]
    groupe_froid(d)["EER"]["v"] = 3.5                                   # registre H12 = 3.0
    assert "valeur 3.5 différente de H12" in erreurs(d, r)


def test_une_valeur_par_ligne_du_registre(base):
    r = base[1]
    assert r["H15"].valeur_lue() == 0.70 and r["H18"].valeur_lue() == 0.35
    assert r["H10"].valeur_lue() == "R717" and r["H64"].valeur_lue() == "<1"


def test_charges_inversees_refusees(base):
    """Faille corrigée : avec une ligne « 0.70 / 0.35 », l'inversion des deux charges passait."""
    d, r = copy.deepcopy(base[0]), base[1]
    gf = groupe_froid(d)
    gf["charge_production"]["v"], gf["charge_hors_production"]["v"] = 0.35, 0.70
    msg = erreurs(d, r)
    assert "différente de H15" in msg and "différente de H18" in msg


def test_nombre_contre_texte_refuse(base):
    d, r = copy.deepcopy(base[0]), base[1]
    groupe_froid(d)["fluide"] = {"v": 717, "u": "-", "h": "H10"}
    assert "valeur texte attendue" in erreurs(d, r)


def test_modes_cee_identiques_aux_cles_de_la_fiche_103():
    import typing
    from chaleurfatale.site import ModeCEE
    fiche = yaml.safe_load((CAS.parent.parent / "fiches" / "IND-UT-103.yaml").read_text(encoding="utf-8"))
    for usage in fiche["formule"]["forfaits_kWh_cumac_par_kW"].values():
        assert set(usage) == set(typing.get_args(ModeCEE))


def test_yaml_vide_refuse(tmp_path):
    (tmp_path / "site.yaml").write_text("", encoding="utf-8")
    with pytest.raises(DonneesInvalides, match="vide"):
        charger_site(tmp_path / "site.yaml")


@pytest.mark.parametrize("champ, valeur, attendu", [
    ("charge_production", 1.2, "maximum physique 1"),
    ("T_boucle_aller", 28, "boucle aller ≤ retour"),
    ("T_condensation", 33, "condensation plus froide"),
])
def test_incoherences_physiques(base, champ, valeur, attendu):
    d = copy.deepcopy(base[0])
    groupe_froid(d)[champ]["v"] = valeur
    # registre ajusté pour isoler le contrôle physique du contrôle de divergence
    r = dict(base[1])
    h = groupe_froid(d)[champ]["h"]
    r[h] = Hypothese(h, "test", str(float(valeur)), r[h].unite, "C", "test")
    assert attendu in erreurs(d, r)


def test_cible_plus_froide_que_entree(base):
    d, r = copy.deepcopy(base[0]), dict(base[1])
    d["besoins"][0]["T_cible"] = {"v": 5, "u": "°C", "h": "H98"}
    r["H98"] = Hypothese("H98", "test", "5", "°C", "C", "test")
    assert "T_cible 5.0 °C ≤ T_entree 10.0 °C" in erreurs(d, r)


def test_chaudiere_inconnue(base):
    d, r = copy.deepcopy(base[0]), base[1]
    d["besoins"][2]["chaudiere"] = "chaudiere_2"
    assert "chaudière « chaudiere_2 » inconnue" in erreurs(d, r)


def test_id_en_double(base):
    d, r = copy.deepcopy(base[0]), base[1]
    d["besoins"][1]["id"] = "eau_nettoyage"
    assert "id « eau_nettoyage » utilisé plusieurs fois" in erreurs(d, r)


def test_toutes_les_erreurs_d_un_coup(base):
    d, r = copy.deepcopy(base[0]), base[1]
    groupe_froid(d)["EER"]["h"] = "H99"
    d["besoins"][2]["chaudiere"] = "chaudiere_2"
    with pytest.raises(DonneesInvalides) as e:
        valider_site(d, r)
    assert len(e.value.erreurs) == 2


# ------------------------------------------------------------ registre

ENTETE = "id,parametre,valeur,unite,niveau,source,a_faire\n"


def messages_registre(tmp_path, lignes):
    p = tmp_path / "h.csv"
    p.write_text(ENTETE + lignes, encoding="utf-8")
    with pytest.raises(RegistreInvalide) as e:
        charger_registre(p)
    return " | ".join(e.value.erreurs)


def test_registre_invalide(tmp_path):
    msg = messages_registre(tmp_path, "H01,a,1,kW,D,src,\nH01,b,2,kW,A,,\nX1,c,3,kW,A,src,\n")
    assert "niveau « D »" in msg and "id en double" in msg and "source manquante" in msg and "id invalide" in msg


def test_registre_colonne_en_trop(tmp_path):
    """Faille corrigée : une virgule non protégée dans la source (53,8 kW) passait sans erreur."""
    msg = messages_registre(tmp_path, "H34,rendement,0.92,-,B,recoupé (53,8 kW),citer\n")
    assert "nombre de colonnes" in msg


@pytest.mark.parametrize("valeur, attendu", [
    ("0,75", "virgule décimale"),
    ("0.70 / 0.35", "plusieurs valeurs"),
    ("50 -> 60", "plusieurs valeurs"),
])
def test_registre_valeur_mal_ecrite(tmp_path, valeur, attendu):
    assert attendu in messages_registre(tmp_path, f'H01,a,"{valeur}",-,C,src,\n')


def test_hypothese_de_methode_absente_du_registre(base):
    d, r = copy.deepcopy(base[0]), dict(base[1])
    del r["H57"]
    assert "hypothèse de méthode H57" in erreurs(d, r)


@pytest.mark.parametrize("modif, attendu", [
    (lambda d: d["conception"][0].update(source="groupe_froid.huile"), "source « groupe_froid.huile » inconnue"),
    (lambda d: d["conception"][1].update(besoin="eau_nettoyage"), "seul un besoin d'appoint"),
    (lambda d: d["conception"][2].update(chaudiere="chaudiere_2"), "chaudière « chaudiere_2 » inconnue"),
    (lambda d: d["conception"][0]["etages"].insert(0, {"type": "finition_vapeur"}), "doit être le dernier étage"),
    (lambda d: d["conception"][0]["besoins"].append("appoint_chaudiere"), "n'est pas un besoin d'eau chaude"),
    (lambda d: d["conception"][0]["etages"][0]["pincement"].update(v=0), "≤ minimum physique 0"),
    (lambda d: d["conception"][0]["etages"][1]["rendement_carnot"].update(v=1.0), "≥ maximum physique 1"),
])
def test_conception_refusee_au_chargement(base, modif, attendu):
    d, r = copy.deepcopy(base[0]), base[1]
    modif(d)
    assert attendu in erreurs(d, r)
