"""Module 7 : les écarts sont recalculés ici par une autre voie (à la main ou par le script de référence)."""
import math
import pathlib
import sys

import pytest

from chaleurfatale.dossier import etudier
from chaleurfatale.note import environ, rediger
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


@pytest.mark.parametrize("h, cote, kw", [("H62", "bas", {"eta_pac": 0.45}), ("H62", "haut", {"eta_pac": 0.60}), ("H63", "haut", {"aux_kW": 2.5})])
def test_pac_comme_la_reference(v, h, cote, kw):
    """Script de référence, écrit avant l'outil : il a gardé 150 €/MWh. Seule l'électricité de la PAC bouge."""
    base, x = reference(0.55, t_pac=45), reference(**{"eta_pac": 0.55, "t_pac": 45, **kw})
    dE = x["E_elec_pac_MWh"] - base["E_elec_pac_MWh"]
    assert v[h][cote].economie == pytest.approx(-dE * 150)
    assert v[h][cote].prime == pytest.approx(-dE * 10.986 * 8.88)
    assert v[h][cote].co2 == pytest.approx(-dE * 0.052)


def test_eau_de_nettoyage(d, v):
    """10 m3/j de moins sur 43 : la chaleur baisse en proportion, les pompes passent à 1,14 kW."""
    Q = 173.998 * 33 / 43
    prime = 10.986 * (Q - Q / 9.2964 - 1.14 * 3.712) * 8.88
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
    h41 = next(x for x in s.variations if x.plage.id == "H41")             # +3 191 d'un côté, -2 132 de l'autre
    assert h41.amplitude("economie") == pytest.approx(h41.effets["bas"].economie) and h41.amplitude("economie") > 3000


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
    assert len(e.bascules) == 1 and e.bascules[0].seuil == pytest.approx(0.4303, abs=1e-4)
    assert e.prime == pytest.approx(-14605.4, abs=0.1) and e.economie < 0  # la prime est perdue, l'économie reste chiffrée


def test_seuil_bloquant(tmp_path):
    s = petite_analyse(tmp_path, "H37,incertitude,,115,,,x")
    e = s.variations[0].effets["haut"]
    assert e.economie is None and "S3, pincement fumées / eau" in e.basculement and e.bascules[-1].seuil == pytest.approx(110, abs=1e-6)


def test_valeur_refusee_au_chargement(tmp_path):
    """Une boucle plus chaude que la condensation est incohérente : signalée, sans arrêter l'analyse."""
    e = petite_analyse(tmp_path, "H16,incertitude,,40,,,x").variations[0].effets["haut"]
    assert e.economie is None and "données incohérentes" in e.basculement


def test_deux_basculements_successifs(tmp_path):
    """Sortie de PAC de plus en plus chaude : la prime est perdue (COP) à 52,9 °C, puis le montage échoue au-dessus de la cible de 60 °C."""
    e = petite_analyse(tmp_path, "H65,choix,,62,,,x").variations[0].effets["haut"]
    assert [b.seuil for b in e.bascules] == pytest.approx([52.87, 60], abs=0.01)
    assert "COP annuel" in e.bascules[0].texte and "S1, étage 2 cible" in e.bascules[1].texte and e.economie is None


def test_seuil_avec_une_hypothese_qui_suit(tmp_path):
    """L'hypothèse qui suit avance du même pas : eau 105 + 15t, fumées 130 + 4t, pincement de 20 K tenu jusqu'à t = 5/11."""
    e = petite_analyse(tmp_path, "H37,choix,,120,,H59=134 H34=0.918,x").variations[0].effets["haut"]
    assert e.bascules[0].seuil == pytest.approx(105 + 15 * 5 / 11, abs=1e-6)


def test_prime_gagnee(d, tmp_path):
    from chaleurfatale.sensibilite import _basculement
    assert _basculement(refaire(d, {"H63": 3.0}), d) == "IND-UT-137 devient éligible pour S1"


def test_projet_qui_devient_perdant(tmp_path):
    e = petite_analyse(tmp_path, "H51,incertitude,,3000,,,x").variations[0].effets["haut"]
    assert "le projet devient perdant" in e.basculement and e.bascules[-1].seuil == pytest.approx(150 + 48308.89 / 24.285, rel=1e-3)


def test_bout_qui_tient_tout_juste(v):
    assert v["H25"]["haut"].sans_marge == ("S3, pincement fumées / eau",) and v["H25"]["bas"].sans_marge == ()


def test_paires_cumulent_les_suivis_communs(d, s):
    """Boucle 2 K plus froide et pincement 2 K plus grand : l'échangeur direct sort à 26 °C, pas à 28."""
    from chaleurfatale.sensibilite import _ensemble
    b = {x.plage.id: x.plage for x in s.variations}
    assert _ensemble(d, b["H16"].bas, b["H61"].haut)["H68"] == 26
    assert not any({"H16", "H61"} == {next(iter(p.a.valeurs)), next(iter(p.b.valeurs))} for p in s.paires)


def test_paires_sans_bout_deja_fautif(tmp_path):
    """Un bout qui bascule seul n'est pas recompté dans les couples."""
    s = petite_analyse(tmp_path, "H62,incertitude,0.35,0.6,,,x", "H63,incertitude,,2.5,,,x", "H60,choix,,5,,,x")
    assert [{next(iter(p.a.valeurs)), next(iter(p.b.valeurs))} for p in s.paires] == [{"H63", "H60"}] and s.paires[0].avec_choix


def test_pompes_de_la_pac_suivent(s):
    """H63 suit la règle du registre : débits x 10 mCE / 0,5, avec la même marge que dans le cas de base."""
    base = dict(t_in=30, t_out=45, src=35, ev=32, r=2, m3=43)

    def pompes(t_in, t_out, src, ev, r, m3):
        P = m3 * 4.186 / 3.6 * (t_out - t_in) / 16
        cop = 0.55 * (t_out + 3 + 273.15) / (t_out - ev + 6)
        debits = P * (1 - 1 / cop) / (4.186 / 3.6 * (src - ev)) + (1 + r) * m3 / 16
        return debits * 10 * 9.81 / 3600 / 0.5 * 1.5 / 1.1
    nom = {"H16": "src", "H66": "ev", "H65": "t_out", "H67": "r", "H68": "t_in", "H40": "m3", "H42": "m3"}
    vus = 0
    for x in s.variations:
        for b in (x.plage.bas, x.plage.haut):
            if b and "H63" in b.valeurs and x.plage.id != "H63":
                k = dict(base)
                for h, val in b.valeurs.items():
                    if h in nom:
                        k[nom[h]] = val + (3 if h == "H40" else 40 if h == "H42" else 0)
                assert b.valeurs["H63"] == pytest.approx(pompes(**k), abs=0.01), x.plage.id
                vus += 1
    assert vus == 15


def test_extremes_recalcules(d, tmp_path):
    s = petite_analyse(tmp_path, "H50,incertitude,51.4,77.2,,,x", "H40,incertitude,30,,,,x", "H06,choix,,6,,,x")
    x = refaire(d, {"H50": 51.4, "H40": 30.0}).economie.totaux["economie"].v
    assert s.extremes == pytest.approx((x, refaire(d, {"H50": 77.2}).economie.totaux["economie"].v))
    assert s.pire == ""


def test_non_testees(s):
    assert {"H09", "H27", "H45", "H48", "H56", "H57", "H01"} <= set(s.non_testees) and s.suiveuses == ["H14", "H38"]


def test_paires(s):
    """Un H62 bas ne supporte pas 2,5 kW d'auxiliaires : le croisement doit le trouver."""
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
    ("H16,choix,33,,H17:28,,x", "suivi"), ("H16,choix,33,,H17=28 H17=27,,x", "une seule fois"), ("H16,choix,33,,,H17=28,x", "haut vide"),
    ("H50,choix,nan,,,,x", "même type"), ("H50,choix,inf,,,,x", "même type"), ("H74,choix,,chauffage_ou_ecs,,,x", "s'écrit dans bas"), ("H50,choix,50", "nombre de colonnes"),
])
def test_plages_invalides(d, tmp_path, ligne, message):
    p = tmp_path / "plages.csv"
    p.write_text(",".join(COLONNES) + "\n" + ligne + "\n", encoding="utf-8")
    with pytest.raises(DonneesInvalides, match=message):
        charger_plages(p, d.registre, {g.h for _, g in d.site.grandeurs()})


def test_plages_vides(d, tmp_path):
    p = tmp_path / "plages.csv"
    p.write_text("", encoding="utf-8")
    with pytest.raises(DonneesInvalides, match="colonnes attendues"):
        charger_plages(p, d.registre, set())


# ------------------------------------------------------------ partie 7 de la note, vérifiée sans la note du dépôt

def test_partie_7(d, s):
    n = rediger(d, s)
    tete, p7 = n.split("## 2.")[0], n.split("## 7. Sensibilité")[1].split("## 8.")[0]
    bas, haut = s.fourchette("economie")
    assert f"entre {environ(48308.89 - bas, 2)} et {environ(48308.89 + haut, 2)} € par an, si les erreurs" in tete
    assert f"environ {environ(s.extremes[0], 2)} € si toutes jouent contre le projet ; dans ce cas, IND-UT-137 refusée pour S1 (COP annuel) (partie 7)" in tete and "ce n'est donc pas un minimum" in tete
    assert "À vérifier en premier : prix gaz industriel [H50], charge moyenne chaudière" in tete and "[H06]" not in tete.split("À vérifier")[1]
    assert "| H50, prix gaz industriel | incertitude | 64,3 €/MWh PCS HT | 51,4 €/MWh PCS HT | -10 423 | 77,2 €/MWh PCS HT | +10 423 |" in p7
    assert p7.index("| H50, prix gaz") < p7.index("| H33, charge") < p7.index("| H40, eau")
    assert "H54, facteur CO2 gaz (-27,7)" in p7 and "H33, charge moyenne chaudière en production (arrêt hors production) (-23,9 / +23,9)" in p7
    risques, choix = p7.split("Deux incertitudes ensemble")[1].split("Couples avec au moins un choix")
    assert "H62 à 0,45, avec" in risques and "H75" not in risques and "H75 à piquage direct, avec" in choix
    assert "H16 H61 H68 bougent ensemble" in p7 and "H25 à 25 K (S3, pincement fumées / eau)" in p7


def test_partie_7_basculement_seul(d, tmp_path):
    s = petite_analyse(tmp_path, "H65,choix,,62,,,x")
    n = rediger(d, s)
    assert "refusée pour S1 (COP annuel), à partir de 52,87 °C environ ; puis plus rien n'est chiffré (S1, étage 2 cible ; S1, étage 3 sens du transfert), à partir de 60 °C environ." in n
    assert "| 62 °C | bloqué |" in n and "Fourchette :" not in n              # aucune incertitude : pas de fourchette en première page


def test_registre_change_sans_le_code(d):
    for h in ("H09", "H27", "H45"):
        with pytest.raises(DonneesInvalides, match="le code utilise"):
            refaire(d, {h: 1.0})
