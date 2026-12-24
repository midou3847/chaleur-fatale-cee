"""Module 8 : temps de retour brut (TRB) et CAPEX cible, à partir de coûts saisis par l'utilisateur.

Aucun coût n'est proposé : sans devis, le TRB reste vide. Seul le CAPEX cible, déduit de l'économie, est toujours donné.

    économie nette (€/an)    économie du module 5 - entretien annuel saisi
    TRB brut (ans)           CAPEX / économie nette
    TRB avec prime (ans)     max(0, CAPEX - prime) / économie nette
    CAPEX cible à N ans (€)  N x économie nette, plus la prime si elle est versée

La chaîne d'eau chaude est coupée en deux postes, échangeur direct et PAC : ensemble, le premier cacherait la faiblesse de la
seconde. L'économie de la PAC est celle de son étage, à solutions suivantes inchangées : sans elle, celles-ci économiseraient un peu plus.
La prime de la chaîne revient à la PAC, seule visée par la fiche.
Un CAPEX n'est calculé que si ses trois briques sont renseignées (0 si une brique est déjà comprise ailleurs) : le prix du matériel
seul n'est pas un coût installé. De même, le total attend tous les postes.
TRB simple : ni actualisation, ni inflation, ni aides autres que la prime CEE.
"""
from __future__ import annotations

import math
import re
from dataclasses import dataclass, field
from pathlib import Path

import yaml

from .dossier import Dossier
from .site import ChaineEauChaude, DonneesInvalides, Economiseur, EtageDirect, EtagePAC
from .trace import Calcul, hyp

BRIQUES = {"materiel": "matériel", "reseaux": "réseaux, génie civil et pose", "ingenierie": "ingénierie et contrôles"}
BORNES = {"bas": "bas", "median": "médian", "haut": "haut"}
HORIZONS = (3, 4, 5)                               # ans
SANS_CAPEX = "N/A — renseigner un CAPEX pour calculer le TRB"
JAMAIS = "jamais : l'économie nette est nulle ou négative"


class CoutsInvalides(DonneesInvalides):
    """Les coûts saisis sont refusés ; .erreurs liste tous les problèmes trouvés."""

    def __init__(self, erreurs: list[str]):
        super().__init__(erreurs)
        self.args = ("Coûts refusés :\n- " + "\n- ".join(erreurs),)


@dataclass(frozen=True)
class Poste:
    id: str
    nom: str
    economie: Calcul                               # €/an, avant entretien
    prime: Calcul | None


@dataclass(frozen=True)
class Couts:
    """Coûts d'un poste, en € HT. Une brique ou une borne absente n'est pas renseignée."""
    briques: dict[str, dict[str, float]] = field(default_factory=dict)     # brique -> borne -> €
    entretien: float | None = None                 # €/an
    source: str = ""                               # devis, date


@dataclass
class Retour:
    """Une borne (bas, médian ou haut) du CAPEX et ses temps de retour ; motif si un calcul manque."""
    capex: Calcul | None = None
    brut: Calcul | None = None
    avec_prime: Calcul | None = None
    sans_prime_pac: Calcul | None = None           # total seulement, si une PAC a une prime
    motif: str = ""


@dataclass
class Ligne:
    id: str
    nom: str
    nette: Calcul                                  # €/an
    prime: Calcul | None
    retours: dict[str, Retour]                     # borne -> Retour
    cible: dict[int, Calcul]                       # ans -> € sans prime ; vide si l'économie nette n'est pas positive
    cible_avec_prime: dict[int, Calcul]            # vide aussi s'il n'y a pas de prime
    sans_entretien: list[str]                      # postes dont l'entretien n'est pas renseigné
    source: str = ""

    def calculs(self) -> list[Calcul]:
        return [self.nette, *(c for r in self.retours.values() for c in (r.capex, r.brut, r.avec_prime, r.sans_prime_pac) if c),
                *self.cible.values(), *self.cible_avec_prime.values()]


@dataclass
class Investissement:
    postes: list[Ligne]
    total: Ligne
    alertes: list[str]                             # celles du module 5 : elles touchent aussi l'économie utilisée ici

    @property
    def lignes(self) -> list[Ligne]:
        return [*self.postes, self.total]

    @property
    def renseigne(self) -> bool:
        """Au moins un CAPEX complet a été saisi."""
        return any(r.capex for x in self.postes for r in x.retours.values())


def postes(d: Dossier) -> list[Poste]:
    """Ce qui s'achète séparément, dans l'ordre d'application. Vide si rien n'est chiffré."""
    out = []
    for c in d.economie.solutions:
        sol = next(s for s in d.site.conception if s.id == c.solution)
        if not isinstance(sol, ChaineEauChaude):
            nom = "économiseur" if isinstance(sol, Economiseur) else "récupération de chaleur"
            out.append(Poste(c.solution, f"{c.solution}, {nom}", c.economie, c.prime))
            continue
        parts = []
        for cle, nom, genre in (("echangeur", "échangeur direct", EtageDirect), ("PAC", "PAC", EtagePAC)):
            etages = [c.details[f"etage{k}.economie"] for k, e in enumerate(sol.etages, start=1) if isinstance(e, genre)]
            if etages:
                parts.append((f"{c.solution}_{cle}", f"{c.solution}, {nom}", etages[0] if len(etages) == 1 else _somme(f"{c.solution} {nom}, économie", etages, "€/an")))
        # la PAC est le dernier poste de la chaîne ; sans PAC, l'échangeur est seul
        out += [Poste(i, nom, eco, c.prime if k == len(parts) else None) for k, (i, nom, eco) in enumerate(parts, start=1)]
    return out


def _somme(nom: str, calculs: list[Calcul], unite: str) -> Calcul:
    return Calcul(nom, sum(c.v for c in calculs), unite, " + ".join(f"{c.v:.2f}" for c in calculs) or "0", hyp(*calculs))


def _verifier(attendus: list[Poste], couts: dict[str, Couts]) -> None:
    ids, noms = [p.id for p in attendus], {p.id: p.nom for p in attendus}
    err = [f"{i} : poste inconnu ; attendus : {', '.join(ids)}" for i in couts if i not in noms]
    for i, c in couts.items():
        nom = noms.get(i, i)
        err += [f"{nom} : brique inconnue « {b} » ; attendues : {', '.join(BRIQUES)}" for b in c.briques if b not in BRIQUES]
        for b, bornes in c.briques.items():
            qui = f"{nom}, {BRIQUES.get(b, b)}"
            err += [f"{qui} : borne inconnue « {x} » ; attendues : {', '.join(BORNES)}" for x in bornes if x not in BORNES]
            err += [f"{qui}, {BORNES.get(x, x)} : {v!r} n'est pas un coût positif ou nul, écrit comme 12000 ou 12000.50" for x, v in bornes.items() if not _cout(v)]
            suite = [bornes[x] for x in BORNES if x in bornes and _cout(bornes[x])]
            if suite != sorted(suite):
                err.append(f"{qui} : il faut bas ≤ médian ≤ haut")
        if c.entretien is not None and not _cout(c.entretien):
            err.append(f"{nom}, entretien : {c.entretien!r} n'est pas un coût positif ou nul")
    if err:
        raise CoutsInvalides(err)


def _cout(v) -> bool:
    return isinstance(v, (int, float)) and not isinstance(v, bool) and math.isfinite(v) and v >= 0


def _trb(nom: str, capex: Calcul, prime: Calcul | None, nette: Calcul) -> Calcul:
    if prime is None:
        return Calcul(nom, capex.v / nette.v, "ans", f"{capex.v:.2f} / {nette.v:.2f}", hyp(capex, nette))
    return Calcul(nom, max(0.0, capex.v - prime.v) / nette.v, "ans", f"max(0, {capex.v:.2f} - {prime.v:.2f}) / {nette.v:.2f}", hyp(capex, prime, nette))


def _ligne(id_: str, nom: str, nette: Calcul, prime: Calcul | None, capex: dict[str, Calcul | str], sans_entretien: list[str], source: str = "",
           hors_pac: Calcul | None = None) -> Ligne:
    """capex : le CAPEX de chaque borne, ou la raison de son absence. hors_pac : primes sans celle de la PAC."""
    retours = {}
    for borne, c in capex.items():
        r = retours[borne] = Retour()
        if isinstance(c, str):
            r.motif = c
            continue
        r.capex = c
        if nette.v <= 0:
            r.motif = JAMAIS
            continue
        r.brut = _trb(f"{nom} TRB brut, {BORNES[borne]}", c, None, nette)
        if prime:
            r.avec_prime = _trb(f"{nom} TRB avec prime, {BORNES[borne]}", c, prime, nette)
        if hors_pac:
            r.sans_prime_pac = _trb(f"{nom} TRB sans la prime de la PAC, {BORNES[borne]}", c, hors_pac, nette)
    cible, avec = {}, {}
    for n in HORIZONS if nette.v > 0 else ():
        cible[n] = Calcul(f"{nom} CAPEX cible à {n} ans, sans prime", n * nette.v, "€", f"{n} x {nette.v:.2f}", hyp(nette))
        if prime:
            avec[n] = Calcul(f"{nom} CAPEX cible à {n} ans, avec prime", n * nette.v + prime.v, "€", f"{n} x {nette.v:.2f} + {prime.v:.2f}", hyp(nette, prime))
    return Ligne(id_, nom, nette, prime, retours, cible, avec, sans_entretien, source)


def _capex(p: Poste, c: Couts, borne: str) -> Calcul | str:
    v = {b: c.briques[b][borne] for b in BRIQUES if borne in c.briques.get(b, {})}
    if not v:
        return SANS_CAPEX
    if manque := [nom for b, nom in BRIQUES.items() if b not in v]:
        return f"N/A — brique à renseigner : {' ; '.join(manque)} (0 si elle est comprise ailleurs)"
    return Calcul(f"{p.nom} CAPEX {BORNES[borne]}", sum(v.values()), "€", " + ".join(f"{x:.2f}" for x in v.values()))


def rentabilite(d: Dossier, couts: dict[str, Couts] | None = None) -> Investissement | None:
    """couts : par id de poste. Renvoie None si rien n'est chiffré. Lève CoutsInvalides si une saisie est incohérente."""
    liste, couts = postes(d), couts or {}
    if not liste:
        return None
    _verifier(liste, couts)
    lignes = []
    for p in liste:
        c = couts.get(p.id, Couts())
        e = p.economie
        nette = Calcul(f"{p.nom} économie nette", e.v - (c.entretien or 0), "€/an", f"{e.v:.2f} - {c.entretien or 0:.2f}", hyp(e))
        lignes.append(_ligne(p.id, p.nom, nette, p.prime, {b: _capex(p, c, b) for b in BORNES}, [] if c.entretien is not None else [p.nom], c.source))

    def total(borne: str) -> Calcul | str:
        manque = [x.nom for x in lignes if not x.retours[borne].capex]
        if len(manque) == len(lignes):
            return SANS_CAPEX
        if manque:
            return f"N/A — CAPEX à compléter : {' ; '.join(manque)}"
        return _somme(f"Total CAPEX {BORNES[borne]}", [x.retours[borne].capex for x in lignes], "€")

    primes = [p.prime for p in liste if p.prime]
    pac = [p for p in liste if p.id.endswith("_PAC") and p.prime]
    hors_pac = _somme("Total primes sans celle de la PAC", [p.prime for p in liste if p.prime and p not in pac], "€") if pac else None
    return Investissement(lignes, _ligne("total", "Total", _somme("Total économie nette", [x.nette for x in lignes], "€/an"),
                                         _somme("Total primes", primes, "€") if primes else None, {b: total(b) for b in BORNES},
                                         [n for x in lignes for n in x.sans_entretien], hors_pac=hors_pac), d.economie.alertes)


class _Lecteur(yaml.BaseLoader):
    """Tout est lu comme du texte : YAML lirait sinon 010000 en octal et 12:30 en base 60. Les clés en double sont refusées."""

    def construct_mapping(self, node, deep=False):
        cles = [self.construct_object(k, deep=True) for k, _ in node.value]
        if double := next((k for n, k in enumerate(cles) if k in cles[:n]), None):
            raise yaml.constructor.ConstructorError(None, None, f"« {double} » est écrit deux fois", node.start_mark)
        return super().construct_mapping(node, deep)


def _montant(texte):
    """Nombre si l'écriture est sans ambiguïté (12000 ou 12000.50), None si vide ; sinon le texte, que le contrôle refusera."""
    if texte == "":
        return None
    return float(texte) if isinstance(texte, str) and re.fullmatch(r"(0|[1-9][0-9]*)(\.[0-9]+)?", texte) else texte


def lire_couts(chemin: str | Path) -> dict[str, Couts]:
    """Fichier YAML de coûts ; modèle vide : docs/couts_modele.yaml. Une valeur vide n'est pas renseignée."""
    try:
        brut = yaml.load(Path(chemin).read_text(encoding="utf-8"), Loader=_Lecteur) or {}      # noqa: S506 (BaseLoader ne crée que du texte)
    except (OSError, ValueError, TypeError, yaml.YAMLError) as e:
        raise CoutsInvalides([f"{chemin} : lecture impossible ({e})"]) from e
    if not isinstance(brut, dict):
        raise CoutsInvalides([f"{chemin} : une liste de postes est attendue, comme dans docs/couts_modele.yaml"])
    out, err = {}, []
    for poste, x in brut.items():
        x = x or {}
        if not isinstance(x, dict):
            err.append(f"{poste} : des briques sont attendues")
            continue
        briques = {}
        for b, bornes in x.items():
            if b in ("entretien_an", "source"):
                continue
            bornes = bornes or {}
            if not isinstance(bornes, dict):
                err.append(f"{poste}, {b} : écrire {{bas: , median: , haut: }}")
                continue
            # une borne inconnue est gardée même vide, pour être refusée : « median: 20,000 » se lit 20, puis une clé 000
            briques[b] = {k: m for k, v in bornes.items() if (m := _montant(v)) is not None or k not in BORNES}
        source = x.get("source", "")
        if not isinstance(source, str):
            err.append(f"{poste}, source : un texte est attendu")
        out[poste] = Couts(briques, _montant(x.get("entretien_an", "")), str(source))
    if err:
        raise CoutsInvalides(err)
    return out
