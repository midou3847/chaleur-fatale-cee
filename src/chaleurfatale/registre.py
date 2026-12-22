"""Registre des hypothèses : chaque valeur d'entrée du site renvoie à une ligne de ce registre.

Format CSV : id, parametre, valeur, unite, niveau, source, a_faire
  - id      : H suivi de deux chiffres (H01, H11...)
  - niveau  : A (texte officiel, donnée fabricant), B (guide, ratio publié), C (hypothèse d'ingénieur)
  - source  : obligatoire, même pour un niveau C (on écrit pourquoi on a choisi cette valeur)
  - valeur  : UNE seule valeur par ligne, nombre avec point décimal (0.75) ou texte (R717, H2).
              Une plage ou un commentaire va dans la colonne source, pas dans valeur.
"""
from __future__ import annotations

import csv
import re
from dataclasses import dataclass
from pathlib import Path

COLONNES = ["id", "parametre", "valeur", "unite", "niveau", "source", "a_faire"]
NIVEAUX = {"A", "B", "C"}
MOTIF_ID = re.compile(r"^H\d{2}$")
_NOMBRE = re.compile(r"^[-+]?\d+(?:\.\d+)?$")
_VIRGULE = re.compile(r"^[-+]?\d+,\d+$")
_COMPOSEE = re.compile(r"\s/\s|->|;")


class RegistreInvalide(Exception):
    """Le registre ne respecte pas le format ; .erreurs liste tous les problèmes trouvés."""

    def __init__(self, erreurs: list[str]):
        self.erreurs = erreurs
        super().__init__("Registre d'hypothèses invalide :\n- " + "\n- ".join(erreurs))


@dataclass(frozen=True)
class Hypothese:
    id: str
    parametre: str
    valeur: str
    unite: str
    niveau: str
    source: str
    a_faire: str = ""

    def valeur_lue(self) -> float | str:
        """La valeur de la ligne : un nombre si elle s'écrit comme un nombre, sinon le texte tel quel."""
        return float(self.valeur) if _NOMBRE.match(self.valeur) else self.valeur


def charger_registre(chemin: str | Path) -> dict[str, Hypothese]:
    """Lit le CSV et renvoie {id: Hypothese}. Lève RegistreInvalide avec toutes les erreurs d'un coup."""
    chemin = Path(chemin)
    erreurs: list[str] = []
    registre: dict[str, Hypothese] = {}
    with chemin.open(encoding="utf-8", newline="") as f:
        lecteur = csv.DictReader(f)
        if lecteur.fieldnames != COLONNES:
            raise RegistreInvalide([f"colonnes attendues {COLONNES}, trouvées {lecteur.fieldnames}"])
        for n, ligne in enumerate(lecteur, start=2):
            if None in ligne or None in ligne.values():
                # DictReader range les champs en trop sous la clé None et complète les manquants par None
                erreurs.append(f"ligne {n} ({ligne.get('id')}) : nombre de colonnes différent de {len(COLONNES)} "
                               "(virgule non protégée par des guillemets ?)")
                continue
            h = Hypothese(**{k: ligne[k].strip() for k in COLONNES})
            ou = f"ligne {n} ({h.id or 'sans id'})"
            if not MOTIF_ID.match(h.id):
                erreurs.append(f"{ou} : id invalide, attendu H suivi de deux chiffres")
            if h.id in registre:
                erreurs.append(f"{ou} : id en double")
            if h.niveau not in NIVEAUX:
                erreurs.append(f"{ou} : niveau « {h.niveau} » invalide, attendu A, B ou C")
            if not h.source:
                erreurs.append(f"{ou} : source manquante")
            if not h.valeur or not h.unite:
                erreurs.append(f"{ou} : valeur ou unité manquante (écrire « - » si sans unité)")
            if _VIRGULE.match(h.valeur):
                erreurs.append(f"{ou} : virgule décimale dans « {h.valeur} », écrire {h.valeur.replace(',', '.')}")
            elif _COMPOSEE.search(h.valeur):
                erreurs.append(f"{ou} : « {h.valeur} » regroupe plusieurs valeurs, une ligne par valeur")
            registre[h.id] = h
    if erreurs:
        raise RegistreInvalide(erreurs)
    return registre
