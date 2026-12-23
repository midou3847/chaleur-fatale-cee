"""Page de présentation : ses graphiques sont à jour, ses textes suivent le calcul, et ses réserves restent affichées."""
import html
import pathlib
import re
import shutil
import sys

import pytest

from chaleurfatale.dossier import etudier
from chaleurfatale.note import environ, nombre
from chaleurfatale.site import DonneesInvalides

RACINE = pathlib.Path(__file__).resolve().parent.parent
PAGE = RACINE / "presentation" / "index.html"
sys.path.insert(0, str(RACINE / "presentation"))
import donnees  # noqa: E402


def normaliser(texte: str) -> str:
    return re.sub(r"\s+", " ", texte)


@pytest.fixture(scope="module")
def page():
    corps = re.sub(r"<!--.*?-->", " ", PAGE.read_text(encoding="utf-8").split("<body>")[1], flags=re.S)
    return re.sub(r" ([,.])", r"\1", normaliser(html.unescape(re.sub(r"<[^>]+>", " ", corps))))


def test_graphiques_a_jour(d, sens):
    assert donnees.SORTIE.read_text(encoding="utf-8") == donnees.ecrire(d, sens), "relancer python presentation/donnees.py"


def test_tableau_et_totaux(d, page):
    t = d.economie.totaux
    lignes = [(c.economie.v, c.gaz_evite.v, c.co2_evite.v, c.prime.v if c.prime else 0) for c in d.economie.solutions]
    lignes.append((t["economie"].v, t["gaz_evite"].v, t["co2_evite"].v, t["prime"].v))
    for valeurs in lignes:
        assert normaliser(" ".join(nombre(v, 0) for v in valeurs)) in page
    for x in (f"Économie annuelle {environ(t['economie'].v, 3)} €", f"sous réserve {environ(t['prime'].v, 3)} €", f"{nombre(t['gaz_evite'].v, 0)} MWh PCI",
              f"{nombre(t['co2_evite'].v, 0)} tonnes"):
        assert normaliser(x) in page, x


def test_calcul_suivi_et_etapes(d, page):
    s1, c = next(r for r in d.resultats if r.id == "S1"), d.economie["S1"]
    un, deux = (v.v for k, v in c.details.items() if v.u == "€/an")
    for x in (f"= {nombre(s1['etage1.Q'].v, 1)} MWh", f"= {nombre(un, 0)} €", f"{nombre(un, 0)} €/an", f"{nombre(deux, 0)} €/an",
              f"estimé à {nombre(s1['etage2.COP_systeme'].v, 1)}", f"{nombre(s1['etage2.COP_si_pompe_comptee'].v, 2)} au prorata",
              f"{nombre(s1['etage2.COP_si_pompe_entiere'].v, 2)} en entier"):
        assert normaliser(x) in page, x


def test_fourchette(d, sens, page):
    base = d.economie.totaux["economie"].v
    bas, haut = sens.fourchette("economie")
    assert normaliser(f"entre {environ(base - bas, 2)} et {environ(base + haut, 2)} € par an") in page
    assert normaliser(f"environ {environ(sens.extremes[0], 2)} €") in page


def test_reglages_de_la_page(d, sens):
    """Le cas de base est au milieu, et les bouts de chaque réglage sont ceux de plages.csv."""
    x = donnees.rassembler(d, sens)
    t = d.economie.totaux
    assert x["essais"][62] == [round(t[k].v) for k in ("economie", "gaz_evite", "co2_evite", "prime")] and len(x["essais"]) == 125
    par_id = {v.plage.id: v for v in sens.variations}
    for h, valeurs in donnees.REGLAGES.items():
        assert [valeurs[0], valeurs[2], valeurs[4]] == [par_id[h].plage.bas.valeur, par_id[h].base, par_id[h].plage.haut.valeur]


def test_donnees_les_plus_sensibles(sens):
    assert donnees.SENSIBLES == [v.plage.id for v in sens.classement("economie") if v.plage.nature == "incertitude"][:5]


@pytest.mark.parametrize("avant, apres", [("P_froid: {v: 600, u: kW", "P_froid: {v: 600000, u: W"), ("T_fumees: {v: 220,", "T_fumees: {v: 240,")])
def test_refus_cites_sont_reels(page, tmp_path, avant, apres):
    cas = shutil.copytree(donnees.CAS, tmp_path / "cas")
    texte = (cas / "site.yaml").read_text(encoding="utf-8")
    assert avant in texte
    (cas / "site.yaml").write_text(texte.replace(avant, apres), encoding="utf-8")
    with pytest.raises(DonneesInvalides) as e:
        etudier(cas / "site.yaml")
    assert len(e.value.erreurs) == 1 and normaliser(e.value.erreurs[0]) in page


def test_reserves_toujours_affichees(page):
    for x in ("ce site n’existe pas", "Les sites présentés sont fictifs", "premier tri, avant une étude", "réalisé avec Claude", "sous réserve",
              "ni investissement ni temps de retour", "comparé ni à des mesures sur un site réel, ni à une étude", "abrogée depuis le 29/10/2026",
              "39 hypothèses, dont 31 estimées", "18 points à justifier", "21 000 €/an", "37 000 €/an"):
        assert x in page, x
