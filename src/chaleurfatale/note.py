"""Module 6 : note de calcul en Markdown, écrite à partir des Calcul tracés des modules 2 à 5.

La note ne calcule rien : elle met en forme. Chaque ligne de calcul donne la formule avec ses valeurs, le résultat et
les hypothèses que la formule utilise directement ; les autres viennent des lignes précédentes. L'annexe donne la
source, le niveau et le rôle de chaque hypothèse : totaux où elle entre, contrôles et conditions qu'elle peut faire échouer.
Pas de date d'écriture dans le texte : à données égales, la note est identique au caractère près (vérifié par un test).
"""
from __future__ import annotations

import math
import re

from .cee.moteur import EvaluationCEE
from .dossier import Dossier
from .investissement import BORNES, HORIZONS, SANS_CAPEX, Investissement, Ligne, rentabilite
from .site import ChaineEauChaude, EchangeurRecuperation, EtageDirect, EtagePAC
from .sensibilite import Bout, Sensibilite, Variation
from .thermo.eau import CP_KJ_KG_K, CP_KWH_M3_K
from .trace import HYPOTHESES_DE_METHODE, Calcul

MARQUE = "<!-- note écrite par chaleurfatale : ne pas modifier à la main -->"
NATURES = {"condenseur_froid": "condenseur du groupe froid", "huile_compresseur": "compresseur d'air (circuit d'huile)",
           "fumees": "fumées de la chaudière"}
NIVEAUX = {"A": "texte officiel, table de référence ou donnée fabricant", "B": "guide ou statistique publiée", "C": "hypothèse d'ingénieur"}
SEUIL_AFFICHAGE = 0.01             # une hypothèse qui change le total de moins de 1 % n'est citée que par son numéro
TOTAUX = {"economie": "économie", "co2_evite": "CO₂", "prime": "prime"}
NON_COMPTES = [
    "L'investissement : l'outil ne donne donc aucun temps de retour.",
    "L'entretien, les petites pompes des échangeurs et la perte de charge des fumées.",
    "Le stockage d'eau chaude et ses pertes : le calcul étale le besoin de la journée sur toutes les heures de production.",
    "L'abonnement des énergies : les prix moyens le contiennent, mais le projet ne l'évite pas (gain un peu surestimé).",
    "La part de la prime gardée par le délégataire CEE.",
    "La ventilation évitée au refroidisseur du groupe froid (gain oublié, donc dans le sens prudent).",
]
LIMITES = [
    "Un seul point de fonctionnement : pas de charge partielle, ni de calcul heure par heure.",
    "Le moteur vérifie un montage, il ne le conçoit pas : le choix des étages et des températures est un choix d'ingénieur.",
    "La récupération sur l'appoint ne réduit pas à son tour le débit d'appoint : effet de second ordre, négligé.",
    "Si un seul contrôle de montage échoue, l'ensemble n'est pas chiffré : il faut revoir ou retirer la solution en cause.",
    "Un verdict « éligible sous réserve » n'est pas un accord : la lecture finale de la fiche revient à l'administration.",
]


# ---------------------------------------------------------------- mise en forme

def fr(texte: str) -> str:
    """Typographie française : virgule décimale, ×, →, espace avant %. Versions, articles, fichiers et adresses ne changent pas."""
    if texte.startswith(("min(", "table(")):                  # la virgule sépare aussi les arguments
        texte = texte.replace(", ", " ; ")
    texte = re.sub(r"https?://\S+|(?<![\w.])(?<!version )(?<!article )(\d+)\.(\d+)(?!\.?\w)",
                   lambda m: f"{m[1]},{m[2]}" if m[1] else m[0], texte)
    texte = re.sub(r"(?<=[\d)] )x(?= )|(?<= )x(?= [\d(])", "×", texte)            # un x entre deux mots reste un x
    return re.sub(r"(?<=\d)%", " %", texte).replace("->", "→")


def nombre(v: float, decimales: int | None = None) -> str:
    """4 chiffres significatifs (tous les chiffres au-delà de 1000), espace pour les milliers, virgule décimale."""
    if decimales is None:
        decimales = max(0, 3 - math.floor(math.log10(abs(v)))) if v else 0
        t = f"{v:,.{decimales}f}"
        t = t.rstrip("0").rstrip(".") if "." in t else t
    else:
        t = f"{v:,.{decimales}f}"
    t = t.replace(",", " ").replace(".", ",")
    return t if re.search("[1-9]", t) else t.removeprefix("-")                       # jamais « -0 »


def environ(v: float, chiffres: int = 3) -> str:
    """Arrondi à 3 chiffres significatifs, pour les phrases : les données ne valent pas mieux."""
    return nombre(round(v, chiffres - 1 - math.floor(math.log10(abs(v))))) if v else "0"


def ecart(v: float | None, decimales: int = 0) -> str:
    """Nombre avec son signe ; « bloqué » si rien n'est chiffré."""
    if v is None:
        return "bloqué"
    t = nombre(v, decimales)
    return f"+{t}" if v > 0 and re.search("[1-9]", t) else t


def _cellule(texte: str) -> str:
    return re.sub(r"\s+", " ", texte.replace("|", "\\|")).strip()


def _registre(texte: str) -> str:
    """Texte libre du registre ou du site : sur une ligne, sans mise en forme involontaire."""
    return re.sub(r"([*`]|<(?=[A-Za-z/!]))", r"\\\1", _cellule(fr(texte)).replace("\\|", "|"))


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
    return "économiseur sur les fumées de la chaudière" + (f" {sol.chaudiere}" if len(d.inventaire.chaudieres) > 1 else "")


def _montage(sol, d: Dossier) -> list[str]:
    """Le montage de la chaîne d'eau chaude en une phrase, tel que le calcul le suppose."""
    if not isinstance(sol, ChaineEauChaude):
        return []
    phrases = [f"l'eau passe par {len(sol.etages)} étage(s) successifs ; chaque étage qui puise dans la source reçoit l'eau à "
               f"{nombre(d.inventaire.source(sol.source).T_disponible.v)} °C (branches parallèles)"]
    for k, e in enumerate(sol.etages, start=1):
        if isinstance(e, EtagePAC):
            phrases.append(f"à l'étage {k}, l'évaporateur est " + ("séparé de la boucle existante par une bouteille de découplage, avec sa pompe dédiée"
                           if e.raccordement_source.v == "decouple" else "piqué directement sur la boucle existante"))
            if e.recirculation.v:
                phrases.append(f"{nombre(e.recirculation.v)} volume(s) d'eau déjà chauffée reviennent à l'entrée du condenseur pour 1 volume d'eau neuve")
    return ["Montage supposé : " + " ; ".join(phrases) + ".", ""]


# ---------------------------------------------------------------- parties

def _resultat(d: Dossier, s: Sensibilite | None, i: Investissement | None) -> list[str]:
    eco, evs = d.economie, {e.solution: e for e in d.evaluations}
    out = ["## 1. Résultat", ""]
    if eco.refus:
        out += [f"**Aucun chiffrage : {eco.refus}.** Le détail des contrôles en échec est en partie 3.", ""]
        return out
    if not d.site.conception:
        return out + ["**Aucune solution étudiée : ni gain, ni prime.**", ""]
    t = eco.totaux
    euros, co2 = t["economie"].v, t["co2_evite"].v
    part = f", soit {nombre(t['part_gaz'].v, 1)} % du gaz de la chaufferie" if "part_gaz" in t else ""
    out += ["**Le projet " + (f"économiserait environ {environ(euros)} € par an" if euros >= 0 else f"coûterait environ {environ(-euros)} € de plus par an")
            + " et " + (f"éviterait environ {environ(co2)} t de CO₂ par an" if co2 >= 0 else f"émettrait environ {environ(-co2)} t de CO₂ de plus par an")
            + f".** Il éviterait environ {environ(t['gaz_evite'].v)} MWh PCI de gaz par an{part}. " + _phrase_prime(d), ""]
    lignes = []
    for sol in d.site.conception:
        c, ev = eco[sol.id], evs.get(sol.id)
        lignes.append([f"{sol.id}, {titre_solution(sol, d)}", nombre(c.gaz_evite.v, 1), nombre(c.economie.v, 0), nombre(c.co2_evite.v, 1),
                       nombre(c.prime.v, 0) if c.prime else "0", f"{ev.fiche} : {ev.verdict}" if ev else "aucune fiche visée"])
    lignes.append(["**Total**", *(f"**{nombre(t[k].v, n)}**" for k, n in (("gaz_evite", 1), ("economie", 0), ("co2_evite", 1), ("prime", 0))), ""])
    out += _tableau(["Solution", "Gaz évité (MWh PCI/an)", "Économie (€/an)", "CO₂ évité (t/an)", "Prime (€, une fois)", "Fiche CEE"], lignes)
    out += ["Les solutions sont calculées dans cet ordre : chacune s'applique à ce qui reste après la précédente. "
            "Le tableau garde la précision du calcul, pas celle des données.", ""]

    return out + ["### À lire avant d'utiliser ces chiffres", "", *a_lire(d, s, i), ""]


def a_lire(d: Dossier, s: Sensibilite | None, i: Investissement | None = None) -> list[str]:
    """Réserves à lire avec les totaux (chiffrage non refusé), une par ligne. L'interface affiche la même liste."""
    eco, t = d.economie, d.economie.totaux
    utilisees = {h for cle in TOTAUX if cle in t for h in t[cle].hypotheses}
    n = {k: sum(d.registre[h].niveau == k for h in utilisees) for k in NIVEAUX}
    out = [f"- **Point fragile :** {_registre(x)}" for x in d.site.meta.points_fragiles]
    out += [f"- **Sans marge, {r.id} :** {c.nom} ({fr(c.detail)}). Le moindre écart défavorable sur {_ids(c.hypotheses)} fait échouer ce contrôle : "
            "le montage est alors à revoir." for r in d.resultats for c in r.controles if c.sans_marge]
    out += [f"- **Fiabilité des données :** {len(utilisees)} hypothèses entrent dans ces totaux, dont {n['C']} de niveau C "
            f"({NIVEAUX['C']}), {n['B']} de niveau B et {n['A']} de niveau A (annexe).",
            f"- **Dossier CEE :** {sum(len(_points(e)) for e in d.evaluations)} points restent à justifier (partie 5)."]
    out += _alertes_sensibilite(d, s) if s else []
    out += [f"- **Alerte :** {fr(a)}." for a in eco.alertes]
    cee: dict[str, list[str]] = {}                              # une même alerte n'est écrite qu'une fois
    for e in d.evaluations:
        for a in e.alertes if e.verdict != "refusée" else ():
            cee.setdefault(a, []).append(e.solution)
    out += [f"- **Alerte CEE, {', '.join(s)} :** {fr(a)}." for a, s in cee.items()]
    investissement, entretien, *reste = NON_COMPTES
    if i and i.renseigne:
        investissement = "L'investissement saisi : il n'entre que dans le temps de retour (partie 6)."
    if i and len(i.total.sans_entretien) < len(i.postes):
        entretien = "L'entretien saisi : il n'entre que dans le temps de retour et le CAPEX cible (partie 6), pas dans l'économie annuelle."
        reste = ["Les petites pompes des échangeurs et la perte de charge des fumées.", *reste]
    return out + [f"- **Non compté :** {x[0].lower()}{x[1:]}" for x in (investissement, entretien, *reste)]


def _bornes(s: Sensibilite, base: float) -> tuple[str, str]:
    """Bornes de l'économie, arrondies à 2 chiffres ; à 3 si la fourchette est étroite, pour ne pas en exclure la base."""
    bas, haut = s.fourchette("economie")
    chiffres = 2 if bas + haut > 0.1 * abs(base) else 3
    return environ(base - bas, chiffres), environ(base + haut, chiffres)


def _alertes_sensibilite(d: Dossier, s: Sensibilite) -> list[str]:
    out = []
    base = d.economie.totaux["economie"].v
    incertaines = [v for v in s.classement("economie") if v.plage.nature == "incertitude" and v.amplitude("economie") >= 0.5][:3]
    if incertaines:
        bas, haut = _bornes(s, base)
        pire = f" ; environ {environ(s.extremes[0], 2)} € si toutes jouent contre le projet" + (f" ; dans ce cas, {fr(s.pire)}" if s.pire else "") if s.extremes else ""
        premieres = ", ".join(f"{d.registre[v.plage.id].parametre} [{v.plage.id}]" for v in incertaines)
        out += [f"- **Fourchette :** plutôt entre {bas} et {haut} € par an, si les erreurs sur les données se compensent en partie{pire} "
                "(partie 7). Les points fragiles sans plage de variation et les choix du site n'y sont pas : "
                f"ce n'est donc pas un minimum. À vérifier en premier : {_registre(premieres)}."]
    seules = [e for v in s.variations if v.plage.nature == "incertitude" for e in v.effets.values() if _perte(e.basculement)]
    a_deux = [p for p in s.paires if not p.avec_choix and _perte(p.basculement)]
    if seules or a_deux:
        exemple = _nom_bout(seules[0].bout, d) if seules else f"{_nom_bout(a_deux[0].a, d)} et {_nom_bout(a_deux[0].b, d)}"
        out += ["- **Prime fragile :** " + ("une seule donnée défavorable" if seules else "deux données défavorables ensemble")
                + f" {'peut' if seules else 'peuvent'} suffire à faire refuser une fiche, par exemple {exemple} (partie 7)."]
    return out


def _perte(texte: str) -> bool:
    return "refusée pour" in texte


def _nom_bout(b: Bout, d: Dossier) -> str:
    h, v = next(iter(b.valeurs.items()))
    return f"{h} à {_valeur(h, v, d)}"


def _phrase_prime(d: Dossier) -> str:
    prime, incomplet = d.economie.totaux["prime"].v, any(e.verdict == "non modélisée" for e in d.evaluations)
    if not prime:
        return "Aucune prime CEE n'est calculée" + (" : une fiche visée n'est pas modélisée." if incomplet else ".")
    return (f"Les primes CEE {'connues ' if incomplet else ''}atteindraient environ {environ(prime)} €, versés une seule fois, sous réserve "
            "et avant la part du délégataire.")


def _points(e: EvaluationCEE) -> list:
    """Points à justifier ; aucun si la fiche est refusée : il n'y a pas de dossier à monter."""
    return [] if e.verdict == "refusée" else [c for c in e.conditions if c.statut == "a_justifier"]


def _roles(d: Dossier) -> dict[str, list[str]]:
    """Hypothèse -> totaux dont le calcul l'utilise, puis contrôles et conditions qu'elle peut faire échouer."""
    out: dict[str, list[str]] = {}
    for cle, nom in TOTAUX.items():
        for h in d.economie.totaux[cle].hypotheses if cle in d.economie.totaux else ():
            out.setdefault(h, []).append(nom)
    for nom, ensembles in (("contrôle du montage", [c.hypotheses for r in d.resultats for c in r.controles]),
                           ("condition CEE", [c.hypotheses for e in d.evaluations for c in e.conditions])):
        for h in set().union(*ensembles):
            out.setdefault(h, []).append(nom)
    return out


def _site(d: Dossier) -> list[str]:
    out = ["## 2. Site : chaleur disponible et besoins", ""] + _calculs(list(d.inventaire.calculs()))
    out += [f"{nombre(CP_KWH_M3_K, 4)} kWh/(m³.K) = {nombre(CP_KJ_KG_K)} × 1000 / 3600 : énergie pour chauffer 1 m³ d'eau de 1 K [H09].", ""]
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
    for r, titre, montage in [*((par_id[s.id], titre_solution(s, d), _montage(s, d)) for s in d.site.conception), (par_id["bilan"], "", [])]:
        out += [f"### {r.id}, {titre}" if titre else "### Contrôles entre solutions", "", *montage]
        # les relevés de données (T source, T sortie) sont déjà dans les formules
        out += _calculs([c for c in r.calculs.values() if c.formule != "donnée"], r.id) if titre else []
        echecs = [c for c in r.controles if not c.ok]
        if echecs:
            out += [f"**{len(echecs)} contrôle(s) en échec :**", "", *(f"- ÉCHEC, {c.nom} : condition non tenue, il faut {fr(c.detail)}" for c in echecs), ""]
        ok = [c for c in r.controles if c.ok]
        if ok:
            out += ["Contrôles tenus :", "", *(f"- {c.nom} : {fr(c.detail)}" + (" (**marge nulle**)" if c.sans_marge else "") for c in ok), ""]
    return out


def _cee(d: Dossier) -> list[str]:
    out = ["## 4. Certificats d'économies d'énergie", ""]
    if not d.evaluations:
        return out + ["Aucune fiche visée.", ""]
    for ev in d.evaluations:
        out += [f"### {ev.solution}, {ev.fiche} v{ev.version} : {ev.verdict}", ""]
        if ev.texte_officiel:
            libelle, url = ev.texte_officiel
            out += [f"Texte lu : [{libelle}]({url})" + (f", le {ev.lu_le:%d/%m/%Y}" if ev.lu_le else "") + "."
                    + (f" Durée de vie conventionnelle : {ev.duree_vie_ans} ans." if ev.duree_vie_ans else ""), ""]
        mots = {"ok": "tenue", "refus": "**REFUS**", "non_modelise": "**non modélisé**"}
        out += _tableau(["Condition", "Résultat", "Détail"],
                        [[c.nom, mots[c.statut], fr(c.detail)] for c in ev.conditions if c.statut != "a_justifier"])
        calculs = [*ev.calculs.values(), *([ev.kWh_cumac] if ev.kWh_cumac else [])]
        out += _calculs(calculs, ev.solution) if calculs else []
    return out


def _justifier(evs: list[EvaluationCEE]) -> list[str]:
    out = ["## 5. Points à justifier avant un dépôt CEE", ""]
    if not any(_points(e) for e in evs):
        return out + ["Aucun.", ""]
    for ev in evs:
        points = _points(ev)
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


def _ans(c: Calcul | None) -> str:
    return "" if not c else "plus de 100 ans" if c.v > 100 else f"{nombre(c.v, 1)} ans"


def cibles(i: Investissement) -> list[str]:
    """Tableau du CAPEX cible. L'interface affiche le même."""
    def cellule(x: Ligne, n: int) -> str:
        if not x.cible:
            return "aucun"
        if not x.cible_avec_prime:
            return f"{nombre(x.cible[n].v, 0)} (aucune prime)"
        return f"{nombre(x.cible_avec_prime[n].v, 0)} (sans prime : {nombre(x.cible[n].v, 0)})"
    return _tableau(["Poste", "Économie nette (€/an)", *(f"Retour en {n} ans (€)" for n in HORIZONS)],
                    [[x.nom, nombre(x.nette.v, 0), *(cellule(x, n) for n in HORIZONS)] for x in i.lignes])


def retours(i: Investissement) -> list[str]:
    """Tableau des temps de retour, une ligne par borne renseignée, même en partie. L'interface affiche le même."""
    lignes = []
    for x in i.lignes:
        vus = [(b, r) for b, r in x.retours.items() if r.motif != SANS_CAPEX]       # une borne commencée dit ce qui lui manque
        if not vus:
            lignes.append([x.nom, "", "", SANS_CAPEX, "", ""])
        for b, r in vus:
            lignes.append([x.nom, BORNES[b], nombre(r.capex.v, 0) if r.capex else "", _ans(r.brut) or r.motif,
                           _ans(r.avec_prime) or ("" if r.motif else "aucune prime"), _ans(r.sans_prime_pac)])
    return _tableau(["Poste", "Borne", "CAPEX (€ HT)", "TRB brut", "TRB avec prime", "TRB sans la prime de la PAC"], lignes)


def reserves_couts(i: Investissement) -> list[str]:
    """Ce qu'il faut lire avec les deux tableaux. L'interface affiche la même liste."""
    out = []
    if i.total.sans_entretien:
        out.append(f"- **Entretien non renseigné, donc non déduit :** {' ; '.join(i.total.sans_entretien)}. Les temps de retour et le CAPEX cible sont trop favorables.")
    if i.renseigne:
        out += [f"- **Coûts de {x.nom} :** " + (f"{_registre(x.source)}." if x.source else "sans source indiquée.")
                for x in i.postes if any(r.capex for r in x.retours.values())]
        out.append("- **Taille des équipements :** un devis vaut pour une taille donnée. Il est à revoir si les données du site changent.")
    if any("_" in x.id for x in i.postes):         # postes d'une chaîne d'eau chaude
        out.append("- **Ballon d'eau chaude :** s'il en faut un, le compter dans les réseaux du premier poste de la chaîne d'eau chaude. Son prix n'est pas compté sinon.")
    out.append("- **Incertitude :** l'économie utilisée est la valeur centrale du calcul. Sa propre incertitude s'ajoute à celle des coûts.")
    return out + [f"- **Alerte :** {fr(a)}." for a in i.alertes] + [
        "- **Ordre des postes :** chaque économie suppose les postes précédents déjà faits. L'économie de la PAC est celle de son étage, les solutions suivantes ne changeant pas : sans elle, ces solutions économiseraient un peu plus.",
        "- **Primes :** sous réserve et avant la part du délégataire. La prime de la chaîne d'eau chaude est attribuée à la PAC, s'il y en a une.",
        "- **Temps de retour simple :** ni actualisation, ni évolution des prix, ni impôt."]


def _investissement(i: Investissement | None) -> list[str]:
    if i is None:
        return []
    detail = [c for x in i.lignes for c in x.calculs() if "CAPEX cible" not in c.nom] if i.renseigne else []
    return ["### Investissement et temps de retour", "",
            "Aucun coût n'est proposé par l'outil : il n'y a de temps de retour que si l'utilisateur saisit un CAPEX.", "",
            *retours(i), "**CAPEX cible :** coût total, tout compris, à ne pas dépasser pour être remboursé dans le délai.", "", *cibles(i),
            *reserves_couts(i), "", *(_calculs(detail) if detail else [])]


def _valeur(h: str, v: float | str, d: Dossier) -> str:
    unite = d.registre[h].unite
    return (nombre(v) if isinstance(v, float) else v.replace("_", " ")) + ("" if unite in ("-", "PRG") else f" {unite}")


def _bout(b: Bout | None, d: Dossier) -> str:
    """« 33 °C (H17 = 28 °C) » : la valeur, puis celles qui la suivent."""
    if b is None:
        return ""
    premiere, *suivantes = (_valeur(h, v, d) for h, v in b.valeurs.items())
    ids = list(b.valeurs)[1:]
    return premiere + (f" (avec {', '.join(f'{h} = {v}' for h, v in zip(ids, suivantes))})" if ids else "")


def _classement(variations: list[Variation], cle: str, d: Dossier) -> list[str]:
    def cote(v: Variation, c: str) -> list[str]:
        return [_valeur(v.plage.id, v.effets[c].bout.valeur, d), ecart(getattr(v.effets[c], cle))] if c in v.effets else ["", ""]
    entete = ["Hypothèse", "Nature", "Base", "Valeur basse", "Écart (€)", "Valeur haute", "Écart (€)"]
    return _tableau(entete, [[f"{v.plage.id}, {_registre(d.registre[v.plage.id].parametre)}", v.plage.nature, _valeur(v.plage.id, v.base, d), *cote(v, "bas"), *cote(v, "haut")]
                             for v in variations])


def _regrouper(paires: list[tuple[str, str]]) -> list[tuple[str, list[str]]]:
    """Couples écrits « A, avec B ou C » : on commence par la valeur la plus souvent en cause."""
    reste, out = list(paires), []
    while reste:
        noms = [n for p in reste for n in p]
        a = max(noms, key=noms.count)
        out.append((a, [y if x == a else x for x, y in reste if a in (x, y)]))
        reste = [p for p in reste if a not in p]
    return out


def _sensibilite(d: Dossier, s: Sensibilite) -> list[str]:
    out = ["## 7. Sensibilité : ce qui change le résultat", "",
           "Chaque hypothèse varie entre deux valeurs plausibles et tout le calcul est refait. Le reste ne bouge pas, sauf les hypothèses qui en "
           "dépendent physiquement (notées « avec » dans le dernier tableau). Les plages sont "
           "écrites par l'ingénieur, avec leur motif à la fin de cette partie. « Incertitude » : valeur à mesurer ou à faire confirmer. "
           "« Choix » : taille du site, horaires ou conception, connus ou décidés avant le projet.", ""]
    for cle, titre, unite in (("economie", "Effet sur l'économie annuelle", "€/an"), ("prime", "Effet sur les primes CEE", "€, une fois")):
        base = d.economie.totaux[cle].v
        ordre = s.classement(cle)
        seuil = SEUIL_AFFICHAGE * abs(base)
        fortes = [v for v in ordre if v.amplitude(cle) >= max(seuil, 0.5) or any(e.basculement for e in v.effets.values())]
        faibles = [v.plage.id for v in ordre if v not in fortes and v.amplitude(cle) >= 0.5]
        out += [f"### {titre} (base : {nombre(base, 0)} {unite})", "", *(_classement(fortes, cle, d) if fortes else ["Aucun effet notable.", ""])]
        if faibles:
            out += [f"Effet inférieur à {SEUIL_AFFICHAGE:.0%} de la base : ".replace("%", " %") + f"{_ids(faibles)}. Aucun effet pour les autres.", ""]
    co2 = "; ".join(f"{v.plage.id}, {_registre(d.registre[v.plage.id].parametre)} ({' / '.join(ecart(x, 1) for x in v.ecarts('co2'))})"
                    for v in s.classement("co2")[:3])
    out += [f"**CO₂ (base : {nombre(d.economie.totaux['co2_evite'].v, 1)} t/an).** Effets les plus forts, en t/an : {co2.replace(';', ' ;')}.", ""]
    base = d.economie.totaux["economie"].v
    bas, haut = _bornes(s, base)
    extremes = (f"Si toutes jouaient du même côté, on irait d'environ {environ(s.extremes[0], 2)} à {environ(s.extremes[1], 2)} €/an (cas recalculés). "
                if s.extremes else "")
    out += [f"**Fourchette de l'économie : {bas} à {haut} €/an.** Elle cumule les seules incertitudes par la racine de la somme des carrés : on suppose "
            f"qu'elles sont indépendantes et se compensent en partie. {extremes}"
            "Ce sont des ordres de grandeur, pas des probabilités.", "", "### Ce qui fait basculer une prime ou le chiffrage", ""]
    seuls = [(v, e) for v in s.variations for e in v.effets.values() if e.bascules]
    if seuls:
        out += ["Hypothèses qui suffisent seules :", ""]
        for v, e in seuls:
            etapes = [f"{fr(b.texte)}, " + (f"à partir de {_valeur(v.plage.id, b.seuil, d)} environ" if b.seuil is not None
                                            else f"avec {_valeur(v.plage.id, e.bout.valeur, d)}") for b in e.bascules]
            out += [f"- **{v.plage.id}, {_registre(d.registre[v.plage.id].parametre)} (base {_valeur(v.plage.id, v.base, d)}) :** {' ; puis '.join(etapes)}."]
        out += [""]
    else:
        out += ["Dans les plages choisies, aucune hypothèse ne suffit à elle seule.", ""]
    nulles = {h for r in d.resultats for c in r.controles if c.sans_marge for h in c.hypotheses}
    if nulles:
        out += [f"Attention aux contrôles sans marge de la partie 1 : ce constat suppose que {_ids(nulles)} bougent ensemble, comme indiqué dans les plages. "
                "Si l'une bouge et que la conception ne suit pas, plus rien n'est chiffré.", ""]
    if any(_points(e) for e in d.evaluations):
        out += ["Les lectures de fiche à confirmer (partie 5) ne sont pas des plages : une réponse défavorable de l'administration peut faire perdre une prime "
                "quelles que soient les données.", ""]
    justes = [f"{_nom_bout(e.bout, d)} ({', '.join(e.sans_marge)})" for v in s.variations for e in v.effets.values() if e.sans_marge]
    if justes:
        out += [f"Tiennent tout juste au bout de leur plage : {fr(' ; '.join(justes))}.", ""]
    for avec_choix, titre in ((False, "Deux incertitudes ensemble, donc un risque réel tant qu'elles ne sont pas mesurées :"),
                              (True, "Couples avec au moins un choix, donc à éviter par la conception :")):
        groupes: dict[str, list[tuple[str, str]]] = {}
        for p in s.paires:
            if p.avec_choix == avec_choix:
                groupes.setdefault(p.basculement, []).append((_nom_bout(p.a, d), _nom_bout(p.b, d)))
        if groupes:
            out += [titre, ""]
            for x, paires in groupes.items():
                out += [f"- **{fr(x)[:1].upper()}{fr(x)[1:]}**", *(f"  - {a}, avec {' ou '.join(l)}" for a, l in _regrouper(paires))]
            out.append("")
    if s.paires:
        out += ["« Plus rien n'est chiffré » : l'outil refuse le montage tel quel, il faudrait le redessiner. Les combinaisons de trois hypothèses ne sont pas testées.", ""]
    out += ["### Plages utilisées", ""]
    out += _tableau(["Id", "Nature", "Valeur basse", "Base", "Valeur haute", "Motif"],
                    [[v.plage.id, v.plage.nature, _bout(v.plage.bas, d), _valeur(v.plage.id, v.base, d), _bout(v.plage.haut, d), _registre(v.plage.motif)]
                     for v in s.variations])
    if s.non_testees:
        out += [f"Sans plage, donc non testées : {_ids(s.non_testees)}."
                + (f" Ne varient qu'avec une autre : {_ids(s.suiveuses)}." if s.suiveuses else ""), ""]
    return out


def _annexe(d: Dossier) -> list[str]:
    roles = _roles(d)
    citees = {h for c in _tous_les_calculs(d) for h in c.hypotheses}
    # une hypothèse peut servir à un contrôle sans entrer dans un calcul : elle reste dans l'annexe
    citees |= {g.h for _, g in d.site.grandeurs()} | set(HYPOTHESES_DE_METHODE) | set(roles)
    citees |= {h for x in d.site.meta.points_fragiles for h in re.findall(r"H\d{2}", x)}
    out = ["## Annexe : hypothèses", "", "Niveaux : " + " ; ".join(f"{k}, {v}" for k, v in NIVEAUX.items()) + ".", "",
           "Rôle : « économie », « CO₂ » ou « prime » si l'hypothèse entre dans la formule de ce total (son effet peut être nul, par exemple "
           "dans un min() où une autre valeur est plus petite) ; « contrôle du montage » si elle peut le faire échouer, et alors le montage n'est plus "
           "chiffré ; « condition CEE » si elle peut faire refuser ou discuter la fiche.", ""]
    lignes = []
    for h in sorted(citees):
        x = d.registre[h]
        lignes.append([h, _registre(x.parametre), _registre(x.valeur) + ("" if x.unite in ("-", "PRG") else f" {x.unite}"), x.niveau,
                       _registre(x.source), _registre(x.a_faire), ", ".join(roles.get(h, [])) or "information"])
    out += _tableau(["Id", "Paramètre", "Valeur", "Niveau", "Source", "À faire", "Rôle"], lignes)
    autres = sorted(set(d.registre) - citees)
    if autres:
        out += [f"Au registre mais non utilisées ici : {', '.join(f'{h} ({_registre(d.registre[h].parametre)})' for h in autres)}.", ""]
    return out


def _tous_les_calculs(d: Dossier) -> list[Calcul]:
    return [*d.inventaire.calculs(), *(c for r in d.resultats for c in r.calculs.values()),
            *(c for e in d.evaluations for c in [*e.calculs.values(), *([e.kWh_cumac] if e.kWh_cumac else [])]),
            *(c for s in d.economie.solutions for c in s.calculs()), *d.economie.totaux.values()]


def rediger(d: Dossier, s: Sensibilite | None = None, avertissement: str = "", i: Investissement | None = None) -> str:
    """avertissement : affiché en tête, par exemple pour une variante dont des valeurs ont été changées dans l'interface.
    i : temps de retour calculé avec des coûts saisis ; par défaut, sans aucun coût."""
    i = i or rentabilite(d)
    m = d.site.meta
    out = [MARQUE, f"# Note de calcul : {m.nom}", "",
           f"Pré-diagnostic de chaleur fatale et de certificats d'économies d'énergie (CEE). " + (f"Version {m.version} du cas, projet" if m.version else "Projet")
           + f" engagé le {m.date_projet:%d/%m/%Y}."]
    if m.fictif:
        out += ["", "> **Cas d'étude fictif.** Le site n'existe pas ; ses données sont des hypothèses, listées en annexe."]
    if avertissement:
        out += ["", f"> {avertissement}"]
    out += ["", *_resultat(d, s, i), *_site(d), *_solutions(d), *_cee(d), *_justifier(d.evaluations), *_economie(d), *_investissement(i),
            *(_sensibilite(d, s) if s else []), f"## {8 if s else 7}. Limites de la méthode", "", *(f"- {x}" for x in LIMITES), "", *_annexe(d)]
    return "\n".join(out).rstrip() + "\n"
