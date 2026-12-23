"""Le cas livré et son analyse de sensibilité (quelques secondes), calculés une seule fois pour tous les tests."""
import pathlib

import pytest

from chaleurfatale.dossier import etudier
from chaleurfatale.sensibilite import analyser

CAS = pathlib.Path(__file__).resolve().parent.parent / "cas" / "laiterie_du_val"


@pytest.fixture(scope="session")
def d():
    return etudier(CAS / "site.yaml")


@pytest.fixture(scope="session")
def sens(d):
    return analyser(d)
