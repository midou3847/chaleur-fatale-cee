"""Module 4 : éligibilité aux fiches CEE et calcul des kWh cumac.

Pour chaque solution qui vise une fiche :
  1. la fiche est-elle applicable à la date d'engagement (meta.date_projet) ? Sinon refus, sans calcul de kWh cumac ;
  2. chaque condition reçoit un statut : ok, refus, ou à justifier (ce que le moteur ne peut pas vérifier :
     pose par un professionnel, étude signée, instrumentation...) ;
  3. les kWh cumac sont calculés si aucune condition n'est refusée. Le verdict reste « sous réserve »
     tant qu'il y a des points à justifier : un pré-diagnostic ne remplace pas le dossier CEE.
Les seuils, forfaits et coefficients viennent des YAML de fiches/, jamais du code.

IND-UT-137   kWh cumac = 10,986 x (Q - E_élec) ; COP = Q / E_élec ≥ table(ΔT, T sortie condenseur)
IND-UT-103   kWh cumac = forfait(usage, mode, zone) x min(P échangeur, P électrique du compresseur)
             P est la puissance PLAQUÉE de l'échangeur, pas la puissance réellement couverte du module 3.
IND-UT-104   kWh cumac = forfait(mode) x P utile nominale (fiche abrogée au 29/10/2026)
"""
from __future__ import annotations

import math
from dataclasses import dataclass, field
from pathlib import Path
from typing import Literal

from ..appariement import Resultat
from ..inventaire import Inventaire
from ..site import ChaineEauChaude, Economiseur, EchangeurRecuperation, EtagePAC, Site
from ..trace import Calcul, hyp
from .fiches import DOSSIER_FICHES, Fiche, charger_fiche

Statut = Literal["ok", "refus", "a_justifier"]


@dataclass(frozen=True)
class Condition:
    nom: str
    statut: Statut
    detail: str


@dataclass
class EvaluationCEE:
    solution: str
    fiche: str
    version: str
    conditions: list[Condition] = field(default_factory=list)
    alertes: list[str] = field(default_factory=list)
    calculs: dict[str, Calcul] = field(default_factory=dict)
    kWh_cumac: Calcul | None = None

    @property
    def verdict(self) -> str:
        statuts = {c.statut for c in self.conditions}
        if "refus" in statuts:
            return "refusée"
        return "éligible sous réserve" if "a_justifier" in statuts else "éligible"

    def juger(self, nom: str, ok: bool, detail: str) -> None:
        self.conditions.append(Condition(nom, "ok" if ok else "refus", detail))

    def a_justifier(self, nom: str, detail: str) -> None:
        self.conditions.append(Condition(nom, "a_justifier", detail))


def cop_minimal(fiche: Fiche, dT_K: float, T_sortie: float) -> float:
    """COP minimal du tableau. ΔT non entier : arrondi vers le bas, donc vers le seuil le plus sévère."""
    table = fiche.donnees["table_cop_min"]
    # le petit terme évite qu'une erreur d'arrondi machine (39,999999) change de ligne
    ligne = min(max(math.floor(dT_K + 1e-9), min(table)), max(table))
    return table[ligne][0 if T_sortie <= 100 else 1]


def _seuil(fiche: Fiche, id_: str) -> float:
    return next(c["valeur"] for c in fiche.donnees["conditions"] if c["id"] == id_)


def _prg(texte: str) -> float:
    """« <1 » se lit comme sa borne haute, 1."""
    return float(texte.strip().lstrip("<≤ "))


# ---------------------------------------------------------------- IND-UT-137

def _ind_ut_137(ev: EvaluationCEE, f: Fiche, sol: ChaineEauChaude, r: Resultat, site: Site, inv: Inventaire) -> Calcul | None:
    etages = [(k, e) for k, e in enumerate(sol.etages, start=1) if isinstance(e, EtagePAC)]
    if len(etages) != 1:
        ev.juger("système de PAC", False, f"{len(etages)} étage(s) PAC : seul un système à une PAC est modélisé "
                 "(en série, Q serait la sortie de la dernière PAC)")
        return None
    k, e = etages[0]
    g = lambda cle: r[f"etage{k}.{cle}"]                                    # noqa: E731
    src = inv.source(sol.source)
    T, Q, E, cop = g("T_source"), g("Q"), g("E_elec"), g("COP_systeme")

    if src.nature == "condenseur_froid":
        ev.juger("nature de la source", True, "eau produite au condenseur d'un groupe frigorifique (exemple cité par la fiche)")
    else:
        ev.a_justifier("nature de la source", f"« {src.nature} » : à justifier comme chaleur fatale")
    seuil = _seuil(f, "puissance_chaud_max")
    ev.juger("puissance chaud", g("P_moyenne").v <= seuil, f"{g('P_moyenne').v:.0f} kW en moyenne ≤ {seuil:g} kW")
    jours = inv.calendrier.jours_production.v
    n = _seuil(f, "temperature_source_25C")
    ev.juger("source ≥ 25 °C", T.v >= 25 and jours >= n, f"{T.v:g} °C pendant au moins {jours:g} jours de production (minimum {n:g})")
    m = _seuil(f, "temperature_source_moyenne")
    ev.juger("source, moyenne annuelle", T.v > m, f"{T.v:g} °C > {m:g} °C, boucle régulée à température fixe [{' '.join(sorted(T.hypotheses))}]")
    prg, pmax = r.donnees[f"etage{k}.PRG"], _seuil(f, "prg_fluide")
    ev.juger("PRG du fluide", _prg(prg) < pmax, f"{r.donnees[f'etage{k}.fluide']} : PRG {prg} < {pmax:g}")

    tec = g("T_entree_condenseur")
    ev.juger("condition II.3 j", tec.v > T.v, f"entrée condenseur {tec.v:.1f} °C > chaleur fatale {T.v:g} °C (marge {tec.v - T.v:.1f} K)")
    ev.a_justifier("condition II.3 j, en permanence", "à tenir aussi au démarrage et ballon froid ; recirculation à faire valider")

    dT, Ts = g("dT"), g("T_sortie")
    mini = cop_minimal(f, dT.v, Ts.v)
    ev.calculs["COP_min"] = Calcul(f"{sol.id} COP minimal", mini, "-", f"table({dT.v:g} K, {Ts.v:g} °C)", hyp(dT, Ts))
    ev.juger("COP annuel", cop.v >= mini, f"{cop.v:.2f} ≥ {mini:g} (marge {cop.v / mini - 1:+.1%})")
    h = inv.calendrier.heures_production
    marge_aux = ev.calculs["marge_auxiliaires"] = Calcul(
        f"{sol.id} auxiliaires supplémentaires possibles avant le seuil", (Q.v / mini - E.v) * 1000 / h.v, "kW",
        f"({Q.v:.2f} / {mini:g} - {E.v:.3f}) x 1000 / {h.v:g}", hyp(Q, E, h, ev.calculs["COP_min"]))
    E_comp_max = Q.v / mini - g("E_aux").v
    if E_comp_max > 0:
        ev.calculs["rendement_min"] = Calcul(
            f"{sol.id} rendement de Carnot minimal", Q.v / E_comp_max / g("COP_carnot").v, "-",
            f"{Q.v:.2f} / ({Q.v:.2f} / {mini:g} - {g('E_aux').v:.3f}) / {g('COP_carnot').v:.3f}",
            hyp(Q, g("E_aux"), g("COP_carnot"), ev.calculs["COP_min"]))
    cle = f"etage{k}.COP_si_pompe_comptee"
    if cle in r.calculs and e.raccordement_source == "decouple":
        c2 = r[cle].v
        ev.a_justifier("pompe existante de la boucle", f"exclue grâce au découplage ; comptée au prorata, COP {c2:.2f} : "
                       + ("toujours au-dessus" if c2 >= mini else "EN DESSOUS") + f" du minimum {mini:g}"
                       + f" ; au plus {marge_aux.v:.2f} kW d'auxiliaires en plus")

    ev.a_justifier("points de fonctionnement", "5 à 10 points demandés, un seul modélisé [H57]")
    ev.a_justifier("étude de dimensionnement", "préalable aux travaux, datée et signée")
    ev.a_justifier("instrumentation", "électricité, chaleur au condenseur et à l'évaporateur ; mesures conservées 6 ans")
    ev.a_justifier("pose", "par un professionnel")
    ev.a_justifier("fraction de chaleur fatale", "ni déjà récupérée, ni déjà valorisée en CEE")

    c = f.donnees["formule"]["coefficient"]
    return Calcul(f"{sol.id} kWh cumac {f.id}", c * (Q.v - E.v) * 1000, "kWh cumac",
                  f"{c:g} x ({Q.v:.3f} - {E.v:.3f}) x 1000", hyp(Q, E))


# ---------------------------------------------------------------- IND-UT-103

def _ind_ut_103(ev: EvaluationCEE, f: Fiche, sol: EchangeurRecuperation, r: Resultat, site: Site, inv: Inventaire) -> Calcul | None:
    src = inv.source(sol.source)
    if src.nature != "huile_compresseur":
        ev.juger("nature de la source", False, f"« {src.nature} » : la fiche ne vise que les compresseurs d'air")
        return None
    ev.juger("nature de la source", True, "compresseur d'air")
    comp = site.equipement(src.equipement).P_electrique
    P = min(sol.P_echangeur.v, comp.v)
    ev.calculs["P_retenue"] = Calcul(f"{sol.id} puissance retenue", P, "kW", f"min({sol.P_echangeur.v:g}, {comp.v:g})", hyp(sol.P_echangeur, comp))
    if sol.P_echangeur.v > comp.v:
        ev.alertes.append(f"attestation partie A non conforme : échangeur {sol.P_echangeur.v:g} kW > compresseur {comp.v:g} kW ; P plafonnée")
    mode, zone = site.calendrier.mode_cee, site.meta.zone_climatique_cee
    forfaits = f.donnees["formule"]["forfaits_kWh_cumac_par_kW"]
    chauffage = forfaits["chauffage_ou_ecs"][mode]
    if zone.v not in chauffage:
        ev.juger("zone climatique", False, f"« {zone.v} » n'est pas une zone de la fiche ({', '.join(chauffage)})")
        return None
    procede = sol.usage_cee == "procede_industriel"
    forfait = forfaits["procede_industriel"][mode] if procede else chauffage[zone.v]
    if procede:
        ev.a_justifier("usage procédé", f"classé en chauffage ou ECS, on tomberait à {chauffage[zone.v] * P / 1000:.0f} MWh cumac")
    ev.a_justifier("pose", "par un professionnel")
    ev.a_justifier("puissance de l'échangeur", "sur la preuve de réalisation, la plaque ou la note de dimensionnement")
    # le mode 2x8h vient des horaires du site (H03)
    return Calcul(f"{sol.id} kWh cumac {f.id}", forfait * P, "kWh cumac", f"{forfait:g} x {P:g}",
                  hyp(ev.calculs["P_retenue"], "H03", *(() if procede else (zone,))))


# ---------------------------------------------------------------- IND-UT-104 (abrogée)

def _ind_ut_104(ev: EvaluationCEE, f: Fiche, sol: Economiseur, r: Resultat, site: Site, inv: Inventaire) -> Calcul | None:
    ch = site.equipement(sol.chaudiere)
    admis = next(c["valeur"] for c in f.donnees["conditions"] if c["id"] == "combustible")
    ev.juger("combustible", ch.combustible in admis, ch.combustible)
    pn, pmax = ch.P_utile.v / ch.rendement_pci.v, _seuil(f, "puissance_nominale_max")
    ev.juger("puissance nominale", pn < pmax, f"{pn:.0f} kW PCI < {pmax:g} kW")
    ev.a_justifier("transition après abrogation", f.donnees["abrogation"]["transition"])
    ev.a_justifier("pose", "par un professionnel")
    forfait = f.donnees["formule"]["forfaits_kWh_cumac_par_kW"][site.calendrier.mode_cee]
    return Calcul(f"{sol.id} kWh cumac {f.id}", forfait * ch.P_utile.v, "kWh cumac", f"{forfait:g} x {ch.P_utile.v:g}", hyp(ch.P_utile, "H03"))


_CALCULS = {"IND-UT-137": (ChaineEauChaude, _ind_ut_137), "IND-UT-103": (EchangeurRecuperation, _ind_ut_103),
            "IND-UT-104": (Economiseur, _ind_ut_104)}


# ---------------------------------------------------------------- évaluation

def evaluer(site: Site, inv: Inventaire, resultats: list[Resultat], dossier: Path = DOSSIER_FICHES) -> list[EvaluationCEE]:
    """Une évaluation par solution qui vise une fiche. Lève FicheInconnue si la fiche n'a pas de YAML."""
    par_id = {r.id: r for r in resultats}
    bilan_ok = par_id["bilan"].ok
    sorties: list[EvaluationCEE] = []
    fiches: dict[str, Fiche] = {}
    for sol in site.conception:
        if sol.fiche_cee is None:
            continue
        f = fiches[sol.fiche_cee] = charger_fiche(sol.fiche_cee, dossier)
        ev = EvaluationCEE(sol.id, f.id, f.version)
        sorties.append(ev)
        ok, raison = f.applicabilite(site.meta.date_projet)
        ev.juger("fiche applicable", ok, raison)
        if not ok:
            continue
        vu = f.derniere_consultation
        if vu and site.meta.date_projet > vu:
            ev.alertes.append(f"statut de la fiche vérifié le {vu:%d/%m/%Y} : à revérifier au Journal officiel avant l'engagement")
        r = par_id[sol.id]
        ev.juger("montage physiquement valide", r.ok and bilan_ok, "contrôles du module 3" if r.ok and bilan_ok else "voir les échecs du module 3")
        type_attendu, calcul = _CALCULS.get(f.id, (None, None))
        if calcul is None or not isinstance(sol, type_attendu):
            ev.juger("fiche adaptée à la solution", False, f"{f.id} n'est pas modélisée pour une solution « {sol.type} »")
            continue
        kwh = calcul(ev, f, sol, r, site, inv)
        if ev.verdict != "refusée":
            ev.kWh_cumac = kwh
    _cumuls(site, sorties, fiches)
    return sorties


def _cumuls(site: Site, evs: list[EvaluationCEE], fiches: dict[str, Fiche]) -> None:
    """Non-cumul entre fiches retenues. Portée « meme_source » : à justifier (fractions distinctes) ;
    portée « toute_source » : refus des deux, l'ingénieur doit choisir."""
    source = {s.id: getattr(s, "source", None) for s in site.conception}
    retenues = [e for e in evs if e.kWh_cumac is not None]
    for i, a in enumerate(retenues):
        for b in retenues[i + 1:]:
            portees = {c["portee"] for x, y in ((a, b), (b, a))
                       for c in fiches[x.fiche].donnees["champ_application"].get("non_cumulable", [])
                       if y.fiche in c.get("fiches", [])}
            for e, autre in ((a, b), (b, a)):
                if "toute_source" in portees:
                    e.juger("non-cumul", False, f"{e.fiche} non cumulable avec {autre.fiche} ({autre.solution}) : choisir l'une des deux")
                    e.kWh_cumac = None
                elif "meme_source" in portees and source[a.solution] == source[b.solution]:
                    e.a_justifier("non-cumul", f"même source que {autre.solution} ({autre.fiche}) : prouver que les fractions sont distinctes")
