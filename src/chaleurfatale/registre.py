"""Registre des hypothèses : chaque valeur d'entrée du site renvoie à une ligne de ce registre.

Format CSV : id, parametre, valeur, unite, niveau, source, a_faire
  - id      : H suivi de deux chiffres (H01, H11...)
  - niveau  : A (texte officiel, donnée fabricant), B (guide, ratio publié), C (hypothèse d'ingénieur)
  - source  : obligatoire, même pour un niveau C (on écrit pourquoi on a choisi cette valeur)
"""
from __future__ import annotations

import csv
import re
from dataclasses import dataclass
from pathlib import Path

COLONNES = ["id", "parametre", "valeur", "unite", "niveau", "source", "a_faire"]
NIVEAUX = {"A", "B", "C"}
MOTIF_ID = re.compile(r"^H\d{2}$")
_NOMBRE = re.compile(r"^[<>≈~]?\s*([-+]?\d+(?:\.\d+)?)")   # nombre en tête du morceau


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

    def valeurs_admises(self) -> list[float | str]:
        """Valeurs que le site peut citer avec ce renvoi.

        Une ligne peut regrouper plusieurs valeurs : « 0.70 / 0.35 » ou « 50 -> 60 ».
        On découpe sur « / » et « -> », puis on garde le premier nombre de chaque morceau
        (« 0.55 (plage 0.50 - 0.60) » donne 0.55 seulement : la plage est un commentaire).
        Un morceau qui ne commence pas par un nombre (R717, H2, oui) est gardé comme texte.
        """
        admises: list[float | str] = []
        for morceau in re.split(r"/|->", self.valeur):
            morceau = morceau.strip()
            m = _NOMBRE.match(morceau)
            admises.append(float(m.group(1)) if m else morceau)
        return admises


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
            h = Hypothese(**{k: (ligne[k] or "").strip() for k in COLONNES})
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
            registre[h.id] = h
    if erreurs:
        raise RegistreInvalide(erreurs)
    return registre
