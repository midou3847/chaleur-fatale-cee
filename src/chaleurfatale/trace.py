"""Traçabilité : chaque chiffre calculé garde sa formule, ses entrées et les hypothèses Hxx dont il dépend.

C'est la base du futur rapport : une ligne de la note de calcul = un Calcul.
"""
from __future__ import annotations

from dataclasses import dataclass, field


@dataclass(frozen=True)
class Calcul:
    nom: str
    v: float
    u: str
    formule: str                                  # formule lisible, avec les valeurs
    hypotheses: frozenset[str] = field(default_factory=frozenset)

    def __float__(self) -> float:
        return float(self.v)

    def ligne(self) -> str:
        h = " ".join(sorted(self.hypotheses))
        corps = f"{self.v:.4g} {self.u} (donnée)" if self.formule == "donnée" else f"{self.formule} = {self.v:.4g} {self.u}"
        return f"{self.nom} = {corps}" + (f"  [{h}]" if h else "")


def hyp(*objets) -> frozenset[str]:
    """Réunit les renvois Hxx de grandeurs du site, de calculs déjà tracés ou cités directement ("H48")."""
    out: set[str] = set()
    for o in objets:
        if isinstance(o, str):                    # hypothèse de méthode citée directement, ex. "H48"
            out.add(o)
        elif isinstance(o, (set, frozenset)):     # ensemble déjà constitué
            out |= o
        elif hasattr(o, "h"):
            out.add(o.h)
        elif isinstance(o, Calcul):
            out |= o.hypotheses
        else:
            raise TypeError(f"objet sans hypothèse traçable : {o!r}")
    return frozenset(out)
