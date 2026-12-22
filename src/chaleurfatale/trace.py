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
    """Réunit les renvois Hxx de grandeurs du site et de calculs déjà tracés."""
    out: set[str] = set()
    for o in objets:
        if hasattr(o, "h"):
            out.add(o.h)
        elif isinstance(o, Calcul):
            out |= o.hypotheses
    return frozenset(out)
