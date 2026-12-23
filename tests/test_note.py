"""Module 6 : la note reprend exactement les chiffres du moteur, et aucune hypothèse ne s'y perd."""
import os
import pathlib
import re
import shutil
import subprocess
import sys

import pytest

from chaleurfatale.__main__ import main
from chaleurfatale.dossier import etudier
from chaleurfatale.note import MARQUE, _roles, _tous_les_calculs, environ, fr, nombre, rediger
from chaleurfatale.site import DonneesInvalides

RACINE = pathlib.Path(__file__).resolve().parent.parent
CAS = RACINE / "cas" / "laiterie_du_val"


def variante(tmp_path, *remplacements):
    """Copie le cas en remplaçant du texte dans site.yaml et dans le registre (chaque texte doit exister)."""
    textes = {n: (CAS / n).read_text(encoding="utf-8") for n in ("site.yaml", "hypotheses.csv")}
    for fichier, avant, apres in remplacements:
        assert avant in textes[fichier]
        textes[fichier] = textes[fichier].replace(avant, apres)
    for n, t in textes.items():
        (tmp_path / n).write_text(t, encoding="utf-8")
    return tmp_path / "site.yaml"


@pytest.fixture(scope="module")
def note(d, sens):
    return rediger(d, sens)


def test_note_du_depot_a_jour(note):
    """Si ce test échoue : relancer la commande --note (README), puis relire les changements."""
    assert (CAS / "note_de_calcul.md").read_text(encoding="utf-8") == note


def test_chaque_resultat_du_moteur_est_dans_la_note(d, note):
    for c in _tous_les_calculs(d):
        if c.formule != "donnée":
            assert f"| {fr(c.formule)} | **{nombre(c.v)}**" in note, c.nom


def test_aucune_hypothese_perdue_entre_les_lignes(d):
    """Une ligne n'affiche que ses hypothèses directes : les autres doivent figurer sur une ligne précédente."""
    vues = set()
    for c in _tous_les_calculs(d):
        assert c.directes <= c.hypotheses
        assert c.hypotheses - c.directes <= vues, c.nom
        vues |= c.directes


def test_chaque_hypothese_citee_a_sa_source_en_annexe(d, note):
    corps, annexe = note.split("## Annexe : hypothèses")
    tableau = annexe.split("Au registre mais non utilisées ici")[0]
    lignes = set(re.findall(r"^\| (H\d{2}) \|", tableau, re.M))
    assert set(re.findall(r"H\d{2}", corps)) <= lignes
    assert {"H27", "H45"} <= lignes                              # hypothèses de méthode, citées par un contrôle
    non_utilisees = {x[:3] for x in re.findall(r"H\d{2} \(", annexe.split("non utilisées ici")[1])}
    assert lignes | non_utilisees == set(d.registre) and not lignes & non_utilisees


def test_resultat_en_premier_et_verdicts(note):
    tete = note.split("## 2.")[0]
    assert "Cas d'étude fictif" in tete and "environ 48 300 € par an" in tete and "environ 173 t" in tete
    assert "environ 22 600 €" in tete and "**48 309**" in tete and "**22 562**" in tete and "avant la part du délégataire" in tete
    assert "IND-UT-104 : refusée" in tete and "aucun temps de retour" in tete and "HP flottante" in tete


def test_tous_les_points_a_justifier_sont_listes(d, note):
    n = sum(c.statut == "a_justifier" for e in d.evaluations for c in e.conditions if e.verdict != "refusée")
    assert n == note.count("- [ ] ") and f"{n} points restent" in note


def test_tableaux_bien_formes(note):
    """Toutes les lignes d'un tableau ont le même nombre de colonnes."""
    colonnes = 0
    for ligne in note.splitlines():
        if not ligne.startswith("|"):
            colonnes = 0
            continue
        n = len(re.findall(r"(?<!\\)\|", ligne))
        assert colonnes in (0, n), ligne
        colonnes = n


@pytest.mark.parametrize("avant, apres", [
    ("0.55 x 16.903", "0,55 × 16,903"), ("choix v0.4 (2.5 kW)", "choix v0.4 (2,5 kW)"), ("min(25.29, 35, 39.38)", "min(25,29 ; 35 ; 39,38)"),
    ("R717 à 27%", "R717 à 27 %"), ("10 -> 30 °C", "10 → 30 °C"), ("le 01/03/2027", "le 01/03/2027"), ("soit 5.9.", "soit 5,9."),
    ("version 0.5", "version 0.5"), ("article 5.2", "article 5.2"), ("fichier 2.3.pdf", "fichier 2.3.pdf"),
    ("https://a.fr/docs/1.5/x", "https://a.fr/docs/1.5/x"), ("axe x et y", "axe x et y"), ("1.25 (H45) x besoin", "1,25 (H45) × besoin"),
])
def test_typographie(avant, apres):
    assert fr(avant) == apres


@pytest.mark.parametrize("v, attendu", [(1644752.3, "1 644 752"), (461.36, "461,4"), (24.2847, "24,28"), (7.165, "7,165"), (560, "560"), (0, "0"),
                                        (-12.5, "-12,5"), (3000, "3 000"), (-17712, "-17 712"), (0.0004, "0,0004"), (0.42983, "0,4298")])
def test_nombre(v, attendu):
    assert nombre(v) == attendu


def test_jamais_moins_zero():
    assert nombre(-0.001, 0) == "0" and nombre(-0.001, 1) == "0,0"


@pytest.mark.parametrize("v, attendu", [(51499.5, "51 500"), (183.4, "183"), (22562, "22 600"), (7.1649, "7,16"), (0, "0")])
def test_environ(v, attendu):
    assert environ(v) == attendu


# ------------------------------------------------------------ cas dégradés

def test_montage_en_echec(tmp_path):
    n = rediger(etudier(variante(tmp_path, ("site.yaml", "{v: 30, u: °C, h: H68}", "{v: 32, u: °C, h: H68}"),
                                 ("hypotheses.csv", "(préchauffage),30", "(préchauffage),32"))))
    assert "**Aucun chiffrage" in n and "ÉCHEC, étage 1 pincement" in n and "€ par an" not in n


def test_sans_solution(tmp_path):
    texte = (CAS / "site.yaml").read_text(encoding="utf-8")
    p = variante(tmp_path)
    p.write_text(texte[:texte.index("conception:")] + "conception: []\n", encoding="utf-8")
    n = rediger(etudier(p))
    assert "Aucune solution décrite" in n and "Aucune fiche visée" in n and "Aucune solution étudiée" in n and " € par an" not in n


def test_site_reel_sans_bandeau_fictif(tmp_path):
    assert "Cas d'étude fictif" not in rediger(etudier(variante(tmp_path, ("site.yaml", "fictif: true", "fictif: false"))))


def montants(n):
    """Première page seulement."""
    return n.split("## 2.")[0]


def test_projet_perdant_n_est_pas_presente_comme_un_gain(tmp_path):
    n = rediger(etudier(variante(tmp_path, ("site.yaml", "{v: 150, u: €/MWh, h: H51}", "{v: 3000, u: €/MWh, h: H51}"),
                                 ("hypotheses.csv", "prix électricité industrielle,150", "prix électricité industrielle,3000"),
                                 ("site.yaml", "{v: 0.052, u: kgCO2e/kWh, h: H55}", "{v: 30, u: kgCO2e/kWh, h: H55}"),
                                 ("hypotheses.csv", "facteur CO2 électricité,0.052", "facteur CO2 électricité,30"))))
    tete = montants(n)
    assert "coûterait environ 20 900 € de plus par an" in tete and "émettrait environ 555 t de CO₂ de plus par an" in tete
    assert "économise" not in tete.split("|")[0]
    assert "S1 économie annuelle négative" in tete and "dont étage 2 (PAC), économie négative" in tete and "S1 augmente" in tete


def test_fiche_refusee_sans_points_a_justifier(tmp_path):
    n = rediger(etudier(variante(tmp_path, ("site.yaml", "{v: 1.5, u: kW, h: H63}", "{v: 3, u: kW, h: H63}"),
                                 ("hypotheses.csv", "recirculation condenseur),1.5", "recirculation condenseur),3"))))
    assert "IND-UT-137 : refusée" in n and "Pas de prime : IND-UT-137 refusée." in n
    partie5 = n.split("## 5.")[1].split("## 6.")[0]
    assert "### S1" not in partie5 and partie5.count("- [ ] ") == 6 and "6 points restent" in n
    assert "| S1, eau chaude par échangeur direct et PAC | 421,8 |" in n and "Alerte CEE, S1" not in n


def test_fiche_inconnue_total_des_primes_incomplet(tmp_path):
    n = rediger(etudier(variante(tmp_path, ("site.yaml", "fiche_cee: IND-UT-137", "fiche_cee: IND-UT-999"))))
    tete = montants(n)
    assert "IND-UT-999 : non modélisée" in tete and "primes CEE connues" in tete and "total des primes incomplet : IND-UT-999 (S1)" in tete
    assert "**non modélisé**" in n and "Pas de prime : IND-UT-999 non modélisée." in n


def test_solution_sans_fiche(tmp_path):
    n = rediger(etudier(variante(tmp_path, ("site.yaml", "    fiche_cee: IND-UT-104            # abrogée au 29/10/2026 : le moteur doit la refuser\n", ""))))
    assert "aucune fiche visée |" in montants(n) and "Pas de prime : aucune fiche CEE visée." in n


def test_chaudiere_a_l_arret(tmp_path):
    """Charge nulle : plus rien à remplacer. Un refus lisible, pas une division par zéro."""
    n = rediger(etudier(variante(tmp_path, ("site.yaml", "{v: 0.50, u: \"-\", h: H33}", "{v: 0, u: \"-\", h: H33}"),
                                 ("hypotheses.csv", "(arrêt hors production),0.50", "(arrêt hors production),0"))))
    assert "**Aucun chiffrage" in n and "besoin nul" in n and "condition non tenue" in n


def test_deux_pac_ont_des_lignes_distinctes(tmp_path):
    texte = (CAS / "site.yaml").read_text(encoding="utf-8")
    debut, fin = texte.index("      - type: pac\n"), texte.index("      - type: finition_vapeur")
    pac = texte[debut:fin]
    p = variante(tmp_path, ("hypotheses.csv", "H66,", "H99,sortie de la seconde PAC,55,°C,C,test,\nH66,"))
    p.write_text(texte[:fin] + pac.replace("{v: 45, u: °C, h: H65}", "{v: 55, u: °C, h: H99}") + texte[fin:], encoding="utf-8")
    n = rediger(etudier(p))
    assert "| Étage 2 COP système |" in n and "| Étage 3 COP système |" in n and "| COP système |" not in n


# ------------------------------------------------------------ première page et rôle des hypothèses

def test_points_fragiles_en_premiere_page(note):
    tete = montants(note)
    assert tete.count("**Point fragile :**") == 3 and "[H62 H76]" in tete and "[H46]" in tete
    assert "**Sans marge, S1 :** étage 1 pincement" in tete and "H16 H61 H68" in tete
    assert "seule recirculation" in tete and "COP 3,08 pour 5,9 exigé" in tete


def test_montants_haute_pression_flottante(d):
    """Les montants écrits à la main dans le site suivent le script de référence et le total de l'outil."""
    sys.path.insert(0, str(RACINE / "reference"))
    from arbitrage_hp_flottante import surcouts
    prod, hors = surcouts()
    total = d.economie.totaux["economie"].v
    texte = d.site.meta.points_fragiles[0]
    assert f"environ {prod / 1000:.0f} k€/an en production, ou {(prod + hors) / 1000:.0f} k€/an toute l'année" in texte
    assert f"{(total - prod) / 1000:.1f} ou {(total - prod - hors) / 1000:.1f} k€/an" in texte


def test_point_fragile_exige_un_renvoi_connu(tmp_path):
    for texte, attendu in (("PAC [H62 H76]", "PAC"), ("Stockage [H46]", "Stockage [H98]")):
        with pytest.raises(DonneesInvalides, match="points_fragiles"):
            etudier(variante(tmp_path, ("site.yaml", texte, attendu)))


def test_roles_des_hypotheses(d):
    """Un rôle annoncé se vérifie : H16, H61, H23... bloquent le chiffrage, H67 ne touche que la fiche."""
    roles = _roles(d)
    for h in ("H16", "H61", "H23", "H24", "H25", "H32", "H37", "H59"):
        assert "contrôle du montage" in roles[h] and "économie" not in roles[h], h
    assert roles["H67"] == ["condition CEE"] and roles["H50"] == ["économie"]
    assert "H10" not in roles and "H13" not in roles


@pytest.mark.parametrize("site, registre", [
    (("{v: 5, u: K, h: H61}", "{v: 5.1, u: K, h: H61}"), ("échangeurs eau/eau,5", "échangeurs eau/eau,5.1")),
    (("{v: 35, u: °C, h: H16}", "{v: 34.9, u: °C, h: H16}"), ("(pas de HP flottante aujourd'hui),35", "(pas de HP flottante aujourd'hui),34.9")),
])
def test_marge_nulle_annoncee_est_reelle(tmp_path, site, registre):
    d = etudier(variante(tmp_path, ("site.yaml", *site), ("hypotheses.csv", *registre)))
    assert d.economie.refus and "Sans marge" not in rediger(d)


def test_formules_affichees_refaisables(d):
    """Chaque formule, recalculée avec les valeurs affichées, redonne le résultat à 0,05 % près."""
    vues = 0
    for c in _tous_les_calculs(d):
        if c.formule == "donnée" or c.formule.startswith("table("):
            continue
        python = re.sub(r"(\d+(?:\.\d+)?) ?%", r"(\1/100)", c.formule).replace(" x ", " * ")
        assert re.fullmatch(r"[\d.+*/(), \-]*(?:min\()?[\d.+*/(), \-]*", python), c.formule
        assert eval(python, {"__builtins__": {}, "min": min}) == pytest.approx(c.v, rel=5e-4), c.nom
        vues += 1
    assert vues > 60


# ------------------------------------------------------------ textes libres

def test_registre_ne_casse_pas_la_mise_en_forme(tmp_path):
    n = rediger(etudier(variante(tmp_path, ("hypotheses.csv", "H02,effectif,", 'H02,"effectif <b>*gras*\nsuite",'),
                                 ("hypotheses.csv", "H40,eau de nettoyage,", 'H40,"eau | de\nnettoyage",'))))
    assert "H02 (effectif \\<b>\\*gras\\* suite)" in n and "| H40 | eau \\| de nettoyage |" in n
    test_tableaux_bien_formes(n)


@pytest.mark.parametrize("nom", ['"Usine\\n# Faux titre"', '"A | B"', '"<b>"', '" "'])
def test_nom_qui_casserait_la_note_refuse(tmp_path, nom):
    with pytest.raises(DonneesInvalides, match="nom vide"):
        etudier(variante(tmp_path, ("site.yaml", "nom: Laiterie du Val (fictive)", f"nom: {nom}")))


# ------------------------------------------------------------ ligne de commande

def test_dossier_de_fiches_absent(tmp_path):
    """Sans les YAML des fiches, l'outil s'arrête au lieu d'annoncer 0 € de prime."""
    shutil.copytree(RACINE / "src" / "chaleurfatale", tmp_path / "chaleurfatale", ignore=shutil.ignore_patterns("__pycache__"))
    r = subprocess.run([sys.executable, "-m", "chaleurfatale", str(CAS / "site.yaml")], cwd=tmp_path, capture_output=True, encoding="utf-8",
                       env={**os.environ, "PYTHONPATH": str(tmp_path)})
    assert r.returncode == 1 and "aucune fiche CEE dans" in r.stdout and "Traceback" not in r.stderr


def test_console_non_utf8():
    r = subprocess.run([sys.executable, "-m", "chaleurfatale", str(CAS / "site.yaml")], capture_output=True,
                       env={**os.environ, "PYTHONPATH": str(RACINE / "src"), "PYTHONIOENCODING": "cp1252", "PYTHONUTF8": "0"})
    assert r.returncode == 0 and "≤" in r.stdout.decode("utf-8")


def test_cible_non_utf8_intacte(tmp_path, capsys):
    cible = tmp_path / "note.md"
    cible.write_bytes(b"\xff\xfe\x00abc")
    assert main([str(CAS / "site.yaml"), "--note", str(cible)]) == 1 and cible.read_bytes() == b"\xff\xfe\x00abc"


def test_commande_note(tmp_path, capsys, note):
    cible = tmp_path / "note.md"
    assert main([str(CAS / "site.yaml"), "--note", str(cible)]) == 0
    assert cible.read_text(encoding="utf-8") == note and note.startswith(MARQUE)


def test_note_reecrite_sans_plages(tmp_path, capsys):
    """Une note de l'outil peut être réécrite ; sans plages.csv, elle n'a pas de partie sensibilité."""
    p = variante(tmp_path, ("site.yaml", "  plages: plages.csv ", "  # "))
    cible = tmp_path / "note.md"
    for _ in range(2):
        assert main([str(p), "--note", str(cible)]) == 0
    n = cible.read_text(encoding="utf-8")
    assert "Sensibilité" not in n and "Fourchette" not in n and "## 7. Limites" in n


def test_plages_illisibles(tmp_path, capsys):
    assert main([str(variante(tmp_path)), "--note", str(tmp_path / "note.md")]) == 1
    assert "plages.csv" in capsys.readouterr().out and not (tmp_path / "note.md").exists()


def test_n_ecrase_pas_un_autre_fichier(tmp_path, capsys):
    p = variante(tmp_path)
    avant = p.read_text(encoding="utf-8")
    assert main([str(p), "--note", str(p)]) == 1
    assert p.read_text(encoding="utf-8") == avant and "rien n'a été écrit" in capsys.readouterr().out


def test_dossier_absent(tmp_path, capsys):
    assert main([str(CAS / "site.yaml"), "--note", str(tmp_path / "absent" / "note.md")]) == 1
    assert "écriture impossible" in capsys.readouterr().out


@pytest.mark.parametrize("argv", [[], ["--note"], ["a.yaml", "--nota", "n.md"], ["a.yaml", "--note"]])
def test_mauvais_arguments(argv, capsys):
    assert main(argv) == 2 and "--note" in capsys.readouterr().out
