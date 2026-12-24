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
from calculs_v03 import CAS_ACTUEL, calculer  # noqa: E402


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
    return calculer(0.55, **CAS_ACTUEL)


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
    assert {"H41", "H68"} <= s1["etage1.Q"].hypotheses                   # entrée 13 °C, sortie 30 °C
    assert {"H68", "H65"} <= s1["etage2.Q"].hypotheses                   # entrée = sortie de l'étage 1
    assert {"H62", "H63", "H57"} <= s1["etage2.E_elec"].hypotheses
    assert "H59" not in res["S3"]["gaz_evite"].hypotheses                # n'entre pas dans la formule...
    assert any("H59" in c.hypotheses for c in res["S3"].controles)       # ... mais peut faire échouer un contrôle


def test_hypotheses_citees_existent(brut, res):
    for r in res.values():
        for c in r.calculs.values():
            assert c.hypotheses <= set(brut[1]), (r.id, c.nom, c.hypotheses - set(brut[1]))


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
    assert "cible atteinte" in echecs(brut, m)


def test_echangeur_compresseur_partiel_ou_inutile(brut):
    """Une couverture partielle est valable (la vapeur finit) ; une chaleur récupérée nulle ne l'est pas."""
    def m(kW):
        def f(d, reg):
            d["conception"][1]["P_echangeur"] = {"v": kW, "u": "kW", "h": "H90"}
            _hyp(reg, "H90", float(kW), "kW")
        return f
    assert "chaleur valorisée" not in echecs(brut, m(20))
    assert "chaleur valorisée" in echecs(brut, m(0))


def test_economiseur_fumees_sous_l_eau_alimentaire(brut):
    def m(d, reg):
        d["conception"][2]["T_fumees_apres"] = {"v": 90, "u": "°C", "h": "H90"}
        _hyp(reg, "H90", 90.0, "°C")
    assert "pincement fumées / eau" in echecs(brut, m)


def test_economiseur_rendement_impossible(brut):
    def m(d, reg):
        d["conception"][2]["rendement_apres"] = {"v": 0.99, "u": "-", "h": "H90"}
        d["conception"][2]["T_fumees_apres"] = {"v": 210, "u": "°C", "h": "H91"}
        _hyp(reg, "H90", 0.99, "-")
        _hyp(reg, "H91", 210.0, "°C")
    assert "gain de rendement plausible" in echecs(brut, m)


def test_etage_direct_au_dessus_de_la_cible(brut):
    def m(d, reg):
        d["equipements"][0]["T_boucle_aller"] = {"v": 70, "u": "°C", "h": "H90"}
        d["equipements"][0]["T_condensation"] = {"v": 73, "u": "°C", "h": "H91"}
        d["conception"][0]["etages"] = [{"type": "echangeur_direct", "T_sortie": {"v": 63, "u": "°C", "h": "H92"},
                                         "pincement": {"v": 5, "u": "K", "h": "H61"}}, {"type": "finition_vapeur"}]
        _hyp(reg, "H90", 70.0, "°C"); _hyp(reg, "H91", 73.0, "°C"); _hyp(reg, "H92", 63.0, "°C")
    assert {"étage 1 cible", "étage 2 sens du transfert"} <= echecs(brut, m)


def test_charge_chaudiere_negative_detectee(brut):
    def m(d, reg):
        d["besoins"][0]["volume"] = {"v": 1000, "u": "m3/jour", "h": "H90"}
        _hyp(reg, "H90", 1000.0, "m3/jour")
    assert "chaudière chaudiere" in echecs(brut, m)


def test_prelevements_cumules_par_source(brut):
    from chaleurfatale.appariement import _bilan
    _, inv = resultats(*brut)
    r = _bilan(inv, {}, {"compresseur_air.huile": [("S2", 30.0, frozenset()), ("S4", 30.5, frozenset())]})
    assert not r.ok and "60.5 kW" in r.controles[0].detail


def test_constantes_du_code_egales_au_registre(brut):
    from chaleurfatale.appariement import PINCEMENT_CRIBLAGE_K, T_ROSEE_FUMEES_GAZ_C
    from chaleurfatale.thermo.eau import CP_KJ_KG_K
    reg = brut[1]
    assert T_ROSEE_FUMEES_GAZ_C == reg["H27"].valeur_lue()
    assert PINCEMENT_CRIBLAGE_K == reg["H61"].valeur_lue()
    assert CP_KJ_KG_K == reg["H09"].valeur_lue()


# ------------------------------------------------------------ criblage

def test_criblage(brut):
    _, inv = resultats(*brut)
    pistes = {(p.source, p.besoin): p for p in cribler(inv)}
    p = pistes[("groupe_froid.condenseur", "eau_nettoyage")]
    assert p.verdict == "direct puis PAC" and p.part_directe == pytest.approx(17 / 47)   # 13 -> 30 sur 13 -> 60
    p = pistes[("compresseur_air.huile", "appoint_chaudiere")]
    assert p.verdict == "direct" and p.ratio_puissance > 1
    p = pistes[("compresseur_air.huile", "eau_nettoyage")]
    assert "ne couvre que" in p.motif                               # 39 kW pour 137 kW


# ------------------------------------------------------------ pompe existante de la boucle (IND-UT-137)

def test_decouplage_pompe_existante_non_comptee(res):
    s1 = res["S1"]
    assert s1.donnees["etage2.raccordement_source"] == "decouple"
    assert "H28" not in s1["etage2.E_elec"].hypotheses
    assert s1["etage2.debit_evaporateur"].v == pytest.approx(s1["etage2.P_evaporateur"].v / (4.186 / 3.6 * 3))
    assert s1["etage2.debit_boucle"].v == pytest.approx(96.32, abs=0.01)
    # v0.4 : le COP reste au-dessus de 5,9 même si un contrôleur compte la pompe au prorata
    assert s1["etage2.COP_systeme"].v > s1["etage2.COP_si_pompe_comptee"].v > 5.9


def test_v03_a_50_degres_refusee_si_pompe_comptee(brut):
    """Raison du passage à 45 °C : à 50 °C, la lecture au prorata passait sous le seuil."""
    d, reg = copy.deepcopy(brut[0]), dict(brut[1])
    d["conception"][0]["etages"][1]["T_sortie"] = {"v": 50, "u": "°C", "h": "H90"}
    _hyp(reg, "H90", 50.0, "°C")
    s1 = resultats(d, reg)[0]["S1"]
    assert s1["etage2.COP_systeme"].v == pytest.approx(calculer(0.55)["COP_systeme"], rel=1e-12)
    assert s1["etage2.COP_si_pompe_comptee"].v == pytest.approx(5.55, abs=0.01)


def test_piquage_direct_compte_la_pompe_au_prorata(brut):
    d, reg = copy.deepcopy(brut[0]), dict(brut[1])
    d["conception"][0]["etages"][1]["raccordement_source"] = {"v": "piquage_direct", "u": "-", "h": "H95"}
    _hyp(reg, "H95", "piquage_direct", "-")
    s1 = resultats(d, reg)[0]["S1"]
    assert "H28" in s1["etage2.E_elec"].hypotheses
    assert s1["etage2.COP_systeme"].v == pytest.approx(6.15, abs=0.01)
    assert s1["etage2.COP_systeme"].v == pytest.approx(s1["etage2.COP_si_pompe_comptee"].v)


def test_debit_evaporateur_superieur_a_la_boucle(brut):
    def m(d, reg):
        d["conception"][0]["etages"][1]["T_sortie_source"] = {"v": 34.8, "u": "°C", "h": "H90"}
        _hyp(reg, "H90", 34.8, "°C")
    assert "débit de la boucle suffisant" in echecs(brut, m)


# ------------------------------------------------------------ débit total sur la boucle du groupe froid

def _petit_groupe(retour, froid=110.0):
    """Assez de puissance pour S1 (102,7 kW pour 95), mais une boucle qui circule peu."""
    def m(d, reg):
        d["equipements"][0]["P_froid"] = {"v": froid, "u": "kW", "h": "H90"}
        d["equipements"][0]["T_boucle_retour"] = {"v": retour, "u": "°C", "h": "H91"}
        _hyp(reg, "H90", froid, "kW"); _hyp(reg, "H91", retour, "°C")
    return m


def test_debit_total_calcule_a_la_main(res):
    """Échangeur : 43 m3 en 16 h, 13 -> 30 °C, boucle rendue à 18 °C au mieux. Il s'ajoute au débit de l'évaporateur."""
    assert res["S1"]["etage1.debit_source"].v == pytest.approx(43 / 16 * (30 - 13) / (35 - 18))
    assert {"H09", "H16", "H41", "H61"} <= res["S1"]["etage1.debit_source"].hypotheses
    c = next(c for c in res["bilan"].controles if c.nom == "débit total sur la boucle groupe_froid")
    assert c.ok and c.marge == pytest.approx(96.32 - 2.6875 - 11.99, abs=0.02)
    assert {"H16", "H17", "H61", "H66", "H68"} <= c.hypotheses


def test_echangeur_et_pac_depassent_ensemble_le_debit_de_la_boucle(brut):
    """Chaque branche passe seule et la puissance suffit : seul le débit total refuse le montage."""
    assert echecs(brut, _petit_groupe(28.5)) == {"débit total sur la boucle groupe_froid"}      # 14,7 m3/h pour 13,6 en circulation
    assert echecs(brut, _petit_groupe(29.5)) == set()                                          # 16,1 en circulation


def test_debit_total_insuffisant_refuse_le_chiffrage(tmp_path):
    """Pour un site décrit dans un fichier : aucun gain ni prime, et la note dit pourquoi."""
    import shutil

    from chaleurfatale.dossier import etudier
    from chaleurfatale.note import rediger
    shutil.copytree(CAS, tmp_path / "cas")
    site, reg = tmp_path / "cas" / "site.yaml", tmp_path / "cas" / "hypotheses.csv"
    d = yaml.safe_load(site.read_text(encoding="utf-8"))
    d["meta"]["plages"] = None
    d["equipements"][0]["P_froid"]["v"], d["equipements"][0]["T_boucle_retour"]["v"] = 110, 28.5
    site.write_text(yaml.safe_dump(d, allow_unicode=True), encoding="utf-8")
    lignes = reg.read_text(encoding="utf-8").splitlines(keepends=True)
    for h, avant, apres in (("H11", ",600,", ",110,"), ("H17", ",30,", ",28.5,")):
        i = next(i for i, x in enumerate(lignes) if x.startswith(h + ","))
        assert avant in lignes[i]
        lignes[i] = lignes[i].replace(avant, apres, 1)
    reg.write_text("".join(lignes), encoding="utf-8")
    dossier = etudier(site)
    assert dossier.economie.refus and not dossier.economie.totaux
    assert "ÉCHEC, débit total sur la boucle groupe_froid" in rediger(dossier)


def test_un_echangeur_seul_compte_aussi_sur_la_boucle(brut):
    """Une récupération branchée sur la même boucle s'ajoute aux étages de S1."""
    def m(d, reg):
        d["equipements"][0]["T_boucle_aller"] = {"v": 62, "u": "°C", "h": "H92"}
        d["equipements"][0]["T_condensation"] = {"v": 65, "u": "°C", "h": "H93"}
        d["equipements"][0]["T_boucle_retour"] = {"v": 57, "u": "°C", "h": "H94"}
        _hyp(reg, "H92", 62.0, "°C"); _hyp(reg, "H93", 65.0, "°C"); _hyp(reg, "H94", 57.0, "°C")
        d["conception"][1]["source"], d["conception"][1]["fiche_cee"] = "groupe_froid.condenseur", None
    d, reg = copy.deepcopy(brut[0]), dict(brut[1])
    m(d, reg)
    r = resultats(d, reg)[0]
    P = r["S2"]["P_couverte"].v
    assert r["S2"]["debit_source"].v == pytest.approx(P / (4.186 / 3.6 * (62 - 18 - 5)))
    c = next(c for c in r["bilan"].controles if c.nom.startswith("débit total"))
    assert "S2, échangeur" in c.detail and "S1 étage 1, échangeur" in c.detail


def test_cop_inferieur_a_un_refuse(brut):
    """Un COP sous 1 donnerait un prélèvement négatif, qui masquerait le débit de l'échangeur."""
    def m(d, reg):
        d["conception"][0]["etages"][1]["rendement_carnot"] = {"v": 0.05, "u": "-", "h": "H92"}
        _hyp(reg, "H92", 0.05, "-")
    assert "étage 2 COP supérieur à 1" in echecs(brut, m)


def test_groupe_froid_a_l_arret_refuse_sans_planter(brut):
    assert {"source suffisante", "débit de la boucle suffisant", "débit total sur la boucle groupe_froid"} <= echecs(brut, _petit_groupe(30, 0.0))


@pytest.mark.parametrize("retirer, debit", [(1, 43 / 16), (0, None)])
def test_une_seule_branche_a_la_limite_exacte(brut, retirer, debit):
    """Échangeur seul puis PAC seule : à l'égalité le débit passe, 0,1 % au-dessous il est refusé."""
    def m(facteur):
        def f(d, reg):
            del d["conception"][0]["etages"][retirer]
            q = debit or next(c.v for k, c in resultats(d, reg)[0]["S1"].calculs.items() if k.endswith("debit_evaporateur"))
            _petit_groupe(15.0, q * facteur * (4.186 / 3.6 * 20) / 0.7 / (4 / 3))(d, reg)      # P froid qui donne ce débit, boucle à 35/15 °C
        return f
    assert "débit total sur la boucle groupe_froid" not in echecs(brut, m(1.0))
    assert "débit total sur la boucle groupe_froid" in echecs(brut, m(0.999))


def test_debit_ignore_pour_une_source_sans_boucle(res):
    """Le débit d'huile du compresseur n'est pas décrit : aucun contrôle inventé."""
    assert "debit_source" not in res["S2"].calculs
    assert sum(c.nom.startswith("débit total") for c in res["bilan"].controles) == 1
