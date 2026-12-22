"""Arbitrage HP flottante : contrôles du modèle et garde-fou sur la conclusion."""
import csv
import itertools
import pathlib
import sys

import pytest

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent.parent / "reference"))
import arbitrage_hp_flottante as a  # noqa: E402


def test_calage_eer():
    assert a.eer(38) == pytest.approx(3.0)
    assert a.eer(22) > a.eer(30) > a.eer(38)               # condenser plus froid améliore l'EER


def test_heures_de_production_conservees():
    assert sum(a.heures_par_mois(3712).values()) == pytest.approx(3712)
    assert a.heures_par_mois(3712)[8] < a.heures_par_mois(3712)[7]     # fermeture d'août


def test_surcout_positif_et_monotone():
    bas, _ = a.surcouts(tc_min=25)
    haut, _ = a.surcouts(tc_min=20)
    assert 0 < bas < haut                                  # plus on peut descendre, plus la consigne fixe coûte


def test_repli_inferieur_a_l_echangeur_direct_v03():
    assert 0 < a.gain_direct_flottant() < 18816            # boucle plus froide : moins de préchauffage


def test_conclusion_non_robuste():
    """Garde-fou : à 150 €/MWh, l'hybride gagne dans le cas de base mais perd au bout de la fourchette. Si ce constat
    change avec une hypothèse, ce test échoue et oblige à corriger la note de calcul."""
    nets = [a.bilan(eta, approche=ap, tc_min=tmin)["net_hybride_vs_flottante"]
            for ap, tmin, eta in itertools.product((10, 12, 15), (20, 22, 25), (0.50, 0.55))]
    assert a.bilan()["net_hybride_vs_flottante"] == pytest.approx(1390, abs=10)
    assert min(nets) == pytest.approx(-647, abs=10) and max(nets) == pytest.approx(4006, abs=10)


def test_prix_et_climat_identiques_au_registre():
    registre = {l["id"]: l for l in csv.DictReader((a.CAS / "hypotheses.csv").open(encoding="utf-8"))}
    assert a.PRIX_ELEC == float(registre["H51"]["valeur"])
    assert sum(t * j for _, t, j in a.climat()) / 365 == pytest.approx(12.7, abs=0.05)      # moyenne annuelle publiée
