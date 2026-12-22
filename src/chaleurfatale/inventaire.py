"""Module 2 : inventaire des sources de chaleur fatale et des besoins de chaleur, état initial du site.

Entrée : un Site validé par le module 1. Sortie : des Calcul tracés (formule + hypothèses Hxx).
Ce module ne choisit rien : il dit ce qui est disponible, à quelle température, quand ; et ce qui est demandé.

Formules
  Calendrier     jours = (52 - semaines de fermeture) x jours par semaine - jours fériés
                 heures de production = jours x heures par jour ; hors production = 8 760 - production
  Groupe froid   P_condenseur = P_froid x charge x (1 + 1/EER)        (chaleur rejetée = froid + électricité)
  Compresseur    P_récupérable = P_électrique x charge x part récupérable   (en production seulement)
  Fumées         température seule : le potentiel dépend de la température de sortie visée (module 3)
  Eau chaude     E = V x rho x cp x (T_cible - T_entrée) x jours ; P moyenne = E / heures de production
  Chaudière      P_utile moyenne = P_utile x charge ; débit vapeur = P_utile moy / (h_vapeur - h_eau)
                 appoint = (1 - retour condensats) x débit vapeur   (eau de densité 1 : t/h = m3/h)
                 gaz PCI = E_utile / rendement PCI
"""
from __future__ import annotations

from dataclasses import dataclass, field
from typing import Iterator, Literal

from .site import BesoinAppointChaudiere, BesoinEauChaude, ChaudiereVapeur, CompresseurAir, GroupeFroid, Site
from .thermo.eau import CP_KWH_M3_K, energie_eau_kWh, puissance_eau_kW
from .trace import Calcul, hyp

HEURES_AN = 8760
Periode = Literal["production", "hors_production"]


@dataclass(frozen=True)
class Calendrier:
    jours_production: Calcul
    heures_production: Calcul
    heures_hors_production: Calcul


@dataclass(frozen=True)
class Source:
    id: str
    nature: Literal["condenseur_froid", "huile_compresseur", "fumees"]
    equipement: str
    T_disponible: Calcul                          # température à laquelle la chaleur est disponible
    puissance: dict[Periode, Calcul] = field(default_factory=dict)   # vide : potentiel évalué au module 3
    energie_an: Calcul | None = None


@dataclass(frozen=True)
class Besoin:
    id: str
    T_entree: Calcul
    T_cible: Calcul
    puissance_production: Calcul                  # puissance moyenne pendant la production
    energie_an: Calcul
    periode: Periode = "production"


@dataclass(frozen=True)
class EtatChaudiere:
    id: str
    P_utile_moyenne: Calcul
    energie_utile_an: Calcul
    gaz_pci_an: Calcul
    debit_vapeur: Calcul
    debit_appoint: Calcul


@dataclass(frozen=True)
class Inventaire:
    calendrier: Calendrier
    sources: list[Source]
    besoins: list[Besoin]
    chaudieres: dict[str, EtatChaudiere]

    def source(self, id_: str) -> Source:
        return next(s for s in self.sources if s.id == id_)

    def besoin(self, id_: str) -> Besoin:
        return next(b for b in self.besoins if b.id == id_)

    def calculs(self) -> Iterator[Calcul]:
        """Tous les calculs, dans l'ordre de la note."""
        c = self.calendrier
        yield from (c.jours_production, c.heures_production, c.heures_hors_production)
        for s in self.sources:
            yield s.T_disponible
            yield from s.puissance.values()
            if s.energie_an:
                yield s.energie_an
        for ch in self.chaudieres.values():
            yield from (ch.P_utile_moyenne, ch.energie_utile_an, ch.gaz_pci_an, ch.debit_vapeur, ch.debit_appoint)
        for b in self.besoins:                       # celui des deux qui sert à calculer l'autre passe en premier
            yield from sorted((b.energie_an, b.puissance_production), key=lambda c: len(c.hypotheses))


def _donnee(nom, g, u=None) -> Calcul:
    """Une grandeur d'entrée reprise telle quelle dans la note."""
    return Calcul(nom, g.v, u or g.u, "donnée", hyp(g))


def _calendrier(site: Site) -> Calendrier:
    c = site.calendrier
    j = (52 - c.semaines_fermeture.v) * c.jours_par_semaine.v - c.jours_feries.v
    jours = Calcul("jours de production", j, "j/an",
                   f"(52 - {c.semaines_fermeture.v:g}) x {c.jours_par_semaine.v:g} - {c.jours_feries.v:g}",
                   hyp(c.semaines_fermeture, c.jours_par_semaine, c.jours_feries))
    hp = Calcul("heures de production", j * c.heures_par_jour.v, "h/an",
                f"{j:g} x {c.heures_par_jour.v:g}", hyp(jours, c.heures_par_jour))
    hh = Calcul("heures hors production", HEURES_AN - hp.v, "h/an", f"{HEURES_AN} - {hp.v:g}", hyp(hp))
    return Calendrier(jours, hp, hh)


def _source_froid(e: GroupeFroid, cal: Calendrier) -> Source:
    def p(charge, periode):
        v = e.P_froid.v * charge.v * (1 + 1 / e.EER.v)
        return Calcul(f"P condenseur {e.id} ({periode})", v, "kW",
                      f"{e.P_froid.v:g} x {charge.v:g} x (1 + 1/{e.EER.v:g})", hyp(e.P_froid, charge, e.EER))
    pp, ph = p(e.charge_production, "production"), p(e.charge_hors_production, "hors production")
    E = Calcul(f"E condenseur {e.id}", (pp.v * cal.heures_production.v + ph.v * cal.heures_hors_production.v) / 1000,
               "MWh/an", f"({pp.v:.1f} x {cal.heures_production.v:g} + {ph.v:.1f} x {cal.heures_hors_production.v:g}) / 1000",
               hyp(pp, ph, cal.heures_production))
    return Source(f"{e.id}.condenseur", "condenseur_froid", e.id,
                  _donnee(f"T disponible {e.id}", e.T_boucle_aller),
                  {"production": pp, "hors_production": ph}, E)


def _source_compresseur(e: CompresseurAir, cal: Calendrier) -> Source:
    v = e.P_electrique.v * e.charge.v * e.part_recuperable.v
    pp = Calcul(f"P récupérable {e.id}", v, "kW", f"{e.P_electrique.v:g} x {e.charge.v:g} x {e.part_recuperable.v:g}",
                hyp(e.P_electrique, e.charge, e.part_recuperable))
    E = Calcul(f"E récupérable {e.id}", v * cal.heures_production.v / 1000, "MWh/an",
               f"{v:.2f} x {cal.heures_production.v:g} / 1000", hyp(pp, cal.heures_production))
    return Source(f"{e.id}.huile", "huile_compresseur", e.id,
                  _donnee(f"T disponible {e.id}", e.T_eau_recuperee), {"production": pp}, E)


def _chaudiere(e: ChaudiereVapeur, cal: Calendrier) -> tuple[Source, EtatChaudiere]:
    if e.marche_hors_production:
        raise NotImplementedError("chaudière en marche hors production : non modélisé")
    pu = e.P_utile.v * e.charge_production.v
    P = Calcul(f"P utile moyenne {e.id}", pu, "kW", f"{e.P_utile.v:g} x {e.charge_production.v:g}",
               hyp(e.P_utile, e.charge_production))
    Eu = Calcul(f"E utile {e.id}", pu * cal.heures_production.v / 1000, "MWh/an",
                f"{pu:g} x {cal.heures_production.v:g} / 1000", hyp(P, cal.heures_production))
    gaz = Calcul(f"gaz PCI {e.id}", Eu.v / e.rendement_pci.v, "MWh PCI/an", f"{Eu.v:.1f} / {e.rendement_pci.v:g}",
                 hyp(Eu, e.rendement_pci))
    dv = pu / (e.h_vapeur.v - e.h_eau_bache.v) * 3.6           # kW / (kJ/kg) = kg/s ; x 3,6 -> t/h
    vap = Calcul(f"débit vapeur {e.id}", dv, "t/h", f"{pu:g} / ({e.h_vapeur.v:g} - {e.h_eau_bache.v:g}) x 3.6",
                 hyp(P, e.h_vapeur, e.h_eau_bache))
    app = Calcul(f"débit appoint {e.id}", (1 - e.retour_condensats.v / 100) * dv, "m3/h",
                 f"(1 - {e.retour_condensats.v:g} %) x {dv:.3f}", hyp(vap, e.retour_condensats))
    fumees = Source(f"{e.id}.fumees", "fumees", e.id, _donnee(f"T fumées {e.id}", e.T_fumees))
    return fumees, EtatChaudiere(e.id, P, Eu, gaz, vap, app)


def _besoin_eau(b: BesoinEauChaude, cal: Calendrier) -> Besoin:
    dT = b.T_cible.v - b.T_entree.v
    E = Calcul(f"E besoin {b.id}", energie_eau_kWh(b.volume.v, dT) * cal.jours_production.v / 1000, "MWh/an",
               f"{b.volume.v:g} x {CP_KWH_M3_K:.4f} x {dT:g} x {cal.jours_production.v:g} / 1000",
               hyp(b.volume, b.T_entree, b.T_cible, cal.jours_production, "H09"))
    P = Calcul(f"P moyenne {b.id}", E.v * 1000 / cal.heures_production.v, "kW",
               f"{E.v:.2f} x 1000 / {cal.heures_production.v:g}", hyp(E, cal.heures_production))
    return Besoin(b.id, _donnee(f"T entrée {b.id}", b.T_entree), _donnee(f"T cible {b.id}", b.T_cible), P, E)


def _besoin_appoint(b: BesoinAppointChaudiere, ch: EtatChaudiere, cal: Calendrier) -> Besoin:
    dT = b.T_cible.v - b.T_entree.v
    P = Calcul(f"P moyenne {b.id}", puissance_eau_kW(ch.debit_appoint.v, dT), "kW",
               f"{ch.debit_appoint.v:.3f} x {CP_KWH_M3_K:.4f} x {dT:g}", hyp(ch.debit_appoint, b.T_entree, b.T_cible, "H09"))
    E = Calcul(f"E besoin {b.id}", P.v * cal.heures_production.v / 1000, "MWh/an",
               f"{P.v:.2f} x {cal.heures_production.v:g} / 1000", hyp(P, cal.heures_production))
    return Besoin(b.id, _donnee(f"T entrée {b.id}", b.T_entree), _donnee(f"T cible {b.id}", b.T_cible), P, E)


def inventorier(site: Site) -> Inventaire:
    cal = _calendrier(site)
    sources: list[Source] = []
    chaudieres: dict[str, EtatChaudiere] = {}
    for e in site.equipements:
        if isinstance(e, GroupeFroid):
            sources.append(_source_froid(e, cal))
        elif isinstance(e, CompresseurAir):
            sources.append(_source_compresseur(e, cal))
        elif isinstance(e, ChaudiereVapeur):
            fumees, etat = _chaudiere(e, cal)
            sources.append(fumees)
            chaudieres[e.id] = etat
    besoins = [_besoin_eau(b, cal) if isinstance(b, BesoinEauChaude) else _besoin_appoint(b, chaudieres[b.chaudiere], cal)
               for b in site.besoins]
    return Inventaire(cal, sources, besoins, chaudieres)
