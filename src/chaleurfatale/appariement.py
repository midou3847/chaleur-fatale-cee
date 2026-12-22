"""Module 3 : appariement des sources et des besoins, puis vérification des montages de l'ingénieur.

1. Criblage automatique (cribler) : pour chaque couple source/besoin, le moteur regarde
     simultanéité   la source est-elle disponible pendant la période du besoin ?
     température    T max en échange direct = T source - pincement ; au-delà, il faut une PAC
     puissance      puissance de la source sur la période / puissance moyenne du besoin
   Il en déduit une piste : direct, direct puis PAC, PAC, ou incompatible. C'est une aide, pas une conception.

2. Vérification des montages (verifier) : les solutions de site.conception sont appliquées DANS L'ORDRE.
   Chaque solution réduit la charge de la chaudière avant la suivante (non-additivité) :
     S1 chaîne d'eau chaude   étages successifs ; les étages direct et PAC remplacent de la vapeur [H56]
     S2 échangeur de récup.   couvre le besoin d'appoint RECALCULÉ après S1 (appoint proportionnel à la vapeur [H48])
     S3 économiseur           s'applique à la charge résiduelle de la chaudière
   Chaque étage porte ses contrôles physiques. Un dernier résultat « bilan » vérifie ce qu'aucune solution ne
   voit seule : la somme des prélèvements sur chaque source et la charge restante de chaque chaudière.
   L'ordre des solutions est un choix de l'ingénieur : le moteur l'applique, il ne le corrige pas.
   Les conditions CEE (seuil de COP, condition j...) sont au module 4 : ce module leur fournit les grandeurs.
"""
from __future__ import annotations

from dataclasses import dataclass, field
from typing import Literal

from .inventaire import Inventaire
from .site import (ChaineEauChaude, EchangeurRecuperation, Economiseur, EtageDirect, EtageFinitionVapeur, EtagePAC,
                   GroupeFroid, Site)
from .thermo.eau import CP_KWH_M3_K, puissance_eau_kW
from .thermo.pac import cop_carnot_chaud, temperature_entree_condenseur
from .trace import Calcul, hyp

T_ROSEE_FUMEES_GAZ_C = 57.0     # point de rosée de l'eau des fumées de gaz naturel [H27]
PINCEMENT_CRIBLAGE_K = 5.0      # pincement par défaut du criblage [H61]


# ---------------------------------------------------------------- résultats

@dataclass(frozen=True)
class Controle:
    nom: str
    ok: bool
    detail: str


@dataclass
class Resultat:
    id: str
    type: str
    calculs: dict[str, Calcul] = field(default_factory=dict)
    donnees: dict[str, str] = field(default_factory=dict)          # faits non numériques (fluide, PRG...)
    controles: list[Controle] = field(default_factory=list)

    @property
    def ok(self) -> bool:
        return all(c.ok for c in self.controles)

    def controler(self, nom: str, ok: bool, detail: str) -> None:
        self.controles.append(Controle(nom, bool(ok), detail))

    def __getitem__(self, cle: str) -> Calcul:
        return self.calculs[cle]

    def ajouter(self, cle: str, c: Calcul) -> Calcul:
        self.calculs[cle] = c
        return c


@dataclass(frozen=True)
class Piste:
    source: str
    besoin: str
    verdict: Literal["direct", "direct puis PAC", "PAC", "incompatible"]
    T_max_direct: float
    part_directe: float          # part de l'énergie du besoin couvrable en direct (thermiquement)
    ratio_puissance: float       # puissance de la source / puissance moyenne du besoin
    motif: str


# ---------------------------------------------------------------- 1. criblage

def cribler(inv: Inventaire, pincement_K: float = PINCEMENT_CRIBLAGE_K) -> list[Piste]:
    pistes = []
    for s in inv.sources:
        if not s.puissance:                      # fumées : traitées par un économiseur, pas par appariement
            continue
        for b in inv.besoins:
            Ts, Te, Tc = s.T_disponible.v, b.T_entree.v, b.T_cible.v
            Tmax = Ts - pincement_K
            if b.periode not in s.puissance:
                pistes.append(Piste(s.id, b.id, "incompatible", Tmax, 0.0, 0.0,
                                    f"source absente pendant la période « {b.periode} »"))
                continue
            ratio = s.puissance[b.periode].v / b.puissance_production.v
            part = min(1.0, max(0.0, (Tmax - Te) / (Tc - Te)))
            verdict = "direct" if part >= 1 else "direct puis PAC" if part > 0 else "PAC"
            motif = f"T source {Ts:g} °C - {pincement_K:g} K = {Tmax:g} °C pour une cible de {Tc:g} °C"
            if ratio < 1:
                motif += f" ; la source ne couvre que {ratio:.0%} de la puissance moyenne"
            pistes.append(Piste(s.id, b.id, verdict, Tmax, part, ratio, motif))
    return pistes


# ---------------------------------------------------------------- 2. vérification

def _chaine(sol: ChaineEauChaude, site: Site, inv: Inventaire, charge: dict[str, Calcul], preleve: dict) -> Resultat:
    r = Resultat(sol.id, sol.type)
    cal = inv.calendrier
    source = inv.source(sol.source)
    besoins_site = [next(b for b in site.besoins if b.id == i) for i in sol.besoins]
    entrees = {b.T_entree.v for b in besoins_site}
    cibles = {b.T_cible.v for b in besoins_site}
    r.controler("besoins homogènes", len(entrees) == 1 and len(cibles) == 1,
                f"T d'entrée {sorted(entrees)} et cibles {sorted(cibles)} identiques pour tous les besoins de la chaîne")
    b0 = besoins_site[0]
    m3j = sum(b.volume.v for b in besoins_site)
    vol = Calcul(f"{sol.id} volume journalier", m3j, "m3/j", " + ".join(f"{b.volume.v:g}" for b in besoins_site),
                 hyp(*(b.volume for b in besoins_site)))
    Ts = source.T_disponible
    T_in, T_cible = b0.T_entree.v, b0.T_cible.v
    h_t = hyp(b0.T_entree)
    remplace = 0.0
    etages_utiles: list[Calcul] = []
    P_source_utilisee = 0.0

    def energie(nom, dT, *h):
        return Calcul(nom, m3j * CP_KWH_M3_K * dT * cal.jours_production.v / 1000, "MWh/an",
                      f"{m3j:g} x {CP_KWH_M3_K:.4f} x {dT:g} x {cal.jours_production.v:g} / 1000",
                      hyp(vol, cal.jours_production, "H09", *h))

    for k, e in enumerate(sol.etages, start=1):
        cle = f"etage{k}"
        if isinstance(e, EtageDirect):
            Q = r.ajouter(f"{cle}.Q", energie(f"{sol.id} étage {k} direct {T_in:g} -> {e.T_sortie.v:g} °C",
                                              e.T_sortie.v - T_in, e.T_sortie, h_t))
            P = Q.v * 1000 / cal.heures_production.v
            r.controler(f"étage {k} pincement", e.T_sortie.v <= Ts.v - e.pincement.v,
                        f"sortie {e.T_sortie.v:g} °C ≤ source {Ts.v:g} - {e.pincement.v:g} K")
            r.controler(f"étage {k} cible", e.T_sortie.v <= T_cible, f"sortie {e.T_sortie.v:g} ≤ cible {T_cible:g} °C")
            r.controler(f"étage {k} sens du transfert", e.T_sortie.v > T_in, f"sortie {e.T_sortie.v:g} > entrée {T_in:g} °C")
            P_source_utilisee += P
            remplace += Q.v
            etages_utiles.append(Q)
        elif isinstance(e, EtagePAC):
            Q = r.ajouter(f"{cle}.Q", energie(f"{sol.id} étage {k} PAC {T_in:g} -> {e.T_sortie.v:g} °C",
                                              e.T_sortie.v - T_in, e.T_sortie, h_t))
            P = r.ajouter(f"{cle}.P_moyenne", Calcul(f"{sol.id} P moyenne PAC", Q.v * 1000 / cal.heures_production.v, "kW",
                                                     f"{Q.v:.2f} x 1000 / {cal.heures_production.v:g}", hyp(Q, cal.heures_production, "H57")))
            tec = temperature_entree_condenseur(T_in, e.T_sortie.v, e.recirculation.v)
            r.ajouter(f"{cle}.T_entree_condenseur", Calcul(f"{sol.id} T entrée condenseur", tec, "°C",
                      f"({T_in:g} + {e.recirculation.v:g} x {e.T_sortie.v:g}) / (1 + {e.recirculation.v:g})",
                      hyp(e.recirculation, e.T_sortie, h_t)))
            r.ajouter(f"{cle}.T_source", Ts)
            r.ajouter(f"{cle}.T_sortie", Calcul(f"{sol.id} T sortie condenseur", e.T_sortie.v, "°C", "donnée", hyp(e.T_sortie)))
            dT = r.ajouter(f"{cle}.dT", Calcul(f"{sol.id} écart sortie condenseur - sortie évaporateur", e.T_sortie.v - e.T_sortie_source.v,
                           "K", f"{e.T_sortie.v:g} - {e.T_sortie_source.v:g}", hyp(e.T_sortie, e.T_sortie_source)))
            carnot = cop_carnot_chaud(e.T_sortie.v, e.T_sortie_source.v, e.pincement.v)
            C = r.ajouter(f"{cle}.COP_carnot", Calcul(f"{sol.id} COP de Carnot", carnot, "-",
                          f"({e.T_sortie.v:g} + {e.pincement.v:g} + 273.15) / ({dT.v:g} + 2 x {e.pincement.v:g})",
                          hyp(e.T_sortie, e.T_sortie_source, e.pincement)))
            cop = r.ajouter(f"{cle}.COP_compresseur", Calcul(f"{sol.id} COP compresseur", e.rendement_carnot.v * carnot, "-",
                            f"{e.rendement_carnot.v:g} x {carnot:.3f}", hyp(C, e.rendement_carnot)))
            Pev = r.ajouter(f"{cle}.P_evaporateur", Calcul(f"{sol.id} prélèvement à l'évaporateur", P.v * (1 - 1 / cop.v), "kW",
                            f"{P.v:.2f} x (1 - 1/{cop.v:.3f})", hyp(P, cop)))
            pompe = _pompe_existante(r, cle, sol, e, site, source, Pev)
            P_aux, f_aux, h_aux = e.auxiliaires.v, f"{e.auxiliaires.v:g}", hyp(e.auxiliaires, e.raccordement_source)
            if pompe and e.raccordement_source.v == "piquage_direct":
                P_aux, f_aux, h_aux = P_aux + pompe.v, f"({f_aux} + {pompe.v:.2f})", hyp(h_aux, pompe)
            Ea = r.ajouter(f"{cle}.E_aux", Calcul(f"{sol.id} électricité auxiliaires", P_aux * cal.heures_production.v / 1000,
                           "MWh/an", f"{f_aux} x {cal.heures_production.v:g} / 1000", hyp(h_aux, cal.heures_production, "H57")))
            E = r.ajouter(f"{cle}.E_elec", Calcul(f"{sol.id} électricité PAC", Q.v / cop.v + Ea.v, "MWh/an",
                          f"{Q.v:.2f} / {cop.v:.3f} + {Ea.v:.3f}", hyp(Q, cop, Ea)))
            # ce que le projet consomme en plus : la pompe existante, comptée par la fiche, tournait déjà
            r.ajouter(f"{cle}.E_elec_ajoutee", Calcul(f"{sol.id} électricité ajoutée par la PAC",
                      Q.v / cop.v + e.auxiliaires.v * cal.heures_production.v / 1000, "MWh/an",
                      f"{Q.v:.2f} / {cop.v:.3f} + {e.auxiliaires.v:g} x {cal.heures_production.v:g} / 1000",
                      hyp(Q, cop, e.auxiliaires, cal.heures_production, "H57")))
            r.ajouter(f"{cle}.COP_systeme", Calcul(f"{sol.id} COP système", Q.v / E.v, "-", f"{Q.v:.2f} / {E.v:.3f}", hyp(Q, E)))
            if pompe:                                # sensibilité affichée quel que soit le raccordement
                E_pr = Q.v / cop.v + (e.auxiliaires.v + pompe.v) * cal.heures_production.v / 1000
                r.ajouter(f"{cle}.COP_si_pompe_comptee", Calcul(
                    f"{sol.id} COP système si la pompe existante est comptée au prorata", Q.v / E_pr, "-",
                    f"{Q.v:.2f} / {E_pr:.3f}", hyp(Q, cop, e.auxiliaires, pompe, cal.heures_production, "H57")))
                p_tot = site.equipement(source.equipement).P_pompe_boucle
                E_tot = Q.v / cop.v + (e.auxiliaires.v + p_tot.v) * cal.heures_production.v / 1000
                r.ajouter(f"{cle}.COP_si_pompe_entiere", Calcul(
                    f"{sol.id} COP système si la pompe existante est comptée en entier", Q.v / E_tot, "-",
                    f"{Q.v:.2f} / {E_tot:.3f}", hyp(Q, cop, e.auxiliaires, p_tot, cal.heures_production, "H57")))
            r.donnees[f"{cle}.raccordement_source"] = str(e.raccordement_source.v)
            r.donnees[f"{cle}.fluide"] = str(e.fluide.v)
            r.donnees[f"{cle}.PRG"] = str(e.prg_fluide.v)                     # [H64], contrôlé au module 4
            r.controler(f"étage {k} source refroidie", e.T_sortie_source.v < Ts.v,
                        f"sortie évaporateur {e.T_sortie_source.v:g} < source {Ts.v:g} °C")
            r.controler(f"étage {k} cible", e.T_sortie.v <= T_cible, f"sortie {e.T_sortie.v:g} ≤ cible {T_cible:g} °C")
            r.controler(f"étage {k} sens du transfert", e.T_sortie.v > T_in, f"sortie {e.T_sortie.v:g} > entrée {T_in:g} °C")
            P_source_utilisee += Pev.v
            remplace += Q.v
            etages_utiles.append(Q)
        elif isinstance(e, EtageFinitionVapeur):
            r.ajouter(f"{cle}.Q", energie(f"{sol.id} étage {k} finition vapeur {T_in:g} -> {T_cible:g} °C", T_cible - T_in, b0.T_cible, h_t))
            r.controler(f"étage {k} sens du transfert", T_cible > T_in, f"cible {T_cible:g} > entrée {T_in:g} °C")
            T_in = T_cible
            continue
        T_in = e.T_sortie.v
        h_t = hyp(e.T_sortie)

    r.controler("cible atteinte", abs(T_in - T_cible) < 1e-9, f"dernier étage à {T_in:g} °C pour une cible de {T_cible:g} °C")
    # avec des étages contigus, croissants et une cible atteinte, la somme des étages égale le besoin : pas de contrôle redondant
    dispo = source.puissance["production"].v
    r.controler("source suffisante", P_source_utilisee <= dispo,
                f"prélèvement moyen {P_source_utilisee:.1f} kW ≤ {dispo:.0f} kW disponibles en production")
    r.ajouter("Q_remplace_vapeur", Calcul(f"{sol.id} chaleur retirée à la vapeur", remplace, "MWh/an",
                                          " + ".join(f"{q.v:.2f}" for q in etages_utiles) or "0", hyp(*etages_utiles, "H56")))
    preleve.setdefault(sol.source, []).append((sol.id, P_source_utilisee))
    _reduire(charge, sol.chaudiere, r["Q_remplace_vapeur"], sol.id)
    r.ajouter("E_utile_chaudiere_apres", charge[sol.chaudiere])
    return r


def _pompe_existante(r: Resultat, cle: str, sol: ChaineEauChaude, e: EtagePAC, site: Site, source, Pev: Calcul) -> Calcul | None:
    """Part de la pompe existante de la boucle qui revient à l'évaporateur, au prorata des débits.

    q = P / (rho.cp x dT), pour l'évaporateur et pour la boucle du condenseur en production.
    Renvoie None si la source n'est pas un groupe froid (pas de pompe de boucle décrite).
    """
    eq = site.equipement(source.equipement)
    if not isinstance(eq, GroupeFroid) or e.T_sortie_source.v >= eq.T_boucle_aller.v:
        return None                                  # le second cas échoue déjà au contrôle « source refroidie »
    P_cond = source.puissance["production"]
    dTe, dTb = eq.T_boucle_aller.v - e.T_sortie_source.v, eq.T_boucle_aller.v - eq.T_boucle_retour.v
    qe = r.ajouter(f"{cle}.debit_evaporateur", Calcul(f"{sol.id} débit à l'évaporateur", Pev.v / (CP_KWH_M3_K * dTe), "m3/h",
                   f"{Pev.v:.2f} / ({CP_KWH_M3_K:.4f} x {dTe:g})", hyp(Pev, eq.T_boucle_aller, e.T_sortie_source, "H09")))
    qb = r.ajouter(f"{cle}.debit_boucle", Calcul(f"{sol.id} débit de la boucle du condenseur", P_cond.v / (CP_KWH_M3_K * dTb), "m3/h",
                   f"{P_cond.v:.1f} / ({CP_KWH_M3_K:.4f} x {dTb:g})", hyp(P_cond, eq.T_boucle_aller, eq.T_boucle_retour, "H09")))
    r.controler("débit de la boucle suffisant", qe.v <= qb.v,
                f"évaporateur {qe.v:.1f} ≤ boucle {qb.v:.1f} m3/h : l'évaporateur reçoit l'eau à {eq.T_boucle_aller.v:g} °C sans mélange")
    return r.ajouter(f"{cle}.P_pompe_existante", Calcul(f"{sol.id} part de la pompe existante au prorata du débit",
                     eq.P_pompe_boucle.v * qe.v / qb.v, "kW", f"{eq.P_pompe_boucle.v:g} x {qe.v:.2f} / {qb.v:.2f}",
                     hyp(eq.P_pompe_boucle, qe, qb)))


def _reduire(charge: dict[str, Calcul], ch: str, Q: Calcul, par: str) -> None:
    avant = charge[ch]
    charge[ch] = Calcul(f"E utile {ch} après {par}", avant.v - Q.v, "MWh/an", f"{avant.v:.2f} - {Q.v:.2f}", hyp(avant, Q))


def _recuperation(sol: EchangeurRecuperation, site: Site, inv: Inventaire, charge: dict[str, Calcul], preleve: dict) -> Resultat:
    r = Resultat(sol.id, sol.type)
    cal = inv.calendrier
    src = inv.source(sol.source)
    b_site = next(b for b in site.besoins if b.id == sol.besoin)
    ch = inv.chaudieres[b_site.chaudiere]
    reduc = charge[ch.id].v / ch.energie_utile_an.v if ch.energie_utile_an.v else 0.0   # chaudière à l'arrêt
    deb = r.ajouter("debit_appoint", Calcul(f"{sol.id} débit d'appoint après les mesures précédentes", ch.debit_appoint.v * reduc,
                    "m3/h", f"{ch.debit_appoint.v:.4f} x {charge[ch.id].v:.2f} / {ch.energie_utile_an.v:.2f}",
                    hyp(ch.debit_appoint, charge[ch.id], "H48")))
    dT = b_site.T_cible.v - b_site.T_entree.v
    Pb = r.ajouter("P_besoin", Calcul(f"{sol.id} besoin d'appoint", puissance_eau_kW(deb.v, dT), "kW",
                   f"{deb.v:.4f} x {CP_KWH_M3_K:.4f} x {dT:g}", hyp(deb, b_site.T_entree, b_site.T_cible, "H09")))
    Ps = src.puissance["production"]
    Pc = min(Pb.v, sol.P_echangeur.v, Ps.v)
    P = r.ajouter("P_couverte", Calcul(f"{sol.id} puissance couverte", Pc, "kW",
                  f"min({Pb.v:.2f}, {sol.P_echangeur.v:g}, {Ps.v:.2f})", hyp(Pb, sol.P_echangeur, Ps)))
    Q = r.ajouter("Q_remplace_vapeur", Calcul(f"{sol.id} chaleur retirée à la vapeur", Pc * cal.heures_production.v / 1000,
                  "MWh/an", f"{Pc:.2f} x {cal.heures_production.v:g} / 1000", hyp(P, cal.heures_production)))
    periode = inv.besoin(sol.besoin).periode
    r.controler("simultanéité", periode in src.puissance, f"source disponible pendant la période « {periode} » du besoin")
    r.controler("pincement", b_site.T_cible.v <= src.T_disponible.v - sol.pincement.v,
                f"cible {b_site.T_cible.v:g} ≤ source {src.T_disponible.v:g} - {sol.pincement.v:g} K")
    # une couverture partielle est valable : la vapeur finit le chauffage
    part = Pc / Pb.v if Pb.v else 0.0
    r.controler("chaleur valorisée", Pc > 0, f"{Pc:.1f} kW récupérés pour un besoin de {Pb.v:.1f} kW (couverture {part:.0%})")
    preleve.setdefault(sol.source, []).append((sol.id, Pc))
    _reduire(charge, ch.id, Q, sol.id)
    r.ajouter("E_utile_chaudiere_apres", charge[ch.id])
    return r


def _economiseur(sol: Economiseur, site: Site, inv: Inventaire, charge: dict[str, Calcul]) -> Resultat:
    r = Resultat(sol.id, sol.type)
    eq = next(e for e in site.equipements if e.id == sol.chaudiere)
    E = charge[sol.chaudiere]
    av = r.ajouter("gaz_avant", Calcul(f"{sol.id} gaz sur la charge résiduelle, sans économiseur", E.v / eq.rendement_pci.v,
                   "MWh PCI/an", f"{E.v:.2f} / {eq.rendement_pci.v:g}", hyp(E, eq.rendement_pci)))
    ap = r.ajouter("gaz_apres", Calcul(f"{sol.id} gaz sur la charge résiduelle, avec économiseur", E.v / sol.rendement_apres.v,
                   "MWh PCI/an", f"{E.v:.2f} / {sol.rendement_apres.v:g}", hyp(E, sol.rendement_apres, sol.T_fumees_apres)))
    r.ajouter("gaz_evite", Calcul(f"{sol.id} gaz évité", av.v - ap.v, "MWh PCI/an", f"{av.v:.2f} - {ap.v:.2f}", hyp(av, ap)))
    r.controler("rendement amélioré", sol.rendement_apres.v > eq.rendement_pci.v,
                f"{sol.rendement_apres.v:g} > {eq.rendement_pci.v:g}")
    r.controler("fumées refroidies", sol.T_fumees_apres.v < eq.T_fumees.v, f"{sol.T_fumees_apres.v:g} < {eq.T_fumees.v:g} °C")
    mini = eq.T_eau_alimentaire.v + sol.pincement_min.v
    r.controler("pincement fumées / eau", sol.T_fumees_apres.v >= mini,
                f"fumées {sol.T_fumees_apres.v:g} °C ≥ eau alimentaire {eq.T_eau_alimentaire.v:g} + {sol.pincement_min.v:g} K")
    gain_max = (eq.T_fumees.v - sol.T_fumees_apres.v) / sol.regle_rendement.v / 100
    r.controler("gain de rendement plausible", sol.rendement_apres.v - eq.rendement_pci.v <= gain_max + 1e-9,
                f"+{(sol.rendement_apres.v - eq.rendement_pci.v) * 100:.1f} points ≤ {gain_max * 100:.1f} points "
                f"({eq.T_fumees.v:g} - {sol.T_fumees_apres.v:g} K / {sol.regle_rendement.v:g} K par point)")
    r.controler("parois au-dessus de la rosée", eq.T_eau_alimentaire.v > T_ROSEE_FUMEES_GAZ_C,
                f"eau alimentaire {eq.T_eau_alimentaire.v:g} °C > rosée ≈ {T_ROSEE_FUMEES_GAZ_C:g} °C : "
                "la paroi côté fumées reste sèche (économiseur non condensant)")
    return r


def verifier(site: Site, inv: Inventaire) -> list[Resultat]:
    """Applique les solutions de site.conception dans l'ordre et renvoie un Resultat par solution."""
    charge = {k: v.energie_utile_an for k, v in inv.chaudieres.items()}
    preleve: dict[str, list[tuple[str, float]]] = {}
    sortie = []
    for sol in site.conception:
        if isinstance(sol, ChaineEauChaude):
            sortie.append(_chaine(sol, site, inv, charge, preleve))
        elif isinstance(sol, EchangeurRecuperation):
            sortie.append(_recuperation(sol, site, inv, charge, preleve))
        elif isinstance(sol, Economiseur):
            sortie.append(_economiseur(sol, site, inv, charge))
    sortie.append(_bilan(inv, charge, preleve))
    return sortie


def _bilan(inv: Inventaire, charge: dict[str, Calcul], preleve: dict[str, list[tuple[str, float]]]) -> Resultat:
    """Contrôles entre solutions : prélèvements cumulés par source, charge restante de chaque chaudière."""
    r = Resultat("bilan", "bilan")
    for src_id, lignes in preleve.items():
        dispo = inv.source(src_id).puissance["production"].v
        total = sum(p for _, p in lignes)
        detail = " + ".join(f"{i} {p:.1f}" for i, p in lignes)
        r.controler(f"source {src_id}", total <= dispo, f"{detail} = {total:.1f} kW ≤ {dispo:.1f} kW disponibles")
    for ch, E in charge.items():
        r.ajouter(f"E_utile_{ch}_final", E)
        r.controler(f"chaudière {ch}", E.v >= 0, f"charge restante {E.v:.1f} MWh/an ≥ 0")
    return r
