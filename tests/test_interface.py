"""L'interface affiche les chiffres du moteur, sans en refaire, et signale toute valeur changée."""
import pathlib
import sys

import pytest
from streamlit.testing.v1 import AppTest

from chaleurfatale.interface import CAS, REGLAGES
from chaleurfatale.note import environ, nombre, rediger
from chaleurfatale.sensibilite import analyser, charger_plages, refaire, varier

RACINE = pathlib.Path(__file__).resolve().parent.parent


@pytest.fixture(scope="module")
def plages(d):
    return charger_plages(CAS / "plages.csv", d.registre, {g.h for _, g in d.site.grandeurs()})


@pytest.fixture
def app():
    a = AppTest.from_file(str(RACINE / "app.py"), default_timeout=60).run()
    assert not a.exception
    return a


def textes(a) -> str:
    return "\n".join(x.value for genre in ("markdown", "info", "warning", "error", "caption") for x in getattr(a, genre))


def test_cas_de_base(app, d):
    t = d.economie.totaux
    assert [m.value for m in app.metric] == [environ(t[k].v) for k in ("economie", "gaz_evite", "co2_evite", "prime")]
    assert not any(m.delta for m in app.metric)
    vu = textes(app)
    assert "Cas d'étude fictif" in vu and "33 000 à 64 000 € par an" in vu and "17 000 €" in vu and "Variante" not in vu
    for c in d.economie.solutions:
        assert f"| {nombre(c.economie.v, 0)} |" in vu
    for x in d.site.meta.points_fragiles:
        assert x.split(".")[0] in vu
    assert "aucun temps de retour" in vu
    assert "fait par Bensalah Mehdi" in vu


def test_curseurs_dans_les_plages_et_a_la_base(app, d, plages):
    par_id = {p.id: p for p in plages}
    assert {s.key for s in app.slider} == set(REGLAGES)
    for s in app.slider:
        assert (s.min, s.max, s.value) == (par_id[s.key].bas.valeur, par_id[s.key].haut.valeur, d.registre[s.key].valeur_lue())


def test_changer_une_valeur_puis_revenir(app, d):
    app.slider(key="H50").set_value(77.2).run()
    x = refaire(d, {"H50": 77.2}).economie.totaux["economie"].v
    assert app.metric[0].value == environ(x) and app.metric[0].delta.startswith("+")
    vu = textes(app)
    assert "Variante" in vu and "Fourchette du cas de base" in vu and "Cas d'étude fictif" in vu
    app.button[0].click().run()
    assert app.slider(key="H50").value == 64.3
    assert app.metric[0].value == environ(d.economie.totaux['economie'].v) and "Variante" not in textes(app)


def test_prime_perdue_visible(app):
    """PAC à 50 °C avec un rendement faible : la prime IND-UT-137 tombe, l'économie reste chiffrée."""
    app.slider(key="H65").set_value(50.0)
    app.slider(key="H62").set_value(0.45).run()
    assert not app.exception and app.metric[3].value == "7 960" and app.metric[3].delta.startswith("-")
    assert "🔴 S1, IND-UT-137 : refusée" in [e.label for e in app.expander]


@pytest.fixture
def cas_modifie(tmp_path, monkeypatch):
    """Lance l'interface sur une copie du cas dont on remplace du texte dans tous les fichiers."""
    def lancer(*remplacements):
        for f in CAS.iterdir():
            texte = f.read_text(encoding="utf-8")
            for avant, apres in remplacements:
                texte = texte.replace(avant, apres)
            (tmp_path / f.name).write_text(texte, encoding="utf-8")
        monkeypatch.setattr("chaleurfatale.interface.CAS", tmp_path)
        return AppTest.from_file(str(RACINE / "app.py"), default_timeout=60).run()
    return lancer


def test_montage_en_echec_rien_de_chiffre(cas_modifie):
    a = cas_modifie(("T_boucle_aller: {v: 35,", "T_boucle_aller: {v: 33,"), ("(pas de HP flottante aujourd'hui),35,", "(pas de HP flottante aujourd'hui),33,"),
                    ("H16,incertitude,33,", "H16,incertitude,32,"))
    assert not a.exception and not a.metric
    assert "rien n'est chiffré" in a.error[0].value and "pincement" in textes(a)


def test_donnees_refusees(cas_modifie):
    a = cas_modifie(("P_froid: {v: 600,", "P_froid: {v: 601,"))
    assert not a.exception and not a.metric and "refusées" in a.error[0].value and "H11" in a.code[0].value


@pytest.mark.parametrize("cote", ["bas", "haut"])
def test_tous_les_curseurs_a_un_bout(app, plages, cote):
    for p in plages:
        if p.id in REGLAGES:
            app.slider(key=p.id).set_value(getattr(p, cote).valeur)
    app.run()
    assert not app.exception and "Variante" in textes(app)


def test_varier_aux_bouts_redonne_l_analyse(d, sens, plages):
    """Même résultat que l'analyse de sensibilité, hypothèses liées comprises."""
    for v in sens.variations:
        if v.plage.id in REGLAGES:
            for e in v.effets.values():
                x = varier(d, plages, {v.plage.id: e.bout.valeur})
                assert x.economie.totaux["economie"].v - d.economie.totaux["economie"].v == pytest.approx(e.economie)


def test_varier_fait_suivre_les_hypotheses_liees(d, plages):
    x = varier(d, plages, {"H41": 14.0, "H40": 45.0})
    assert x.registre["H49"].valeur == "19" and float(x.registre["H63"].valeur) == pytest.approx(1.67)
    assert x.registre["H41"].niveau == "C" and "cas de base : 13" in x.registre["H41"].source
    assert d.registre["H41"].valeur == "13" and varier(d, plages, {"H41": 13.0}) is d
    with pytest.raises(ValueError, match="hors de la plage"):
        varier(d, plages, {"H41": 16.0})


def test_note_d_une_variante(d, plages):
    x = varier(d, plages, {"H50": 70.0})
    note = rediger(x, None, "**Variante**")
    assert "> **Variante**" in note and "| 70 €/MWh PCS HT | C | valeur essayée, sans source ; cas de base : 64,3 |" in note
    assert "Fourchette" not in note


def _saisir(a, ecran, poste, montants, entretien=None):
    for brique, v in zip(("materiel", "reseaux", "ingenierie"), montants):
        a.number_input(key=f"cout_{ecran}_{poste}_{brique}_median").set_value(v)
    if entretien is not None:
        a.number_input(key=f"cout_{ecran}_{poste}_entretien").set_value(entretien)
    return a.run()


def test_couts_vides_par_defaut(app):
    champs = [n for n in app.number_input if n.key.startswith("cout_")]
    assert len(champs) == 4 * 10 and all(n.value is None for n in champs)
    vu = textes(app)
    assert "N/A — renseigner un CAPEX pour calculer le TRB" in vu and "167 489" in vu and "| médian |" not in vu


def test_temps_de_retour_saisi_puis_efface(app, d):
    """28 000 € pour 7 100,99 - 100,99 = 7 000 €/an : 4 ans ; avec 7 956,48 € de prime, 2,9 ans."""
    metriques = [m.value for m in app.metric]
    _saisir(app, "livre", "S2", (20000.0, 8000.0, 0.0), 100.99)
    assert not app.exception and [m.value for m in app.metric] == metriques
    vu = textes(app)
    assert "| médian | 28 000 | 4,0 ans | 2,9 ans |" in vu and "CAPEX à compléter" in vu and "aucun temps de retour" not in vu
    app.button(key="vider_livre").click().run()
    assert not app.exception and "aucun temps de retour" in textes(app)
    assert all(n.value is None for n in app.number_input if n.key.startswith("cout_"))


def test_couts_incoherents_ignores(app):
    app.number_input(key="cout_livre_S2_materiel_bas").set_value(9000.0)
    _saisir(app, "livre", "S2", (5000.0, 0.0, 0.0))
    assert not app.exception and "aucun coût saisi" in app.error[0].value and "bas ≤ médian ≤ haut" in app.code[0].value
    assert "aucun temps de retour" in textes(app)


def test_couts_gardes_d_un_ecran_a_l_autre_sans_se_melanger(app):
    _saisir(app, "livre", "S3", (30000.0, 0.0, 0.0))
    app.radio(key="ecran").set_value("Un autre site").run()
    assert not app.exception and all(n.value is None for n in app.number_input if n.key.startswith("cout_"))
    _saisir(app, "autre", "S3", (12345.0, 0.0, 0.0))
    assert "| 12 345 |" in textes(app)
    next(b for b in app.button if b.label == "Revenir à l'exemple").click().run()
    assert not app.exception and "| 12 345 |" not in textes(app)
    app.radio(key="ecran").set_value("Laiterie du Val (cas d'étude)").run()
    assert app.number_input(key="cout_livre_S3_materiel_median").value == 30000.0 and "| 30 000 |" in textes(app)


def test_code_recharge_sans_redemarrer(app, monkeypatch):
    """L'hébergeur recharge les modules à chaque mise à jour, sans vider les calculs gardés en mémoire."""
    avant = [m.value for m in app.metric]
    for nom in [n for n in sys.modules if n.split(".")[0] == "chaleurfatale"]:
        monkeypatch.delitem(sys.modules, nom)      # remis en place à la fin du test
    app.run()
    assert not app.exception and [m.value for m in app.metric] == avant
