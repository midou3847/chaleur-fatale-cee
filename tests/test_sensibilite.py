"""Module 7 : les écarts sont recalculés ici par une autre voie (à la main ou par le script de référence)."""
import math
import pathlib
import sys

import pytest

from chaleurfatale.dossier import etudier
from chaleurfatale.sensibilite import COLONNES, analyser, charger_plages, refaire
from chaleurfatale.site import DonneesInvalides

RACINE = pathlib.Path(__file__).resolve().parent.parent
CAS = RACINE / "cas" / "laiterie_du_val"
sys.path.insert(0, str(RACINE / "reference"))
from calculs_v03 import calculer as reference  # noqa: E402


@pytest.fixture(scope="module")
def s(sens):
    return sens


@pytest.fixture(scope="module")
def v(s):
    return {x.plage.id: x.effets for x in s.variations}


def petite_analyse(tmp_path, *lignes):
    """Analyse du cas avec quelques plages seulement."""
    for n in ("site.yaml", "hypotheses.csv"):
        (tmp_path / n).write_text((CAS / n).read_text(encoding="utf-8"), encoding="utf-8")
    (tmp_path / "plages.csv").write_text("\n".join([",".join(COLONNES), *lignes]) + "\n", encoding="utf-8")
    return analyser(etudier(tmp_path / "site.yaml"))


# ------------------------------------------------------------ écarts

def test_refaire_sans_changement_redonne_la_base(d):
    x = refaire(d, {"H62": 0.55, "H16": 35.0})
    assert {k: c.v for k, c in x.economie.totaux.items()} == {k: c.v for k, c in d.economie.totaux.items()}


def test_prix_du_gaz(d, v):
    """Le gaz évité ne change pas : l'écart vaut gaz évité x PCS/PCI x écart de prix."""
    attendu = d.economie.totaux["gaz_evite"].v * 1.11 * (77.2 - 64.3)
    assert v["H50"]["haut"].economie == pytest.approx(attendu) and v["H50"]["bas"].economie == pytest.approx(-attendu)
    assert v["H50"]["haut"].prime == 0 and v["H50"]["haut"].co2 == 0


@pytest.mark.parametrize("h, cote, kw", [("H62", "bas", {"eta_pac": 0.50}), ("H62", "haut", {"eta_pac": 0.60}), ("H63", "haut", {"aux_kW": 2.5})])
def test_pac_comme_la_reference(v, h, cote, kw):
    """Script de référence, écrit avant l'outil : il a gardé 150 €/MWh. Seule l'électricité de la PAC bouge."""
    base, x = reference(0.55, t_pac=45), reference(**{"eta_pac": 0.55, "t_pac": 45, **kw})
    dE = x["E_elec_pac_MWh"] - base["E_elec_pac_MWh"]
    assert v[h][cote].economie == pytest.approx(-dE * 150)
    assert v[h][cote].prime == pytest.approx(-dE * 10.986 * 8.88)
    assert v[h][cote].co2 == pytest.approx(-dE * 0.052)


def test_eau_de_nettoyage(d, v):
    """10 m3/j de moins sur 43 : la prime 137 n'est pas proportionnelle, à cause des auxiliaires fixes."""
    Q = 173.998 * 33 / 43
    prime = 10.986 * (Q - Q / 9.2964 - 5.568) * 8.88
    assert v["H40"]["bas"].prime == pytest.approx(prime - 14605.4, abs=1)


def test_usage_chauffage(v):
    assert v["H74"]["bas"].prime == pytest.approx((525 - 896) * 8.88) and v["H74"]["bas"].economie == 0


def test_les_hypotheses_liees_suivent(d):
    """Boucle à 33 °C : sans suivi, le pincement échoue ; avec, le montage reste valable."""
    assert refaire(d, {"H16": 33.0}).economie.refus
    assert refaire(d, {"H16": 33.0, "H17": 28.0, "H68": 28.0, "H66": 30.0}).economie.refus is None


# ------------------------------------------------------------ classement et fourchette

def test_classement(s):
    assert [x.plage.id for x in s.classement("economie")][:4] == ["H50", "H06", "H33", "H40"]
    a = [x.amplitude("economie") for x in s.classement("economie")]
    assert a == sorted(a, reverse=True)


def test_fourchette_sur_les_seules_incertitudes(tmp_path):
    s = petite_analyse(tmp_path, "H50,incertitude,51.4,77.2,,,x", "H40,incertitude,30,,,,x", "H06,choix,,6,,,x")
    e = {x.plage.id: x.effets for x in s.variations}
    bas, haut = s.fourchette("economie")
    assert bas == pytest.approx(math.hypot(e["H50"]["bas"].economie, e["H40"]["bas"].economie))
    assert haut == pytest.approx(e["H50"]["haut"].economie)                # H06 est un choix ; H40 n'a pas de valeur haute


# ------------------------------------------------------------ basculements

def test_seuil_du_cop(tmp_path):
    """Rendement de Carnot minimal : le seuil trouvé par dichotomie est celui que le module 4 calcule par formule."""
    s = petite_analyse(tmp_path, "H62,incertitude,0.35,,,,x")
    e = s.variations[0].effets["bas"]
    assert "IND-UT-137 refusée pour S1 (COP annuel)" in e.basculement
    assert e.seuil == pytest.approx(0.4303, abs=1e-4)
    assert e.prime == pytest.approx(-14605.4, abs=0.1) and e.economie < 0  # la prime est perdue, l'économie reste chiffrée


def test_seuil_bloquant(tmp_path):
    s = petite_analyse(tmp_path, "H37,incertitude,,115,,,x")
    e = s.variations[0].effets["haut"]
    assert e.economie is None and "S3, pincement fumées / eau" in e.basculement and e.seuil == pytest.approx(110, abs=1e-6)


def test_valeur_refusee_au_chargement(tmp_path):
    """Une boucle plus chaude que la condensation est incohérente : signalée, sans arrêter l'analyse."""
    e = petite_analyse(tmp_path, "H16,incertitude,,40,,,x").variations[0].effets["haut"]
    assert e.economie is None and "données refusées" in e.basculement and e.seuil == pytest.approx(38, abs=1e-6)


def test_paires(s):
    """Le registre annonce qu'un H62 à 0,50 ne supporte pas 2,5 kW d'auxiliaires (COP 5,83) : le croisement doit le trouver."""
    couples = {(next(iter(p.a.valeurs)), next(iter(p.b.valeurs))): p.basculement for p in s.paires}
    assert "COP annuel" in couples["H62", "H63"] and "COP annuel" in couples["H62", "H75"]
    assert "condition II.3 j" in couples["H65", "H67"] and "S2, pincement" in couples["H23", "H39"]
    assert not any("H50" in c for c in couples)


def test_cas_non_chiffre(d, tmp_path):
    assert analyser(refaire(d, {"H61": 7.0})) is None


# ------------------------------------------------------------ lecture des plages

@pytest.mark.parametrize("ligne, message", [
    ("H99,choix,1,2,,,x", "aucune grandeur du site"), ("H27,choix,50,60,,,x", "aucune grandeur du site"),
    ("H50,choix,70,80,,,x", "mauvais côté"), ("H50,choix,,,,,x", "ni bas ni haut"), ("H50,choix,50,,,,", "motif manquant"),
    ("H50,avis,50,,,,x", "nature"), ("H50,choix,bas,,,,x", "même type"), ("H74,choix,procede_industriel,,,,x", "autre valeur"),
    ("H16,choix,33,,H17:28,,x", "suivi"), ("H50,choix,50", "nombre de colonnes"),
])
def test_plages_invalides(d, tmp_path, ligne, message):
    p = tmp_path / "plages.csv"
    p.write_text(",".join(COLONNES) + "\n" + ligne + "\n", encoding="utf-8")
    with pytest.raises(DonneesInvalides, match=message):
        charger_plages(p, d.registre, {g.h for _, g in d.site.grandeurs()})
