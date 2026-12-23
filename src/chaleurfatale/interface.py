"""Interface Streamlit (streamlit run app.py). Elle ne calcule rien : elle appelle etudier, analyser, varier et rediger, puis affiche.

Valeurs à essayer : quelques hypothèses, chacune dans la plage écrite dans plages.csv ; celles qui en dépendent suivent.
L'analyse de sensibilité n'est faite que pour le cas de base : ses plages sont écrites autour de ces valeurs-là.
"""
from __future__ import annotations

import math
import re
from dataclasses import replace
from pathlib import Path

import altair as alt
import pandas as pd
import streamlit as st

from .cee.fiches import DOSSIER_FICHES
from .dossier import Dossier, etudier
from .note import (MARQUE, NIVEAUX, _bornes, _bout, _cee, _economie, _justifier, _points, _roles, _site, _solutions, _tableau, _valeur,
                   a_lire, ecart, environ, fr, nombre, rediger, titre_solution)
from .registre import RegistreInvalide
from .sensibilite import Sensibilite, Variation, analyser, charger_plages, varier
from .site import DonneesInvalides

CAS = Path(__file__).resolve().parents[2] / "cas" / "laiterie_du_val"
# id -> (libellé court, pas du curseur)
REGLAGES = {"H50": ("Prix du gaz", 0.1), "H51": ("Prix de l'électricité", 0.1), "H52": ("Prix des CEE", 0.01),
            "H33": ("Charge moyenne de la chaudière", 0.01), "H40": ("Eau de nettoyage", 0.5), "H41": ("Température de l'eau de réseau", 0.1),
            "H62": ("Rendement de la PAC (part du COP de Carnot)", 0.01),
            "H65": ("Température de sortie de la PAC", 0.5), "H69": ("Échangeur du compresseur d'air", 0.5)}
VERDICTS = {"éligible": "🟢", "éligible sous réserve": "🟠", "refusée": "🔴", "non modélisée": "⚪"}
BAISSE, HAUSSE = "#dc3c3d", "#2a78d6"
NB_BARRES = 10


def _empreinte() -> tuple:
    """Change dès qu'un fichier de données change : le calcul gardé en mémoire est alors refait."""
    return tuple((str(p), p.stat().st_mtime_ns) for d in (CAS, DOSSIER_FICHES) for p in sorted(d.iterdir()) if p.suffix in (".yaml", ".csv"))


@st.cache_resource(show_spinner="Calcul du cas et de sa sensibilité (quelques secondes)…", max_entries=1)
def _base(empreinte: tuple) -> tuple[Dossier, Sensibilite | None, list]:
    d = etudier(CAS / "site.yaml")
    plages = charger_plages(CAS / d.site.meta.plages, d.registre, {g.h for _, g in d.site.grandeurs()})
    return d, analyser(d), plages


def _texte(lignes: list[str]) -> None:
    """Lignes de la note. Le tilde y veut dire « environ » : sans échappement, Streamlit barrerait le texte."""
    st.markdown("\n".join(lignes).replace("~", "\\~"))


def _minuscule(t: str) -> str:
    return t[:1].lower() + t[1:]


def _reinitialiser() -> None:
    for h in REGLAGES:
        st.session_state.pop(h, None)


def _curseurs(d: Dossier, plages: list) -> dict[str, float]:
    st.sidebar.header("Essayer d'autres valeurs")
    st.sidebar.caption("Chaque curseur reste dans la plage jugée plausible pour ce cas. Tout le calcul est refait.")
    par_id, valeurs = {p.id: p for p in plages}, {}
    for h, (nom, pas) in REGLAGES.items():
        p, x = par_id[h], d.registre[h]
        base = x.valeur_lue()
        unite = "" if x.unite == "-" else f" ({x.unite})"
        valeurs[h] = st.sidebar.slider(f"{nom}{unite}", p.bas.valeur, p.haut.valeur, base, pas, key=h, format="%.2f" if pas < 0.1 else "%.1f",
                                       help=f"{h}, {x.parametre}. Cas de base : {_valeur(h, base, d)}. Plage : {fr(p.motif)}.")
    st.sidebar.button("Revenir au cas de base", on_click=_reinitialiser, width="stretch")
    return valeurs


def _chiffres(d: Dossier, base: Dossier) -> None:
    t, b = d.economie.totaux, base.economie.totaux
    colonnes = st.columns(4)
    for col, (cle, nom, unite) in zip(colonnes, (("economie", "Économie", "€/an"), ("gaz_evite", "Gaz évité", "MWh PCI/an"),
                                                      ("co2_evite", "CO₂ évité", "t/an"), ("prime", "Primes CEE", "€, une fois"))):
        e = ecart(t[cle].v - b[cle].v)
        col.metric(f"{nom} ({unite})", environ(t[cle].v), None if e == "0" else e, border=True, height="stretch")


def _resultat(d: Dossier, base: Dossier, s: Sensibilite | None) -> None:
    lignes, evs = [], {e.solution: e for e in d.evaluations}
    for sol in d.site.conception:
        c, ev = d.economie[sol.id], evs.get(sol.id)
        lignes.append([f"**{sol.id}**, {titre_solution(sol, d)}", nombre(c.gaz_evite.v, 1), nombre(c.economie.v, 0), nombre(c.co2_evite.v, 1),
                       nombre(c.prime.v, 0) if c.prime else "0", f"{VERDICTS[ev.verdict]} {ev.fiche}, {ev.verdict}" if ev else "aucune fiche visée"])
    t = d.economie.totaux
    lignes.append(["**Total**", *(f"**{nombre(t[k].v, n)}**" for k, n in (("gaz_evite", 1), ("economie", 0), ("co2_evite", 1), ("prime", 0))), ""])
    _texte(_tableau(["Solution", "Gaz évité (MWh PCI/an)", "Économie (€/an)", "CO₂ évité (t/an)", "Prime (€, une fois)", "Fiche CEE"], lignes))
    st.caption("Chaque solution s'applique à ce qui reste après la précédente. Le tableau garde la précision du calcul, pas celle des données.")
    if "part_gaz" in t:
        st.markdown(f"Le gaz évité représente **{nombre(t['part_gaz'].v, 1)} %** du gaz de la chaufferie.")
    st.info("**L'investissement n'est pas chiffré** : aucun devis, donc aucun temps de retour affiché. Les primes sont sous réserve et avant la part du délégataire.")


def _barres(d: Dossier, variations: list[Variation]) -> alt.Chart:
    lignes = [{"hypothese": f"{d.registre[v.plage.id].parametre.partition(' (')[0]} [{v.plage.id}]", "ecart": e.economie, "essai": _bout(e.bout, d),
               "base": _valeur(v.plage.id, v.base, d), "texte": f"{ecart(e.economie)} €/an", "sens": "Économie plus faible" if e.economie < 0 else "Économie plus forte"}
              for v in variations for e in v.effets.values() if e.economie]
    ordre = list(dict.fromkeys(l["hypothese"] for l in lignes))
    return (alt.Chart(pd.DataFrame(lignes)).mark_bar(size=16, cornerRadiusEnd=4)
            .encode(x=alt.X("ecart:Q", title="Écart sur l'économie annuelle (€/an)", axis=alt.Axis(labelExpr="replace(format(datum.value, ',d'), /,/g, ' ')")),
                    y=alt.Y("hypothese:N", sort=ordre, title=None, axis=alt.Axis(labelLimit=330)),
                    color=alt.Color("sens:N", title=None, scale=alt.Scale(domain=["Économie plus faible", "Économie plus forte"], range=[BAISSE, HAUSSE]),
                                    legend=alt.Legend(orient="top")),
                    tooltip=[alt.Tooltip("hypothese", title="Hypothèse"), alt.Tooltip("base", title="Cas de base"), alt.Tooltip("essai", title="Valeur essayée"),
                             alt.Tooltip("texte", title="Écart")])
            .properties(height=36 * len(ordre) + 70))


def _fragilite(d: Dossier, base: Dossier, s: Sensibilite | None) -> None:
    # les renvois « (partie 7) » ou « (annexe) » n'ont de sens que dans la note
    reserves = [re.sub(r" \((partie \d|annexe)\)", "", x) for x in a_lire(d, s if d is base else None)]
    if d is not base:
        st.info("Les montants cités dans les points fragiles sont ceux du cas de base.")
    _texte([x for x in reserves if not x.startswith("- **Non compté")])
    with st.expander("Ce que le calcul ne compte pas"):
        _texte([x.replace("**Non compté :** ", "") for x in reserves if x.startswith("- **Non compté")])
    if s is None:
        return
    st.subheader("Les données qui changent le plus le résultat")
    st.caption("Cas de base. Chaque donnée incertaine varie seule entre deux valeurs plausibles, avec celles qui en dépendent.")
    fortes = [v for v in s.classement("economie") if v.plage.nature == "incertitude" and v.amplitude("economie") >= 0.5][:NB_BARRES]
    if fortes:
        st.altair_chart(_barres(base, fortes), width="stretch")
        with st.expander("Voir ces chiffres en tableau"):
            _texte(_tableau(["Hypothèse", "Cas de base", "Valeur essayée", "Écart (€/an)"],
                            [[f"{v.plage.id}, {base.registre[v.plage.id].parametre}", _valeur(v.plage.id, v.base, base), _bout(e.bout, base), ecart(e.economie)]
                             for v in fortes for e in v.effets.values()]))


def _certificats(d: Dossier) -> None:
    st.markdown(f"Projet supposé engagé le **{d.site.meta.date_projet:%d/%m/%Y}** : c'est cette date qui fixe la version des fiches. "
                "« Sous réserve » n'est pas un accord : la lecture finale revient à l'administration.")
    for ev in d.evaluations:
        n = len(_points(ev))
        titre = f"{VERDICTS[ev.verdict]} {ev.solution}, {ev.fiche} : {ev.verdict}" + (f", {n} points à justifier" if n else "")
        with st.expander(titre, expanded=ev.verdict == "refusée"):
            seule = replace(d, evaluations=[ev])
            for a in ev.alertes if ev.verdict != "refusée" else ():
                st.warning(f"{fr(a)[:1].upper()}{fr(a)[1:]}.")
            _texte(_cee(seule)[4:])                                        # sans les deux titres, déjà affichés
            if n:
                _texte(["**À justifier avant un dépôt**", "", *(x.replace("- [ ] ", "- ") for x in _justifier([ev])[4:])])


def _hypotheses(d: Dossier) -> None:
    niveaux = st.multiselect("Niveau de fiabilité", list(NIVEAUX), list(NIVEAUX), format_func=lambda k: f"{k} : {NIVEAUX[k]}")
    roles = _roles(d)
    st.dataframe(pd.DataFrame([{"Id": h, "Hypothèse": x.parametre, "Valeur": fr(x.valeur) + ("" if x.unite in ("-", "PRG") else f" {x.unite}"),
                                "Niveau": x.niveau, "Source": fr(x.source), "À faire": fr(x.a_faire), "Sert à": ", ".join(roles.get(h, [])) or "information"}
                               for h, x in d.registre.items() if x.niveau in niveaux],
                              columns=["Id", "Hypothèse", "Valeur", "Niveau", "Source", "À faire", "Sert à"]),
                 hide_index=True, width="stretch", height=560)


def _calculs(d: Dossier) -> None:
    st.caption("Chaque ligne donne la formule avec ses valeurs et les hypothèses qu'elle utilise directement.")
    for titre, lignes in (("Site : chaleur disponible et besoins", _site(d)), ("Solutions et contrôles", _solutions(d)),
                          ("Euros, CO₂ et primes", _economie(d))):
        with st.expander(titre):
            _texte(lignes[2:])


def page() -> None:
    st.set_page_config(page_title="Chaleur fatale et CEE", page_icon="♨️", layout="wide")
    try:
        base, s, plages = _base(_empreinte())
    except (DonneesInvalides, RegistreInvalide) as e:
        st.error("Les données du cas sont refusées.")
        st.code(str(e), language=None)
        return
    m = base.site.meta
    st.title("Chaleur fatale industrielle et CEE")
    st.markdown(f"Pré-diagnostic : **{m.nom}**, version {m.version} du cas.")
    if m.fictif:
        st.warning("**Cas d'étude fictif.** Le site n'existe pas ; ses données sont des hypothèses.", icon="⚠️")

    valeurs = _curseurs(base, plages)
    essais = {h: v for h, v in valeurs.items() if not math.isclose(v, base.registre[h].valeur_lue())}
    try:
        d = varier(base, plages, essais)
    except DonneesInvalides as e:
        st.error("Ces valeurs ensemble sont incohérentes : rien n'est chiffré.")
        st.code("\n".join(e.erreurs), language=None)
        return
    avertissement = ""
    if essais:
        liste = ", ".join(f"{_minuscule(REGLAGES[h][0].partition(' (')[0])} {_valeur(h, v, base)} au lieu de {_valeur(h, base.registre[h].valeur_lue(), base)} [{h}]"
                          for h, v in essais.items())
        avertissement = (f"**Variante, pas le cas de base.** Valeurs essayées dans l'interface : {liste}. Les montants cités dans les points fragiles et dans "
                         "les textes du registre restent ceux du cas de base ; l'analyse de sensibilité n'est pas refaite.")
        st.info(f"**Variante** : {liste}. Les hypothèses qui en dépendent suivent. Les écarts sont donnés par rapport au cas de base.")

    if d.economie.refus:
        st.error("Le montage ne tient pas avec ces valeurs : rien n'est chiffré.")
        _texte([f"- {r.id}, {c.nom} : il faut {fr(c.detail)}" for r in d.resultats for c in r.controles if not c.ok])
    else:
        _chiffres(d, base)
        if s:
            bas, haut = _bornes(s, base.economie.totaux["economie"].v)
            pire = f" ; environ {environ(s.extremes[0], 2)} € si toutes jouent contre le projet" if s.extremes else ""
            st.markdown(f"**Fourchette{' du cas de base' if essais else ''} : {bas} à {haut} € par an** si les erreurs sur les données se compensent en partie{pire}. "
                        "Ce n'est pas un minimum : voir les points fragiles.")
        onglets = st.tabs(["Résultat", "Points fragiles", "Conditions CEE", "Hypothèses", "Calculs"])
        for onglet, contenu in zip(onglets, (lambda: _resultat(d, base, s), lambda: _fragilite(d, base, s), lambda: _certificats(d),
                                             lambda: _hypotheses(d), lambda: _calculs(d))):
            with onglet:
                contenu()

    note = rediger(d, None if essais else s, avertissement)
    st.divider()
    st.download_button("Télécharger la note de calcul" + (" de cette variante" if essais else ""), note, type="primary",
                       file_name=f"note_de_calcul_v{m.version}{'_variante' if essais else ''}.md", mime="text/markdown", on_click="ignore")
    with st.expander("Lire la note ici"):
        _texte([note.removeprefix(MARQUE)])
