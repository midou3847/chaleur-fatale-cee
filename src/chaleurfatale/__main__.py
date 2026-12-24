"""Ligne de commande :
    python -m chaleurfatale <site.yaml>                    affiche tous les calculs
    python -m chaleurfatale <site.yaml> --note <note.md>   écrit la note de calcul (module 6), avec
                                                           l'analyse de sensibilité (module 7) si le site donne des plages
    --couts <couts.yaml>, avec ou sans --note              ajoute vos coûts au calcul du temps de retour (module 8) ;
                                                           modèle vide : docs/couts_modele.yaml

Charge et contrôle le site (module 1), affiche l'inventaire tracé (module 2),
le criblage et la vérification des montages (module 3), les fiches CEE (module 4),
puis les euros, le CO₂ et les primes (module 5), et le temps de retour (module 8).
"""
import sys
from pathlib import Path

from .cee.fiches import DossierFichesAbsent
from .dossier import Dossier, etudier
from .investissement import Investissement, lire_couts, rentabilite
from .note import MARQUE, rediger
from .registre import RegistreInvalide
from .sensibilite import analyser
from .site import DonneesInvalides


def main(argv: list[str]) -> int:
    options = dict(zip(argv[1::2], argv[2::2]))    # paires --option valeur
    if len(argv) % 2 == 0 or argv[0].startswith("-") or len(options) != len(argv) // 2 or not options.keys() <= {"--note", "--couts"}:
        print(__doc__)
        return 2
    try:
        d = etudier(argv[0])
        i = rentabilite(d, lire_couts(options["--couts"]) if "--couts" in options else None)
    except (DonneesInvalides, RegistreInvalide, DossierFichesAbsent) as e:
        print(e)
        return 1
    return ecrire_note(d, Path(options["--note"]), i) if "--note" in options else afficher(d, i)


def ecrire_note(d: Dossier, chemin: Path, i: Investissement | None = None) -> int:
    """Écrit la note. N'écrase qu'une note déjà écrite par l'outil, jamais un autre fichier."""
    if not chemin.parent.is_dir():               # vu avant l'analyse de sensibilité, qui prend quelques secondes
        print(f"{chemin} : écriture impossible (dossier {chemin.parent} absent)")
        return 1
    try:
        if chemin.exists() and not chemin.read_text(encoding="utf-8").startswith(MARQUE):
            print(f"{chemin} existe et n'est pas une note écrite par l'outil : rien n'a été écrit")
            return 1
        chemin.write_text(rediger(d, analyser(d), i=i), encoding="utf-8")
    except DonneesInvalides as e:                # plages.csv
        print(e)
        return 1
    except (OSError, UnicodeDecodeError) as e:
        print(f"{chemin} : écriture impossible ({e})")
        return 1
    print(f"note écrite dans {chemin}")
    return 0


def afficher(d: Dossier, i: Investissement | None = None) -> int:
    site, resultats, evaluations, eco, avertissements = d.site, d.resultats, d.evaluations, d.economie, d.avertissements
    print(f"# {site.meta.nom} (v{site.meta.version}, projet daté du {site.meta.date_projet})\n")
    print("## Inventaire")
    for c in d.inventaire.calculs():
        print(c.ligne())
    print("\n## Criblage source / besoin")
    for p in d.pistes:
        print(f"{p.source} -> {p.besoin} : {p.verdict} ({p.motif})")
    print("\n## Montages, dans l'ordre d'application")
    for r in resultats:
        print(f"### {r.id} ({r.type}) : {'contrôles OK' if r.ok else 'CONTRÔLES EN ÉCHEC'}")
        for c in r.calculs.values():
            print("  " + c.ligne())
        for k, v in r.donnees.items():
            print(f"  {k} = {v}")
        for c in r.controles:
            print(f"  [{'ok' if c.ok else 'ÉCHEC'}] {c.nom} : {c.detail}{' (MARGE NULLE)' if c.sans_marge else ''}")
    print("\n## Certificats d'économies d'énergie")
    marques = {"ok": "ok", "refus": "REFUS", "a_justifier": "à justifier", "non_modelise": "NON MODÉLISÉ"}
    for ev in evaluations:
        print(f"### {ev.solution} -> {ev.fiche} v{ev.version} : {ev.verdict}")
        for c in ev.conditions:
            print(f"  [{marques[c.statut]}] {c.nom} : {c.detail}")
        for c in [*ev.calculs.values(), *([ev.kWh_cumac] if ev.kWh_cumac else [])]:
            print("  " + c.ligne())
        for x in ev.alertes:
            print(f"  ALERTE : {x}")
    print("\n## Économie, CO₂ et primes (investissement, entretien et frais CEE non comptés)")
    if eco.refus:
        print(eco.refus)
    for c in eco.solutions:
        print(f"### {c.solution} (prime : {c.motif_prime})")
        for x in c.calculs():
            print("  " + x.ligne())
    for x in eco.totaux.values():
        print(x.ligne())
    for x in eco.alertes:
        print(f"ALERTE : {x}")
    if i:
        print("\n## Investissement et temps de retour (aucun coût proposé par l'outil)")
        for x in i.lignes:
            print(f"### {x.nom}")
            for c in x.calculs():
                print("  " + c.ligne())
            for motif in dict.fromkeys(r.motif for r in x.retours.values() if r.motif):
                print(f"  {motif}")
            if x.sans_entretien:
                print("  entretien non renseigné, donc non déduit")
    for x in site.meta.points_fragiles:
        print(f"POINT FRAGILE : {x}")
    if avertissements:
        print(f"\n{len(avertissements)} avertissement(s) :")
        print("\n".join(f"  {a}" for a in avertissements))
    return 0


if __name__ == "__main__":
    for flux in (sys.stdout, sys.stderr):        # une console Windows redirigée n'est pas en UTF-8 et planterait sur « ≤ »
        flux.reconfigure(encoding="utf-8")
    sys.exit(main(sys.argv[1:]))
