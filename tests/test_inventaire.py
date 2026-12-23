"""Module 2 : l'inventaire retrouve exactement les chiffres du script de référence v0.3."""
import pathlib
import sys

import pytest

from chaleurfatale.inventaire import inventorier
from chaleurfatale.site import charger_site

RACINE = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(RACINE / "reference"))
from calculs_v03 import CAS_ACTUEL, calculer  # noqa: E402


@pytest.fixture(scope="module")
def inv():
    site, registre, _ = charger_site(RACINE / "cas" / "laiterie_du_val" / "site.yaml")
    return inventorier(site), registre


@pytest.fixture(scope="module")
def ref():
    return calculer(**CAS_ACTUEL)


def test_calendrier(inv, ref):
    c = inv[0].calendrier
    assert c.jours_production.v == ref["jours"] == 232
    assert c.heures_production.v == ref["h_prod"] == 3712
    assert c.heures_hors_production.v == ref["h_hors"] == 5048


def test_sources(inv, ref):
    i = inv[0]
    assert i.source("groupe_froid.condenseur").energie_an.v == pytest.approx(ref["E_cond_MWh"], rel=1e-12)
    assert i.source("groupe_froid.condenseur").T_disponible.v == 35
    assert i.source("compresseur_air.huile").puissance["production"].v == pytest.approx(ref["P_recup_comp_kW"])
    assert "hors_production" not in i.source("compresseur_air.huile").puissance
    assert i.source("chaudiere.fumees").T_disponible.v == 220
    assert i.source("chaudiere.fumees").energie_an is None          # potentiel évalué au module 3


def test_besoins_eau_chaude(inv, ref):
    i = inv[0]
    total = i.besoin("eau_nettoyage").energie_an.v + i.besoin("ecs_vestiaires").energie_an.v
    assert total == pytest.approx(ref["E_besoin_60_MWh"], rel=1e-12)


def test_chaudiere_et_appoint(inv, ref):
    i = inv[0]
    ch = i.chaudieres["chaudiere"]
    assert ch.debit_vapeur.v == pytest.approx(ref["vapeur_t_h"], rel=1e-12)
    assert ch.debit_appoint.v == pytest.approx(ref["appoint_m3_h_avant"], rel=1e-12)
    assert ch.energie_utile_an.v == pytest.approx(ref["E_utile_ch_MWh"])
    assert ch.gaz_pci_an.v == pytest.approx(ref["E_gaz_MWh"])
    # appoint avant projet : 0,596 m3/h x 1,163 x (55 - 18)
    assert i.besoin("appoint_chaudiere").puissance_production.v == pytest.approx(25.64, abs=0.01)


def test_conservation_groupe_froid(inv):
    """Chaleur rejetée = froid produit + électricité absorbée."""
    p = inv[0].source("groupe_froid.condenseur").puissance["production"].v
    assert p == pytest.approx(600 * 0.70 + 600 * 0.70 / 3.0)


def test_tracabilite(inv):
    i, registre = inv
    e = i.source("groupe_froid.condenseur").energie_an
    assert {"H11", "H12", "H15", "H18", "H07"} <= e.hypotheses       # les deux charges et le calendrier
    for c in i.calculs():
        assert c.hypotheses, c.nom                                     # aucun chiffre sans hypothèse
        assert c.hypotheses <= set(registre), c.nom
        assert c.ligne().startswith(c.nom)
