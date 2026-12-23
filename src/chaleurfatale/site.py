"""Module 1 : lecture et contrôle de la description d'un site.

Le site est décrit dans un YAML. Chaque grandeur s'écrit {v: valeur, u: unité, h: renvoi au registre} :

    P_froid: {v: 600, u: kW, h: H11}

Le chargement refuse le fichier, avec la liste complète des problèmes, si :
  - un champ est inconnu (faute de frappe) ou manquant ;
  - une unité n'est pas celle attendue (aucune conversion silencieuse : 0,6 MW est refusé, il faut 600 kW) ;
  - un renvoi Hxx n'existe pas dans le registre, ou son unité diffère ;
  - la valeur écrite dans le site diffère de celle du registre (les deux ont divergé) ;
  - une valeur est physiquement incohérente (charge > 1, cible plus froide que l'entrée...).

Les lignes du registre qu'aucune grandeur n'utilise sont signalées en avertissement, pas en erreur.
"""
from __future__ import annotations

import datetime as dt
import re
from pathlib import Path
from typing import Annotated, Iterator, Literal, Union

import yaml
from pydantic import AfterValidator, BaseModel, ConfigDict, Field, ValidationError

from .registre import Hypothese, charger_registre


class DonneesInvalides(Exception):
    """Le site ne peut pas être calculé ; .erreurs liste tous les problèmes trouvés."""

    def __init__(self, erreurs: list[str]):
        self.erreurs = erreurs
        super().__init__("Description du site invalide :\n- " + "\n- ".join(erreurs))


# ---------------------------------------------------------------- grandeurs

class Grandeur(BaseModel):
    """Une valeur d'entrée, son unité et son renvoi au registre."""
    model_config = ConfigDict(extra="forbid", frozen=True)
    v: float | str
    u: str
    h: str = Field(pattern=r"^H\d{2}$")


def _en(unite: str, texte: bool = False, mini: float | None = None, maxi: float | None = None,
        strict: bool = False, non_nul: bool = False):
    """Type « Grandeur exprimée en <unite> », avec bornes physiques facultatives."""
    def verifier(g: Grandeur) -> Grandeur:
        if g.u != unite:
            raise ValueError(f"unité attendue « {unite} », trouvée « {g.u} »")
        if texte:
            if not isinstance(g.v, str):
                raise ValueError("valeur texte attendue")
            return g
        if not isinstance(g.v, float):
            raise ValueError(f"valeur numérique attendue, trouvée « {g.v} »")
        if non_nul and g.v == 0:
            raise ValueError("une valeur nulle est impossible")
        if mini is not None and (g.v <= mini if strict else g.v < mini):
            raise ValueError(f"{g.v} {'≤' if strict else '<'} minimum physique {mini}")
        if maxi is not None and (g.v >= maxi if strict else g.v > maxi):
            raise ValueError(f"{g.v} {'≥' if strict else '>'} maximum physique {maxi}")
        return g
    return Annotated[Grandeur, AfterValidator(verifier)]


kW = _en("kW", mini=0)
degC = _en("°C", mini=-50, maxi=400)
fraction = _en("-", mini=0, maxi=1)          # charge, part récupérable, rendement
rendement = _en("-", mini=0, maxi=1, strict=False, non_nul=True)
sans_unite = _en("-", mini=0)
texte = _en("-", texte=True)
kJ_kg = _en("kJ/kg", mini=0)
pourcent = _en("%", mini=0, maxi=100)
pincement_K = _en("K", mini=0, strict=True)   # un pincement nul suppose un échangeur infini


def _verifier_prg(g: Grandeur) -> Grandeur:
    """Potentiel de réchauffement global : un nombre (150) ou une borne haute (« <1 »)."""
    if g.u != "PRG":
        raise ValueError(f"unité attendue « PRG », trouvée « {g.u} »")
    if isinstance(g.v, str) and not re.fullmatch(r"<\s*\d+(\.\d+)?", g.v):
        raise ValueError(f"PRG « {g.v} » illisible, attendu un nombre ou « <1 »")
    return g


prg = Annotated[Grandeur, AfterValidator(_verifier_prg)]


def _choix(*valeurs: str):
    """Choix d'ingénieur parmi une liste : il a sa ligne au registre comme une valeur numérique."""
    def verifier(g: Grandeur) -> Grandeur:
        if g.u != "-" or g.v not in valeurs:
            raise ValueError(f"« {g.v} » ({g.u}) inconnu, attendu l'un de {', '.join(valeurs)} (unité « - »)")
        return g
    return Annotated[Grandeur, AfterValidator(verifier)]



rendement_exergetique = _en("-", mini=0, maxi=1, strict=True)


def _nom(t: str) -> str:
    if not t.strip() or re.search(r"[\n\r|*<>`\[\]]", t):
        raise ValueError("nom vide, sur plusieurs lignes, ou contenant l'un de | * < > ` [ ] : il casserait la mise en forme de la note")
    return t


Nom = Annotated[str, AfterValidator(_nom)]


class _Strict(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)


# ---------------------------------------------------------------- blocs du site

ModeCEE = Literal["1x8h", "2x8h", "3x8h_avec_arret_weekend", "3x8h_sans_arret_weekend"]   # clés d'IND-UT-103


class Meta(_Strict):
    nom: Nom
    fictif: bool
    version: str
    date_projet: dt.date                     # date d'engagement de l'opération : choisit la version des fiches
    zone_climatique_cee: texte
    registre: str = "hypotheses.csv"         # chemin relatif au YAML
    plages: str | None = None                # plages de variation pour l'analyse de sensibilité, chemin relatif au YAML
    points_fragiles: list[str] = []          # ce que l'ingénieur veut faire lire avant les chiffres, avec ses renvois [Hxx]


class Calendrier(_Strict):
    semaines_fermeture: _en("semaines/an", mini=0, maxi=52)
    jours_par_semaine: _en("jours/semaine", mini=0, maxi=7)
    jours_feries: _en("jours/an", mini=0, maxi=30)
    heures_par_jour: _en("h/jour", mini=0, maxi=24)
    mode_cee: ModeCEE                        # libellé des forfaits IND-UT-103


class Energie(_Strict):
    prix_gaz: _en("€/MWh PCS HT", mini=0)
    prix_electricite: _en("€/MWh", mini=0)
    prix_cee: _en("€/MWh cumac", mini=0)
    pcs_sur_pci: _en("-", mini=1, maxi=1.2)
    co2_gaz: _en("kgCO2e/kWh PCI", mini=0)
    co2_electricite: _en("kgCO2e/kWh", mini=0)


class GroupeFroid(_Strict):
    type: Literal["groupe_froid"]
    id: Nom
    fluide: texte
    P_froid: kW
    EER: _en("-", mini=0, strict=True)
    T_evaporation: degC
    T_condensation: degC
    T_boucle_aller: degC                     # eau chaude sortant du condenseur : la chaleur fatale
    T_boucle_retour: degC
    P_pompe_boucle: kW                       # pompe existante de la boucle du condenseur (électrique)
    charge_production: fraction
    charge_hors_production: fraction


class CompresseurAir(_Strict):
    type: Literal["compresseur_air"]
    id: Nom
    P_electrique: kW
    charge: fraction
    part_recuperable: fraction
    T_eau_recuperee: degC


class ChaudiereVapeur(_Strict):
    type: Literal["chaudiere_vapeur"]
    id: Nom
    combustible: Literal["gaz_naturel"]
    P_utile: kW
    rendement_pci: rendement
    T_fumees: degC
    charge_production: fraction
    marche_hors_production: bool
    h_vapeur: kJ_kg                          # enthalpie de la vapeur produite
    h_eau_bache: kJ_kg                       # enthalpie de l'eau alimentaire
    T_eau_alimentaire: degC                  # eau qui entre dans l'économiseur éventuel
    retour_condensats: pourcent


Equipement = Annotated[Union[GroupeFroid, CompresseurAir, ChaudiereVapeur], Field(discriminator="type")]


class BesoinEauChaude(_Strict):
    type: Literal["eau_chaude"]
    id: Nom
    volume: _en("m3/jour", mini=0, strict=True)
    T_entree: degC
    T_cible: degC
    periode: Literal["production"]


class BesoinAppointChaudiere(_Strict):
    """Préchauffage de l'eau d'appoint : le débit n'est pas une donnée, il découle de la vapeur."""
    type: Literal["appoint_chaudiere"]
    id: Nom
    chaudiere: str                           # id de la chaudière alimentée
    T_entree: degC
    T_cible: degC


Besoin = Annotated[Union[BesoinEauChaude, BesoinAppointChaudiere], Field(discriminator="type")]


# ---------------------------------------------------------------- conception (module 3)
# Les montages sont des choix d'ingénieur : le moteur les vérifie, il ne les invente pas.

class EtageDirect(_Strict):
    type: Literal["echangeur_direct"]
    T_sortie: degC
    pincement: pincement_K


class EtagePAC(_Strict):
    type: Literal["pac"]
    T_sortie: degC                           # eau chaude en sortie de condenseur
    T_sortie_source: degC                    # eau de la boucle en sortie d'évaporateur
    recirculation: sans_unite                # débit recirculé / débit d'eau neuve, côté condenseur
    rendement_carnot: rendement_exergetique  # COP réel / COP de Carnot
    pincement: pincement_K                   # au condenseur et à l'évaporateur
    auxiliaires: kW                          # pompes dédiées à la PAC : évaporateur et recirculation du condenseur
    # IND-UT-137 compte les pompes qui alimentent l'évaporateur, « préexistantes ou non » :
    #   decouple        bouteille de découplage et pompe dédiée : la pompe existante n'alimente pas l'évaporateur
    #   piquage_direct  la pompe existante alimente l'évaporateur : comptée au prorata des débits
    raccordement_source: _choix("decouple", "piquage_direct")
    prg_fluide: prg
    fluide: texte


class EtageFinitionVapeur(_Strict):
    """Dernier étage : la vapeur de la chaudière de la chaîne finit le chauffage jusqu'à la cible."""
    type: Literal["finition_vapeur"]


Etage = Annotated[Union[EtageDirect, EtagePAC, EtageFinitionVapeur], Field(discriminator="type")]


class ChaineEauChaude(_Strict):
    """Une source qui chauffe un ou plusieurs besoins d'eau en étages successifs.

    montage_source « parallele » : chaque étage qui puise dans la source reçoit l'eau de la boucle à sa
    température disponible (débit partagé). Le montage en série n'est pas modélisé.
    chaudiere : chaudière qui produit cette eau aujourd'hui [H56] et dont la charge baisse.
    """
    type: Literal["chaine_eau_chaude"]
    id: Nom
    source: str                              # id de source de l'inventaire, ex. groupe_froid.condenseur
    montage_source: Literal["parallele"]
    chaudiere: str
    besoins: list[str] = Field(min_length=1)
    etages: list[Etage]
    fiche_cee: str | None = None             # fiche visée ; son éligibilité est jugée au module 4


class EchangeurRecuperation(_Strict):
    type: Literal["echangeur_recuperation"]
    id: Nom
    source: str
    besoin: str
    P_echangeur: kW                          # puissance plaquée
    pincement: pincement_K
    fiche_cee: str | None = None
    # clés d'IND-UT-103 ; obligatoire : l'usage change le forfait, le moteur ne choisit pas à la place de l'ingénieur
    usage_cee: _choix("procede_industriel", "chauffage_ou_ecs")


class Economiseur(_Strict):
    type: Literal["economiseur"]
    id: Nom
    chaudiere: str
    rendement_apres: rendement
    T_fumees_apres: degC
    pincement_min: pincement_K               # fumées sortantes - eau alimentaire entrante
    regle_rendement: _en("K/point", mini=0, strict=True)   # baisse des fumées pour 1 point de rendement PCI
    fiche_cee: str | None = None


Solution = Annotated[Union[ChaineEauChaude, EchangeurRecuperation, Economiseur], Field(discriminator="type")]


class Site(_Strict):
    meta: Meta
    calendrier: Calendrier
    energie: Energie
    equipements: list[Equipement]
    besoins: list[Besoin]
    conception: list[Solution] = []          # dans l'ordre d'application (non-additivité)

    def equipement(self, id_: str):
        return next(e for e in self.equipements if e.id == id_)

    def grandeurs(self) -> Iterator[tuple[str, Grandeur]]:
        """Toutes les grandeurs du site, avec leur chemin (pour les messages et la traçabilité)."""
        yield from _parcourir(self, "")


def _parcourir(obj, chemin: str) -> Iterator[tuple[str, Grandeur]]:
    if isinstance(obj, Grandeur):
        yield chemin, obj
    elif isinstance(obj, BaseModel):
        for nom in type(obj).model_fields:
            yield from _parcourir(getattr(obj, nom), f"{chemin}.{nom}" if chemin else nom)
    elif isinstance(obj, list):
        for i, x in enumerate(obj):
            yield from _parcourir(x, f"{chemin}[{getattr(x, 'id', i)}]")


# ---------------------------------------------------------------- contrôles

def _controles_croises(site: Site, registre: dict[str, Hypothese]) -> list[str]:
    err: list[str] = []

    ids = [x.id for x in [*site.equipements, *site.besoins, *site.conception]]
    for i in sorted({i for i in ids if ids.count(i) > 1}):
        err.append(f"id « {i} » utilisé plusieurs fois")

    for i, texte_ in enumerate(site.meta.points_fragiles, start=1):
        renvois = set(re.findall(r"H\d{2}", texte_))
        if not renvois:
            err.append(f"meta.points_fragiles, point {i} : aucun renvoi [Hxx]")
        err += [f"meta.points_fragiles, point {i} : renvoi {h} absent du registre" for h in sorted(renvois - set(registre))]

    for chemin, g in site.grandeurs():
        h = registre.get(g.h)
        if h is None:
            err.append(f"{chemin} : renvoi {g.h} absent du registre")
            continue
        if g.u != h.unite:
            err.append(f"{chemin} : unité « {g.u} » mais {g.h} est en « {h.unite} »")
        attendu = h.valeur_lue()
        if isinstance(g.v, float) != isinstance(attendu, float):
            err.append(f"{chemin} : {g.v} et {g.h} (« {h.valeur} ») ne sont pas du même type (nombre ou texte)")
        elif (abs(g.v - attendu) > 1e-9) if isinstance(attendu, float) else (g.v != attendu):
            err.append(f"{chemin} : valeur {g.v} différente de {g.h} (« {h.valeur} ») : site et registre ont divergé")

    chaudieres = {e.id for e in site.equipements if isinstance(e, ChaudiereVapeur)}
    for b in site.besoins:
        if b.T_cible.v <= b.T_entree.v:
            err.append(f"besoins[{b.id}] : T_cible {b.T_cible.v} °C ≤ T_entree {b.T_entree.v} °C")
        if isinstance(b, BesoinAppointChaudiere) and b.chaudiere not in chaudieres:
            err.append(f"besoins[{b.id}] : chaudière « {b.chaudiere} » inconnue")

    for e in site.equipements:
        if isinstance(e, GroupeFroid):
            if e.T_boucle_aller.v <= e.T_boucle_retour.v:
                err.append(f"equipements[{e.id}] : boucle aller ≤ retour")
            if e.T_condensation.v < e.T_boucle_aller.v:
                err.append(f"equipements[{e.id}] : condensation plus froide que l'eau qu'elle chauffe")
            if e.T_evaporation.v >= e.T_condensation.v:
                err.append(f"equipements[{e.id}] : évaporation ≥ condensation")
        if isinstance(e, ChaudiereVapeur) and e.marche_hors_production:
            err.append(f"equipements[{e.id}] : marche hors production non modélisée")
        if isinstance(e, ChaudiereVapeur) and e.h_vapeur.v <= e.h_eau_bache.v:
            err.append(f"equipements[{e.id}] : enthalpie vapeur ≤ enthalpie eau")

    err += _controles_conception(site)

    c = site.calendrier
    if (52 - c.semaines_fermeture.v) * c.jours_par_semaine.v - c.jours_feries.v <= 0:
        err.append("calendrier : aucun jour de production")
    err += _controles_mode_cee(c, registre)
    return err


HEURES_MODE_CEE = {"1x8h": 8, "2x8h": 16, "3x8h_avec_arret_weekend": 24, "3x8h_sans_arret_weekend": 24}


def _controles_mode_cee(c: Calendrier, registre: dict[str, Hypothese]) -> list[str]:
    """Le mode fixe le forfait CEE : il ne peut pas dépasser les horaires réels, ni diverger du registre [H03]."""
    err = []
    if c.heures_par_jour.v < HEURES_MODE_CEE[c.mode_cee]:
        err.append(f"calendrier : mode CEE {c.mode_cee} mais {c.heures_par_jour.v:g} h/jour de production")
    if c.mode_cee == "3x8h_sans_arret_weekend" and c.jours_par_semaine.v < 7:
        err.append(f"calendrier : mode CEE {c.mode_cee} mais {c.jours_par_semaine.v:g} jours/semaine")
    if "H03" in registre and registre["H03"].valeur != c.mode_cee:
        err.append(f"calendrier : mode CEE {c.mode_cee} différent de H03 (« {registre['H03'].valeur} »)")
    return err


SUFFIXES_SOURCES = {"groupe_froid": "condenseur", "compresseur_air": "huile"}   # ids créés par l'inventaire


def _controles_conception(site: Site) -> list[str]:
    err: list[str] = []
    sources = {f"{e.id}.{SUFFIXES_SOURCES[e.type]}" for e in site.equipements if e.type in SUFFIXES_SOURCES}
    chaudieres = {e.id for e in site.equipements if isinstance(e, ChaudiereVapeur)}
    besoins = {b.id: b for b in site.besoins}
    servis: list[str] = []
    if any(s.id == "bilan" for s in site.conception):
        err.append("conception : l'id « bilan » est réservé au résultat global")
    # l'appoint baisse avec la vapeur [H48] : une récupération calculée avant la chaîne compterait un besoin trop grand
    recuperees: dict[str, str] = {}
    for sol in site.conception:
        if isinstance(sol, EchangeurRecuperation) and isinstance(besoins.get(sol.besoin), BesoinAppointChaudiere):
            recuperees[besoins[sol.besoin].chaudiere] = sol.id
        elif isinstance(sol, ChaineEauChaude) and sol.chaudiere in recuperees:
            err.append(f"conception[{recuperees[sol.chaudiere]}] : à placer après {sol.id}, qui réduit la vapeur et donc l'appoint "
                       f"de la chaudière « {sol.chaudiere} »")
    economiseurs = [s.chaudiere for s in site.conception if isinstance(s, Economiseur)]
    for c in sorted({c for c in economiseurs if economiseurs.count(c) > 1}):
        err.append(f"chaudière « {c} » : plusieurs économiseurs, non modélisé")
    for sol in site.conception:
        ou = f"conception[{sol.id}]"
        if hasattr(sol, "source") and sol.source not in sources:
            err.append(f"{ou} : source « {sol.source} » inconnue (attendu l'une de {sorted(sources)})")
        if hasattr(sol, "chaudiere") and sol.chaudiere not in chaudieres:
            err.append(f"{ou} : chaudière « {sol.chaudiere} » inconnue")
        if isinstance(sol, ChaineEauChaude):
            for i in sol.besoins:
                if i not in besoins:
                    err.append(f"{ou} : besoin « {i} » inconnu")
                elif not isinstance(besoins[i], BesoinEauChaude):
                    err.append(f"{ou} : le besoin « {i} » n'est pas un besoin d'eau chaude")
            servis += sol.besoins
            for k, e in enumerate(sol.etages, start=1):
                if isinstance(e, EtagePAC) and e.T_sortie.v + e.pincement.v <= e.T_sortie_source.v - e.pincement.v:
                    err.append(f"{ou} : étage {k}, la PAC condense ({e.T_sortie.v:g} + {e.pincement.v:g} °C) plus froid qu'elle "
                               f"n'évapore ({e.T_sortie_source.v:g} - {e.pincement.v:g} °C)")
            if not sol.etages:
                err.append(f"{ou} : aucun étage")
            for k, e in enumerate(sol.etages[:-1], start=1):
                if isinstance(e, EtageFinitionVapeur):
                    err.append(f"{ou} : la finition vapeur (étage {k}) doit être le dernier étage")
        if isinstance(sol, EchangeurRecuperation):
            b = besoins.get(sol.besoin)
            if b is None:
                err.append(f"{ou} : besoin « {sol.besoin} » inconnu")
            elif not isinstance(b, BesoinAppointChaudiere):
                err.append(f"{ou} : seul un besoin d'appoint chaudière est modélisé pour un échangeur de récupération")
            servis.append(sol.besoin)
    for i in sorted({i for i in servis if servis.count(i) > 1}):
        err.append(f"besoin « {i} » servi par plusieurs solutions : non modélisé")
    return err


def _constantes() -> dict[str, tuple[float, str]]:
    """Constantes écrites dans le code et inscrites au registre : si le registre change seul, le calcul garderait l'ancienne valeur."""
    from .appariement import T_ROSEE_FUMEES_GAZ_C
    from .cee.moteur import SURDIMENSIONNEMENT
    from .thermo.eau import CP_KJ_KG_K
    return {"H09": (CP_KJ_KG_K, "thermo/eau.py"), "H27": (T_ROSEE_FUMEES_GAZ_C, "appariement.py"), "H45": (SURDIMENSIONNEMENT, "cee/moteur.py")}


def valider_site(donnees: dict, registre: dict[str, Hypothese]) -> tuple[Site, list[str]]:
    """Valide un site déjà lu (dict). Renvoie (site, avertissements) ou lève DonneesInvalides."""
    try:
        site = Site.model_validate(donnees)
    except ValidationError as e:
        raise DonneesInvalides([
            f"{'.'.join(str(p) for p in x['loc'])} : {x['msg'].removeprefix('Value error, ')}"
            for x in e.errors()
        ]) from None
    erreurs = _controles_croises(site, registre)
    if erreurs:
        raise DonneesInvalides(erreurs)
    from .trace import HYPOTHESES_DE_METHODE
    manquantes = sorted(set(HYPOTHESES_DE_METHODE) - set(registre))
    if manquantes:
        raise DonneesInvalides([f"hypothèse de méthode {h} ({HYPOTHESES_DE_METHODE[h]}) absente du registre"
                                for h in manquantes])
    ecarts = [f"{h} (« {registre[h].valeur} ») : le code utilise {v:g}, à changer aussi dans {ou}"
              for h, (v, ou) in _constantes().items() if registre[h].valeur_lue() != v]
    if ecarts:
        raise DonneesInvalides(ecarts)
    utilises = {g.h for _, g in site.grandeurs()} | set(HYPOTHESES_DE_METHODE)
    avertissements = [f"{h} ({registre[h].parametre}) n'est utilisée par aucune grandeur du site"
                      for h in sorted(set(registre) - utilises)]
    return site, avertissements


def charger_site(chemin: str | Path) -> tuple[Site, dict[str, Hypothese], list[str]]:
    """Lit site.yaml et son registre. Renvoie (site, registre, avertissements)."""
    chemin = Path(chemin)
    try:
        donnees = yaml.safe_load(chemin.read_text(encoding="utf-8"))
    except OSError as e:
        raise DonneesInvalides([f"{chemin} illisible : {e.strerror}"]) from None
    except yaml.YAMLError as e:
        raise DonneesInvalides([f"{chemin.name} n'est pas un YAML valide : {e}"]) from None
    if not isinstance(donnees, dict):
        raise DonneesInvalides([f"{chemin.name} est vide ou n'est pas un dictionnaire YAML"])
    meta = donnees.get("meta")
    nom_registre = meta.get("registre", "hypotheses.csv") if isinstance(meta, dict) else "hypotheses.csv"
    try:
        registre = charger_registre(chemin.parent / str(nom_registre))
    except OSError as e:
        raise DonneesInvalides([f"registre {nom_registre} illisible : {e.strerror}"]) from None
    site, avertissements = valider_site(donnees, registre)
    return site, registre, avertissements
