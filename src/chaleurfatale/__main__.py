"""Ligne de commande : python -m chaleurfatale <site.yaml>

Charge et contrôle le site (module 1), affiche l'inventaire tracé (module 2),
le criblage et la vérification des montages (module 3), les fiches CEE (module 4),
puis les euros, le CO₂ et les primes (module 5).
"""
import sys

from .appariement import cribler, verifier
from .cee import evaluer
from .economie import chiffrer
from .inventaire import inventorier
from .registre import RegistreInvalide
from .site import DonneesInvalides, charger_site


def main(argv: list[str]) -> int:
    if len(argv) != 1 or argv[0].startswith("-"):
        print(__doc__)
        return 2
    try:
        site, _, avertissements = charger_site(argv[0])
    except (DonneesInvalides, RegistreInvalide) as e:
        print(e)
        return 1
    print(f"# {site.meta.nom} (v{site.meta.version}, projet daté du {site.meta.date_projet})\n")
    inv = inventorier(site)
    print("## Inventaire")
    for c in inv.calculs():
        print(c.ligne())
    print("\n## Criblage source / besoin")
    for p in cribler(inv):
        print(f"{p.source} -> {p.besoin} : {p.verdict} ({p.motif})")
    print("\n## Montages, dans l'ordre d'application")
    resultats = verifier(site, inv)
    for r in resultats:
        print(f"### {r.id} ({r.type}) : {'contrôles OK' if r.ok else 'CONTRÔLES EN ÉCHEC'}")
        for c in r.calculs.values():
            print("  " + c.ligne())
        for k, v in r.donnees.items():
            print(f"  {k} = {v}")
        for c in r.controles:
            print(f"  [{'ok' if c.ok else 'ÉCHEC'}] {c.nom} : {c.detail}")
    print("\n## Certificats d'économies d'énergie")
    evaluations = evaluer(site, inv, resultats)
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
    eco = chiffrer(site, inv, resultats, evaluations)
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
    if avertissements:
        print(f"\n{len(avertissements)} avertissement(s) :")
        print("\n".join(f"  {a}" for a in avertissements))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
