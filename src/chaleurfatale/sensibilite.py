"""Module 7 : sensibilité. Chaque hypothèse varie SEULE entre deux valeurs plausibles, tout le reste restant fixe.

Les plages sont écrites par l'ingénieur dans plages.csv : id, nature, bas, haut, suivi_bas, suivi_haut, motif.
  - nature : « incertitude » (valeur à mesurer ou à faire confirmer) ou « choix » (taille du site, horaires, conception : connue
    ou décidée par l'ingénieur). Seules les incertitudes entrent dans la fourchette globale ;
  - bas ou haut peut être vide ; une hypothèse texte n'a qu'une variante, écrite dans bas ;
  - suivi : hypothèses qui changent en même temps parce qu'elles en dépendent (« H68=28 » : si la boucle est plus froide,
    l'échangeur direct sort plus froid). Sans suivi, le montage serait incohérent et le contrôle échouerait à tort.

Le moteur refait tout le calcul (modules 2 à 5) à chaque bout de plage et mesure l'écart sur les euros, le CO₂ et la prime.
Si la situation change à un bout (chiffrage bloqué, fiche perdue), il cherche le seuil par dichotomie entre la base et ce bout.
Cette recherche suppose un seul basculement dans l'intervalle.

Fourchette globale : racine de la somme des carrés des écarts. Elle vaut pour des écarts indépendants et des plages de même
vraisemblance : c'est un ordre de grandeur, pas une probabilité.

Paires : varier une hypothèse à la fois cache les cumuls. Les bouts de plage sans conséquence seuls sont donc aussi croisés
deux à deux, pour trouver les couples qui font refuser une fiche ou bloquent le chiffrage.
"""
from __future__ import annotations

import csv
import math
import re
from dataclasses import dataclass, field, replace
from itertools import combinations
from pathlib import Path

from .dossier import Dossier, calculer
from .registre import Hypothese
from .site import DonneesInvalides, valider_site

COLONNES = ["id", "nature", "bas", "haut", "suivi_bas", "suivi_haut", "motif"]
ITERATIONS = 30                                    # la dichotomie divise l'intervalle par 2 à chaque pas


@dataclass(frozen=True)
class Bout:
    """Un bout de plage : la valeur de l'hypothèse et celles qui la suivent."""
    valeurs: dict[str, float | str]                # {id: valeur}, l'hypothèse étudiée en premier

    @property
    def valeur(self) -> float | str:
        return next(iter(self.valeurs.values()))


@dataclass(frozen=True)
class Plage:
    id: str
    nature: str                                    # « incertitude » ou « choix »
    bas: Bout | None
    haut: Bout | None
    motif: str


@dataclass(frozen=True)
class Effet:
    """Écarts par rapport au cas de base ; None si rien n'est chiffré à ce bout."""
    bout: Bout
    economie: float | None
    co2: float | None
    prime: float | None
    basculement: str = ""                          # ce qui change de nature : chiffrage bloqué, fiche perdue
    seuil: float | None = None                     # valeur de l'hypothèse où cela bascule


@dataclass(frozen=True)
class Variation:
    plage: Plage
    base: float | str
    effets: dict[str, Effet]                       # clés « bas » et « haut »

    def ecarts(self, cle: str) -> list[float]:
        return [v for e in self.effets.values() if (v := getattr(e, cle)) is not None]

    def amplitude(self, cle: str) -> float:
        return max((abs(v) for v in self.ecarts(cle)), default=0.0)


@dataclass(frozen=True)
class Paire:
    """Deux bouts de plage sans conséquence chacun de leur côté, mais qui font basculer la situation ensemble."""
    a: Bout
    b: Bout
    basculement: str


@dataclass
class Sensibilite:
    variations: list[Variation] = field(default_factory=list)
    paires: list[Paire] = field(default_factory=list)
    non_testees: list[str] = field(default_factory=list)          # au dossier mais sans plage

    def classement(self, cle: str) -> list[Variation]:
        return sorted(self.variations, key=lambda v: (-v.amplitude(cle), v.plage.id))

    def fourchette(self, cle: str) -> tuple[float, float]:
        """(baisse, hausse) cumulées des incertitudes, toutes deux positives."""
        num = [v for v in self.variations if v.plage.nature == "incertitude"]
        baisse = math.sqrt(sum(min(0.0, *v.ecarts(cle), 0.0) ** 2 for v in num))
        hausse = math.sqrt(sum(max(0.0, *v.ecarts(cle), 0.0) ** 2 for v in num))
        return baisse, hausse


# ---------------------------------------------------------------- lecture des plages

def _lire(texte: str) -> float | str:
    try:
        return float(texte)
    except ValueError:
        return texte


def charger_plages(chemin: Path, registre: dict[str, Hypothese], variables: set[str]) -> list[Plage]:
    """variables : hypothèses portées par une grandeur du site ; les autres ne changeraient rien au calcul."""
    try:
        with chemin.open(encoding="utf-8", newline="") as f:
            lecteur = csv.DictReader(f)
            lignes = list(lecteur)
    except (OSError, UnicodeDecodeError) as e:
        raise DonneesInvalides([f"plages {chemin.name} illisibles : {e}"]) from None
    if lecteur.fieldnames != COLONNES:
        raise DonneesInvalides([f"plages : colonnes attendues {COLONNES}, trouvées {lecteur.fieldnames}"])
    err: list[str] = []
    plages: list[Plage] = []
    for n, l in enumerate(lignes, start=2):
        ou = f"plages, ligne {n} ({l['id']})"
        if None in l or None in l.values():
            err.append(f"{ou} : nombre de colonnes différent de {len(COLONNES)}")
            continue
        id_ = l["id"]
        if id_ not in registre or id_ not in variables:
            err.append(f"{ou} : aucune grandeur du site ne porte cette hypothèse")
            continue
        if id_ in {p.id for p in plages}:
            err.append(f"{ou} : id en double")
        if l["nature"] not in ("incertitude", "choix"):
            err.append(f"{ou} : nature « {l['nature']} » inconnue, attendu incertitude ou choix")
        if not l["motif"].strip():
            err.append(f"{ou} : motif manquant")
        base, bouts = registre[id_].valeur_lue(), {}
        for cote, sens in (("bas", -1), ("haut", 1)):
            if not l[cote].strip():
                bouts[cote] = None
                continue
            valeurs = {id_: _lire(l[cote].strip())}
            for x in l[f"suivi_{cote}"].split():
                m = re.fullmatch(r"(H\d{2})=(\S+)", x)
                if not m or m[1] not in variables or m[1] == id_:
                    err.append(f"{ou} : suivi « {x} » invalide, attendu Hxx=valeur d'une autre grandeur du site")
                    continue
                valeurs[m[1]] = _lire(m[2])
            for h, v in valeurs.items():
                if isinstance(v, float) != isinstance(registre[h].valeur_lue(), float):
                    err.append(f"{ou} : « {v} » et {h} (« {registre[h].valeur} ») ne sont pas du même type")
            v = valeurs[id_]
            if isinstance(v, float) and isinstance(base, float) and (v - base) * sens <= 0:
                err.append(f"{ou} : {cote} {v:g} du mauvais côté de la valeur de base {base:g}")
            if isinstance(v, str) and (cote == "haut" or v == base):
                err.append(f"{ou} : une hypothèse texte s'écrit dans bas, avec une autre valeur que la base")
            bouts[cote] = Bout(valeurs)
        if not any(bouts.values()):
            err.append(f"{ou} : ni bas ni haut")
        plages.append(Plage(id_, l["nature"], bouts["bas"], bouts["haut"], l["motif"].strip()))
    if err:
        raise DonneesInvalides(err)
    return plages


# ---------------------------------------------------------------- calcul

def refaire(d: Dossier, valeurs: dict[str, float | str]) -> Dossier:
    """Refait toute l'étude avec d'autres valeurs, dans le site et dans le registre à la fois."""
    def changer(x):
        if isinstance(x, dict):
            if x.get("h") in valeurs:
                return {**x, "v": valeurs[x["h"]]}
            return {k: changer(v) for k, v in x.items()}
        return [changer(v) for v in x] if isinstance(x, list) else x
    # un nombre s'écrit en entier dans le registre (pas de 1e-05), sinon il serait relu comme un texte
    registre = {h: replace(x, valeur=v if isinstance(v := valeurs[h], str) else f"{v:.12f}") if h in valeurs else x
                for h, x in d.registre.items()}
    site, avertissements = valider_site(changer(d.site.model_dump()), registre)
    return calculer(site, registre, avertissements, d.dossier)


def _basculement(base: Dossier, d: Dossier) -> str:
    """Ce qui a changé de nature par rapport à la base. Vide si seuls des montants ont bougé."""
    if d.economie.refus:
        echecs = [f"{r.id}, {c.nom}" for r in d.resultats for c in r.controles if not c.ok]
        return "plus rien n'est chiffré (" + " ; ".join(echecs) + ")"
    perdues = []
    apres = {e.solution: e for e in d.evaluations}
    for e in base.evaluations:
        if e.kWh_cumac and not apres[e.solution].kWh_cumac:
            refus = [c.nom for c in apres[e.solution].conditions if c.statut == "refus"]
            perdues.append(f"{e.fiche} refusée pour {e.solution} ({', '.join(refus)})")
    return " ; ".join(perdues)


def _entre(base: dict[str, float | str], bout: Bout, t: float) -> dict[str, float]:
    return {h: base[h] + t * (v - base[h]) for h, v in bout.valeurs.items()}


def _effet(d: Dossier, bout: Bout) -> Effet:
    base = {h: d.registre[h].valeur_lue() for h in bout.valeurs}

    def etat(valeurs) -> tuple[str, Dossier | None]:
        try:
            x = refaire(d, valeurs)
        except DonneesInvalides as e:              # incohérence vue au chargement : même conséquence, rien n'est chiffré
            return f"données refusées ({' ; '.join(e.erreurs)})", None
        return _basculement(d, x), x

    texte, x = etat(bout.valeurs)
    seuil = None
    if texte and all(isinstance(v, float) for v in bout.valeurs.values()):
        bon, mauvais = 0.0, 1.0
        for _ in range(ITERATIONS):
            t = (bon + mauvais) / 2
            bon, mauvais = (bon, t) if etat(_entre(base, bout, t))[0] else (t, mauvais)
        seuil = next(iter(_entre(base, bout, mauvais).values()))
    if x is None or x.economie.refus:
        return Effet(bout, None, None, None, texte, seuil)
    a, b = d.economie.totaux, x.economie.totaux
    return Effet(bout, *(b[k].v - a[k].v for k in ("economie", "co2_evite", "prime")), texte, seuil)


def _paires(d: Dossier, variations: list[Variation]) -> list[Paire]:
    """Croise deux à deux les bouts inoffensifs seuls. Une hypothèse suivie des deux côtés rend la paire incohérente : écartée."""
    # une hypothèse absente de tout contrôle et de toute condition ne peut rien faire basculer
    decisives = set().union(*(c.hypotheses for r in d.resultats for c in r.controles),
                            *(c.hypotheses for e in d.evaluations for c in e.conditions))
    surs = [e.bout for v in variations for e in v.effets.values() if not e.basculement and e.bout.valeurs.keys() & decisives]
    sorties = []
    for a, b in combinations(surs, 2):
        if a.valeurs.keys() & b.valeurs.keys():
            continue
        try:
            texte = _basculement(d, refaire(d, {**a.valeurs, **b.valeurs}))
        except DonneesInvalides as e:
            texte = f"données refusées ({' ; '.join(e.erreurs)})"
        if texte:
            sorties.append(Paire(a, b, texte))
    return sorties


def analyser(d: Dossier) -> Sensibilite | None:
    """None si le site ne donne pas de plages, ou si le cas de base n'est pas chiffré."""
    if d.site.meta.plages is None or d.economie.refus or not d.site.conception:
        return None
    variables = {g.h for _, g in d.site.grandeurs()}
    plages = charger_plages(d.dossier / d.site.meta.plages, d.registre, variables)
    variations = [Variation(p, d.registre[p.id].valeur_lue(), {c: _effet(d, b) for c, b in (("bas", p.bas), ("haut", p.haut)) if b})
                  for p in plages]
    return Sensibilite(variations, _paires(d, variations), sorted(variables - {p.id for p in plages}))
