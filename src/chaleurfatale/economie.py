"""Module 5 : gaz évité, électricité ajoutée, euros, CO₂ et prime CEE de chaque solution.

Les solutions sont chiffrées DANS L'ORDRE de site.conception, avec les charges de chaudière du module 3 :

    gaz évité (MWh PCI)   chaleur retirée à la vapeur / rendement de la chaudière à ce moment-là
                          économiseur : charge résiduelle x (1/rendement avant - 1/rendement après)
    économie (€/an)       gaz évité x PCS/PCI x prix du gaz (vendu en PCS) - électricité ajoutée x prix de l'électricité
    CO₂ évité (t/an)      gaz évité x facteur gaz (PCI) - électricité ajoutée x facteur électricité
    prime CEE (€)         kWh cumac / 1000 x prix du CEE ; versée UNE fois, jamais ajoutée à l'économie annuelle

L'électricité ajoutée est celle que le projet fait consommer en plus. Elle peut être plus petite que E_élec de la fiche
IND-UT-137, qui compte aussi la part d'une pompe existante : cette pompe tournait déjà, elle ne coûte rien de plus.

Non comptés, donc à ajouter avant toute décision : investissement et entretien (module 8, si l'utilisateur les saisit), part de la prime gardée par le délégataire,
petites pompes des échangeurs, perte de charge des fumées, ventilation évitée au refroidisseur, et surcoût d'une
condensation maintenue chaude si le site est en HP flottante (signalé en alerte, chiffré dans reference/).
Si un montage du module 3 est en échec, rien n'est chiffré, même les autres solutions : un total partiel serait trompeur.
"""
from __future__ import annotations

from dataclasses import dataclass, field

from .appariement import Resultat
from .cee.moteur import EvaluationCEE
from .inventaire import Inventaire
from .site import ChaineEauChaude, Economiseur, GroupeFroid, Site
from .trace import Calcul, hyp


@dataclass
class Chiffrage:
    solution: str
    gaz_evite: Calcul                 # MWh PCI/an
    elec_ajoutee: Calcul | None       # MWh/an, None si aucune n'est modélisée
    economie: Calcul                  # €/an
    co2_evite: Calcul                 # tCO2e/an
    prime: Calcul | None              # €, une seule fois ; None si aucune prime
    motif_prime: str
    details: dict[str, Calcul] = field(default_factory=dict)       # part de chaque étage

    def calculs(self) -> list[Calcul]:
        return [c for c in (self.gaz_evite, self.elec_ajoutee, self.economie, self.co2_evite, self.prime) if c] + [*self.details.values()]


@dataclass
class Economie:
    solutions: list[Chiffrage] = field(default_factory=list)
    totaux: dict[str, Calcul] = field(default_factory=dict)        # gaz_evite, part_gaz, elec_ajoutee, economie, co2_evite, prime
    alertes: list[str] = field(default_factory=list)
    refus: str | None = None                                       # raison si rien n'est chiffré

    def __getitem__(self, solution: str) -> Chiffrage:
        return next(c for c in self.solutions if c.solution == solution)


def _euros(nom: str, gaz: Calcul, elec: Calcul | None, site: Site) -> Calcul:
    e = site.energie
    v = gaz.v * e.pcs_sur_pci.v * e.prix_gaz.v
    formule, h = f"{gaz.v:.2f} x {e.pcs_sur_pci.v:g} x {e.prix_gaz.v:g}", hyp(gaz, e.pcs_sur_pci, e.prix_gaz)
    if elec:
        v -= elec.v * e.prix_electricite.v
        formule, h = formule + f" - {elec.v:.3f} x {e.prix_electricite.v:g}", hyp(h, elec, e.prix_electricite)
    return Calcul(nom, v, "€/an", formule, h)


def _co2(nom: str, gaz: Calcul, elec: Calcul | None, site: Site) -> Calcul:
    e = site.energie                                               # kg/kWh = t/MWh
    v, formule, h = gaz.v * e.co2_gaz.v, f"{gaz.v:.2f} x {e.co2_gaz.v:g}", hyp(gaz, e.co2_gaz)
    if elec:
        v -= elec.v * e.co2_electricite.v
        formule, h = formule + f" - {elec.v:.3f} x {e.co2_electricite.v:g}", hyp(h, elec, e.co2_electricite)
    return Calcul(nom, v, "tCO2e/an", formule, h)


def _somme(nom: str, calculs: list[Calcul], unite: str) -> Calcul:
    return Calcul(nom, sum(c.v for c in calculs), unite, " + ".join(f"{c.v:.2f}" for c in calculs) or "0", hyp(*calculs))


def _prime(sol, ev: EvaluationCEE | None, site: Site) -> tuple[Calcul | None, str]:
    if ev is None:
        return None, "aucune fiche CEE visée"
    if ev.kWh_cumac is None:
        return None, f"{ev.fiche} {ev.verdict}"
    p = site.energie.prix_cee
    return Calcul(f"{sol.id} prime CEE, versée une fois", ev.kWh_cumac.v / 1000 * p.v, "€",
                  f"{ev.kWh_cumac.v:.0f} / 1000 x {p.v:g}", hyp(ev.kWh_cumac, p)), f"{ev.fiche} {ev.verdict}"


def chiffrer(site: Site, inv: Inventaire, resultats: list[Resultat], evaluations: list[EvaluationCEE]) -> Economie:
    eco = Economie()
    echecs = [r.id for r in resultats if not r.ok]
    if echecs:
        eco.refus = f"rien n'est chiffré tant que des contrôles du module 3 sont en échec : {', '.join(echecs)}"
        return eco
    par_id, evs = {r.id: r for r in resultats}, {e.solution: e for e in evaluations}
    rendement = {c: site.equipement(c).rendement_pci for c in inv.chaudieres}

    for sol in site.conception:
        r, details, elec = par_id[sol.id], {}, None
        if isinstance(sol, Economiseur):
            gaz = r["gaz_evite"]
            rendement[sol.chaudiere] = sol.rendement_apres         # les solutions suivantes profitent du nouveau rendement
        else:
            ch = sol.chaudiere if isinstance(sol, ChaineEauChaude) else next(b for b in site.besoins if b.id == sol.besoin).chaudiere
            eta = rendement[ch]

            def en_gaz(nom: str, Q: Calcul) -> Calcul:
                return Calcul(nom, Q.v / eta.v, "MWh PCI/an", f"{Q.v:.2f} / {eta.v:g}", hyp(Q, eta, "H56"))
            gaz = en_gaz(f"{sol.id} gaz évité", r["Q_remplace_vapeur"])
            if isinstance(sol, ChaineEauChaude):
                elecs = []
                for k, e in enumerate(sol.etages, start=1):
                    if e.type == "finition_vapeur":
                        continue
                    el = r.calculs.get(f"etage{k}.E_elec_ajoutee")
                    elecs += [el] if el else []
                    nom = f"{sol.id} dont étage {k} ({'PAC' if el else 'échangeur direct'})"
                    details[f"etage{k}.economie"] = _euros(f"{nom}, économie", en_gaz(nom, r[f"etage{k}.Q"]), el, site)
                elec = _somme(f"{sol.id} électricité ajoutée", elecs, "MWh/an") if elecs else None
        prime, motif = _prime(sol, evs.get(sol.id), site)
        c = Chiffrage(sol.id, gaz, elec, _euros(f"{sol.id} économie annuelle", gaz, elec, site),
                      _co2(f"{sol.id} CO₂ évité", gaz, elec, site), prime, motif, details)
        eco.solutions.append(c)
        if isinstance(sol, ChaineEauChaude):
            eq = site.equipement(inv.source(sol.source).equipement)
            if isinstance(eq, GroupeFroid):
                eco.alertes.append(f"{sol.id} suppose que le groupe froid condense déjà à {eq.T_condensation.v:g} °C [{eq.T_condensation.h}]. "
                                   "Si le site est en HP flottante, déduire le surcoût électrique du groupe froid")
        for x in (c.economie, *details.values()):
            if x.v < 0:
                eco.alertes.append(f"{x.nom} négative : l'électricité coûte plus que le gaz évité")
        if c.co2_evite.v < 0:
            eco.alertes.append(f"{sol.id} augmente les émissions de CO₂")

    for ev in evaluations:
        if ev.verdict == "non modélisée":
            eco.alertes.append(f"total des primes incomplet : {ev.fiche} ({ev.solution}) n'est pas modélisée")

    s = eco.solutions
    t = eco.totaux
    t["gaz_evite"] = _somme("total gaz évité", [c.gaz_evite for c in s], "MWh PCI/an")
    avant = _somme("gaz avant projet", [c.gaz_pci_an for c in inv.chaudieres.values()], "MWh PCI/an")
    if avant.v:
        t["part_gaz"] = Calcul("total part du gaz évité", 100 * t["gaz_evite"].v / avant.v, "%",
                               f"100 x {t['gaz_evite'].v:.2f} / {avant.v:.2f}", hyp(t["gaz_evite"], avant))
    t["elec_ajoutee"] = _somme("total électricité ajoutée", [c.elec_ajoutee for c in s if c.elec_ajoutee], "MWh/an")
    t["economie"] = _somme("total économie annuelle", [c.economie for c in s], "€/an")
    t["co2_evite"] = _somme("total CO₂ évité", [c.co2_evite for c in s], "tCO2e/an")
    t["prime"] = _somme("total primes CEE, sous réserve, versées une fois", [c.prime for c in s if c.prime], "€")
    return eco
