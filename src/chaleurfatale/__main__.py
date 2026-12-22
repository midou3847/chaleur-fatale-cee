"""Ligne de commande : python -m chaleurfatale <site.yaml>

Charge et contrôle le site (module 1), affiche l'inventaire tracé (module 2),
puis le criblage et la vérification des montages (module 3).
"""
import sys

from .appariement import cribler, verifier
from .inventaire import inventorier
from .registre import RegistreInvalide
from .site import DonneesInvalides, charger_site


def main(argv: list[str]) -> int:
    if len(argv) != 1:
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
    for r in verifier(site, inv):
        print(f"### {r.id} ({r.type}) : {'contrôles OK' if r.ok else 'CONTRÔLES EN ÉCHEC'}")
        for c in r.calculs.values():
            print("  " + c.ligne())
        for k, v in r.donnees.items():
            print(f"  {k} = {v}")
        for c in r.controles:
            print(f"  [{'ok' if c.ok else 'ÉCHEC'}] {c.nom} : {c.detail}")
    if avertissements:
        print(f"\n{len(avertissements)} avertissement(s) :")
        print("\n".join(f"  {a}" for a in avertissements))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
