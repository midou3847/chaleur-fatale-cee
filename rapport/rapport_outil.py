"""Rapport PDF court (3 pages) : l'outil d'abord, la Laiterie du Val (fictive) comme démonstration.

    python rapport/rapport_outil.py                      écrit rapport/rapport_outil.pdf
    python rapport/rapport_outil.py --auteur "Nom"       change le nom affiché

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
import arbitrage_hp_flottante as hp  # noqa: E402

from chaleurfatale.autre_site import CHAMPS, EXEMPLE, etudier_autre  # noqa: E402
from chaleurfatale.dossier import Dossier, etudier  # noqa: E402
from chaleurfatale.note import environ, nombre  # noqa: E402
from chaleurfatale.sensibilite import Sensibilite, analyser  # noqa: E402

CAS = RACINE / "cas" / "laiterie_du_val" / "site.yaml"
SORTIE = Path(__file__).resolve().parent / "rapport_outil.pdf"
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
    prod, hors = hp.surcouts(h_prod_an=d.inventaire.calendrier.heures_production.v)
    serre = any(c.nom == "étage 1 pincement" and c.sans_marge for r in d.resultats if r.id == "S1" for c in r.controles)
    if premieres != ["H50", "H33", "H40"] or not serre or not 0 < s1 - prod < 0.3 * s1 or not s1 < prod + hors:
        raise SystemExit("Le classement, la marge de l'échangeur ou l'arbitrage du groupe froid a changé : relire les phrases du rapport.")
    r1, r2 = (next(r for r in d.resultats if r.id == k) for k in ("S1", "S2"))
    seuil = next(e for e in d.evaluations if e.solution == "S1").calculs.get("COP_min")
    if not seuil or not r1["etage2.COP_si_pompe_comptee"].v >= seuil.v > r1["etage2.COP_si_pompe_entiere"].v:
        raise SystemExit("La prime de S1 ne réagit plus de la même façon à la pompe existante : relire les phrases du rapport.")
    if d.site.conception[1].P_echangeur.v <= float(d.registre["H45"].valeur) * r2["P_besoin"].v:
        raise SystemExit("L'échangeur de S2 n'est plus surdimensionné : relire les phrases du rapport.")
    g = d.site.equipement("groupe_froid")
    if (g.P_froid.v, g.EER.v, g.T_evaporation.v, g.T_condensation.v, g.charge_production.v, g.charge_hors_production.v, d.site.energie.prix_electricite.v) != (
            hp.P_FROID, hp.EER_REF, hp.TE, hp.TC_REF, hp.CH_PROD, hp.CH_HORS, hp.PRIX_ELEC):
        raise SystemExit("reference/arbitrage_hp_flottante.py n'a plus les valeurs du site : le surcoût du groupe froid serait faux.")
    if not d.site.meta.fictif or d.economie.refus or vu != attendu or etages != ["echangeur_direct", "pac", "finition_vapeur"] \
            or s.extremes is None or "IND-UT-137 refusée" not in s.pire:
        raise SystemExit("Le cas a changé de nature : relire les phrases de rapport_outil.py avant d'écrire le rapport.")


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


class Flux(Figure):
    """Trois colonnes reliées : ce qu'on entre, ce que l'outil calcule, ce qu'on obtient."""
    def __init__(self, colonnes):
        super().__init__(30 + 14 * max(len(l) for _, l in colonnes))
        self.colonnes = colonnes

    def draw(self):
        c, l = self.canv, 146
        pas = (self.width - l) / 2
        for k, (titre, lignes) in enumerate(self.colonnes):
            x = k * pas
            c.setFillColor(white if k == 1 else FOND), c.setStrokeColor(BLEU if k == 1 else FOND), c.setLineWidth(1)
            c.roundRect(x, 0, l, self.height, 4, stroke=1, fill=1)
            self.texte(x + 9, self.height - 17, titre, 10, gras=True)
            for i, t in enumerate(lignes):
                self.texte(x + 9, self.height - 34 - 14 * i, t, 8.5)
            if k:
                self.fleche(x - pas + l + 4, x - 4, self.height / 2)


class Montee(Figure):
    """Température de l'eau selon la chaleur reçue : une couleur par étage, la source en pointillé."""
    def __init__(self, etages, source):
        super().__init__(150)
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
    cal, chaudiere, groupe = d.inventaire.calendrier, d.site.equipement("chaudiere"), d.site.equipement("groupe_froid")
    appoint = d.inventaire.besoin("appoint_chaudiere")
    base = t["economie"].v
    baisse, hausse = s.fourchette("economie")
    bas, haut = environ(base - baisse, 2), environ(base + hausse, 2)
    prod, hors = hp.surcouts(h_prod_an=cal.heures_production.v)
    T0, T1, T2, T3 = d.inventaire.besoins[0].T_entree.v, r1["etage2.T_entree"].v, r1["etage2.T_sortie"].v, d.inventaire.besoins[0].T_cible.v
    volume = sum(x.volume.v for x in d.site.besoins if x.type == "eau_chaude")
    niveaux = [d.registre[h].niveau for h in set().union(*(t[k].hypotheses for k in ("economie", "co2_evite", "prime")))]
    a_justifier = sum(c.statut == "a_justifier" for k in ("S1", "S2") for c in cee[k].conditions)
    abrogation = yaml.safe_load((RACINE / "fiches" / "IND-UT-104.yaml").read_text(encoding="utf-8"))["abrogation"]["date_effet"]
    cop, seuil = r1["etage2.COP_systeme"].v, cee["S1"].calculs["COP_min"].v
    champs = sum(len(l) for l in CHAMPS.values())
    prime_chauffage = eco["S2"].prime.v + next(v for v in s.variations if v.plage.id == "H74").effets["bas"].prime
    brasserie = etudier_autre(d, EXEMPLE, "Brasserie d'exemple", fictif=True).dossier.economie.totaux

    page1 = [
        P("Pré-diagnostic de chaleur fatale industrielle", TITRE),
        P("Un outil en Python, avec les certificats d'économies d'énergie (CEE).<br/>Démonstration sur un site " + b("fictif") + ", la Laiterie du Val", SOUS_TITRE),
        Spacer(1, 4),
        P((f"Projet personnel de {auteur}, " if auteur != PROVISOIRE else f"{PROVISOIRE}. Projet personnel ") + "réalisé avec Claude, l'IA d'Anthropic.", PETIT),
        Spacer(1, 9),
        P(f"À partir de {champs} données d'un site industriel, l'outil estime la chaleur perdue que l'on peut réutiliser, ce qu'elle ferait économiser et les primes CEE "
          "accessibles. Chaque chiffre garde sa formule et ses hypothèses. C'est un premier tri, avant une étude.", _style("chapeau", 11, 16, spaceAfter=9)),
        P("Ce qu'on y entre, ce qui en sort", H2),
        Flux([("On entre", ["Horaires de production", "Chaudière vapeur au gaz", "Volume d'eau chaude", "Groupe froid", "Compresseur d'air", "Prix de l'énergie et des CEE"]),
              ("L'outil calcule", ["Chaleur perdue et besoins", "Trois solutions, dans l'ordre", "Contrôles des montages", "Validité des fiches CEE", "Gaz, euros, CO₂, primes"]),
              ("On obtient", ["Économie et CO₂ par solution", "Primes, avec leurs réserves", "Raison de chaque refus", "Points fragiles", "Note de calcul complète"])]),
        Spacer(1, 6),
        P(f"L'interface demande ces {champs} valeurs et quelques choix, comme la zone climatique. Elle règle le montage par des règles simples, affichées à l'écran, puis garde la variante valable au plus grand gain annuel, hors prime et investissement. Un site peut aussi être décrit en détail dans un fichier, "
          "avec une plage plausible pour les données incertaines : l'outil calcule alors aussi une fourchette.", TEXTE),
        P("Ce que l'outil contrôle", H2),
        *puces([
            f"{b('La physique.')} Chaque montage passe des contrôles de température, de débit et de puissance. S'il échoue, il est refusé et la raison est donnée.",
            f"{b('Les doubles comptes.')} Chaque solution s'applique à la chaleur qui reste à fournir après la précédente.",
            f"{b('Les fiches CEE.')} L'outil refuse une fiche abrogée ou hors de ses dates connues à la date du projet, contrôle les conditions calculables et liste ce qui reste à justifier.",
            f"{b('Les données.')} Une unité inattendue, une valeur incohérente ou sans hypothèse déclarée bloque le calcul. L'interface signale aussi certaines saisies peu plausibles, comme un rendement trop élevé pour la température des fumées."]),
        P("Pour quels sites", H2),
        tableau(["L'outil convient à", "Il ne traite pas"], [
            ["Un site avec une chaudière vapeur au gaz naturel, qui produit aussi l'eau chaude", "Les autres combustibles et les réseaux de chaleur"],
            ["Au plus un groupe froid et un compresseur d'air", "Les fours, les séchoirs et les autres rejets de chaleur"],
            ["Des besoins de chaleur pendant la production", "Le stockage et les variations heure par heure"],
            ["Un premier tri entre trois solutions connues", "Le choix d'un montage nouveau et le prix des travaux, à saisir pour obtenir un temps de retour"]], [.5, .5]),
    ]

    def ligne(k, nom):
        e = cee[k]
        verdict = f"{e.fiche}, sous réserve" if e.kWh_cumac else f"{e.fiche}, refusée"
        return [nom, nombre(eco[k].gaz_evite.v, 0), nombre(eco[k].economie.v, 0), nombre(eco[k].co2_evite.v, 0),
                (nombre(eco[k].prime.v, 0) if eco[k].prime else "0") + f'<br/><font size="7.5" color="#5b6a73">{verdict}</font>']

    page2 = [
        PageBreak(),
        P("Démonstration : la Laiterie du Val, un site fictif", H2),
        P(f"Ce site sert de cas de test. Il produit {nombre(cal.heures_production.v)} h par an, avec une chaudière de {nombre(chaudiere.P_utile.v)} kW et {nombre(volume)} m³ d'eau à "
          f"{nombre(T3)} °C par jour. L'outil y trouve environ {b(environ(base) + ' € par an')} d'économie, en évitant {nombre(t['part_gaz'].v, 1)} % du gaz de la chaufferie, "
          f"et {environ(t['prime'].v)} € de primes, versées une seule fois et sous réserve.", TEXTE),
        Schema([
            [("Groupe froid", f"eau à {nombre(froid.T_disponible.v)} °C, {nombre(froid.puissance['production'].v, 0)} kW rejetés"),
             ("S1. Échangeur, puis PAC", f"eau de {nombre(T0)} à {nombre(T2)} °C"), ("Eau de nettoyage, vestiaires", f"finition à {nombre(T3)} °C par la vapeur")],
            [("Compresseur d'air", f"eau à {nombre(air.T_disponible.v)} °C, {nombre(air.puissance['production'].v, 0)} kW"),
             ("S2. Échangeur sur l'huile", f"{nombre(r2['P_couverte'].v, 0)} kW récupérés"),
             ("Eau d'appoint de chaudière", f"de {nombre(appoint.T_entree.v)} à {nombre(appoint.T_cible.v)} °C")],
            [("Fumées de la chaudière", f"{nombre(fumees.T_disponible.v)} °C"), ("S3. Économiseur", f"fumées refroidies à {nombre(econ.T_fumees_apres.v)} °C"),
             ("Eau alimentaire de chaudière", f"rendement de {nombre(100 * chaudiere.rendement_pci.v)} à {nombre(100 * econ.rendement_apres.v)} %")]]),
        Spacer(1, 8),
        tableau(["Solution", "Gaz évité<br/>(MWh PCI/an)", "Économie<br/>(€/an)", "CO₂ évité<br/>(t/an)", "Prime CEE<br/>(€, une fois)"],
                [ligne("S1", "S1. Eau chaude par échangeur et pompe à chaleur (PAC)"), ligne("S2", "S2. Récupération sur le compresseur"), ligne("S3", "S3. Économiseur sur les fumées"),
                 [b("Total"), *(b(nombre(t[k].v, 0)) for k in ("gaz_evite", "economie", "co2_evite", "prime"))]],
                [.31, .15, .14, .14, .26], droites=(1, 2, 3, 4), total=True),
        P("Ce que l'outil a vu sur ce cas", H2),
        *puces([
            f"{b('S1 : la prime tient, mais dépend de deux lectures de la fiche.')} Le coefficient de performance (COP) de la PAC est estimé à {nombre(cop, 1)} pour {nombre(seuil, 1)} exigé. "
            f"Si l'administration compte la pompe existante, malgré la bouteille de découplage prévue, il tombe à {nombre(r1['etage2.COP_si_pompe_comptee'].v, 2)} au prorata du débit (la prime tient de peu) "
            f"ou à {nombre(r1['etage2.COP_si_pompe_entiere'].v, 2)} en entier (elle est perdue). "
            "Elle l'est aussi si l'administration refuse la recirculation d'eau chaude à l'entrée du condenseur.",
            f"{b('S2 : échangeur surdimensionné.')} {nombre(recup.P_echangeur.v)} kW pour {nombre(r2['P_besoin'].v, 0)} kW de besoin : la prime gonfle sans économie réelle. "
            f"Elle tomberait à environ {environ(prime_chauffage, 2)} € si l'usage de la chaleur était classé en chauffage et non en procédé.",
            f"{b('S3 : fiche refusée.')} Elle est abrogée depuis le {abrogation:%d/%m/%Y}. Le gain de gaz reste compté, sans prime.",
            f"{b('Dossiers CEE incomplets.')} Il reste {a_justifier} points à justifier pour S1 et S2, dont une étude de la PAC à plusieurs points de fonctionnement."]),
        Spacer(1, 4),
        Montee([("Échangeur direct", T0, T1, r1["etage1.Q"].v, BLEU), ("PAC", T1, T2, r1["etage2.Q"].v, ORANGE), ("Vapeur existante", T2, T3, r1["etage3.Q"].v, ACIER)],
               froid.T_disponible.v),
        Spacer(1, 3),
        P("Solution S1 : température de l'eau selon la chaleur reçue sur un an. Un échangeur s'arrête un peu sous la température de la source ; au-delà, il faut une PAC.", PETIT),
    ]

    barres = []
    for v in [v for v in s.classement("economie") if v.plage.nature == "incertitude" and len(v.effets) == 2][:5]:
        h, valeurs = v.plage.id, [v.effets[c].bout.valeur for c in ("bas", "haut")]
        a, z = (valeur_plage(h, x, d) for x in valeurs)
        unite = a.split(" ", 1)[1]
        barres.append((NOMS.get(h, d.registre[h].parametre), f"{a.removesuffix(' ' + unite)} à {z} (base {valeur_plage(h, v.base, d).removesuffix(' ' + unite)})",
                       min(v.ecarts("economie")), max(v.ecarts("economie"))))
    page3 = [
        PageBreak(),
        P("Ce qui change le résultat de la laiterie", H2),
        P("L'outil fait varier chaque donnée incertaine dans sa plage, avec celles qui en dépendent, et refait tout le calcul. Il montre ainsi quoi mesurer en premier. "
          "Voici les cinq effets les plus forts.", TEXTE),
        Tornade(barres),
        Spacer(1, 8),
        P(f"Si les erreurs se compensent en partie, l'économie se situe entre {bas} et {haut} € par an. Si toutes jouent contre le projet, il reste environ "
          f"{environ(s.extremes[0], 2)} € et la prime de S1 est perdue. "
          "Le réglage du groupe froid (voir les limites) n'est pas dans cette fourchette.", TEXTE),
        P("Le même outil sur un autre site", H2),
        P("L'interface est livrée avec une brasserie fictive, à remplacer par ses propres données. Le montage est réglé automatiquement.", TEXTE),
        tableau(["Site fictif", "Gaz évité<br/>(MWh PCI/an)", "Économie<br/>(€/an)", "CO₂ évité<br/>(t/an)", "Primes CEE<br/>(€, sous réserve)"],
                [[nom, *(environ(x[k].v) for k in ("gaz_evite", "economie", "co2_evite", "prime"))] for nom, x in (("Laiterie du Val", t), ("Brasserie d'exemple", brasserie))],
                [.36, .16, .16, .15, .17], droites=(1, 2, 3, 4)),
        P("Comment l'outil a été vérifié", H2),
        *puces([
            f"{b('Tests automatiques.')} Plus de 300 tests sont relancés à chaque modification. Certains comparent le moteur à un calcul de référence écrit séparément.",
            f"{b('Relecture indépendante.')} Un agent IA distinct a refait les calculs avec son propre code. Le 23/12/2026, sur 12 189 sites tirés au hasard, "
            "l'outil et ce calcul différaient d'au plus 0,11 %. Ce calcul avait été complété pendant le développement d'une limite de débit, et l'agent n'a pas relu les dernières corrections.",
            f"{b('Ce qui manque.')} L'outil n'a été comparé ni à des mesures sur un site réel, ni à une étude de bureau d'études."]),
        P("Limites à connaître", H2),
        *puces([
            f"{b('Réglage du groupe froid.')} S1 suppose une condensation fixe, à {nombre(groupe.T_condensation.v)} °C pour la laiterie. Sur un site qui la laisse baisser par temps froid, "
            f"la maintenir en production coûterait environ {environ(prod, 2)} €/an, et S1 perdrait l'essentiel de son intérêt. À l'inverse, laisser flotter une condensation fixe pourrait rapporter "
            f"environ {environ(prod + hors, 2)} €/an, plus que S1. L'outil le signale, mais ne compare pas les deux pistes.",
            f"{b('Hypothèses.')} Pour la laiterie, {niveaux.count('C')} des {len(niveaux)} hypothèses utilisées sont des hypothèses d'ingénieur. Aucune PAC d'environ "
            f"{nombre(r1['etage2.P_moyenne'].v, 0)} kW n'a été trouvée à ce régime : son COP est une estimation. "
            "L'échangeur direct de S1 est réglé sans aucune marge de température.",
            f"{b('Coûts.')} Sans devis, l'outil ne donne ni investissement ni temps de retour, seulement un coût à ne pas dépasser. L'entretien et le ballon d'eau chaude ne sont comptés que si vous les saisissez."]),
        Spacer(1, 4),
        P(f"Sources : fiches CEE du ministère chargé de l'énergie, à revérifier avant tout engagement (arrêté d'abrogation non lu sur Légifrance) ; prix du gaz ({nombre(d.site.energie.prix_gaz.v)} €/MWh PCS) "
          f"et de l'électricité ({nombre(d.site.energie.prix_electricite.v)} €/MWh), moyennes nationales du SDES, 1er semestre 2026 ; CEE à {nombre(d.site.energie.prix_cee.v)} €/MWh cumac, avant la part de "
          f"l'entreprise qui monte le dossier ; CO₂ : Base Empreinte, lue dans des documents qui la citent. Cas v{d.site.meta.version}, projet supposé engagé le {d.site.meta.date_projet:%d/%m/%Y}.", PETIT),
    ]
    return page1 + page2 + page3


def _pied(c, doc):
    c.saveState()
    c.setFont("Fira", 8), c.setFillColor(GRIS)
    c.drawString(20 * mm, 11 * mm, typo("Outil de pré-diagnostic. Les sites présentés sont fictifs."))
    c.drawRightString(A4[0] - 20 * mm, 11 * mm, f"{doc.page} / 3")
    c.restoreState()


def ecrire(d: Dossier, s: Sensibilite, chemin: Path, auteur: str = PROVISOIRE) -> None:
    verifier_le_cas(d, s)
    for nom, fichier in (("Fira", "FiraSans_400Regular.ttf"), ("FiraB", "FiraSans_600SemiBold.ttf")):
        pdfmetrics.registerFont(TTFont(nom, str(POLICES / fichier)))
    tampon = io.BytesIO()                                     # rien n'est écrit si le rapport est refusé
    doc = SimpleDocTemplate(tampon, pagesize=A4, leftMargin=20 * mm, rightMargin=20 * mm, topMargin=16 * mm, bottomMargin=18 * mm,
                            title="Un outil de pré-diagnostic de la chaleur fatale industrielle", author=auteur, lang="fr-FR",
                            subject="Chaleur fatale et CEE, démonstration sur un site fictif", invariant=1)
    # le cadre de reportlab ajoute 6 points de marge de chaque côté : on les retire pour aligner textes et figures
    doc.leftMargin -= 6
    doc.rightMargin -= 6
    doc._calc()
    doc.build(contenu(d, s, auteur), onFirstPage=_pied, onLaterPages=_pied)
    if doc.page != 3:
        raise SystemExit(f"Le rapport fait {doc.page} pages au lieu de 3 : raccourcir le texte.")
    chemin.write_bytes(tampon.getvalue())


if __name__ == "__main__":
    a = argparse.ArgumentParser(description="Écrit le rapport PDF court de l'outil.")
    a.add_argument("--auteur", default=PROVISOIRE)
    a.add_argument("--sortie", type=Path, default=SORTIE)
    o = a.parse_args()
    dossier = etudier(CAS)
    ecrire(dossier, analyser(dossier), o.sortie, o.auteur)
    print(f"rapport écrit dans {o.sortie}")
