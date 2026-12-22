"""Fiches CEE : lecture des YAML et choix selon la date d'engagement de l'opération."""
from __future__ import annotations

import datetime as dt
from dataclasses import dataclass
from pathlib import Path

import yaml

DOSSIER_FICHES = Path(__file__).resolve().parents[3] / "fiches"


class FicheInconnue(Exception):
    pass


@dataclass(frozen=True)
class Fiche:
    id: str
    version: str
    donnees: dict

    @property
    def derniere_consultation(self) -> dt.date | None:
        dates = [s["consulte_le"] for s in self.donnees.get("sources", []) if isinstance(s, dict) and "consulte_le" in s]
        return max(dates, default=None)

    def applicabilite(self, engagement: dt.date) -> tuple[bool, str]:
        """La fiche s'applique-t-elle à une opération engagée à cette date ? Renvoie (oui/non, raison)."""
        d = self.donnees
        if d["statut"] == "abrogee":
            effet = d["abrogation"]["date_effet"]
            if engagement >= effet:
                return False, f"abrogée au {effet:%d/%m/%Y} : {d['abrogation']['texte']}"
        debut = d.get("date_application")
        if debut and engagement < debut:
            return False, f"version {self.version} applicable à partir du {debut:%d/%m/%Y} seulement"
        fin = d.get("applicable_aux_operations_engagees_avant")
        if fin and engagement >= fin:
            return False, f"réservée aux opérations engagées avant le {fin:%d/%m/%Y}"
        return True, f"version {self.version} applicable à une opération engagée le {engagement:%d/%m/%Y}"


def charger_fiche(id_: str, dossier: Path = DOSSIER_FICHES) -> Fiche:
    chemin = Path(dossier) / f"{id_}.yaml"
    if not chemin.is_file():
        connues = sorted(p.stem for p in Path(dossier).glob("*.yaml"))
        raise FicheInconnue(f"fiche « {id_} » absente de {Path(dossier).name}/ (connues : {', '.join(connues)})")
    d = yaml.safe_load(chemin.read_text(encoding="utf-8"))
    return Fiche(d["id"], d["version"], d)
