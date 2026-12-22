"""Module 6 : note de calcul en Markdown, écrite à partir des Calcul tracés des modules 2 à 5.

La note ne calcule rien : elle met en forme. Chaque ligne de calcul donne la formule avec ses valeurs, le résultat et
les hypothèses que la formule utilise directement ; les autres viennent des lignes précédentes. L'annexe donne la
source et le niveau de chaque hypothèse, et les résultats finaux sur lesquels elle pèse.
Pas de date d'écriture dans le texte : à données égales, la note est identique au caractère près (vérifié par un test).
"""
from __future__ import annotations

import re

from .cee.moteur import EvaluationCEE
from .dossier import Dossier
from .site import ChaineEauChaude, EchangeurRecuperation, EtageDirect, EtagePAC
from .trace import HYPOTHESES_DE_METHODE, Calcul

MARQUE = "<!-- note écrite par chaleurfatale : ne pas modifier à la main -->"
NATURES = {"condenseur_froid": "condenseur du groupe froid", "huile_compresseur": "compresseur d'air (circuit d'huile)",
           "fumees": "fumées de la chaudière"}
NIVEAUX = {"A": "texte officiel ou donnée fabricant", "B": "guide ou statistique publiée", "C": "hypothèse d'ingénieur"}
NON_COMPTES = [
    "L'investissement : l'outil ne donne donc aucun temps de retour.",
    "L'entretien, les petites pompes des échangeurs et la perte de charge des fumées.",
    "La part de la prime gardée par le délégataire CEE : les primes affichées sont un maximum.",
    "La ventilation évitée au refroidisseur du groupe froid (gain oublié, donc dans le sens prudent).",
]
LIMITES = [
    "Un seul point de fonctionnement : pas de charge partielle, ni de calcul heure par heure.",
    "Le moteur vérifie un montage, il ne le conçoit pas : le choix des étages et des températures est un choix d'ingénieur.",
    "Un verdict « éligible sous réserve » n'est pas un accord : la lecture finale de la fiche revient à l'administration.",
]


# ---------------------------------------------------------------- mise en forme

def fr(texte: str) -> str:
    """Typographie française : virgule décimale, ×, →, espace avant %. Les versions (v0.5) ne changent pas."""
    if texte.startswith(("min(", "table(")):                  # la virgule sépare aussi les arguments
        texte = texte.replace(", ", " ; ")
    texte = re.sub(r"(?<![\w.])(\d+)\.(\d+)(?!\.?\d)", r"\1,\2", texte)
    texte = re.sub(r"(?<=[\d) ])x(?= )", "×", texte)
    return re.sub(r"(?<=\d)%", " %", texte).replace("->", "→")


def nombre(v: float, decimales: int | None = None) -> str:
    """4 chiffres significatifs, espace pour les milliers, virgule décimale."""
    if decimales is None:
        decimales = 0 if abs(v) >= 1000 else 1 if abs(v) >= 100 else 2 if abs(v) >= 10 else 3
        t = f"{v:,.{decimales}f}"
        t = t.rstrip("0").rstrip(".") if "." in t else t
    else:
        t = f"{v:,.{decimales}f}"
    return t.replace(",", " ").replace(".", ",")


def _cellule(texte: str) -> str:
    return texte.replace("|", "\\|").replace("\n", " ").strip()


def _tableau(entete: list[str], lignes: list[list[str]]) -> list[str]:
    return ["| " + " | ".join(entete) + " |", "|" + "---|" * len(entete),
            *("| " + " | ".join(_cellule(c) for c in l) + " |" for l in lignes), ""]


def _ids(ids) -> str:
    return " ".join(sorted(ids))


def _calculs(calculs: list[Calcul], prefixe: str = "") -> list[str]:
    lignes = []
    for c in calculs:
        nom = fr(c.nom.removeprefix(f"{prefixe} ")).replace("_", " ")
        nom = nom if nom.startswith("kWh") else nom[:1].upper() + nom[1:]
        unite = "" if c.u == "-" else f" {c.u}"
        lignes.append([nom, fr(c.formule), f"**{nombre(c.v)}**{unite}", _ids(c.directes)])
    return _tableau(["Grandeur", "Calcul", "Résultat", "Hypothèses"], lignes)


def titre_solution(sol, d: Dossier) -> str:
    if isinstance(sol, ChaineEauChaude):
        noms = [n for n, t in (("échangeur direct", EtageDirect), ("PAC", EtagePAC)) if any(isinstance(e, t) for e in sol.etages)]
        return f"eau chaude par {' et '.join(noms) or 'la vapeur seule'}"
    if isinstance(sol, EchangeurRecuperation):
        return f"récupération de chaleur sur le {NATURES[d.inventaire.source(sol.source).nature]}"
    return "économiseur sur les fumées de la chaudière"


# ---------------------------------------------------------------- parties

def _resultat(d: Dossier) -> list[str]:
    eco, evs = d.economie, {e.solution: e for e in d.evaluations}
    out = ["## 1. Résultat", ""]
    if eco.refus:
        out += [f"**Aucun chiffrage : {eco.refus}.** Le détail des contrôles en échec est en partie 3.", ""]
        return out
    t = eco.totaux
    part = f", soit {nombre(t['part_gaz'].v, 1)} % du gaz de la chaufferie" if "part_gaz" in t else ""
    out += [f"**Le projet économise {nombre(t['economie'].v, 0)} € par an et évite {nombre(t['co2_evite'].v, 1)} t de CO₂ par an.** "
            f"Il évite {nombre(t['gaz_evite'].v, 1)} MWh PCI de gaz par an{part}. "
            f"Les primes CEE atteindraient {nombre(t['prime'].v, 0)} €, versés une seule fois et sous réserve.", ""]
    lignes = []
    for sol in d.site.conception:
        c, ev = eco[sol.id], evs.get(sol.id)
        lignes.append([f"{sol.id}, {titre_solution(sol, d)}", nombre(c.gaz_evite.v, 1), nombre(c.economie.v, 0), nombre(c.co2_evite.v, 1),
                       nombre(c.prime.v, 0) if c.prime else "0", f"{ev.fiche} : {ev.verdict}" if ev else "aucune fiche visée"])
    lignes.append(["**Total**", *(f"**{nombre(t[k].v, n)}**" for k, n in (("gaz_evite", 1), ("economie", 0), ("co2_evite", 1), ("prime", 0))), ""])
    out += _tableau(["Solution", "Gaz évité (MWh PCI/an)", "Économie (€/an)", "CO₂ évité (t/an)", "Prime (€, une fois)", "Fiche CEE"], lignes)
    out += ["Les solutions sont calculées dans cet ordre : chacune s'applique à ce qui reste après la précédente.", ""]

    utilisees = _pesent(d)
    n = {k: sum(d.registre[h].niveau == k for h in utilisees) for k in NIVEAUX}
    out += ["### À lire avant d'utiliser ces chiffres", "",
            f"- **Fiabilité des données :** {len(utilisees)} hypothèses pèsent sur ces totaux, dont {n['C']} de niveau C "
            f"({NIVEAUX['C']}), {n['B']} de niveau B et {n['A']} de niveau A (annexe).",
            f"- **Dossier CEE :** {sum(c.statut == 'a_justifier' for e in d.evaluations for c in e.conditions)} points restent à justifier (partie 5)."]
    out += [f"- **Alerte :** {fr(a)}." for a in eco.alertes]
    cee: dict[str, list[str]] = {}                              # une même alerte n'est écrite qu'une fois
    for e in d.evaluations:
        for a in e.alertes if e.verdict != "refusée" else ():
            cee.setdefault(a, []).append(e.solution)
    out += [f"- **Alerte CEE, {', '.join(s)} :** {fr(a)}." for a, s in cee.items()]
    return out + [f"- **Non compté :** {x[0].lower()}{x[1:]}" for x in NON_COMPTES] + [""]


def _pesent(d: Dossier) -> dict[str, list[str]]:
    """Hypothèse -> résultats finaux sur lesquels elle pèse."""
    out: dict[str, list[str]] = {}
    for cle, nom in (("economie", "économie"), ("co2_evite", "CO₂"), ("prime", "prime")):
        for h in d.economie.totaux[cle].hypotheses if cle in d.economie.totaux else ():
            out.setdefault(h, []).append(nom)
    return out


def _site(d: Dossier) -> list[str]:
    out = ["## 2. Site : chaleur disponible et besoins", ""] + _calculs(list(d.inventaire.calculs()))
    out += ["### Quelles sources pour quels besoins", "",
            "Criblage automatique : une aide pour choisir un montage, pas une conception.", ""]
    return out + _tableau(["Source", "Besoin", "Piste", "Raison"],
                          [[NATURES[d.inventaire.source(p.source).nature], p.besoin.replace("_", " "), p.verdict, fr(p.motif)]
                           for p in d.pistes])


def _solutions(d: Dossier) -> list[str]:
    out = ["## 3. Solutions, dans l'ordre d'application", ""]
    par_id = {r.id: r for r in d.resultats}
    if not d.site.conception:
        return out + ["Aucune solution décrite.", ""]
    for r, titre in [*((par_id[s.id], titre_solution(s, d)) for s in d.site.conception), (par_id["bilan"], "")]:
        out += [f"### {r.id}, {titre}" if titre else "### Contrôles entre solutions", ""]
        # les relevés de données (T source, T sortie) sont déjà dans les formules
        out += _calculs([c for c in r.calculs.values() if c.formule != "donnée"], r.id) if titre else []
        echecs = [c for c in r.controles if not c.ok]
        if echecs:
            out += [f"**{len(echecs)} contrôle(s) en échec :**", "", *(f"- ÉCHEC, {c.nom} : condition non tenue, il faut {fr(c.detail)}" for c in echecs), ""]
        ok = [c for c in r.controles if c.ok]
        if ok:
            out += ["Contrôles tenus :", "", *(f"- {c.nom} : {fr(c.detail)}" for c in ok), ""]
    return out


def _cee(d: Dossier) -> list[str]:
    out = ["## 4. Certificats d'économies d'énergie", ""]
    if not d.evaluations:
        return out + ["Aucune fiche visée.", ""]
    for ev in d.evaluations:
        out += [f"### {ev.solution}, {ev.fiche} v{ev.version} : {ev.verdict}", ""]
        mots = {"ok": "tenue", "refus": "**REFUS**", "non_modelise": "**non modélisé**"}
        out += _tableau(["Condition", "Résultat", "Détail"],
                        [[c.nom, mots[c.statut], fr(c.detail)] for c in ev.conditions if c.statut != "a_justifier"])
        calculs = [*ev.calculs.values(), *([ev.kWh_cumac] if ev.kWh_cumac else [])]
        out += _calculs(calculs, ev.solution) if calculs else []
    return out


def _justifier(evs: list[EvaluationCEE]) -> list[str]:
    out = ["## 5. Points à justifier avant un dépôt CEE", ""]
    if not any(c.statut == "a_justifier" for e in evs for c in e.conditions):
        return out + ["Aucun.", ""]
    for ev in evs:
        points = [c for c in ev.conditions if c.statut == "a_justifier"]
        if points:
            out += [f"### {ev.solution}, {ev.fiche}", "", *(f"- [ ] **{c.nom} :** {fr(c.detail)}" for c in points), ""]
    return out


def _economie(d: Dossier) -> list[str]:
    out = ["## 6. Euros, CO₂ et primes", ""]
    if d.economie.refus:
        return out + [f"{d.economie.refus[0].upper()}{d.economie.refus[1:]}.", ""]
    for c in d.economie.solutions:
        out += [f"### {c.solution}", "", *_calculs(c.calculs(), c.solution)]
        if c.prime is None:
            out += [f"Pas de prime : {c.motif_prime}.", ""]
    return out + ["### Total", "", *_calculs(list(d.economie.totaux.values()))]


def _annexe(d: Dossier) -> list[str]:
    pesent = _pesent(d)
    citees = {h for c in _tous_les_calculs(d) for h in c.hypotheses}
    # une hypothèse peut servir à un contrôle sans entrer dans un calcul : elle reste dans l'annexe
    citees |= {g.h for _, g in d.site.grandeurs()} | set(HYPOTHESES_DE_METHODE)
    out = ["## Annexe : hypothèses", "", "Niveaux : " + " ; ".join(f"{k}, {v}" for k, v in NIVEAUX.items()) + ".", ""]
    lignes = []
    for h in sorted(citees):
        x = d.registre[h]
        lignes.append([h, x.parametre, fr(x.valeur) + ("" if x.unite in ("-", "PRG") else f" {x.unite}"), x.niveau, fr(x.source), fr(x.a_faire),
                       ", ".join(pesent.get(h, [])) or "contrôle ou information"])
    out += _tableau(["Id", "Paramètre", "Valeur", "Niveau", "Source", "À faire", "Pèse sur"], lignes)
    autres = sorted(set(d.registre) - citees)
    if autres:
        out += [f"Au registre mais non utilisées ici : {', '.join(f'{h} ({fr(d.registre[h].parametre)})' for h in autres)}.", ""]
    return out


def _tous_les_calculs(d: Dossier) -> list[Calcul]:
    return [*d.inventaire.calculs(), *(c for r in d.resultats for c in r.calculs.values()),
            *(c for e in d.evaluations for c in [*e.calculs.values(), *([e.kWh_cumac] if e.kWh_cumac else [])]),
            *(c for s in d.economie.solutions for c in s.calculs()), *d.economie.totaux.values()]


def rediger(d: Dossier) -> str:
    m = d.site.meta
    out = [MARQUE, f"# Note de calcul : {m.nom}", "",
           f"Pré-diagnostic de chaleur fatale et de certificats d'économies d'énergie (CEE). Version {m.version} du cas, "
           f"projet engagé le {m.date_projet:%d/%m/%Y}."]
    if m.fictif:
        out += ["", "> **Cas d'étude fictif.** Le site n'existe pas ; ses données sont des hypothèses, listées en annexe."]
    out += ["", *_resultat(d), *_site(d), *_solutions(d), *_cee(d), *_justifier(d.evaluations), *_economie(d),
            "## 7. Limites de la méthode", "", *(f"- {x}" for x in LIMITES), "", *_annexe(d)]
    return "\n".join(out).rstrip() + "\n"
