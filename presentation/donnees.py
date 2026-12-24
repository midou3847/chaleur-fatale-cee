"""Écrit donnees.js : les résultats des graphiques et des réglages de la page viennent du moteur.

python presentation/donnees.py
"""
import json
import pathlib
from itertools import product

from chaleurfatale.dossier import Dossier, etudier
from chaleurfatale.sensibilite import Sensibilite, analyser, charger_plages, varier

ICI = pathlib.Path(__file__).resolve().parent
CAS = ICI.parent / "cas" / "laiterie_du_val"
SORTIE = ICI / "donnees.js"

# Les trois données les plus influentes du cas, avec cinq positions chacune, bouts de plage compris (plages.csv).
REGLAGES = {"H50": [51.4, 57.85, 64.3, 70.75, 77.2], "H33": [0.35, 0.425, 0.5, 0.575, 0.65], "H40": [30, 35, 40, 45, 50]}
SENSIBLES = ["H50", "H33", "H40", "H44", "H32"]


def rassembler(d: Dossier, s: Sensibilite) -> dict:
    s1 = next(x for x in d.resultats if x.id == "S1")
    par_id = {v.plage.id: v for v in s.variations}
    plages = charger_plages(CAS / d.site.meta.plages, d.registre, {g.h for _, g in d.site.grandeurs()})
    reseau, chaude = d.registre["H41"].valeur_lue(), d.registre["H47"].valeur_lue()
    paliers = [reseau, s1["etage2.T_entree"].v, s1["etage2.T_sortie"].v, chaude]

    def essai(valeurs: tuple) -> list[int]:
        x = varier(d, plages, dict(zip(REGLAGES, valeurs))).economie.totaux
        return [round(x[k].v) for k in ("economie", "gaz_evite", "co2_evite", "prime")]

    return {
        "source": d.inventaire.source("groupe_froid.condenseur").T_disponible.v,
        "etages": [{"de": paliers[n], "a": paliers[n + 1], "energie": round(s1[f"etage{n + 1}.Q"].v, 1)} for n in range(3)],
        "sensibles": {h: [round(par_id[h].effets[c].economie) for c in ("bas", "haut")] for h in SENSIBLES},
        "reglages": REGLAGES,
        "essais": [essai(v) for v in product(*REGLAGES.values())],
    }


def ecrire(d: Dossier, s: Sensibilite) -> str:
    contenu = json.dumps(rassembler(d, s), ensure_ascii=False, separators=(",", ":"))
    return f"/* Écrit par presentation/donnees.py à partir du moteur : ne pas modifier à la main. */\nwindow.DONNEES = {contenu};\n"


if __name__ == "__main__":
    dossier = etudier(CAS / "site.yaml")
    SORTIE.write_text(ecrire(dossier, analyser(dossier)), encoding="utf-8")
