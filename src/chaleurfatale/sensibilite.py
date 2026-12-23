"""Module 7 : sensibilité. Chaque hypothèse varie SEULE entre deux valeurs plausibles, tout le reste restant fixe.

Les plages sont écrites par l'ingénieur dans plages.csv : id, nature, bas, haut, suivi_bas, suivi_haut, motif.
  - nature : « incertitude » (valeur à mesurer ou à faire confirmer) ou « choix » (taille du site, horaires, conception : connue
    ou décidée par l'ingénieur). Seules les incertitudes entrent dans la fourchette globale ;
  - bas ou haut peut être vide ; une hypothèse texte n'a qu'une variante, écrite dans bas ;
  - suivi : hypothèses qui changent en même temps parce qu'elles en dépendent (« H68=28 » : si la boucle est plus froide,
    l'échangeur direct sort plus froid). Sans suivi, le montage serait incohérent et le contrôle échouerait à tort.

Le moteur refait tout le calcul (modules 2 à 5) à chaque bout de plage et mesure l'écart sur les euros, le CO₂ et la prime.
Si la situation change à un bout (chiffrage bloqué, fiche perdue ou gagnée, projet perdant), il cherche par dichotomie la valeur
où elle bascule, puis recommence au-delà : une même hypothèse peut faire perdre la prime, puis bloquer le chiffrage.

Fourchette globale : racine de la somme des carrés des écarts. Elle vaut pour des écarts indépendants et des plages de même
vraisemblance : c'est un ordre de grandeur, pas une probabilité. Le cas extrême, où toutes les
incertitudes jouent du même côté, est recalculé pour de bon.

Paires : varier une hypothèse à la fois cache les cumuls. Les bouts de plage sans conséquence seuls sont donc aussi croisés
deux à deux. Si les deux bouts entraînent la même troisième hypothèse, leurs écarts s'ajoutent (boucle 2 K plus froide et
pincement 2 K plus grand : l'échangeur direct sort 4 K plus froid). Les triplets ne sont pas testés.
"""
from __future__ import annotations

import csv
import math
from dataclasses import dataclass, field, replace
from itertools import combinations
from pathlib import Path

from .dossier import Dossier, calculer
from .registre import _NOMBRE, Hypothese
from .site import DonneesInvalides, valider_site
from .trace import HYPOTHESES_DE_METHODE

COLONNES = ["id", "nature", "bas", "haut", "suivi_bas", "suivi_haut", "motif"]
BLOQUE = "plus rien n'est chiffré"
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
class Bascule:
    texte: str                                     # ce qui change de nature
    seuil: float | None                            # valeur de l'hypothèse où cela bascule ; None pour un texte


@dataclass(frozen=True)
class Effet:
    """Écarts par rapport au cas de base ; None si rien n'est chiffré à ce bout."""
    bout: Bout
    economie: float | None
    co2: float | None
    prime: float | None
    bascules: tuple[Bascule, ...] = ()             # dans l'ordre, de la base vers ce bout
    sans_marge: tuple[str, ...] = ()               # contrôles qui ne tiennent plus que tout juste à ce bout

    @property
    def basculement(self) -> str:
        """Situation à ce bout ; vide si seuls des montants ont bougé."""
        return self.bascules[-1].texte if self.bascules else ""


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
    avec_choix: bool                               # au moins un des deux se décide : l'ingénieur peut éviter la paire


@dataclass
class Sensibilite:
    variations: list[Variation] = field(default_factory=list)
    paires: list[Paire] = field(default_factory=list)
    non_testees: list[str] = field(default_factory=list)          # utilisées par le calcul, mais jamais modifiées
    suiveuses: list[str] = field(default_factory=list)            # sans plage propre : ne varient qu'avec une autre
    extremes: tuple[float, float] | None = None                   # économie si toutes les incertitudes jouent contre, puis pour ;
                                                                  # None si l'un des deux cas n'est pas chiffrable
    pire: str = ""                                                # ce qui bascule quand toutes les incertitudes jouent contre

    def classement(self, cle: str) -> list[Variation]:
        return sorted(self.variations, key=lambda v: (-v.amplitude(cle), v.plage.id))

    def fourchette(self, cle: str) -> tuple[float, float]:
        """(baisse, hausse) cumulées des incertitudes, toutes deux positives."""
        num = [v for v in self.variations if v.plage.nature == "incertitude"]
        baisses, hausses = [-min(0.0, *v.ecarts(cle), 0.0) for v in num], [max(0.0, *v.ecarts(cle), 0.0) for v in num]
        return math.hypot(*baisses), math.hypot(*hausses)


# ---------------------------------------------------------------- lecture des plages

def _lire(texte: str) -> float | str:
    return float(texte) if _NOMBRE.match(texte) else texte                 # même règle qu'au registre : ni 1e3, ni nan


def charger_plages(chemin: Path, registre: dict[str, Hypothese], variables: set[str]) -> list[Plage]:
    """variables : hypothèses portées par une grandeur du site ; les autres ne changeraient rien au calcul."""
    try:
        with chemin.open(encoding="utf-8", newline="") as f:
            lecteur = csv.DictReader(f)
            colonnes, lignes = lecteur.fieldnames, list(lecteur)
    except (OSError, UnicodeDecodeError) as e:
        raise DonneesInvalides([f"plages {chemin.name} illisibles : {e}"]) from None
    if colonnes != COLONNES:
        raise DonneesInvalides([f"plages : colonnes attendues {COLONNES}, trouvées {colonnes}"])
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
                if l[f"suivi_{cote}"].strip():
                    err.append(f"{ou} : suivi_{cote} rempli mais {cote} vide")
                continue
            valeurs = {id_: _lire(l[cote].strip())}
            for x in l[f"suivi_{cote}"].split():
                h, egal, v = x.partition("=")
                if not egal or not v or h not in variables or h in valeurs:
                    err.append(f"{ou} : suivi « {x} » invalide, attendu Hxx=valeur d'une autre grandeur du site, une seule fois")
                    continue
                valeurs[h] = _lire(v)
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

def remplacer(x, valeurs: dict[str, float | str]):
    """Copie d'un site écrit en dictionnaire, où chaque grandeur dont l'hypothèse est dans valeurs prend sa nouvelle valeur."""
    if isinstance(x, dict):
        if x.get("h") in valeurs:
            return {**x, "v": valeurs[x["h"]]}
        return {k: remplacer(v, valeurs) for k, v in x.items()}
    return [remplacer(v, valeurs) for v in x] if isinstance(x, list) else x


def refaire(d: Dossier, valeurs: dict[str, float | str]) -> Dossier:
    """Refait toute l'étude avec d'autres valeurs, dans le site et dans le registre à la fois."""
    # un nombre s'écrit en entier dans le registre (pas de 1e-05), sinon il serait relu comme un texte
    registre = {h: replace(x, valeur=v if isinstance(v := valeurs[h], str) else f"{v:.12f}") if h in valeurs else x
                for h, x in d.registre.items()}
    site, avertissements = valider_site(remplacer(d.site.model_dump(), valeurs), registre)
    return calculer(site, registre, avertissements, d.dossier)


def _basculement(base: Dossier, d: Dossier) -> str:
    """Ce qui a changé de nature par rapport à la base. Vide si seuls des montants ont bougé."""
    if d.economie.refus:
        echecs = [f"{r.id}, {c.nom}" for r in d.resultats for c in r.controles if not c.ok]
        return f"{BLOQUE} ({' ; '.join(echecs)})"
    textes = []
    apres = {e.solution: e for e in d.evaluations}
    for e in base.evaluations:
        x = apres[e.solution]
        if e.kWh_cumac and not x.kWh_cumac:
            textes.append(f"{e.fiche} refusée pour {e.solution} ({', '.join(c.nom for c in x.conditions if c.statut == 'refus')})")
        elif x.kWh_cumac and not e.kWh_cumac:
            textes.append(f"{e.fiche} devient éligible pour {e.solution}")
    if d.economie.totaux["economie"].v < 0 <= base.economie.totaux["economie"].v:
        textes.append("le projet devient perdant")
    return " ; ".join(textes)


def _etat(d: Dossier, valeurs: dict[str, float | str]) -> tuple[str, Dossier | None]:
    try:
        x = refaire(d, valeurs)
    except DonneesInvalides as e:                  # incohérence vue au chargement : même conséquence, rien n'est chiffré
        return f"{BLOQUE} (données incohérentes : {' ; '.join(e.erreurs)})", None
    return _basculement(d, x), x


def _nature(texte: str) -> str:
    """Le détail d'un blocage change avec les valeurs ; le blocage, lui, reste le même."""
    return BLOQUE if texte.startswith(BLOQUE) else texte


def _bascules(d: Dossier, base: dict[str, float | str], bout: Bout, fin: str) -> tuple[Bascule, ...]:
    if not fin:
        return ()
    if any(isinstance(v, str) for v in bout.valeurs.values()):
        return (Bascule(fin, None),)

    def a(t: float) -> dict[str, float]:           # les hypothèses qui suivent avancent du même pas
        return {h: base[h] + t * (v - base[h]) for h, v in bout.valeurs.items()}

    sorties: list[Bascule] = []
    depart, courant = 0.0, ""
    while _nature(courant) != _nature(fin) and len(sorties) < 5:
        bon, mauvais = depart, 1.0
        for _ in range(ITERATIONS):
            t = (bon + mauvais) / 2
            bon, mauvais = (t, mauvais) if _nature(_etat(d, a(t))[0]) == _nature(courant) else (bon, t)
        depart, courant = mauvais, _etat(d, a(mauvais))[0]
        sorties.append(Bascule(courant or "retour à la situation de base", a(mauvais)[next(iter(bout.valeurs))]))
    return tuple(sorties)


def _effet(d: Dossier, bout: Bout) -> Effet:
    texte, x = _etat(d, bout.valeurs)
    bascules = _bascules(d, {h: d.registre[h].valeur_lue() for h in bout.valeurs}, bout, texte)
    if x is None or x.economie.refus:
        return Effet(bout, None, None, None, bascules)
    a, b = d.economie.totaux, x.economie.totaux
    deja = {(r.id, c.nom) for r in d.resultats for c in r.controles if c.sans_marge}
    justes = tuple(f"{r.id}, {c.nom}" for r in x.resultats for c in r.controles if c.sans_marge and (r.id, c.nom) not in deja)
    return Effet(bout, *(b[k].v - a[k].v for k in ("economie", "co2_evite", "prime")), bascules, justes)


def _ensemble(d: Dossier, *bouts: Bout) -> dict[str, float | str]:
    """Plusieurs bouts à la fois. Une hypothèse touchée par plusieurs cumule leurs écarts."""
    valeurs: dict[str, float | str] = {}
    for b in bouts:
        for h, v in b.valeurs.items():
            valeurs[h] = valeurs[h] + v - d.registre[h].valeur_lue() if h in valeurs and isinstance(v, float) else v
    return valeurs


def varier(d: Dossier, plages: list[Plage], valeurs: dict[str, float]) -> Dossier:
    """Refait l'étude avec des valeurs choisies dans leurs plages (interface). Les hypothèses liées avancent du même pas
    que dans l'analyse. Chaque valeur changée est signalée au registre : sa source d'origine ne la justifie plus."""
    par_id, bouts = {p.id: p for p in plages}, []
    for h, v in valeurs.items():
        base = d.registre[h].valeur_lue()
        if math.isclose(v, base):
            continue
        fin = par_id[h].bas if v < base else par_id[h].haut
        t = (v - base) / (fin.valeur - base) if fin else math.inf
        if t > 1 + 1e-9:
            raise ValueError(f"{h} : {v:g} hors de la plage")
        bouts.append(Bout({x: d.registre[x].valeur_lue() + t * (y - d.registre[x].valeur_lue()) for x, y in fin.valeurs.items()}))
    if not bouts:
        return d
    nouvelles = _ensemble(d, *bouts)
    x = refaire(d, nouvelles)
    registre = {h: replace(y, valeur=f"{nouvelles[h]:.6g}", niveau="C",
                           source=f"{'valeur essayée' if h in valeurs else 'suit une valeur essayée'}, sans source ; cas de base : {d.registre[h].valeur}")
                if h in nouvelles else y for h, y in x.registre.items()}
    return replace(x, registre=registre)


def _extremes(d: Dossier, variations: list[Variation]) -> tuple[tuple[float, float] | None, str]:
    """Économie annuelle quand chaque incertitude prend son bout le plus défavorable, puis le plus favorable ;
    et ce qui bascule dans le premier cas."""
    sorties, textes = [], []
    for sens in (-1, 1):
        bouts = []
        for v in variations:
            e = max(v.effets.values(), key=lambda e: sens * (e.economie or 0.0))
            if v.plage.nature == "incertitude" and sens * (e.economie or 0.0) > 0:
                bouts.append(e.bout)
        texte, x = _etat(d, _ensemble(d, *bouts))
        textes.append(texte)
        if x is None or x.economie.refus:
            return None, textes[0]
        sorties.append(x.economie.totaux["economie"].v)
    return (sorties[0], sorties[1]), textes[0]


def _paires(d: Dossier, variations: list[Variation]) -> list[Paire]:
    """Croise deux à deux les bouts de plage inoffensifs seuls."""
    # une hypothèse absente de tout contrôle et de toute condition ne peut rien faire basculer
    decisives = set().union(*(c.hypotheses for r in d.resultats for c in r.controles),
                            *(c.hypotheses for e in d.evaluations for c in e.conditions))
    surs = [(e.bout, v.plage) for v in variations for e in v.effets.values() if not e.basculement and e.bout.valeurs.keys() & decisives]
    sorties = []
    for (a, pa), (b, pb) in combinations(surs, 2):
        if pa.id != pb.id and (texte := _etat(d, _ensemble(d, a, b))[0]):
            sorties.append(Paire(a, b, texte, "choix" in (pa.nature, pb.nature)))
    return sorties


def analyser(d: Dossier) -> Sensibilite | None:
    """None si le site ne donne pas de plages, ou si le cas de base n'est pas chiffré."""
    if d.site.meta.plages is None or d.economie.refus or not d.site.conception:
        return None
    variables = {g.h for _, g in d.site.grandeurs()}
    plages = charger_plages(d.dossier / d.site.meta.plages, d.registre, variables)
    variations = [Variation(p, d.registre[p.id].valeur_lue(), {c: _effet(d, b) for c, b in (("bas", p.bas), ("haut", p.haut)) if b})
                  for p in plages]
    propres = {p.id for p in plages}
    suiveuses = {h for p in plages for b in (p.bas, p.haut) if b for h in b.valeurs} - propres
    extremes, pire = _extremes(d, variations)
    return Sensibilite(variations, _paires(d, variations), sorted((variables | set(HYPOTHESES_DE_METHODE)) - propres - suiveuses), sorted(suiveuses),
                       extremes, pire)
