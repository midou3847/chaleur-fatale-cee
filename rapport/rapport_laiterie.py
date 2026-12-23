"""Rapport PDF court (3 pages) de la Laiterie du Val, à montrer à un lecteur qui ne connaît pas l'outil.

    python rapport/rapport_laiterie.py                      écrit rapport/rapport_laiterie_du_val.pdf
    python rapport/rapport_laiterie.py --auteur "Nom"       change le nom affiché

Aucun calcul propre : chaque chiffre vient du moteur, de l'analyse de sensibilité ou de reference/arbitrage_hp_flottante.py.
Les phrases, elles, sont écrites pour CE cas : `verifier_le_cas` refuse d'écrire si le montage ou les verdicts ont changé.
À données égales, le PDF est identique (aucune date d'écriture).
"""
from __future__ import annotations

import argparse
import io
import re
import sys
from pathlib import Path

import yaml
from reportlab.lib.colors import HexColor, white
from reportlab.lib.enums import TA_RIGHT
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle
from reportlab.lib.units import mm
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.platypus import Flowable, PageBreak, Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle

RACINE = Path(__file__).resolve().parent.parent
sys.path[:0] = [str(RACINE / "src"), str(RACINE / "reference")]
from arbitrage_hp_flottante import surcouts  # noqa: E402

from chaleurfatale.dossier import Dossier, etudier  # noqa: E402
from chaleurfatale.note import environ, nombre  # noqa: E402
from chaleurfatale.sensibilite import Sensibilite, analyser  # noqa: E402

CAS = RACINE / "cas" / "laiterie_du_val" / "site.yaml"
SORTIE = Path(__file__).resolve().parent / "rapport_laiterie_du_val.pdf"
POLICES = Path(__file__).resolve().parent / "polices"

ENCRE, GRIS, FILET, FOND = HexColor("#1b2a33"), HexColor("#5b6a73"), HexColor("#d5dce0"), HexColor("#f3f6f7")
BLEU, ORANGE, ACIER = HexColor("#2a78d6"), HexColor("#d9591c"), HexColor("#7b8a93")
PROVISOIRE = "Rapport X"          # mention demandée par Mehdi à la place de son nom : à remplacer avant tout envoi (--auteur)
LARGEUR = A4[0] - 40 * mm

# Noms courts pour le graphique ; à défaut, celui du registre.
NOMS = {"H50": "Prix du gaz", "H33": "Charge moyenne de la chaudière", "H40": "Volume d'eau de nettoyage",
        "H44": "Retour des condensats", "H32": "Température des fumées", "H41": "Température de l'eau de réseau",
        "H34": "Rendement avec économiseur", "H31": "Rendement actuel de la chaudière"}


def _style(nom: str, taille: float, interligne: float, **kw) -> ParagraphStyle:
    return ParagraphStyle(nom, **{"fontName": "Fira", "fontSize": taille, "leading": interligne, "textColor": ENCRE, **kw})


TITRE = _style("titre", 23, 27, fontName="FiraB")
SOUS_TITRE = _style("sous_titre", 11, 15, textColor=GRIS, spaceBefore=2)
H2 = _style("h2", 13.5, 17, fontName="FiraB", spaceBefore=13, spaceAfter=5)
TEXTE = _style("texte", 9.6, 14, spaceAfter=6)
PUCE = _style("puce", 9.6, 13.6, leftIndent=10, bulletIndent=0, spaceAfter=4)
PETIT = _style("petit", 8, 11, textColor=GRIS)
CASE = _style("case", 8.8, 11.8)
CASE_D = _style("case_d", 8.8, 11.8, alignment=TA_RIGHT)
ENTETE = _style("entete", 8, 10.5, textColor=GRIS)
ENTETE_D = _style("entete_d", 8, 10.5, textColor=GRIS, alignment=TA_RIGHT)


def typo(t: str) -> str:
    """Apostrophes courbes, et espaces insécables dans les nombres, avant les unités et avant « : »."""
    t = re.sub(r"(?<=\d) (?=\d{3}(?!\d)|€|°C|kW|MWh|m³|%|[Kth]\b)", "\u00a0", t.replace("'", "’"))
    return re.sub(r" (?=[:;](?!\S))", "\u00a0", t)


def P(texte: str, style: ParagraphStyle, **kw) -> Paragraph:
    return Paragraph(typo(texte), style, **kw)


def verifier_le_cas(d: Dossier, s: Sensibilite) -> None:
    """Les phrases du rapport supposent ce montage, ces verdicts et cette perte de prime dans le cas défavorable."""
    vu = [(e.solution, e.fiche, e.verdict) for e in d.evaluations]
    attendu = [("S1", "IND-UT-137", "éligible sous réserve"), ("S2", "IND-UT-103", "éligible sous réserve"), ("S3", "IND-UT-104", "refusée")]
    etages = [e.type for e in d.site.conception[0].etages]
    premieres = [v.plage.id for v in s.classement("economie") if v.plage.nature == "incertitude"][:3]
    s1 = d.economie["S1"].economie.v if not d.economie.refus else 0
    prod, hors = surcouts(h_prod_an=d.inventaire.calendrier.heures_production.v)
    serre = any(c.nom == "étage 1 pincement" and c.sans_marge for r in d.resultats if r.id == "S1" for c in r.controles)
    if premieres != ["H50", "H33", "H40"] or not serre or not prod < s1 < prod + hors:
        raise SystemExit("Le classement, la marge de l'échangeur ou l'arbitrage du groupe froid a changé : relire les phrases du rapport.")
    if not d.site.meta.fictif or d.economie.refus or vu != attendu or etages != ["echangeur_direct", "pac", "finition_vapeur"] \
            or s.extremes is None or "IND-UT-137 refusée" not in s.pire:
        raise SystemExit("Le cas a changé de nature : relire les phrases de rapport_laiterie.py avant d'écrire le rapport.")


# ---------------------------------------------------------------- figures

class Figure(Flowable):
    """Dessin sur toute la largeur du texte."""
    def __init__(self, hauteur: float):
        super().__init__()
        self.width, self.height = LARGEUR, hauteur

    def wrap(self, *_):
        return self.width, self.height

    def texte(self, x, y, t, taille=8.5, gras=False, couleur=ENCRE, ancre="g"):
        c = self.canv
        c.setFont("FiraB" if gras else "Fira", taille)
        c.setFillColor(couleur)
        {"g": c.drawString, "m": c.drawCentredString, "d": c.drawRightString}[ancre](x, y, typo(t))

    def fleche(self, x1, x2, y, couleur=ACIER):
        c = self.canv
        c.setStrokeColor(couleur), c.setFillColor(couleur), c.setLineWidth(1.4)
        c.line(x1, y, x2 - 5, y)
        p = c.beginPath()
        p.moveTo(x2, y), p.lineTo(x2 - 6, y + 3.2), p.lineTo(x2 - 6, y - 3.2), p.close()
        c.drawPath(p, stroke=0, fill=1)


class Schema(Figure):
    """Trois lignes : d'où vient la chaleur, par quoi elle passe, à quoi elle sert."""
    LIGNE, ENTRE = 41, 8

    def __init__(self, lignes):
        super().__init__(3 * self.LIGNE + 2 * self.ENTRE + 16)
        self.lignes = lignes

    def draw(self):
        c, l = self.canv, 144
        pas = (self.width - l) / 2
        for k, t in enumerate(("Chaleur perdue aujourd'hui", "Équipement ajouté", "Utilisation")):
            self.texte(k * pas, self.height - 9, t, 8, couleur=GRIS)
        for i, cases in enumerate(self.lignes):
            y = self.height - 16 - (i + 1) * self.LIGNE - i * self.ENTRE
            for k, (titre, detail) in enumerate(cases):
                x = k * pas
                c.setFillColor(FOND if k != 1 else white)
                c.setStrokeColor(FOND if k != 1 else BLEU), c.setLineWidth(1)
                c.roundRect(x, y, l, self.LIGNE, 4, stroke=1, fill=1)
                self.texte(x + 9, y + 24, titre, 9, gras=True)
                self.texte(x + 9, y + 10.5, detail, 8, couleur=GRIS)
                if k:
                    self.fleche(x - pas + l + 4, x - 4, y + self.LIGNE / 2)


class Montee(Figure):
    """Température de l'eau selon la chaleur reçue : une couleur par étage, la source en pointillé."""
    def __init__(self, etages, source):
        super().__init__(200)
        self.etages, self.source = etages, source             # etages : (nom, T entrée, T sortie, MWh/an, couleur)

    def draw(self):
        c = self.canv
        x0, x1, y0, y1 = 30, self.width - 6, 30, self.height - 16
        total, tmax = sum(e[3] for e in self.etages), 70
        X, Y = lambda q: x0 + q / total * (x1 - x0), lambda t: y0 + t / tmax * (y1 - y0)
        c.setLineWidth(0.5)
        for t in range(0, tmax + 1, 20):
            c.setStrokeColor(FILET)
            c.line(x0, Y(t), x1, Y(t))
            self.texte(x0 - 5, Y(t) - 3, str(t), 8, couleur=GRIS, ancre="d")
        self.texte(0, self.height - 7, "Température de l'eau (°C)", 8, couleur=GRIS)
        q = 0
        for nom, a, b, e, couleur in self.etages:
            c.setStrokeColor(couleur), c.setLineWidth(3), c.setLineCap(1)
            c.line(X(q), Y(a), X(q + e), Y(b))
            milieu = (X(q) + X(q + e)) / 2
            self.texte(milieu, 15, nom, 9, gras=True, ancre="m")
            self.texte(milieu, 3, f"{nombre(e, 0)} MWh/an, de {nombre(a)} à {nombre(b)} °C", 8, couleur=GRIS, ancre="m")
            q += e
            if q < total:
                c.setStrokeColor(FILET), c.setLineWidth(1)
                c.line(X(q), y0, X(q), y1)
        c.setStrokeColor(ENCRE), c.setLineWidth(1), c.setLineCap(0), c.setDash(4, 3)
        c.line(x0, Y(self.source), x1, Y(self.source))
        c.setDash()
        self.texte(x1, Y(self.source) - 11, f"Chaleur rejetée par le groupe froid : {nombre(self.source)} °C", 8.5, ancre="d")


class Tornade(Figure):
    """Écart sur l'économie annuelle quand une seule donnée passe d'un bout à l'autre de sa plage."""
    LIGNE = 21

    def __init__(self, lignes):
        super().__init__(len(lignes) * self.LIGNE + 14)
        self.lignes = lignes                                  # (nom, plage, écart le plus bas, écart le plus haut)

    def draw(self):
        c = self.canv
        gauche, droite = 232, self.width - 38
        maxi = max(max(-b, h) for *_, b, h in self.lignes)
        x0 = (gauche + droite) / 2
        X = lambda v: x0 + v / maxi * (droite - gauche - 76) / 2
        self.texte(0, self.height - 8, "Donnée et plage essayée", 8, couleur=GRIS)
        self.texte(x0, self.height - 8, "Écart sur l'économie annuelle (€/an)", 8, couleur=GRIS, ancre="m")
        for i, (nom, plage, bas, haut) in enumerate(self.lignes):
            y = self.height - 14 - (i + 1) * self.LIGNE
            self.texte(0, y + 9.5, nom, 9)
            self.texte(0, y + 0.5, plage, 7.5, couleur=GRIS)
            for v, couleur, ancre, dx in ((bas, ORANGE, "d", -4), (haut, BLEU, "g", 4)):
                c.setFillColor(couleur)
                c.rect(min(X(v), x0), y + 2, abs(X(v) - x0), 11, stroke=0, fill=1)
                self.texte(X(v) + dx, y + 4.5, ("+" if v > 0 else "−") + environ(abs(v), 2), 8, ancre=ancre)
        c.setStrokeColor(ENCRE), c.setLineWidth(0.8)
        c.line(x0, 0, x0, len(self.lignes) * self.LIGNE)


# ---------------------------------------------------------------- tableaux

def tableau(entete, lignes, largeurs, droites=(), total=False) -> Table:
    def case(t, k, haut):
        return P(t, (ENTETE_D if haut else CASE_D) if k in droites else (ENTETE if haut else CASE))
    t = Table([[case(x, k, i == 0) for k, x in enumerate(l)] for i, l in enumerate([entete, *lignes])],
              colWidths=[LARGEUR * w for w in largeurs], repeatRows=1)
    t.setStyle(TableStyle([("VALIGN", (0, 0), (-1, -1), "TOP"), ("LINEBELOW", (0, 0), (-1, 0), 0.8, ENCRE),
                           ("LINEBELOW", (0, 1), (-1, -2), 0.4, FILET), ("LEFTPADDING", (0, 0), (0, -1), 0),
                           ("RIGHTPADDING", (-1, 0), (-1, -1), 0), ("TOPPADDING", (0, 0), (-1, -1), 4),
                           ("BOTTOMPADDING", (0, 0), (-1, -1), 4.5),
                           *([("LINEABOVE", (0, -1), (-1, -1), 0.8, ENCRE)] if total else [])]))
    return t


def chiffres_cles(cases) -> Table:
    grand, petit = _style("grand", 18, 22, fontName="FiraB"), _style("legende", 8.3, 11.2, textColor=GRIS)
    t = Table([[[P(v, grand), P(l, petit)] for v, l in cases]], colWidths=[LARGEUR / len(cases)] * len(cases))
    t.setStyle(TableStyle([("VALIGN", (0, 0), (-1, -1), "TOP"), ("BACKGROUND", (0, 0), (-1, -1), FOND),
                           ("LEFTPADDING", (0, 0), (-1, -1), 10), ("RIGHTPADDING", (0, 0), (-1, -1), 6),
                           ("TOPPADDING", (0, 0), (-1, -1), 8), ("BOTTOMPADDING", (0, 0), (-1, -1), 9)]))
    return t


def b(t: str) -> str:
    return f'<font name="FiraB">{t}</font>'


def puces(textes) -> list:
    return [P(t, PUCE, bulletText="•") for t in textes]


def valeur_plage(h: str, v, d: Dossier) -> str:
    unite = d.registre[h].unite
    if unite == "-":
        return f"{nombre(100 * v)} %"
    return f"{nombre(v)} {unite.replace(' HT', '').replace('m3/jour', 'm³/jour')}"


# ---------------------------------------------------------------- contenu

def contenu(d: Dossier, s: Sensibilite, auteur: str) -> list:
    t, eco = d.economie.totaux, d.economie
    r1, r2 = (next(r for r in d.resultats if r.id == k) for k in ("S1", "S2"))
    cee = {e.solution: e for e in d.evaluations}
    froid, air, fumees = d.inventaire.sources
    chaine, recup, econ = d.site.conception
    cal, chaudiere = d.inventaire.calendrier, d.site.equipement("chaudiere")
    groupe = d.site.equipement("groupe_froid")
    base = t["economie"].v
    baisse, hausse = s.fourchette("economie")
    bas, haut = environ(base - baisse, 2), environ(base + hausse, 2)
    prod, hors = surcouts(h_prod_an=cal.heures_production.v)
    T1, T2 = r1["etage2.T_entree"].v, r1["etage2.T_sortie"].v
    T0, T3 = d.inventaire.besoins[0].T_entree.v, d.inventaire.besoins[0].T_cible.v
    prelevement = r1["etage1.Q"].v * 1000 / cal.heures_production.v + r1["etage2.P_evaporateur"].v
    rejet = froid.puissance["production"].v
    niveaux = [d.registre[h].niveau for h in set().union(*(t[k].hypotheses for k in ("economie", "co2_evite", "prime")))]
    volume = sum(x.volume.v for x in d.site.besoins if x.type == "eau_chaude")
    cumac = {k: nombre(cee[k].kWh_cumac.v / 1000, 0) for k in ("S1", "S2")}
    cop, seuil = r1["etage2.COP_systeme"].v, cee["S1"].calculs["COP_min"].v
    a_justifier = sum(c.statut == "a_justifier" for k in ("S1", "S2") for c in cee[k].conditions)
    abrogation = yaml.safe_load((RACINE / "fiches" / "IND-UT-104.yaml").read_text(encoding="utf-8"))["abrogation"]["date_effet"]
    rdt_min = cee["S1"].calculs["rendement_min"].v

    page1 = [
        P("Récupérer la chaleur perdue d'une laiterie", TITRE),
        P("Pré-diagnostic de chaleur fatale et de certificats d'économies d'énergie (CEE)<br/>"
                  "Laiterie du Val, cas d'étude " + b("fictif") + ", près de Nantes", SOUS_TITRE),
        Spacer(1, 4),
        P((f"Projet personnel de {auteur}, " if auteur != PROVISOIRE else f"{PROVISOIRE}. Projet personnel ") + "réalisé avec Claude, l'IA d'Anthropic. Le code et la note de calcul complète existent à part.", PETIT),
        Spacer(1, 10),
        P(f"Trois récupérations de chaleur feraient économiser environ {b(environ(base) + ' € par an')} à ce site, en réduisant de "
                  f"{nombre(t['part_gaz'].v, 1)} % le gaz de sa chaufferie. Les données d'entrée sont des hypothèses : le résultat se lit comme un "
                  f"ordre de grandeur, plutôt entre {bas} et {haut} € par an si le groupe froid est bien réglé comme supposé (page 3).", _style("chapeau", 11, 16, spaceAfter=9)),
        chiffres_cles([(f"{environ(base)} €", "économisés par an"),
                       (f"{environ(t['gaz_evite'].v)} MWh", "de gaz évités par an (PCI)"),
                       (f"{environ(t['co2_evite'].v)} t", "de CO₂ évitées par an"),
                       (f"{environ(t['prime'].v)} €", "de primes CEE, une seule fois, sous réserve")]),
        P("Le site et les trois solutions", H2),
        P(f"La laiterie produit {nombre(cal.heures_production.v)} h par an ({nombre(cal.jours_production.v)} jours en 2x8 h). Une chaudière vapeur au gaz de "
                  f"{nombre(chaudiere.P_utile.v)} kW fournit toute la chaleur, y compris pour {nombre(volume)} m³ d'eau par jour à {nombre(T3)} °C pour le nettoyage et les vestiaires. "
                  f"Sur l'année entière, le groupe froid rejette {environ(froid.energie_an.v, 2)} MWh de chaleur, dont "
                  f"{environ(rejet * cal.heures_production.v / 1000, 2)} pendant la production.", TEXTE),
        Schema([
            [("Groupe froid", f"eau à {nombre(froid.T_disponible.v)} °C, {nombre(rejet, 0)} kW rejetés"),
             ("S1. Échangeur, puis PAC", f"eau de {nombre(T0)} à {nombre(T2)} °C"),
             ("Eau de nettoyage, vestiaires", f"finition à {nombre(T3)} °C par la vapeur")],
            [("Compresseur d'air", f"huile, eau à {nombre(air.T_disponible.v)} °C, {nombre(air.puissance['production'].v, 0)} kW"),
             ("S2. Échangeur sur l'huile", f"{nombre(r2['P_couverte'].v, 0)} kW récupérés"),
             ("Eau d'appoint de chaudière", f"de {nombre(d.inventaire.besoin('appoint_chaudiere').T_entree.v)} à {nombre(d.inventaire.besoin('appoint_chaudiere').T_cible.v)} °C")],
            [("Fumées de la chaudière", f"{nombre(fumees.T_disponible.v)} °C"),
             ("S3. Économiseur", f"fumées refroidies à {nombre(econ.T_fumees_apres.v)} °C"),
             ("Eau alimentaire de chaudière", f"rendement de {nombre(100 * chaudiere.rendement_pci.v)} à {nombre(100 * econ.rendement_apres.v)} %")]]),
        Spacer(1, 10),
        tableau(["Solution", "Gaz évité<br/>(MWh PCI/an)", "Économie<br/>(€/an)", "CO₂ évité<br/>(t/an)", "Prime CEE<br/>(€, une fois)"],
                [[nom, nombre(eco[k].gaz_evite.v, 0), nombre(eco[k].economie.v, 0), nombre(eco[k].co2_evite.v, 0),
                  nombre(eco[k].prime.v, 0) if eco[k].prime else "aucune"]
                 for k, nom in (("S1", "S1. Eau chaude par échangeur et PAC"), ("S2", "S2. Récupération sur le compresseur"), ("S3", "S3. Économiseur sur les fumées"))]
                + [[b("Total"), *(b(nombre(t[k].v, 0)) for k in ("gaz_evite", "economie", "co2_evite", "prime"))]],
                [.36, .16, .16, .15, .17], droites=(1, 2, 3, 4), total=True),
        Spacer(1, 5),
        P("Les gains ne s'additionnent pas librement : chaque solution est calculée sur ce qui reste après la précédente. "
                  "Le prix de l'électricité consommée par la PAC est déjà déduit. Montants hors investissement ; totaux calculés avant arrondi.", PETIT),
        P("Comment ces chiffres sont produits", H2),
        P("Les calculs viennent d'un outil en Python écrit pour ce projet. Il lit la description du site, contrôle les températures et les puissances de chaque montage, "
                  "applique les fiches CEE, puis écrit une note où chaque chiffre porte sa formule et ses hypothèses. Une interface permet d'essayer d'autres valeurs ou un autre site. "
                  "Des tests automatiques comparent le moteur à un calcul de référence écrit séparément. "
                  f"Ce rapport correspond à la version {d.site.meta.version} du cas.", TEXTE),
    ]

    page2 = [
        PageBreak(),
        P("S1 : chauffer l'eau avec la chaleur du groupe froid", H2),
        P(f"La chaleur rejetée est à {nombre(froid.T_disponible.v)} °C et l'eau doit atteindre {nombre(T3)} °C. Un échangeur suffit donc pour les premiers degrés. "
                  f"Au-delà, une pompe à chaleur (PAC) prend le relais, et la vapeur existante termine.", TEXTE),
        Montee([("Échangeur direct", T0, T1, r1["etage1.Q"].v, BLEU), ("PAC", T1, T2, r1["etage2.Q"].v, ORANGE),
                ("Vapeur existante", T2, T3, r1["etage3.Q"].v, ACIER)], froid.T_disponible.v),
        Spacer(1, 5),
        P(f"Axe horizontal : chaleur fournie à l'eau sur un an. Les deux premiers étages apportent {nombre(r1['Q_remplace_vapeur'].v, 0)} MWh, retirés à la chaudière.", PETIT),
        Spacer(1, 7),
        *puces([
            f"{b('Échangeur avant la PAC.')} Il rapporte {environ(eco['S1'].details['etage1.economie'].v)} €/an presque sans électricité. "
            f"Il s'arrête à {nombre(T1)} °C pour garder {nombre(chaine.etages[0].pincement.v)} K d'écart avec la source, sans aucune marge : une source un peu plus froide oblige à revoir le montage.",
            f"{b(f'PAC arrêtée à {nombre(T2)} °C.')} Moins elle monte en température, moins elle consomme. Son coefficient de performance (COP) annuel, pompes comprises, "
            f"est estimé à {nombre(cop, 1)}. La PAC ajoute {environ(eco['S1'].details['etage2.economie'].v)} €/an, électricité déduite.",
            f"{b('Source largement suffisante.')} S1 prélève {nombre(prelevement, 0)} kW en moyenne sur les {nombre(rejet, 0)} kW rejetés en production : "
            "c'est le besoin d'eau chaude qui limite le gain.",
            f"{b('Ballon nécessaire.')} L'eau de nettoyage est tirée surtout en fin de poste : il faudrait stocker environ "
            f"{nombre(float(d.registre['H46'].valeur))} m³. Son prix, ses pertes et le risque de légionelles ne sont pas traités."]),
        P("Les primes CEE", H2),
        P(f"L'outil applique les fiches en vigueur à la date d'engagement supposée, le {d.site.meta.date_projet:%d/%m/%Y}, et contrôle les conditions calculables. "
                  f"Il reste {a_justifier} points à justifier dans les deux dossiers, dont une étude de la PAC sur 5 à 10 points de fonctionnement.", TEXTE),
        tableau(["Fiche", "Résultat", "Calcul", "Ce qui peut réduire ou annuler la prime"], [
            [f"{b('S1')}, IND-UT-137<br/>PAC sur chaleur fatale", f"Éligible sous réserve<br/>{nombre(eco['S1'].prime.v, 0)} €",
             f"{cumac['S1']} MWh cumac.<br/>COP de {nombre(cop, 1)} pour {nombre(seuil, 1)} exigé",
             f"Pompe existante comptée : COP de {nombre(r1['etage2.COP_si_pompe_comptee'].v, 2)} au prorata du débit, de {nombre(r1['etage2.COP_si_pompe_entiere'].v, 2)} en entier. "
             "Recirculation au condenseur non admise par l'administration"],
            [f"{b('S2')}, IND-UT-103<br/>compresseur d'air", f"Éligible sous réserve<br/>{nombre(eco['S2'].prime.v, 0)} €",
             f"{cumac['S2']} MWh cumac pour {nombre(cee['S2'].calculs['P_retenue'].v)} kW installés",
             f"Usage classé en chauffage et non en procédé : la prime baisse. L'échangeur est surdimensionné ({nombre(recup.P_echangeur.v)} kW pour {nombre(r2['P_besoin'].v, 0)} kW de besoin), ce qui gonfle la prime sans économie réelle"],
            [f"{b('S3')}, IND-UT-104<br/>économiseur", "Refusée<br/>0 €", "Aucun", f"Fiche abrogée au {abrogation:%d/%m/%Y}. Le gain de gaz reste compté, sans prime"]],
            [.21, .19, .24, .36]),
        Spacer(1, 5),
        P(f"MWh cumac : énergie économisée, cumulée et actualisée sur la durée de vie de la fiche. Prime au prix de {nombre(d.site.energie.prix_cee.v)} €/MWh cumac, avant la part "
                  "gardée par l'entreprise qui monte le dossier. L'accord de cette entreprise doit être écrit avant toute signature de devis.", PETIT),
    ]

    barres = []
    for v in [v for v in s.classement("economie") if v.plage.nature == "incertitude" and len(v.effets) == 2][:7]:
        h, valeurs = v.plage.id, [v.effets[c].bout.valeur for c in ("bas", "haut")]
        a, z = (valeur_plage(h, x, d) for x in valeurs)
        unite = a.split(" ", 1)[1]
        barres.append((NOMS.get(h, d.registre[h].parametre), f"{a.removesuffix(' ' + unite)} à {z} (base {valeur_plage(h, v.base, d).removesuffix(' ' + unite)})",
                       min(v.ecarts("economie")), max(v.ecarts("economie"))))
    page3 = [
        PageBreak(),
        P("Ce qui change le résultat", H2),
        P("Chaque donnée incertaine varie entre deux valeurs plausibles, avec celles qui en dépendent directement, et tout le calcul est refait. Le prix du gaz, la charge de la chaudière et le volume "
                  "d'eau de nettoyage sont à vérifier en premier.", TEXTE),
        Tornade(barres),
        Spacer(1, 9),
        P(f"Si les erreurs se compensent en partie, l'économie se situe entre {bas} et {haut} € par an. Si toutes jouent contre le projet, il reste environ "
                  f"{b(environ(s.extremes[0], 2) + ' € par an')} et la prime de S1 est perdue. Les limites ci-dessous ne sont pas dans cette fourchette.", TEXTE),
        P("Limites à connaître", H2),
        *puces([
            f"{b('Réglage du groupe froid.')} Le calcul suppose une condensation déjà fixe à {nombre(groupe.T_condensation.v)} °C. Si le site la laisse baisser par temps froid, "
            f"la maintenir coûterait environ {environ(prod, 2)} €/an en production : il ne resterait qu'environ {environ(base - prod, 2)} €/an. En la maintenant toute l'année, il ne "
            f"resterait qu'environ {environ(base - prod - hors, 2)} €/an, et S1 ferait perdre de l'argent. Si le site est bien à {nombre(groupe.T_condensation.v)} °C fixes, "
            f"laisser flotter la condensation pourrait rapporter jusqu'à {environ(prod + hors, 2)} €/an, plus que S1 : les deux pistes sont à comparer en premier.",
            f"{b('PAC non trouvée au catalogue.')} Aucune machine d'environ {nombre(r1['etage2.P_moyenne'].v, 0)} kW n'a été trouvée à ce régime. Le COP suppose "
            f"{nombre(100 * chaine.etages[1].rendement_carnot.v)} % du rendement idéal de Carnot. Sous {nombre(100 * rdt_min, 0)} %, la prime est perdue, "
            "et le seuil monte si la pompe existante est comptée.",
            f"{b('Investissement non chiffré.')} Aucun devis n'existe : ce rapport ne donne donc aucun temps de retour. L'entretien n'est pas compté non plus.",
            f"{b('Données non mesurées.')} {len(niveaux)} hypothèses entrent dans les totaux, dont {niveaux.count('C')} sont des hypothèses d'ingénieur. "
            "Le calcul utilise un seul point de fonctionnement, sans profil horaire."]),
        P("Suite sur un site réel", H2),
        *puces([
            "Relever les factures de gaz, la charge de la chaudière, le volume d'eau chaude heure par heure et le réglage de la condensation.",
            "Demander à un fabricant de PAC ses performances à ce régime, puis des devis pour les trois solutions et le ballon.",
            "Faire confirmer la lecture des fiches CEE par une entreprise qui monte ces dossiers."]),
        Spacer(1, 6),
        P(f"Sources principales : fiches officielles du ministère chargé de l'énergie, lues entre le 20 et le 23/12/2026, à revérifier avant tout engagement (l'arrêté d'abrogation n'a pas été lu sur Légifrance) ; prix du gaz ({nombre(d.site.energie.prix_gaz.v)} €/MWh PCS) et de l'électricité "
                                f"({nombre(d.site.energie.prix_electricite.v)} €/MWh), moyennes nationales du SDES, 1er semestre 2026 ; facteurs CO₂ de la Base Empreinte, lus dans des "
                                "documents qui la citent.", PETIT),
    ]
    return page1 + page2 + page3


def _pied(c, doc):
    c.saveState()
    c.setFont("Fira", 8), c.setFillColor(GRIS)
    c.drawString(20 * mm, 11 * mm, typo("Laiterie du Val, cas d'étude fictif. Pré-diagnostic, pas une étude d'exécution."))
    c.drawRightString(A4[0] - 20 * mm, 11 * mm, f"{doc.page} / 3")
    c.restoreState()


def ecrire(d: Dossier, s: Sensibilite, chemin: Path, auteur: str = PROVISOIRE) -> None:
    verifier_le_cas(d, s)
    for nom, fichier in (("Fira", "FiraSans_400Regular.ttf"), ("FiraB", "FiraSans_600SemiBold.ttf")):
        pdfmetrics.registerFont(TTFont(nom, str(POLICES / fichier)))
    tampon = io.BytesIO()                                     # rien n'est écrit si le rapport est refusé
    doc = SimpleDocTemplate(tampon, pagesize=A4, leftMargin=20 * mm, rightMargin=20 * mm, topMargin=16 * mm, bottomMargin=18 * mm,
                            title="Récupérer la chaleur perdue d'une laiterie (cas fictif)", author=auteur, lang="fr-FR",
                            subject="Pré-diagnostic de chaleur fatale et de CEE", invariant=1)
    # le cadre de reportlab ajoute 6 points de marge de chaque côté : on les retire pour aligner textes et figures
    doc.leftMargin -= 6
    doc.rightMargin -= 6
    doc._calc()
    doc.build(contenu(d, s, auteur), onFirstPage=_pied, onLaterPages=_pied)
    if doc.page != 3:
        raise SystemExit(f"Le rapport fait {doc.page} pages au lieu de 3 : raccourcir le texte.")
    chemin.write_bytes(tampon.getvalue())


if __name__ == "__main__":
    a = argparse.ArgumentParser(description="Écrit le rapport PDF court de la Laiterie du Val.")
    a.add_argument("--auteur", default=PROVISOIRE)
    a.add_argument("--sortie", type=Path, default=SORTIE)
    o = a.parse_args()
    dossier = etudier(CAS)
    ecrire(dossier, analyser(dossier), o.sortie, o.auteur)
    print(f"rapport écrit dans {o.sortie}")
