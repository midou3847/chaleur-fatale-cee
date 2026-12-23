"""Écrit donnees.js : tous les chiffres des graphiques de la page viennent du moteur, aucun n'est recopié à la main.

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


def _solution(d: Dossier, id_: str) -> dict:
    c = d.economie[id_]
    ev = next(e for e in d.evaluations if e.solution == id_)
    return {"gaz": round(c.gaz_evite.v, 1), "economie": round(c.economie.v), "co2": round(c.co2_evite.v, 1),
            "prime": round(c.prime.v) if c.prime else 0, "fiche": ev.fiche, "verdict": ev.verdict}


def rassembler(d: Dossier, s: Sensibilite) -> dict:
    r = {x.id: x for x in d.resultats}
    s1, s2, inv, t = r["S1"], r["S2"], d.inventaire, d.economie.totaux
    heures = inv.calendrier.heures_production.v
    froid, air = inv.source("groupe_froid.condenseur"), inv.source("compresseur_air.huile")
    chaudiere = inv.besoin("appoint_chaudiere")
    par_id = {v.plage.id: v for v in s.variations}
    bas, haut = s.fourchette("economie")
    plages = charger_plages(CAS / d.site.meta.plages, d.registre, {g.h for _, g in d.site.grandeurs()})

    def essai(valeurs: tuple) -> list[int]:
        x = varier(d, plages, dict(zip(REGLAGES, valeurs))).economie.totaux
        return [round(x[k].v) for k in ("economie", "gaz_evite", "co2_evite", "prime")]

    return {
        "version": d.site.meta.version,
        "rejets": {
            "froid": {"T": froid.T_disponible.v, "energie": round(froid.energie_an.v),
                      "repris": round(s1["etage1.Q"].v + s1["etage2.P_evaporateur"].v * heures / 1000)},
            "air": {"T": air.T_disponible.v, "energie": round(air.energie_an.v), "repris": round(s2["Q_remplace_vapeur"].v)},
            "fumees": {"T": d.registre["H32"].valeur_lue(), "sortie": d.registre["H59"].valeur_lue()},
        },
        "appoint": {"entree": chaudiere.T_entree.v, "cible": chaudiere.T_cible.v, "energie": round(s2["Q_remplace_vapeur"].v)},
        "etages": [{"de": a, "a": b, "energie": round(s1[f"etage{n}.Q"].v, 1)}
                   for n, a, b in ((1, d.registre["H41"].valeur_lue(), s1["etage2.T_entree"].v), (2, s1["etage2.T_entree"].v, s1["etage2.T_sortie"].v),
                                   (3, s1["etage2.T_sortie"].v, d.registre["H47"].valeur_lue()))],
        "charge": [round(x) for x in (s1["E_utile_chaudiere_apres"].v + s1["Q_remplace_vapeur"].v,
                                      s1["E_utile_chaudiere_apres"].v, s2["E_utile_chaudiere_apres"].v)],
        "controles": [
            {"nom": "Eau en sortie d’échangeur", "valeur": s1["etage2.T_entree"].v, "limite": froid.T_disponible.v - d.registre["H61"].valeur_lue(), "u": "°C"},
            {"nom": "Puissance prise au compresseur", "valeur": round(s2["P_couverte"].v, 1), "limite": round(air.puissance["production"].v, 1), "u": "kW"},
            {"nom": "Puissance prise au groupe froid", "valeur": round((s1["etage1.Q"].v * 1000 / heures) + s1["etage2.P_evaporateur"].v), "limite": round(froid.puissance["production"].v), "u": "kW"},
            {"nom": "Débit pris par la PAC sur la boucle", "valeur": round(s1["etage2.debit_evaporateur"].v), "limite": round(s1["etage2.debit_boucle"].v), "u": "m³/h"},
        ],
        "gaz_total": round(t["gaz_evite"].v / t["part_gaz"].v * 100),
        "solutions": {i: _solution(d, i) for i in ("S1", "S2", "S3")},
        "total": {"gaz": round(t["gaz_evite"].v, 1), "economie": round(t["economie"].v), "co2": round(t["co2_evite"].v, 1), "prime": round(t["prime"].v)},
        "fourchette": [round(t["economie"].v - bas), round(t["economie"].v + haut)],
        "pire": round(s.extremes[0]),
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
