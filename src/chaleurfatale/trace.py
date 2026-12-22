"""Traçabilité : chaque chiffre calculé garde sa formule, ses entrées et les hypothèses Hxx dont il dépend.

Une ligne de la note de calcul (note.py) = un Calcul.
"""
from __future__ import annotations

from dataclasses import dataclass, field


# Hypothèses de méthode : citées par le code et non par une grandeur du site. Le chargement vérifie
# qu'elles existent au registre ; les constantes correspondantes sont comparées au registre par les tests.
HYPOTHESES_DE_METHODE = {
    "H03": "mode de fonctionnement CEE (forfaits IND-UT-103 et 104)",
    "H09": "cp de l'eau constant (thermo/eau.py)",
    "H27": "point de rosée des fumées de gaz naturel (appariement.py)",
    "H45": "règle de dimensionnement de l'échangeur (cee/moteur.py)",
    "H48": "appoint proportionnel au débit de vapeur",
    "H56": "eau chaude produite aujourd'hui par la vapeur",
    "H57": "PAC à puissance constante, un seul point de fonctionnement",
    "H61": "pincement par défaut du criblage",
}


class Renvois(frozenset):
    """Toutes les hypothèses d'un calcul. « directes » : celles que sa formule utilise elle-même ;
    les autres viennent des calculs précédents. La note affiche les directes, ligne par ligne."""
    directes: frozenset[str] = frozenset()


@dataclass(frozen=True)
class Calcul:
    nom: str
    v: float
    u: str
    formule: str                                  # formule lisible, avec les valeurs
    hypotheses: frozenset[str] = field(default_factory=frozenset)

    def __float__(self) -> float:
        return float(self.v)

    @property
    def directes(self) -> frozenset[str]:
        return getattr(self.hypotheses, "directes", self.hypotheses)

    def ligne(self) -> str:
        h = " ".join(sorted(self.hypotheses))
        v = f"{self.v:,.0f}".replace(",", " ") if abs(self.v) >= 1e4 else f"{self.v:.4g}"
        corps = f"{v} {self.u} (donnée)" if self.formule == "donnée" else f"{self.formule} = {v} {self.u}"
        return f"{self.nom} = {corps}" + (f"  [{h}]" if h else "")


def hyp(*objets) -> frozenset[str]:
    """Réunit les renvois Hxx de grandeurs du site, de calculs déjà tracés ou cités directement ("H48")."""
    out: set[str] = set()
    directes: set[str] = set()
    for o in objets:
        if isinstance(o, str):                    # hypothèse de méthode citée directement, ex. "H48"
            out.add(o)
            directes.add(o)
        elif isinstance(o, (set, frozenset)):     # ensemble déjà constitué
            out |= o
            directes |= getattr(o, "directes", o)
        elif hasattr(o, "h"):
            out.add(o.h)
            directes.add(o.h)
        elif isinstance(o, Calcul):
            out |= o.hypotheses
            if o.formule == "donnée":             # une donnée d'entrée reprise telle quelle
                directes |= o.hypotheses
        else:
            raise TypeError(f"objet sans hypothèse traçable : {o!r}")
    r = Renvois(out)
    r.directes = frozenset(directes)
    return r
