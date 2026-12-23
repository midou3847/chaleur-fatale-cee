"""Enchaîne les modules 1 à 5 sur un site : un seul point d'entrée pour la ligne de commande et la note de calcul."""
from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

from .appariement import Piste, Resultat, cribler, verifier
from .cee import evaluer
from .cee.moteur import EvaluationCEE
from .economie import Economie, chiffrer
from .inventaire import Inventaire, inventorier
from .registre import Hypothese
from .site import Site, charger_site


@dataclass(frozen=True)
class Dossier:
    site: Site
    registre: dict[str, Hypothese]
    avertissements: list[str]
    inventaire: Inventaire
    pistes: list[Piste]
    resultats: list[Resultat]
    evaluations: list[EvaluationCEE]
    economie: Economie
    dossier: Path                                  # dossier du site : plages.csv y est cherché


def etudier(chemin: str | Path) -> Dossier:
    """Lit site.yaml et son registre, puis calcule tout. Lève DonneesInvalides ou RegistreInvalide."""
    return calculer(*charger_site(chemin), Path(chemin).parent)


def calculer(site: Site, registre: dict[str, Hypothese], avertissements: list[str], dossier: Path) -> Dossier:
    """Modules 2 à 5 sur un site déjà lu (l'analyse de sensibilité relance ce calcul avec d'autres valeurs)."""
    inv = inventorier(site)
    resultats = verifier(site, inv)
    evaluations = evaluer(site, inv, resultats)
    return Dossier(site, registre, avertissements, inv, cribler(inv), resultats, evaluations,
                   chiffrer(site, inv, resultats, evaluations), dossier)
