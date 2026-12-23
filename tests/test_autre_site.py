"""Un autre site que le cas livré : mêmes données, même résultat ; sinon des réglages déduits et aucun texte de la laiterie."""
import pathlib
import random

import pytest
from streamlit.testing.v1 import AppTest

from chaleurfatale.autre_site import CHAMPS, EXEMPLE, REGLES, etudier_autre
from chaleurfatale.note import rediger
from chaleurfatale.site import DonneesInvalides

RACINE = pathlib.Path(__file__).resolve().parent.parent


@pytest.fixture(scope="module")
def laiterie(d):
    return {h: d.registre[h].valeur_lue() for h in EXEMPLE}


def totaux(e):
    return {k: c.v for k, c in e.dossier.economie.totaux.items()}


def test_donnees_de_la_laiterie_redonnent_le_cas_livre(d, laiterie):
    e = etudier_autre(d, laiterie, "x")
    t = {k: c.v for k, c in d.economie.totaux.items()}
    for k in ("gaz_evite", "elec_ajoutee", "economie", "co2_evite"):
        assert totaux(e)[k] == pytest.approx(t[k], rel=1e-6)
    assert not e.retirees
    # seule différence : l'échangeur du compresseur est taillé à 1,25 x le besoin, au lieu des 35 kW du cas livré
    P = 1.25 * next(r for r in d.resultats if r.id == "S2")["P_besoin"].v
    assert totaux(e)["prime"] == pytest.approx(d.economie["S1"].prime.v + 25600 * P / 1000 * 8.88, rel=1e-5)
    for h in REGLES:
        if h not in ("H03", "H69", "H77", "H78"):
            assert e.dossier.registre[h].valeur_lue() == pytest.approx(d.registre[h].valeur_lue(), rel=1e-3), h


def test_exemple_refait_a_la_main(d):
    """Brasserie : 32 m3/j de 13 à 70 °C, boucle à 40 °C, 24 h x (49 x 5 - 8 = 237 j). Calcul écrit sans le moteur."""
    cp, jours, heures = 4.186 / 3.6, 237, 237 * 24
    direct, pac = (32 * cp * dT * jours / 1000 for dT in (35 - 13, 50 - 35))
    carnot = (50 + 3 + 273.15) / (50 - 37 + 6)
    q = 32 / 24
    pompes = q * cp * 15 * (1 - 1 / (0.55 * carnot)) / (3 * cp) + 3 * q
    q0 = 43 / 16
    pompes0 = q0 * cp * 15 * (1 - 1 / (0.55 * (321.15 / 19))) / (3 * cp) + 3 * q0
    elec = pac / (0.55 * carnot) + 1.5 * pompes / pompes0 * heures / 1000
    vapeur = 1500 * 0.5 * heures / 1000
    appoint = 0.4 * 750 / (2781 - 440) * 3.6 * (vapeur - direct - pac) / vapeur * cp * (55 - 18)
    s2 = min(appoint, 55 * 0.7 * 0.75)
    reste = vapeur - direct - pac - s2 * heures / 1000
    gaz = (direct + pac + s2 * heures / 1000) / 0.88 + reste * (1 / 0.88 - 1 / (0.88 + 80 / 2250))
    e = etudier_autre(d, EXEMPLE, "x")
    assert totaux(e)["gaz_evite"] == pytest.approx(gaz, rel=1e-4)
    assert totaux(e)["economie"] == pytest.approx(gaz * 1.11 * 64.3 - elec * 150, rel=1e-4)
    prime = 10.986 * (pac - elec) * 8.88 + 31800 * 1.25 * appoint / 1000 * 8.88         # 3x8 avec arrêt le week-end
    assert totaux(e)["prime"] == pytest.approx(prime, rel=1e-4)


def test_equipements_absents_et_solutions_ecartees(d):
    e = etudier_autre(d, EXEMPLE, "x", froid=False)
    assert e.retirees == {"S1": "aucun groupe froid"} and [s.id for s in e.dossier.site.conception] == ["S2", "S3"]
    e = etudier_autre(d, EXEMPLE, "x", froid=False, air=False)
    assert [s.id for s in e.dossier.site.conception] == ["S3"] and totaux(e)["prime"] == 0
    e = etudier_autre(d, {**EXEMPLE, "H11": 40}, "x")                    # trop petit pour tout chauffer avec la PAC
    assert not e.retirees and "21.42 des 32 m3" in e.remarque                 # 36,75 kW x 24 h / 41,2 kWh pris à la source par m3
    assert totaux(e)["economie"] > 36962 and e.dossier.economie["S1"].prime.v > 0             # 36 962 : échangeur direct seul, toute l'eau
    e = etudier_autre(d, {**EXEMPLE, "H11": 60, "H40": 200, "H30": 6000}, "x")
    assert "plus grand sans PAC" in e.retirees["PAC de S1"] and e.dossier.economie["S1"].prime is None
    e = etudier_autre(d, {**EXEMPLE, "H32": 125}, "x")
    assert "S3" in e.retirees and e.dossier.economie.refus is None


@pytest.mark.parametrize("h, bas, haut", [("H16", 368, 460), ("H23", 300, 460)])
def test_un_arrondi_n_ecarte_aucune_solution(d, h, bas, haut):
    """36,3 - 5 = 31,299999… pour la machine : S1 ou S2 était écartée pour 36,3 °C et pas pour 36,2."""
    for dixiemes in (*range(bas, haut, 7), 323, 363, 368):
        if h == "H16" and dixiemes < 360:
            continue
        assert not etudier_autre(d, {**EXEMPLE, h: dixiemes / 10}, "x").retirees, dixiemes


def test_pac_sans_interet(d):
    e = etudier_autre(d, {**EXEMPLE, "H47": 40}, "x")                    # source à 40 °C
    assert "pas plus chaude" in e.retirees["PAC de S1"] and e.dossier.economie["S1"].prime is None
    e = etudier_autre(d, {**EXEMPLE, "H50": 10, "H51": 500}, "x")        # gaz bon marché, électricité chère
    assert "gain annuel est plus grand sans PAC" in e.retirees["PAC de S1"] and totaux(e)["economie"] > 0
    complet = etudier_autre(d, EXEMPLE, "x")                             # la prime ne dépend pas des prix de l'énergie
    assert f"{totaux(complet)['prime']:.0f} € avec PAC, contre {totaux(e)['prime']:.0f} sans" in e.retirees["PAC de S1"]


def test_groupe_froid_trop_petit_recuperation_partielle(d):
    """60 kW de froid, 202 m3/j à chauffer : S1 en chauffe une partie, à la main, au lieu d'être retirée."""
    s = {**EXEMPLE, "H11": 60, "H40": 200, "H30": 6000}
    e = etudier_autre(d, s, "x")
    source = 60 * 0.7 * (1 + 1 / 3.2)
    m3 = float(e.dossier.registre["H77"].valeur)
    assert e.dossier.economie["S1"].details.keys() == {"etage1.economie"}                      # direct seul : tout le gaz évité vient de la source
    assert m3 == pytest.approx(source / (4.186 / 3.6 * 22) * 24, abs=0.011) and m3 + float(e.dossier.registre["H78"].valeur) == pytest.approx(202)
    assert e.dossier.economie["S1"].gaz_evite.v == pytest.approx(source * 237 * 24 / 1000 / 0.88, rel=1e-3)
    assert f"{m3:g} des 202 m3" in e.remarque and "S1" not in e.retirees
    sans = etudier_autre(d, s, "x", froid=False)
    assert totaux(e)["economie"] > totaux(sans)["economie"] + 20000


def test_le_gain_ne_monte_jamais_avec_le_prix_de_l_electricite(d):
    """Toutes les variantes sont comparées : une électricité plus chère ne peut pas améliorer le résultat, et la prime abandonnée est dite."""
    for froid in (30, 40, 300):
        gains = []
        for prix in range(100, 501, 20):
            e = etudier_autre(d, {**EXEMPLE, "H11": froid, "H51": prix, "H50": 30}, "x")
            gains.append(totaux(e)["economie"])
            avec_pac = any("COP" in k for r in e.dossier.resultats for k in " ".join(r.calculs).split())
            assert avec_pac or "€ avec PAC, contre" in e.retirees["PAC de S1"]
        assert gains == sorted(gains, reverse=True)


def test_debits_sur_la_boucle(d):
    """Échangeur direct et évaporateur en parallèle : la somme de leurs débits ne dépasse pas celui de la boucle."""
    for froid, retour in ((60, 30), (80, 30), (60, 32), (300, 35)):
        e = etudier_autre(d, {**EXEMPLE, "H11": froid, "H17": retour}, "x")
        m3 = float(e.dossier.registre["H77"].valeur) if e.remarque else 32
        evaporateur = next((c.v for r in e.dossier.resultats for k, c in r.calculs.items() if k.endswith("debit_evaporateur")), 0)
        assert m3 / 24 + evaporateur <= froid * 0.7 * (1 + 1 / 3.2) / (4.186 / 3.6 * (40 - retour)) + 1e-3


def test_usage_du_compresseur(d):
    """Le forfait d'IND-UT-103 suit l'usage choisi, et l'outil signale un usage douteux."""
    s = {**EXEMPLE, "H40": 0, "H42": 40, "H30": 200, "H33": 0.9}
    a, b = (etudier_autre(d, s, "x", usage=u) for u in ("procede_industriel", "chauffage_ou_ecs"))
    assert a.dossier.economie["S2"].prime.v / b.dossier.economie["S2"].prime.v == pytest.approx(31800 / 18600)
    assert any("eau sanitaire" in x for x in a.alertes) and not any("eau sanitaire" in x for x in b.alertes)
    assert etudier_autre(d, s, "x", "H1", usage="chauffage_ou_ecs").dossier.economie["S2"].prime.v > b.dossier.economie["S2"].prime.v


def test_pac_gardee_des_que_l_eau_demandee_depasse_la_source(d):
    """Source à 40 °C : à 44,9 °C la PAC est rentable et éligible, comme à 45 °C ; à 41 °C elle est rentable, mais II.3 j refuse la prime."""
    a, b = (etudier_autre(d, {**EXEMPLE, "H47": T}, "x") for T in (44.9, 45))
    assert not a.retirees and totaux(a)["economie"] == pytest.approx(totaux(b)["economie"], rel=0.01)
    assert totaux(a)["prime"] == pytest.approx(totaux(b)["prime"], rel=0.02)
    e = etudier_autre(d, {**EXEMPLE, "H47": 41}, "x")
    assert not e.retirees and "condition II.3 j" in [c.nom for c in e.dossier.evaluations[0].conditions if c.statut == "refus"]


def test_echangeur_du_compresseur_jamais_juge_surdimensionne(d):
    for m3 in range(10, 90):
        e = etudier_autre(d, {**EXEMPLE, "H40": m3}, "x")
        assert "dimensionnement de l'échangeur" not in [c.nom for x in e.dossier.evaluations for c in x.conditions], m3


def test_saisies_peu_plausibles_signalees(d):
    assert etudier_autre(d, EXEMPLE, "x").alertes == []
    for x, mot in (({"H30": 150, "H40": 47}, "l'eau chaude demande"), ({"H12": 8, "H16": 70}, "EER"), ({"H31": 0.94, "H32": 350}, "rendement"),
                   ({"H31": 0.7, "H32": 112}, "rendement"), ({"H12": 7.2}, "EER"), ({"H32": 150}, "économiseur existe"), ({"H47": 41}, "COP")):
        assert any(mot in a for a in etudier_autre(d, {**EXEMPLE, **x}, "x").alertes), mot


def test_donnees_impossibles(d):
    for x, texte in (({"H17": 45}, "plus froide"), ({"H04": 30, "H06": 1, "H05": 15, "H07": 25}, "hors des limites")):
        with pytest.raises(DonneesInvalides, match=texte):
            etudier_autre(d, {**EXEMPLE, **x}, "x")


def test_aucune_source_du_cas_livre_sur_une_valeur_changee(d, laiterie):
    e = etudier_autre(d, EXEMPLE, "Ma brasserie", "H1")
    r = e.dossier.registre
    for h in EXEMPLE:
        if h not in ("H50", "H51", "H52"):
            assert r[h].source == "valeur de l'exemple fictif, non remplacée" and r[h].niveau == "C"
    assert etudier_autre(d, {**EXEMPLE, "H30": 900}, "x").dossier.registre["H30"].source == "valeur saisie, non vérifiée"
    for h, _ in e.reglages:
        assert r[h].source.startswith("règle simple")
    note = rediger(e.dossier, None, "avertissement")
    for mot in ("Laiterie", "laiterie", "Nantes", "Pays de la Loire", "yaourt", "20 m3,", "47 kW", "21 k€", "5 850"):
        assert mot not in note, mot


def test_toute_saisie_permise_donne_un_resultat_ou_un_refus_clair(d):
    alea, calcules = random.Random(7), 0
    for _ in range(300):
        s = {c.h: alea.choice((c.mini, c.maxi, alea.uniform(c.mini, c.maxi))) for l in CHAMPS.values() for c in l}
        try:
            e = etudier_autre(d, s, "x", froid=alea.random() < 0.8, air=alea.random() < 0.8)
        except DonneesInvalides:
            continue
        assert e.dossier.economie.refus is None
        rediger(e.dossier)
        calcules += 1
    assert calcules > 100


def test_ecran_autre_site(d):
    a = AppTest.from_file(str(RACINE / "app.py"), default_timeout=60).run()
    a.radio[0].set_value("Un autre site").run()
    assert not a.exception and "Exemple fictif" in a.warning[0].value and len(a.metric) == 4
    avant = a.metric[0].value
    a.number_input(key="site_H30").set_value(3000.0).run()
    assert a.metric[0].value != avant and "Données saisies, non vérifiées" in a.warning[0].value
    assert "sont encore celles de la brasserie fictive" in a.warning[0].value
    a.checkbox(key="site_groupe_froid").uncheck().run()
    assert not a.exception and "aucun groupe froid" in a.info[0].value
    a.text_input(key="site_nom").set_value("a|b [c]").run()
    assert not a.exception and len(a.metric) == 4
    a.selectbox(key="site_usage").set_value("chauffage_ou_ecs").run()
    assert not a.exception
    a.button[0].click().run()
    assert a.metric[0].value == avant and "Exemple fictif" in a.warning[0].value
    a.number_input(key="site_H17").set_value(50.0).run()
    assert not a.exception and not a.metric and "plus froide" in a.code[0].value
