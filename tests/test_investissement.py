"""Module 8 : temps de retour et CAPEX cible. Valeurs attendues calculées à la main à partir des économies de la note v0.6."""
import pathlib
from dataclasses import replace

import pytest

from chaleurfatale.__main__ import main
from chaleurfatale.autre_site import EXEMPLE, etudier_autre
from chaleurfatale.investissement import BRIQUES, JAMAIS, SANS_CAPEX, Couts, lire_couts, postes, rentabilite
from chaleurfatale.note import rediger
from chaleurfatale.sensibilite import refaire
from chaleurfatale.site import DonneesInvalides

RACINE = pathlib.Path(__file__).resolve().parent.parent
SITE = str(RACINE / "cas/laiterie_du_val/site.yaml")
IDS = ["S1_echangeur", "S1_PAC", "S2", "S3"]


def cout(materiel, reseaux, ingenierie, entretien=None, borne="median"):
    return Couts({"materiel": {borne: materiel}, "reseaux": {borne: reseaux}, "ingenierie": {borne: ingenierie}}, entretien)


def ligne(i, id_):
    return next(x for x in i.lignes if x.id == id_)


def test_postes_de_la_laiterie(d):
    p = {x.id: x for x in postes(d)}
    assert list(p) == IDS
    assert [round(x.economie.v) for x in p.values()] == [15994, 10470, 7101, 14744]
    assert [round(x.prime.v) if x.prime else None for x in p.values()] == [None, 14605, 7956, None]
    assert sum(x.economie.v for x in p.values()) == pytest.approx(d.economie.totaux["economie"].v)


def test_sans_saisie_aucun_temps_de_retour(d):
    i = rentabilite(d)
    assert not i.renseigne
    for x in i.lignes:
        assert all(r.motif == SANS_CAPEX and not (r.capex or r.brut or r.avec_prime or r.sans_prime_pac) for r in x.retours.values())
    assert SANS_CAPEX == "N/A — renseigner un CAPEX pour calculer le TRB"


def test_capex_cible(d):
    i = rentabilite(d)
    attendu = {"S1_echangeur": (47982, 63975, 79969), "S1_PAC": (31409, 41878, 52348), "S2": (21303, 28404, 35505), "S3": (44233, 58978, 73722),
               "total": (144927, 193236, 241544)}
    avec = {"S1_PAC": (46014, 56484, 66953), "S2": (29259, 36360, 43461), "total": (167489, 215797, 264106)}
    for x in i.lignes:
        assert [round(c.v) for c in x.cible.values()] == list(attendu[x.id])
        assert [round(c.v) for c in x.cible_avec_prime.values()] == list(avec.get(x.id, ()))


def test_temps_de_retour_d_un_poste(d):
    """PAC : 40 000 + 25 000 + 5 000 = 70 000 € ; 10 469,54 - 469,54 = 10 000 €/an ; prime 14 605,40 €."""
    x = ligne(rentabilite(d, {"S1_PAC": cout(40000, 25000, 5000, 469.54)}), "S1_PAC")
    r = x.retours["median"]
    assert r.capex.v == 70000 and x.nette.v == pytest.approx(10000, abs=0.01)
    assert r.brut.v == pytest.approx(7.0, abs=1e-4) and r.avec_prime.v == pytest.approx(5.53946, abs=1e-4)
    assert r.sans_prime_pac is None                         # n'a de sens que sur le total
    assert x.retours["bas"].motif == x.retours["haut"].motif == SANS_CAPEX


def test_total_et_stress_sans_prime_pac(d):
    """200 000 € pour 48 308,88 - 3 308,88 = 45 000 €/an ; primes 22 561,88 €, dont 7 956,48 hors PAC."""
    couts = {i: cout(30000, 15000, 5000, 827.22) for i in IDS}
    r = ligne(rentabilite(d, couts), "total").retours["median"]
    assert r.capex.v == 200000
    assert r.brut.v == pytest.approx(4.44444, abs=1e-4)
    assert r.avec_prime.v == pytest.approx(3.94307, abs=1e-4)
    assert r.sans_prime_pac.v == pytest.approx(4.26764, abs=1e-4)


def test_cible_et_temps_de_retour_sont_reciproques(d):
    for x in rentabilite(d, {i: Couts(entretien=500) for i in IDS}).postes:
        for n, c in x.cible.items():
            r = ligne(rentabilite(d, {x.id: cout(c.v, 0, 0, 500)}), x.id).retours["median"]
            assert r.brut.v == pytest.approx(n)
        for n, c in x.cible_avec_prime.items():
            r = ligne(rentabilite(d, {x.id: cout(0, c.v, 0, 500)}), x.id).retours["median"]
            assert r.avec_prime.v == pytest.approx(n)


def test_prime_superieure_au_capex(d):
    r = ligne(rentabilite(d, {"S2": cout(5000, 0, 0)}), "S2").retours["median"]
    assert r.avec_prime.v == 0 and r.brut.v > 0


def test_brique_ou_poste_manquant(d):
    i = rentabilite(d, {"S1_PAC": Couts({"materiel": {"median": 40000}}), "S2": cout(20000, 0, 0)})
    motif = ligne(i, "S1_PAC").retours["median"].motif
    assert "réseaux" in motif and "ingénierie" in motif and "matériel" not in motif
    t = i.total.retours["median"]
    assert t.capex is None and t.brut is None and "S1, PAC" in t.motif and "S2" not in t.motif


def test_entretien_absent_signale_mais_zero_accepte(d):
    i = rentabilite(d, {"S2": Couts(entretien=0)})
    assert not ligne(i, "S2").sans_entretien and len(i.total.sans_entretien) == 3
    assert "Entretien non renseigné" in rediger(d, i=i)


def test_jamais_rembourse(d):
    x = ligne(rentabilite(d, {"S2": cout(20000, 0, 0, 8000)}), "S2")
    r = x.retours["median"]
    assert r.capex.v == 20000 and r.brut is None and r.avec_prime is None and r.motif == JAMAIS
    assert not x.cible and not x.cible_avec_prime
    assert "| aucun | aucun | aucun |" in rediger(d, i=rentabilite(d, {"S2": Couts(entretien=8000)}))


@pytest.mark.parametrize("couts, message", [
    ({"S9": Couts()}, "poste inconnu"),
    ({"S2": Couts({"pose": {"bas": 1}})}, "brique inconnue"),
    ({"S2": Couts({"materiel": {"moyen": 1}})}, "borne inconnue"),
    ({"S2": Couts({"materiel": {"bas": 10, "haut": 5}})}, "bas ≤ médian ≤ haut"),
    ({"S2": Couts({"materiel": {"bas": -1}})}, "positif ou nul"),
    ({"S2": Couts({"materiel": {"bas": float("nan")}})}, "positif ou nul"),
    ({"S2": Couts({"materiel": {"bas": "12 k€"}})}, "positif ou nul"),
    ({"S2": Couts(entretien=float("inf"))}, "entretien"),
])
def test_saisies_refusees(d, couts, message):
    with pytest.raises(DonneesInvalides, match=message):
        rentabilite(d, couts)


def test_les_couts_ne_changent_aucun_autre_chiffre(d, sens):
    avec = rediger(d, sens, i=rentabilite(d, {i: cout(1000, 1000, 1000, 100) for i in IDS}))
    sans = rediger(d, sens)
    titre = "### Investissement et temps de retour"
    assert avec.split("### Total")[0].split("## 2.")[1] == sans.split("### Total")[0].split("## 2.")[1]
    assert avec.split("## 7.")[1] == sans.split("## 7.")[1] and titre in avec and titre in sans
    assert "aucun temps de retour" in sans.split("## 2.")[0] and "aucun temps de retour" not in avec.split("## 2.")[0]


def test_prime_perdue_et_site_sans_pac(d):
    x = refaire(d, {"H62": 0.40})                           # IND-UT-137 refusée
    i = rentabilite(x, {p: cout(10000, 0, 0) for p in IDS})
    assert ligne(i, "S1_PAC").prime is None and i.total.retours["median"].sans_prime_pac is None
    e = etudier_autre(d, {**EXEMPLE, "H47": 35.0}, "Sans PAC").dossier
    assert "S1_echangeur" in [p.id for p in postes(e)] and "S1_PAC" not in [p.id for p in postes(e)]


def test_rien_de_chiffre_aucun_investissement(d):
    x = refaire(d, {"H16": 33.0})
    assert x.economie.refus and rentabilite(x) is None
    assert "Investissement et temps de retour" not in rediger(x)
    assert rentabilite(replace(d, economie=replace(d.economie, solutions=[]))) is None


def test_modele_vide_et_fichier_de_couts(d, tmp_path, capsys):
    modele = RACINE / "docs/couts_modele.yaml"
    vide = lire_couts(modele)
    assert list(vide) == IDS and all(set(c.briques) == set(BRIQUES) for c in vide.values())
    assert not rentabilite(d, vide).renseigne
    f = tmp_path / "c.yaml"
    f.write_text("S2:\n  materiel: {median: 20000}\n  reseaux: {median: 8000}\n  ingenierie: {median: 0}\n  entretien_an: 100.99\n  source: devis A\n", encoding="utf-8")
    assert main([SITE, "--couts", str(f)]) == 0
    assert "28000.00 / 7000.00 = 4 ans" in capsys.readouterr().out
    assert main([SITE, "--couts", str(f), "--note", str(tmp_path / "n.md")]) == 0
    note = (tmp_path / "n.md").read_text(encoding="utf-8")
    assert "| médian | 28 000 | 4,0 ans | 2,9 ans |" in note and "**Coûts de S2, récupération de chaleur :** devis A." in note
    f.write_text("S2: 12000\n", encoding="utf-8")
    assert main([SITE, "--couts", str(f)]) == 1
    assert main([SITE, "--couts", str(tmp_path / "absent.yaml")]) == 1
    assert main([SITE, "--couts"]) == 2 and main([SITE, "--couts", "a", "--couts", "b"]) == 2


@pytest.mark.parametrize("texte", [
    "S2: {materiel: {median: 20,000}}", "S2: {materiel: {median: 12000,50}}", "S2: {materiel: {median: 010000}}", "S2: {materiel: {median: 12:30:00}}",
    "S2: {materiel: {median: 12 000}}", "S2: {materiel: {mediane: }}", "S2: {entretien_an: 1,5}", "S2: {materiel: {median: 1}}\nS2: {materiel: {median: 2}}",
    "S2: {materiel: {median: 1, median: 2}}", "S2: {materiel: {median: " + "9" * 400 + "}}", "S2: {materiel: [1, 2]}", "S2: {source: [a]}", "- S2", "S2: {", "? [a]\n: 1",
])
def test_fichier_de_couts_ambigu_refuse(tmp_path, capsys, texte):
    """Un montant mal écrit ne doit jamais être lu avec une autre valeur."""
    f = tmp_path / "c.yaml"
    f.write_text(texte, encoding="utf-8")
    assert main([SITE, "--couts", str(f)]) == 1
    assert "Coûts refusés" in capsys.readouterr().out


def test_source_en_forme_de_date(tmp_path):
    f = tmp_path / "c.yaml"
    f.write_text("S2: {source: 2026-13-45, materiel: {median: 12000.50}}", encoding="utf-8")
    c = lire_couts(f)["S2"]
    assert c.source == "2026-13-45" and c.briques == {"materiel": {"median": 12000.5}}


def test_trois_bornes_et_tableau_affiche(d):
    """Totaux : 100 000, 200 000 et 300 000 € pour 45 000 €/an."""
    c = Couts({b: {"bas": x, "median": 2 * x, "haut": 3 * x} for b, x in (("materiel", 15000), ("reseaux", 7500), ("ingenierie", 2500))}, 827.22)
    note = rediger(d, i=rentabilite(d, dict.fromkeys(IDS, c)))
    assert "| Total | bas | 100 000 | 2,2 ans | 1,7 ans | 2,0 ans |" in note
    assert "| Total | médian | 200 000 | 4,4 ans | 3,9 ans | 4,3 ans |" in note
    assert "| Total | haut | 300 000 | 6,7 ans | 6,2 ans | 6,5 ans |" in note


def test_total_dit_quelle_borne_manque(d):
    couts = dict.fromkeys(IDS, Couts({b: {"bas": 1000, "median": 2000} for b in BRIQUES})) | {"S3": cout(2000, 0, 0)}
    note = rediger(d, i=rentabilite(d, couts))
    assert "| Total | bas |  | N/A — CAPEX à compléter : S3, économiseur |" in note and "| Total | médian | 20 000 |" in note


def test_la_note_dit_vrai_sur_l_entretien(d):
    def tete(couts):
        return rediger(d, i=rentabilite(d, couts)).split("## 2.")[0]
    sans, seul = tete({"S2": cout(20000, 0, 0)}), tete({"S2": Couts(entretien=100)})
    assert "l'investissement saisi" in sans and "l'entretien, les petites pompes" in sans
    assert "aucun temps de retour" in seul and "l'entretien saisi" in seul


def test_retour_tres_long(d):
    assert "plus de 100 ans" in rediger(d, i=rentabilite(d, {"S2": cout(20000, 0, 0, 7100.9)}))
