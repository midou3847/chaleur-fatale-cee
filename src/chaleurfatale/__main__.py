"""Ligne de commande : python -m chaleurfatale <site.yaml>

Charge et contrôle le site (module 1), puis affiche l'inventaire tracé (module 2).
"""
import sys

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
    for c in inventorier(site).calculs():
        print(c.ligne())
    if avertissements:
        print(f"\n{len(avertissements)} avertissement(s) :")
        print("\n".join(f"  {a}" for a in avertissements))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
