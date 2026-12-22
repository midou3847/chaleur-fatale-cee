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
    assert len(list(site.grandeurs())) == 39
    # les hypothèses de conception (PAC, économiseur) attendent le module 3 : avertissement, pas erreur
    assert any(a.startswith("H62") for a in avert)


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
    assert "valeur 3.5 absente de H12" in erreurs(d, r)


def test_valeur_composee_du_registre(base):
    d, r = copy.deepcopy(base[0]), base[1]
    assert r["H15"].valeurs_admises() == [0.70, 0.35]
    assert r["H62"].valeurs_admises() == [0.55]                         # la plage est un commentaire
    assert r["H10"].valeurs_admises() == ["R717"]
    groupe_froid(d)["charge_hors_production"]["v"] = 0.4
    assert "absente de H15" in erreurs(d, r)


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
    r[h] = Hypothese(h, "test", str(valeur), r[h].unite, "C", "test")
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

def test_registre_invalide(tmp_path):
    p = tmp_path / "h.csv"
    p.write_text("id,parametre,valeur,unite,niveau,source,a_faire\n"
                 "H01,a,1,kW,D,src,\n"
                 "H01,b,2,kW,A,,\n"
                 "X1,c,3,kW,A,src,\n", encoding="utf-8")
    with pytest.raises(RegistreInvalide) as e:
        charger_registre(p)
    msg = " | ".join(e.value.erreurs)
    assert "niveau « D »" in msg and "id en double" in msg and "source manquante" in msg and "id invalide" in msg
