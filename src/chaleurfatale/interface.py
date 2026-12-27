"""Interface Streamlit (streamlit run app.py). Elle ne calcule rien : elle appelle etudier, analyser, varier, rentabilite et rediger, puis affiche.

Deux écrans : le cas livré, avec des valeurs à essayer, et « Un autre site », où l'on saisit ses données (autre_site.py).
Valeurs à essayer : quelques hypothèses, chacune dans la plage écrite dans plages.csv ; celles qui en dépendent suivent.
L'analyse de sensibilité n'est faite que pour le cas de base : ses plages sont écrites autour de ces valeurs-là.
"""
from __future__ import annotations

import math
import re
import time
from dataclasses import replace
from pathlib import Path

import altair as alt
import pandas as pd
import streamlit as st
import yaml

from .autre_site import CHAMPS, EXEMPLE, FACULTATIFS, REGLES, USAGES, etudier_autre
from .cee.fiches import DOSSIER_FICHES, DossierFichesAbsent
from .dossier import Dossier, etudier
from .investissement import BORNES, BRIQUES, SANS_CAPEX, Couts, Investissement, postes, rentabilite
from .note import (MARQUE, NIVEAUX, _bornes, _bout, _cee, _economie, _justifier, _points, _roles, _site, _solutions, _tableau, _valeur,
                   a_lire, cibles, ecart, environ, fr, nombre, rediger, reserves_couts, retours, titre_solution)
from .registre import RegistreInvalide
from .sensibilite import Sensibilite, Variation, analyser, charger_plages, varier
from .site import DonneesInvalides

CHARGEMENT = time.time_ns()   # nouvelle valeur à chaque rechargement du module
CAS = Path(__file__).resolve().parents[2] / "cas" / "laiterie_du_val"
# id -> (libellé court, pas du curseur)
REGLAGES = {"H50": ("Prix du gaz", 0.1), "H51": ("Prix de l'électricité", 0.1), "H52": ("Prix des CEE", 0.01),
            "H33": ("Charge moyenne de la chaudière", 0.01), "H40": ("Eau de nettoyage", 0.5), "H41": ("Température de l'eau de réseau", 0.1),
            "H62": ("Rendement de la PAC (part du COP de Carnot)", 0.01),
            "H65": ("Température de sortie de la PAC", 0.5), "H69": ("Échangeur du compresseur d'air", 0.5)}
VERDICTS = {"éligible": "🟢", "éligible sous réserve": "🟠", "refusée": "🔴", "non modélisée": "⚪"}
BAISSE, HAUSSE = "#dc3c3d", "#2a78d6"
NB_BARRES = 10
LIVRE, AUTRE = "Laiterie du Val (cas d'étude)", "Un autre site"
TEXTES_DE_BASE = "Les textes des points fragiles et des sources (montants, températures, volumes) sont écrits pour le cas de base."


def _empreinte() -> tuple:
    """Change dès qu'un fichier de données change, ou que le code est rechargé : le calcul gardé en mémoire est alors refait.
    Sans CHARGEMENT, une mise à jour de l'appli en ligne garderait des objets de l'ancien code, que le nouveau refuse."""
    return (CHARGEMENT,) + tuple((str(p), p.stat().st_mtime_ns) for d in (CAS, DOSSIER_FICHES) for p in sorted(d.iterdir()) if p.suffix in (".yaml", ".csv"))


@st.cache_resource(show_spinner="Calcul du cas et de sa sensibilité (quelques secondes)…", max_entries=1)
def _base(empreinte: tuple) -> tuple[Dossier, Sensibilite | None, list]:
    d = etudier(CAS / "site.yaml")
    plages = charger_plages(CAS / d.site.meta.plages, d.registre, {g.h for _, g in d.site.grandeurs()}) if d.site.meta.plages else []
    return d, analyser(d), plages


def _texte(lignes: list[str]) -> None:
    """Lignes de la note. Le tilde y veut dire « environ » : sans échappement, Streamlit barrerait le texte."""
    st.markdown("\n".join(lignes).replace("~", "\\~"))


def _minuscule(t: str) -> str:
    return t[:1].lower() + t[1:]


def _reinitialiser(valeurs: dict[str, float]) -> None:
    """Écrit les valeurs : les effacer laisserait les curseurs du navigateur sur leur ancienne position."""
    st.session_state.update(valeurs)


def _revenir_a_l_exemple(depart: dict) -> None:
    """Efface aussi les coûts : ceux d'un vrai site ne valent rien pour la brasserie fictive."""
    _reinitialiser(depart)
    _vider_couts("autre")


def _garder_saisies() -> None:
    """Streamlit oublie un champ dès qu'il n'est plus affiché : sans cela, changer d'écran effacerait la saisie."""
    for k in list(st.session_state):
        if k in REGLAGES or str(k).startswith(("site_", "cout_")):
            st.session_state[k] = st.session_state[k]


def _nettoyer(texte: str) -> str:
    """Retire les caractères qui casseraient la note, refusés par le moteur."""
    return re.sub(r"[\n\r|*<>`\[\]]", " ", texte).strip()


def _couts(d: Dossier, ecran: str) -> tuple[Investissement | None, list[str]]:
    """Temps de retour avec les coûts saisis dans l'onglet Investissement, lus avant l'affichage car d'autres onglets s'en servent.
    Une saisie incohérente est signalée et laissée de côté."""
    lu = st.session_state.get
    saisie = {}
    for p in postes(d):
        cle = f"cout_{ecran}_{p.id}"
        briques = {b: {x: v for x in BORNES if (v := lu(f"{cle}_{b}_{x}")) is not None} for b in BRIQUES}
        saisie[p.id] = Couts(briques, lu(f"{cle}_entretien"), _nettoyer(lu(f"{cle}_source") or ""))
    try:
        return rentabilite(d, saisie), []
    except DonneesInvalides as e:
        return rentabilite(d), e.erreurs


def _vider_couts(ecran: str) -> None:
    for k in st.session_state:
        if str(k).startswith(f"cout_{ecran}_"):
            st.session_state[k] = "" if str(k).endswith("_source") else None


def _investissement(i: Investissement, erreurs: list[str], ecran: str) -> None:
    # une seule boîte : si le nombre de lignes au-dessus des champs changeait, le navigateur replierait le volet en cours de saisie
    with st.container():
        if erreurs:
            st.error("Des coûts sont incohérents : aucun coût saisi n'est pris en compte tant qu'ils ne sont pas corrigés.")
            st.code("\n".join(erreurs), language=None)
        st.subheader("Combien le projet peut-il coûter ?")
        st.caption("CAPEX cible : coût total, tout compris, à ne pas dépasser pour être remboursé dans le délai. Il ne demande aucun devis.")
        _texte(cibles(i))
        st.subheader("Temps de retour brut (TRB)")
        if i.renseigne:
            _texte(retours(i))
        else:
            st.info(SANS_CAPEX)
            if any(r.motif != SANS_CAPEX for x in i.postes for r in x.retours.values()):
                _texte(retours(i))
        _texte(reserves_couts(i))
    st.subheader("Vos coûts")
    st.caption("Montants en € HT, vides par défaut : l'outil ne propose aucun prix. Un seul chiffre suffit par brique, dans la colonne médian. Les trois briques sont "
               "nécessaires, car le prix du matériel seul n'est pas un coût installé ; mettez 0 si une brique est déjà comprise dans une autre. "
               "Un devis vaut pour une taille d'équipement : vérifiez-le si vous changez les données du site.")
    for x in i.postes:
        cle = f"cout_{ecran}_{x.id}"
        with st.expander(x.nom):
            for b, nom in BRIQUES.items():
                for col, (borne, titre) in zip(st.columns(3), BORNES.items()):
                    k = f"{cle}_{b}_{borne}"
                    st.session_state.setdefault(k, None)
                    col.number_input(f"{nom[:1].upper()}{nom[1:]}, {titre} (€)", min_value=0.0, step=500.0, format="%.0f", key=k, placeholder="vide")
            gauche, droite = st.columns([1, 2])
            st.session_state.setdefault(f"{cle}_entretien", None)
            st.session_state.setdefault(f"{cle}_source", "")
            gauche.number_input("Entretien (€/an)", min_value=0.0, step=100.0, format="%.0f", key=f"{cle}_entretien", placeholder="vide")
            droite.text_input("Source (devis, date)", max_chars=120, key=f"{cle}_source")
    if any(v not in (None, "") for k, v in st.session_state.items() if str(k).startswith(f"cout_{ecran}_")):
        st.button("Effacer mes coûts", on_click=_vider_couts, args=(ecran,), key=f"vider_{ecran}")


def _curseurs(d: Dossier, plages: list) -> dict[str, float]:
    st.sidebar.header("Essayer d'autres valeurs")
    st.sidebar.caption("Chaque curseur reste dans la plage jugée plausible pour ce cas. Tout le calcul est refait.")
    par_id, valeurs = {p.id: p for p in plages}, {}
    actifs = [h for h in REGLAGES if h in par_id and par_id[h].bas and par_id[h].haut] if not d.economie.refus else []
    for h in actifs:
        nom, pas = REGLAGES[h]
        p, x = par_id[h], d.registre[h]
        base = x.valeur_lue()
        st.session_state.setdefault(h, base)
        unite = "" if x.unite == "-" else f" ({x.unite})"
        valeurs[h] = st.sidebar.slider(f"{nom}{unite}", p.bas.valeur, p.haut.valeur, step=pas, key=h, format="%.2f" if pas < 0.1 else "%.1f",
                                       help=f"{h}, {x.parametre}. Cas de base : {_valeur(h, base, d)}. Motif de la plage, écrit pour le cas de base : {fr(p.motif)}.")
    st.sidebar.button("Revenir au cas de base", on_click=_reinitialiser,
                      args=({h: d.registre[h].valeur_lue() for h in actifs},), width="stretch")
    return valeurs


def _chiffres(d: Dossier, base: Dossier) -> None:
    t, b = d.economie.totaux, base.economie.totaux
    # conteneur qui passe à la ligne : quatre colonnes fixes tronquent les chiffres sur un petit écran
    rangee = st.container(horizontal=True)
    for cle, nom, unite in (("economie", "Économie", "€/an"), ("gaz_evite", "Gaz évité", "MWh PCI/an"),
                            ("co2_evite", "CO₂ évité", "t/an"), ("prime", "Primes sous réserve", "€")):
        e = ecart(t[cle].v - b[cle].v)
        rangee.metric(f"{nom} ({unite})", environ(t[cle].v), None if e == "0" else e, border=True, width="stretch")


def _resultat(d: Dossier, i: Investissement) -> None:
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
    st.info(("**Temps de retour** : dans l'onglet Investissement, avec les coûts que vous avez saisis." if i.renseigne else
             "**L'investissement n'est pas chiffré** : aucun devis, donc aucun temps de retour affiché. L'onglet Investissement permet de saisir vos coûts.")
            + " Les primes sont sous réserve et avant la part du délégataire.")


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


def _fragilite(d: Dossier, base: Dossier, s: Sensibilite | None, i: Investissement) -> None:
    # les renvois « (partie 7) » ou « (annexe) » n'ont de sens que dans la note
    reserves = [re.sub(r" \((partie \d|annexe)\)", "", x) for x in a_lire(d, s if d is base else None, i)]
    if d is not base:
        st.info(TEXTES_DE_BASE)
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


def _hypotheses(d: Dossier, base: Dossier) -> None:
    if d is not base:
        st.info(TEXTES_DE_BASE)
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


def _champs() -> tuple[dict[str, float], dict[str, bool], str, str, str]:
    """Saisie d'un autre site : valeurs par hypothèse, équipements présents, nom, zone climatique, usage CEE."""
    st.sidebar.header("Données du site")
    st.sidebar.caption("Les valeurs de départ sont celles d'une brasserie fictive : remplacez-les par les vôtres. Le résultat suit.")
    depart = {"site_nom": "Brasserie d'exemple", "site_zone": "H2", "site_usage": "procede_industriel", **{f"site_{h}": v for h, v in EXEMPLE.items()},
              **{f"site_{t}": True for t in FACULTATIFS.values()}}
    for k, v in depart.items():
        st.session_state.setdefault(k, v)
    nom = st.sidebar.text_input("Nom du site", max_chars=60, key="site_nom")
    zone = st.sidebar.selectbox("Zone climatique CEE", ["H1", "H2", "H3"], key="site_zone",
                                help="Ne change la prime que si la chaleur du compresseur sert au chauffage ou à l'eau sanitaire.")
    usage = st.session_state["site_usage"]
    valeurs, presents = dict(EXEMPLE), {g: True for g in FACULTATIFS}
    base = _base(_empreinte())[0]
    for groupe, champs in CHAMPS.items():
        with st.sidebar.expander(groupe, expanded=groupe == "Horaires"):
            if groupe in FACULTATIFS:
                presents[groupe] = st.checkbox("Présent sur le site", key=f"site_{FACULTATIFS[groupe]}")
                if not presents[groupe]:
                    continue
            for c in champs:
                u = base.registre[c.h].unite
                cle = f"site_{c.h}"
                x = st.number_input(c.nom + ("" if u == "-" else f" ({u})"), float(c.mini), float(c.maxi),
                                    step=float(c.pas), format="%g", key=cle)
                valeurs[c.h] = float(x)
            if groupe == "Compresseur d'air":
                usage = st.selectbox("La vapeur de la chaudière sert surtout à", list(USAGES), key="site_usage", format_func=USAGES.get,
                                     help="Fixe le forfait de la fiche IND-UT-103. Lecture à confirmer par un délégataire CEE.")
    st.sidebar.button("Revenir à l'exemple", on_click=_revenir_a_l_exemple, args=(depart,), width="stretch")
    return valeurs, presents, _nettoyer(nom) or "Site sans nom", zone, usage


def _onglets(d: Dossier, base: Dossier, s: Sensibilite | None, i: Investissement, erreurs: list[str], ecran: str) -> None:
    onglets = st.tabs(["Résultat", "Investissement", "Points fragiles", "Conditions CEE", "Hypothèses", "Calculs"])
    for onglet, contenu in zip(onglets, (lambda: _resultat(d, i), lambda: _investissement(i, erreurs, ecran), lambda: _fragilite(d, base, s, i),
                                         lambda: _certificats(d),
                                         lambda: _hypotheses(d, base), lambda: _calculs(d))):
        with onglet:
            contenu()


def _telecharger(note: str, libelle: str, fichier: str) -> None:
    st.divider()
    st.download_button(libelle, note, type="primary", file_name=fichier, mime="text/markdown", on_click="ignore")
    with st.expander("Lire la note ici"):
        _texte([note.removeprefix(MARQUE)])


def _refus(titre: str, e: DonneesInvalides) -> None:
    st.error(titre)
    st.code("\n".join(e.erreurs), language=None)


def _page_autre(base: Dossier) -> None:
    valeurs, presents, nom, zone, usage = _champs()
    exemple = valeurs == EXEMPLE and all(presents.values()) and usage == "procede_industriel"
    utiles = {c.h for g, l in CHAMPS.items() if presents.get(g, True) for c in l}
    n = sum(valeurs[h] == EXEMPLE[h] for h in utiles)
    reste = f"{n} valeurs sur {len(utiles)} sont encore celles de la brasserie fictive. " if n > 1 else ""
    st.markdown(f"Pré-diagnostic : **{nom}**, projet supposé engagé le {base.site.meta.date_projet:%d/%m/%Y}.")
    if exemple:
        st.warning("**Exemple fictif.** Cette brasserie n'existe pas. Remplacez ses données par les vôtres, dans la colonne de gauche.", icon="⚠️")
    else:
        st.warning(f"**Données saisies, non vérifiées.** {reste}Le montage vient du cas livré, réglé par des règles simples : c'est un premier tri, pas une étude.", icon="⚠️")
    try:
        e = etudier_autre(base, valeurs, nom, zone, presents["Groupe froid"], presents["Compresseur d'air"], fictif=exemple, usage=usage)
    except DonneesInvalides as x:
        _refus("Ces données ne permettent pas de calcul.", x)
        return
    d = e.dossier
    i, erreurs = _couts(d, "autre")
    if not d.site.conception:
        st.error("Aucune solution ne convient à ce site.")
    else:
        _chiffres(d, d)
        st.markdown("Pas de fourchette ici : elle demande des plages d'incertitude propres au site.")
    for a in e.alertes:
        st.warning(f"**Saisie à vérifier :** {fr(a)}.", icon="⚠️")
    if e.remarque:
        st.info(f"**Récupération partielle :** {fr(e.remarque)}.")
    if e.retirees:
        st.info("**Solutions écartées :**\n" + "\n".join(f"- **{k}** : {fr(v)}." for k, v in e.retirees.items()))
    if d.site.conception:
        _onglets(d, d, None, i, erreurs, "autre")
        with st.expander("Comment le montage est réglé pour ce site"):
            st.markdown("Le moteur vérifie un montage, il ne l'invente pas. Ces réglages sont déduits des données saisies :")
            _texte(_tableau(["Réglage", "Valeur", "Règle"], [[f"{REGLES[h][0]} [{h}]", _valeur(h, d.registre[h].valeur_lue(), d), fr(regle)] for h, regle in e.reglages]))
            st.markdown("Limites : gaz naturel seulement, vapeur à 11 bar absolus, eau chaude produite aujourd'hui par la vapeur, besoins pendant la production, un seul groupe froid et un seul compresseur d'air.")
    avertissement = ("**Exemple fictif, pas un vrai site.** " if exemple else f"**Données saisies dans l'interface, non vérifiées.** {reste}") + (
        "Le montage vient du cas livré, réglé par des règles simples (annexe). Ni sensibilité, ni fourchette."
        + "".join(f" Saisie à vérifier : {fr(a)}." for a in e.alertes) + (f" {fr(e.remarque)}." if e.remarque else "") + "".join(f" {k} écartée : {fr(v)}." for k, v in e.retirees.items()))
    _telecharger(rediger(d, None, avertissement, i), "Télécharger la note de calcul de ce site", "note_de_calcul_site_saisi.md")


def _page_livree(base: Dossier, s: Sensibilite | None, plages: list) -> None:
    m = base.site.meta
    st.markdown(f"Pré-diagnostic : **{m.nom}**, version {m.version} du cas.")
    if m.fictif:
        st.warning("**Cas d'étude fictif.** Le site n'existe pas ; ses données sont des hypothèses.", icon="⚠️")
    valeurs = _curseurs(base, plages)
    essais = {h: v for h, v in valeurs.items() if not math.isclose(v, base.registre[h].valeur_lue())}
    try:
        d = varier(base, plages, essais)
    except DonneesInvalides as e:
        _refus("Ces valeurs ensemble sont incohérentes : rien n'est chiffré.", e)
        return
    avertissement = ""
    if essais:
        liste = ", ".join(f"{_minuscule(REGLAGES[h][0].partition(' (')[0])} {_valeur(h, v, base)} au lieu de {_valeur(h, base.registre[h].valeur_lue(), base)} [{h}]"
                          for h, v in essais.items())
        avertissement = f"**Variante, pas le cas de base.** Valeurs essayées dans l'interface : {liste}. {TEXTES_DE_BASE} L'analyse de sensibilité n'est pas refaite."
        st.info(f"**Variante** : {liste}. Les hypothèses qui en dépendent suivent. Les écarts sont donnés par rapport au cas de base.")

    i, erreurs = _couts(d, "livre")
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
        _onglets(d, base, s, i, erreurs, "livre")
    _telecharger(rediger(d, None if essais else s, avertissement, i), "Télécharger la note de calcul" + (" de cette variante" if essais else ""),
                 f"note_de_calcul_v{m.version}{'_variante' if essais else ''}.md")


def page() -> None:
    st.set_page_config(page_title="Chaleur fatale et CEE", page_icon="♨️", layout="wide")
    _garder_saisies()
    try:
        base, s, plages = _base(_empreinte())
    except (DonneesInvalides, RegistreInvalide, DossierFichesAbsent, yaml.YAMLError) as e:
        st.error("Les données du cas sont refusées.")
        st.code(str(e), language=None)
        return
    st.title("Chaleur fatale industrielle et CEE")
    if st.sidebar.radio("Site étudié", [LIVRE, AUTRE], key="ecran") == LIVRE:
        _page_livree(base, s, plages)
    else:
        _page_autre(base)
    st.caption("Outil de récupération de chaleur fatale fait par Bensalah Mehdi")
