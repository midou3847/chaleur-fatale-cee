"""Rapport PDF court : ses chiffres suivent le calcul, et le PDF du dépôt est à jour."""
import pathlib
import re
import sys
from dataclasses import replace

import pytest
from pypdf import PdfReader

RACINE = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(RACINE / "rapport"))
import rapport_laiterie as rapport  # noqa: E402


def lire(chemin) -> list[str]:
    return [re.sub(r"\s+", " ", p.extract_text()) for p in PdfReader(chemin).pages]


@pytest.fixture(scope="module")
def pages(d, sens, tmp_path_factory):
    chemin = tmp_path_factory.mktemp("rapport") / "r.pdf"
    rapport.ecrire(d, sens, chemin)
    return lire(chemin)


def test_pdf_du_depot_a_jour(pages):
    assert lire(rapport.SORTIE) == pages, "relancer python rapport/rapport_laiterie.py"


def test_chiffres_du_cas_v06(pages):
    """Valeurs écrites en dur, prises dans la note de calcul : le rapport ne peut pas dériver en silence avec le moteur."""
    un, deux, trois = pages
    for x in ("48 300 € par an", "13,8 %", "entre 33 000 et 64 000 €", "728 MWh", "173 t", "22 600 €", "26 463", "7 101", "14 744", "48 309", "22 562"):
        assert x in un, x
    for x in ("COP de 7,2 pour 5,9 exigé", "COP de 3,1", "1 645 MWh cumac", "896 MWh cumac", "14 605 €", "7 956 €", "95 kW en moyenne sur les 560 kW", "371 MWh",
              "16 000 €/an", "10 500 €/an", "abrogée au 29/10/2026"):
        assert x in deux, x
    for x in ("17 000 € par an", "21 000 €/an en production", "environ 27 000 €/an", "environ 11 000 €/an", "Sous 43 %", "39 hypothèses", "dont 31", "+10 000", "−7 100"):
        assert x in trois, x


def test_reserves_toujours_affichees(pages):
    assert all("cas d’étude fictif" in p for p in pages)
    assert "réalisé avec Claude" in pages[0]
    assert "aucun temps de retour" in pages[2] and "sous réserve" in pages[0]


def test_refuse_un_cas_dont_les_verdicts_ont_change(d, sens, tmp_path):
    autre = replace(d, evaluations=d.evaluations[:2])
    with pytest.raises(SystemExit, match="changé de nature"):
        rapport.ecrire(autre, sens, tmp_path / "r.pdf")
    assert not (tmp_path / "r.pdf").exists()
