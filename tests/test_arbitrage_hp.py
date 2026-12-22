"""Arbitrage HP flottante : contrôles du modèle et garde-fou sur la conclusion."""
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


def test_conclusion_sur_toute_la_fourchette():
    """Garde-fou : si une hypothèse change et que la conclusion bascule, ce test échoue et oblige à le dire."""
    for ap, tmin, eta in itertools.product((10, 12, 15), (20, 22, 25), (0.50, 0.55)):
        assert a.bilan(eta, approche=ap, tc_min=tmin)["net_hybride_vs_flottante"] > 0
