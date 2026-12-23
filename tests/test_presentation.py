"""Page de présentation : ses chiffres, écrits à la main, suivent le calcul, et ses réserves restent affichées."""
import html
import pathlib
import re

import pytest

from chaleurfatale.note import environ, nombre

PAGE = pathlib.Path(__file__).resolve().parent.parent / "presentation" / "index.html"


def normaliser(texte: str) -> str:
    return re.sub(r"\s+", " ", texte)


@pytest.fixture(scope="module")
def page():
    corps = re.sub(r"<!--.*?-->|<script>.*?</script>", " ", PAGE.read_text(encoding="utf-8").split("<body>")[1], flags=re.S)
    return normaliser(html.unescape(re.sub(r"<[^>]+>", " ", corps)))


def test_tableau_et_totaux(d, page):
    t = d.economie.totaux
    lignes = [(c.gaz_evite.v, c.economie.v, c.co2_evite.v, c.prime.v if c.prime else 0) for c in d.economie.solutions]
    lignes.append((t["gaz_evite"].v, t["economie"].v, t["co2_evite"].v, t["prime"].v))
    for valeurs in lignes:
        assert normaliser(" ".join(nombre(v, 0) for v in valeurs)) in page
    assert normaliser(f"{environ(t['economie'].v, 3)} € par an") in page and normaliser(f"{environ(t['prime'].v, 3)} € une seule fois") in page
    assert f"{nombre(t['part_gaz'].v, 1)} % du gaz" in page


def test_fourchette(d, sens, page):
    base = d.economie.totaux["economie"].v
    bas, haut = sens.fourchette("economie")
    assert normaliser(f"entre {environ(base - bas, 2)} et {environ(base + haut, 2)} € par an") in page
    assert normaliser(f"environ {environ(sens.extremes[0], 2)} €") in page


def test_reserves_toujours_affichees(page):
    for x in ("un site fictif", "Les sites présentés sont fictifs", "premier tri, avant une étude", "réalisé avec Claude", "sous réserve",
              "ni investissement ni temps de retour", "ni à des mesures sur un site réel", "refusée, abrogée depuis le 29/10/2026"):
        assert x in page, x
