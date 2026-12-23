"""Les chiffres recopiés à la main dans les textes suivent le calcul : un changement de donnée fait échouer ces tests."""
import pathlib

import yaml

from chaleurfatale.note import environ, nombre

RACINE = pathlib.Path(__file__).resolve().parent.parent


def test_note_de_version_a_jour(d):
    texte = (RACINE / "docs" / f"note_calcul_v{d.site.meta.version}.md").read_text(encoding="utf-8")
    t = d.economie.totaux
    assert f"| **Total** | **{nombre(t['gaz_evite'].v, 1)} ({nombre(t['part_gaz'].v, 1)} %)** |" in texte
    assert f"**{nombre(round(t['economie'].v, -1), 0)}** | **{nombre(round(t['prime'].v, -1), 0)} €** | **{nombre(t['co2_evite'].v, 1)} t**" in texte


def test_taille_de_l_echangeur_du_compresseur(d):
    """H69 : le besoin d'appoint cité dans le registre et dans les plages est celui du calcul."""
    marge = float(d.registre["H45"].valeur)
    avant = d.inventaire.besoin("appoint_chaudiere").puissance_production.v
    apres = next(r for r in d.resultats if r.id == "S2")["P_besoin"].v
    assert f"1.25 (H45) x {avant:.1f} kW avant projet = {marge * avant:.1f} kW" in d.registre["H69"].source
    ligne = next(x for x in (RACINE / "cas/laiterie_du_val/plages.csv").read_text(encoding="utf-8").splitlines() if x.startswith("H69,"))
    assert f"{marge * apres:.1f} kW après S1" in ligne


def test_etat_du_projet_a_jour(d, sens):
    """ETAT.md est lu au début de chaque étape : ses chiffres clés et le statut des fiches suivent le calcul et les YAML."""
    texte = (RACINE / "ETAT.md").read_text(encoding="utf-8")
    t = d.economie.totaux
    assert f"Cas v{d.site.meta.version}." in texte
    assert [c.solution for c in d.economie.solutions] == ["S1", "S2", "S3"]
    for c in d.economie.solutions:
        ligne = next(x for x in texte.splitlines() if x.startswith(f"| {c.solution} |"))
        assert f"| {nombre(c.economie.v, 0)} €/an |" in ligne and f"| {nombre(c.prime.v if c.prime else 0, 0)} € |" in ligne
    assert f"gaz évité {nombre(t['gaz_evite'].v, 1)} MWh PCI/an | **{nombre(t['economie'].v, 0)} €/an** | **{nombre(t['prime'].v, 0)} €**" in texte
    assert f"**{nombre(t['co2_evite'].v, 1)} t/an**" in texte
    base = t["economie"].v
    bas, haut = sens.fourchette("economie")
    assert f"Fourchette {environ(base - bas, 2)} à {environ(base + haut, 2)} €/an" in texte and f"{environ(sens.extremes[0], 2)} € si toutes" in texte
    for chemin in (RACINE / "fiches").glob("*.yaml"):
        f = yaml.safe_load(chemin.read_text(encoding="utf-8"))
        ligne = next(x for x in texte.splitlines() if x.startswith(f"| {f['id']}, "))
        assert ligne.split("|")[2].strip().startswith(f["version"]) and ("**abrogée**" if f["statut"] == "abrogee" else "en vigueur") in ligne
        if f["statut"] == "abrogee":
            assert f"{f['abrogation']['date_effet']:%d/%m/%Y}" in ligne
