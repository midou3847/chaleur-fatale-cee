"""Rapport PDF court : ses chiffres suivent le calcul, et le PDF du dépôt est à jour."""
import pathlib
import re
import sys
from dataclasses import replace

import pytest
from pypdf import PdfReader

from chaleurfatale.sensibilite import refaire

RACINE = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(RACINE / "rapport"))
import rapport_outil as rapport  # noqa: E402


def lire(chemin) -> list[str]:
    return [re.sub(r"\s+", " ", p.extract_text()) for p in PdfReader(chemin).pages]


def dessin(chemin) -> list[bytes]:
    """Instructions de dessin de chaque page : voit aussi un graphique périmé, que le texte seul ne montre pas."""
    return [p.get_contents().get_data() for p in PdfReader(chemin).pages]


class Pages(list):
    def __init__(self, textes, dessins):
        super().__init__(textes)
        self.dessins = dessins


@pytest.fixture(scope="module")
def pages(d, sens, tmp_path_factory):
    chemin = tmp_path_factory.mktemp("rapport") / "r.pdf"
    rapport.ecrire(d, sens, chemin)
    return Pages(lire(chemin), dessin(chemin))


def test_pdf_du_depot_a_jour(pages):
    assert lire(rapport.SORTIE) == list(pages), "relancer python rapport/rapport_outil.py"
    assert dessin(rapport.SORTIE) == pages.dessins, "relancer python rapport/rapport_outil.py"


def test_chiffres_du_cas_v06(pages):
    """Valeurs écrites en dur, prises dans la note de calcul : le rapport ne peut pas dériver en silence avec le moteur."""
    un, deux, trois = pages
    assert "À partir de 27 données" in un and "ces 27 valeurs" in un
    for x in ("48 300 € par an", "13,8 %", "22 600 € de primes", "26 463", "7 101", "14 744", "48 309", "22 562", "14 605", "7 956", "3 712 h",
              "estimé à 7,2 pour 5,9 exigé", "6,15 au prorata du débit", "3,08 en entier", "18 points", "35 kW pour 24 kW", "environ 4 700 €", "29/10/2026",
              "IND-UT-137, sous réserve", "IND-UT-103, sous réserve", "IND-UT-104, refusée"):
        assert x in deux, x
    for x in ("entre 33 000 et 64 000 €", "environ 17 000 €", "environ 21 000 €/an", "environ 37 000 €/an", "31 des 39 hypothèses",
              "Laiterie du Val 728 48 300 173 22 600", "Brasserie d’exemple 659 44 300 156 17 600",
              "−10 000 +10 000", "−7 100 +7 100", "−5 700 +5 700", "−3 500 +3 300", "−3 200 +3 100"):
        assert x in trois, x


def test_reserves_toujours_affichees(pages):
    assert all("Les sites présentés sont fictifs" in p for p in pages)
    assert "Outil de récupération de chaleur fatale fait par Bensalah Mehdi" in pages[0]
    assert "premier tri, avant une étude" in pages[0] and "sous réserve" in pages[1]
    assert "ni investissement ni temps de retour" in pages[2] and "ni à des mesures sur un site réel" in pages[2]


def test_refuse_un_cas_dont_les_verdicts_ont_change(d, sens, tmp_path):
    autre = replace(d, evaluations=d.evaluations[:2])
    with pytest.raises(SystemExit, match="changé de nature"):
        rapport.ecrire(autre, sens, tmp_path / "r.pdf")
    assert not (tmp_path / "r.pdf").exists()


def test_refuse_un_autre_classement_des_incertitudes(d, sens, tmp_path):
    """La page 3 nomme les trois données à vérifier en premier."""
    autre = replace(sens, variations=[v for v in sens.variations if v.plage.id != "H33"])
    with pytest.raises(SystemExit, match="classement"):
        rapport.ecrire(d, autre, tmp_path / "r.pdf")


def test_nom_de_l_auteur(d, sens, tmp_path):
    rapport.ecrire(d, sens, tmp_path / "r.pdf", "Camille Exemple")
    un = lire(tmp_path / "r.pdf")[0]
    assert "Outil de récupération de chaleur fatale fait par Camille Exemple" in un and "Bensalah" not in un


@pytest.mark.parametrize("valeurs, message", [({"H28": 12.0}, "pompe existante"), ({"H69": 29.4}, "surdimensionné"), ({"H51": 200.0}, "groupe froid")])
def test_refuse_les_valeurs_qui_rendraient_une_phrase_fausse(d, sens, tmp_path, valeurs, message):
    with pytest.raises(SystemExit, match=message):
        rapport.ecrire(refaire(d, valeurs), sens, tmp_path / "r.pdf")
