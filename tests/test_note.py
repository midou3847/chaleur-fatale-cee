"""Module 6 : la note reprend exactement les chiffres du moteur, et aucune hypothèse ne s'y perd."""
import pathlib
import re

import pytest

from chaleurfatale.__main__ import main
from chaleurfatale.dossier import etudier
from chaleurfatale.note import MARQUE, _tous_les_calculs, fr, nombre, rediger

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
def d():
    return etudier(CAS / "site.yaml")


@pytest.fixture(scope="module")
def note(d):
    return rediger(d)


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
    assert "Cas d'étude fictif" in tete and "51 499 € par an" in tete and "183,4 t" in tete and "22 562 €" in tete
    assert "IND-UT-104 : refusée" in tete and "aucun temps de retour" in tete and "HP flottante" in tete


def test_tous_les_points_a_justifier_sont_listes(d, note):
    n = sum(c.statut == "a_justifier" for e in d.evaluations for c in e.conditions)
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
])
def test_typographie(avant, apres):
    assert fr(avant) == apres


@pytest.mark.parametrize("v, attendu", [(1644752.3, "1 644 752"), (461.36, "461,4"), (24.2847, "24,28"), (7.165, "7,165"), (560, "560"), (0, "0"),
                                        (-12.5, "-12,5"), (3000, "3 000")])
def test_nombre(v, attendu):
    assert nombre(v) == attendu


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
    assert "Aucune solution décrite" in n and "Aucune fiche visée" in n and "économise 0 €" in n


def test_site_reel_sans_bandeau_fictif(tmp_path):
    assert "Cas d'étude fictif" not in rediger(etudier(variante(tmp_path, ("site.yaml", "fictif: true", "fictif: false"))))


# ------------------------------------------------------------ ligne de commande

def test_commande_note_et_reecriture(tmp_path, capsys, note):
    cible = tmp_path / "note.md"
    for _ in range(2):                                           # une note de l'outil peut être réécrite
        assert main([str(CAS / "site.yaml"), "--note", str(cible)]) == 0
    assert cible.read_text(encoding="utf-8") == note and note.startswith(MARQUE)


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
