"""Étudie un autre site que le cas livré, à partir de ses données principales (puissances, températures, heures, volumes, prix).

Le moteur vérifie un montage, il ne l'invente pas : ici, le montage du cas livré (S1, S2, S3) est repris et ses réglages sont
déduits des données saisies par les règles simples de REGLES, écrites aussi dans le registre. Plusieurs variantes sont calculées :
montage complet, sans PAC, avec une partie de l'eau seulement, sans une solution. On garde la variante valable au plus grand gain annuel,
et on dit pourquoi ; si elle n'a pas de PAC, le gain et la prime de la meilleure variante avec PAC sont donnés. Tous les calculs sont ceux des modules 2 à 5.

Limites : une chaudière vapeur au gaz qui produit aussi l'eau chaude, au plus un groupe froid et un compresseur d'air,
besoins pendant la production seulement. Pas d'analyse de sensibilité : ses plages sont propres à chaque site.
"""
from __future__ import annotations

import math
from dataclasses import dataclass, field, replace

from .dossier import Dossier, calculer
from .registre import Hypothese
from .sensibilite import remplacer
from .site import DonneesInvalides, valider_site
from .thermo.eau import CP_KWH_M3_K
from .thermo.pac import cop_carnot_chaud
from .trace import HYPOTHESES_DE_METHODE


@dataclass(frozen=True)
class Champ:
    h: str
    nom: str
    mini: float
    maxi: float
    pas: float
    exemple: float                                 # site d'exemple : une brasserie fictive, à remplacer par ses propres données


CHAMPS: dict[str, list[Champ]] = {
    "Horaires": [
        Champ("H07", "Heures de production par jour", 8, 24, 1, 24), Champ("H06", "Jours de production par semaine", 1, 7, 1, 5),
        Champ("H04", "Semaines de fermeture par an", 0, 30, 1, 3), Champ("H05", "Jours fériés chômés", 0, 15, 1, 8)],
    "Chaudière vapeur au gaz": [
        Champ("H30", "Puissance utile", 100, 30000, 50, 1500), Champ("H33", "Charge moyenne en production (0 à 1)", 0.05, 1, 0.05, 0.5),
        Champ("H31", "Rendement PCI actuel (0 à 1)", 0.7, 0.94, 0.01, 0.88), Champ("H32", "Température des fumées", 100, 350, 5, 210),
        Champ("H37", "Température de l'eau d'alimentation", 60, 140, 1, 105), Champ("H44", "Retour de condensats", 0, 100, 5, 60)],
    "Eau chaude": [
        Champ("H40", "Eau chaude de procédé ou de nettoyage", 0, 1000, 1, 30), Champ("H42", "Eau chaude sanitaire", 0, 100, 1, 2),
        Champ("H41", "Température de l'eau de réseau", 5, 25, 0.5, 13), Champ("H47", "Température d'eau chaude demandée", 30, 95, 1, 70)],
    "Groupe froid": [
        Champ("H11", "Puissance froid", 20, 10000, 10, 300), Champ("H12", "EER moyen", 1.5, 8, 0.1, 3.2),
        Champ("H15", "Charge moyenne en production (0 à 1)", 0.05, 1, 0.05, 0.7), Champ("H18", "Charge moyenne hors production (0 à 1)", 0, 1, 0.05, 0.35),
        Champ("H16", "Eau sortant du condenseur", 15, 70, 1, 40), Champ("H17", "Eau revenant au condenseur", 10, 65, 1, 35)],
    "Compresseur d'air": [
        Champ("H20", "Puissance électrique", 5, 1000, 5, 55), Champ("H21", "Charge moyenne (0 à 1)", 0.05, 1, 0.05, 0.7),
        Champ("H22", "Part de chaleur récupérable sur l'huile (0 à 1)", 0.1, 0.95, 0.05, 0.75), Champ("H23", "Température de l'eau récupérée", 30, 90, 1, 65)],
    "Prix": [
        Champ("H50", "Prix du gaz", 10, 250, 1, 64.3), Champ("H51", "Prix de l'électricité", 20, 500, 1, 150), Champ("H52", "Prix des CEE", 1, 20, 0.1, 8.88)],
}
FACULTATIFS = {"Groupe froid": "groupe_froid", "Compresseur d'air": "compresseur_air"}
PRIX = {"H50", "H51", "H52"}
EXEMPLE = {c.h: float(c.exemple) for l in CHAMPS.values() for c in l}

# hypothèse déduite -> (libellé, règle)
REGLES = {
    "H03": ("mode de fonctionnement CEE", "déduit des heures par jour et des jours par semaine"),
    "H14": ("T condensation du groupe froid", "eau sortant du condenseur [H16] + 3 K"),
    "H28": ("puissance électrique de la pompe existante de la boucle du condenseur", "au prorata du débit de la boucle : 8.7 kW pour 96.32 m3/h ; estimation"),
    "H34": ("rendement PCI avec économiseur", "rendement actuel [H31] + 1 point par 22.5 K de fumées refroidies, au plus 0.95"),
    "H38": ("enthalpie de l'eau d'alimentation", "440 kJ/kg à 105 °C, puis 4.2 kJ/kg par degré [H37]"),
    "H39": ("T cible du préchauffage de l'eau d'appoint", "la plus basse entre 55 °C, eau du compresseur [H23] - 5 K et eau d'alimentation [H37] - 5 K"),
    "H49": ("T eau d'appoint avant préchauffage", "eau de réseau [H41] + 5 K"),
    "H59": ("T fumées après économiseur", "la plus haute entre 130 °C et l'eau d'alimentation [H37] + 25 K"),
    "H63": ("auxiliaires de la PAC (pompe évaporateur + recirculation)", "au prorata des débits : 1.5 kW pour 20 m3/h"),
    "H65": ("T sortie de la PAC", "13 K au-dessus de la source refroidie [H66], sans dépasser la température demandée [H47]"),
    "H66": ("T de la source en sortie d'évaporateur", "eau sortant du condenseur [H16] - 3 K"),
    "H68": ("T sortie de l'échangeur direct", "eau sortant du condenseur [H16] - 5 K, sans dépasser la température demandée [H47]"),
    "H69": ("puissance plaquée de l'échangeur du compresseur", "1.25 [H45] x besoin d'appoint après S1, sans dépasser la puissance récupérable à pleine charge [H20 H22]"),
    "H77": ("volume d'eau chaude chauffé par S1", "ce que le groupe froid peut chauffer, sur le total [H40 H42]"),
    "H78": ("volume d'eau chaude laissé à la vapeur", "le reste du total [H40 H42]"),
}
# hypothèses gardées, mais dont le texte du registre parle du cas livré : (source, à faire)
TEXTES = {
    "H01": ("zone choisie par l'utilisateur", "ne compte que si la chaleur du compresseur sert au chauffage ou à l'eau sanitaire"),
    "H10": ("valeur du cas livré, sans effet sur le calcul", ""),
    "H13": ("valeur du cas livré, sans effet sur le calcul", ""),
    "H62": ("ordre de grandeur pour une PAC industrielle", "donnée fabricant à 5 à 10 points de fonctionnement"),
    "H67": ("choix de conception du cas livré ; aide à tenir la condition II.3 j", "à faire valider"),
    "H74": ("usage choisi par l'utilisateur ; il fixe le forfait de la fiche", "à confirmer par un délégataire CEE"),
    "H75": ("choix de conception du cas livré : bouteille de découplage et pompe dédiée", "à confirmer par un délégataire CEE"),
    "H76": ("choix de conception du cas livré : PRG très bas (H64)", "vérifier qu'une machine existe à ces températures"),
}
USAGES = {"procede_industriel": "procédé industriel", "chauffage_ou_ecs": "chauffage ou eau chaude sanitaire"}
COP_DOUTEUX = 12                                   # au-delà, le rendement constant de la PAC [H62] n'est plus crédible
T_VAPEUR_C = 184                                   # saturation à 11 bar abs, pression de l'enthalpie de vapeur H36
MODES = ((24, 7, "3x8h_sans_arret_weekend"), (24, 0, "3x8h_avec_arret_weekend"), (16, 0, "2x8h"), (0, 0, "1x8h"))


@dataclass
class Etude:
    dossier: Dossier
    retirees: dict[str, str] = field(default_factory=dict)     # solution -> raison
    alertes: list[str] = field(default_factory=list)           # saisies peu plausibles
    remarque: str = ""                                         # S1 ne chauffe qu'une partie de l'eau
    reglages: list[tuple[str, str]] = field(default_factory=list)        # (hypothèse déduite, règle), celles qui servent ici


def _debits(m3_jour: float, heures: float, T_in: float, T_out: float, T_source: float, r: float, eta: float, pinc: float) -> float:
    """Débits (m3/h) des deux pompes de la PAC : évaporateur, puis condenseur avec sa recirculation."""
    q = m3_jour / heures
    P = q * CP_KWH_M3_K * (T_out - T_in)
    cop = eta * cop_carnot_chaud(T_out, T_source, pinc)
    return P * (1 - 1 / cop) / (CP_KWH_M3_K * 3) + (1 + r) * q


def _verifier_saisie(v: dict[str, float], froid: bool) -> None:
    err = [f"{c.nom} : {v[c.h]:g} hors des limites ({c.mini:g} à {c.maxi:g})" for l in CHAMPS.values() for c in l if not c.mini <= v[c.h] <= c.maxi]
    if froid and v["H17"] >= v["H16"]:
        err.append("Groupe froid : l'eau doit revenir au condenseur plus froide qu'elle n'en sort")
    if (52 - v["H04"]) * v["H06"] - v["H05"] <= 0:
        err.append("Horaires : aucun jour de production")
    if err:
        raise DonneesInvalides(err)


def _invraisemblances(v: dict[str, float], froid: bool, s2_procede: bool, s3: bool) -> list[str]:
    """Saisies que le moteur accepte, mais qui se contredisent. Ordres de grandeur, larges exprès."""
    out = []
    eau = (v["H40"] + v["H42"]) * CP_KWH_M3_K * (v["H47"] - v["H41"]) / v["H07"]
    chaudiere = v["H30"] * v["H33"]
    if eau > chaudiere:
        out.append(f"l'eau chaude demande {eau:.0f} kW en moyenne, plus que les {chaudiere:.0f} kW de la chaudière, qui est supposée la produire")
    ecs = v["H42"] * CP_KWH_M3_K * (v["H47"] - v["H41"]) / v["H07"] / chaudiere
    if s2_procede and ecs > 0.5:
        out.append(f"l'eau sanitaire prend {min(ecs, 1):.0%} de la chaleur de la chaudière : pour le compresseur d'air, l'usage « {USAGES['chauffage_ou_ecs']} » "
                   "convient sans doute mieux, avec une prime plus basse")
    if froid and v["H12"] > 0.75 * (eer_max := 278.15 / (v["H16"] + 3 - 5)):        # Carnot entre 5 °C et la condensation
        out.append(f"un EER de {v['H12']:g} est peu plausible avec de l'eau à {v['H16']:g} °C au condenseur : il dépasse 75% du maximum théorique, "
                   f"{eer_max:.1f} pour un froid à 5 °C")
    attendu = 1 - (v["H32"] - 25) / 2250           # pertes par les fumées seules : 1 point par 22.5 K au-dessus de 25 °C
    if v["H31"] > attendu + 0.03 or v["H31"] < attendu - 0.15:
        out.append(f"un rendement de {v['H31']:g} est peu plausible avec des fumées à {v['H32']:g} °C : elles indiquent environ {attendu:.2f}, avant les autres pertes")
    if s3 and v["H32"] < T_VAPEUR_C:
        out.append(f"les fumées ({v['H32']:g} °C) sont plus froides que la vapeur (environ {T_VAPEUR_C} °C) : un économiseur existe sans doute déjà, et S3 ferait double emploi")
    return out


def _raison(resultats, id_: str) -> str:
    """Contrôles en échec, en clair."""
    textes = []
    for c in (c for r in resultats if r.id == id_ for c in r.controles if not c.ok):
        if c.nom.startswith("chaudière"):
            textes.append("les solutions retireraient plus de chaleur que la chaudière n'en produit")
        elif c.nom == "source suffisante" or c.nom.startswith("source groupe"):
            textes.append(f"le groupe froid ne fournit pas assez de chaleur ({c.detail.replace('≤', 'pour')})")
        elif c.nom == "débit de la boucle suffisant":
            textes.append("la PAC demanderait plus d'eau que la boucle du groupe froid n'en fait circuler")
        elif c.nom.startswith("débit total sur la boucle"):
            textes.append("les échangeurs branchés sur la boucle demanderaient au total plus d'eau que la boucle du groupe froid n'en fait circuler")
        else:
            textes.append(f"{c.nom} : il faut {c.detail}")
    return " ; ".join(textes)


def _deduire(v: dict[str, float], fixe) -> dict[str, float | str]:
    """Réglages du montage, par les règles de REGLES (H69 est réglée après S1)."""
    x: dict[str, float | str] = {"H03": next(m for h, j, m in MODES if v["H07"] >= h and v["H06"] >= j)}
    x["H14"], x["H66"] = v["H16"] + 3, v["H16"] - 3
    x["H68"] = min(v["H16"] - fixe("H61"), v["H47"])
    x["H65"] = min(x["H66"] + 13, v["H47"])
    P_cond = v["H11"] * v["H15"] * (1 + 1 / v["H12"])
    x["H28"] = max(0.1, 8.7 * P_cond / (CP_KWH_M3_K * max(v["H16"] - v["H17"], 0.1)) / 96.32)
    T_in = max(x["H68"], v["H41"])
    if x["H65"] > T_in and v["H40"] + v["H42"]:
        autres = (x["H66"], fixe("H67"), fixe("H62"), fixe("H60"))
        x["H63"] = max(0.01, 1.5 * _debits(v["H40"] + v["H42"], v["H07"], T_in, x["H65"], *autres)
                       / _debits(43, 16, 30, 45, 32, 2, 0.55, 3))
    else:
        x["H63"] = 0.01                            # pas de PAC : sans effet
    x["H49"] = v["H41"] + 5
    x["H39"] = min(55, v["H23"] - fixe("H61"), v["H37"] - 5)
    x["H38"] = 440 + 4.2 * (v["H37"] - 105)
    x["H59"] = max(130, v["H37"] + 25)
    x["H34"] = min(0.95, v["H31"] + max(0.0, v["H32"] - x["H59"]) / 22.5 / 100)
    x["H69"] = v["H20"] * v["H22"]
    return {h: float(f"{y:.6g}") if isinstance(y, (int, float)) else y for h, y in x.items()}


def _registre(base: dict[str, Hypothese], v: dict[str, float], x: dict[str, float | str], textes: dict[str, str]) -> dict[str, Hypothese]:
    """Aucune source du cas livré ne reste attachée à une valeur saisie ou déduite."""
    noms = {c.h: f"{c.nom}, {groupe.lower()}" for groupe, l in CHAMPS.items() for c in l}
    out = {}
    ajoutees = {h: Hypothese(h, REGLES[h][0], "", "m3/jour", "C", "") for h in ("H77", "H78") if h in x}
    for h, y in {**base, **ajoutees}.items():
        if h in PRIX and v[h] == y.valeur_lue():
            y = replace(y, a_faire="prendre le prix du contrat ou de la tranche du site")
        elif h in v:
            y = replace(y, parametre=noms[h], valeur=f"{v[h]:.12f}".rstrip("0").rstrip("."), niveau="C", a_faire="à justifier",
                        source="valeur de l'exemple fictif, non remplacée" if v[h] == EXEMPLE[h] else "valeur saisie, non vérifiée")
        elif h in x:
            valeur = x[h] if isinstance(x[h], str) else f"{x[h]:.12f}".rstrip("0").rstrip(".")
            y = replace(y, parametre=REGLES[h][0], valeur=valeur, niveau="C", source=f"règle simple : {REGLES[h][1]}", a_faire="à régler par un ingénieur")
        elif h in TEXTES:
            y = replace(y, valeur=textes.get(h, y.valeur), niveau="C", source=TEXTES[h][0], a_faire=TEXTES[h][1])
        out[h] = y
    return out


def etudier_autre(base: Dossier, saisie: dict[str, float], nom: str, zone: str = "H2", froid: bool = True, air: bool = True, fictif: bool = False,
                  usage: str = "procede_industriel") -> Etude:
    """base : le cas livré, dont le montage sert de modèle. saisie : une valeur par champ de CHAMPS."""
    v = {h: float(f"{float(saisie[h]):.6g}") for h in EXEMPLE}             # même arrondi que les réglages déduits
    _verifier_saisie(v, froid)
    x = _deduire(v, lambda h: base.registre[h].valeur_lue())
    modele, volume = base.site.model_dump(), v["H40"] + v["H42"]
    s1, s2, s3 = modele["conception"]
    T_direct, direct = x["H68"], x["H68"] > v["H41"]
    pac = x["H65"] > v["H41"] and x["H65"] > v["H16"]          # sinon la PAC chaufferait moins haut que sa source
    retirees: dict[str, str] = {}
    if not froid:
        retirees["S1"] = "aucun groupe froid"
    elif not volume:
        retirees["S1"] = "aucun besoin d'eau chaude"
    elif v["H47"] <= v["H41"]:
        raise DonneesInvalides(["Eau chaude : la température demandée doit dépasser celle de l'eau de réseau"])
    elif not (direct or pac):
        retirees["S1"] = "la boucle du groupe froid est trop froide pour chauffer cette eau"
    elif not pac:
        retirees["PAC de S1"] = ("l'eau demandée n'est pas plus chaude que la source : une PAC ne servirait à rien. "
                                 "Sans PAC, la fiche IND-UT-137 ne s'applique pas")
    if not air:
        retirees["S2"] = "aucun compresseur d'air"
    elif x["H39"] <= x["H49"]:
        retirees["S2"] = "l'eau du compresseur est trop froide pour préchauffer l'appoint"
    elif v["H44"] >= 100:
        retirees["S2"] = "tous les condensats reviennent : aucun besoin d'eau d'appoint"
    if v["H32"] <= x["H59"]:
        retirees["S3"] = f"les fumées sont déjà à {v['H32']:g} °C : rien à récupérer au-dessus de {x['H59']:g} °C"

    textes = {"H01": zone, "H74": usage}

    def volume_possible(avec_direct: bool, avec_pac: bool) -> float:
        """Eau (m3/j) que la source et le débit de sa boucle permettent de chauffer. L'échangeur direct et l'évaporateur sont en
        parallèle : leurs débits s'ajoutent. L'échangeur rend l'eau de la boucle à 5 K au-dessus du réseau, au mieux."""
        fixe = lambda h: base.registre[h].valeur_lue()                      # noqa: E731
        P_cond, T_in = v["H11"] * v["H15"] * (1 + 1 / v["H12"]), x["H68"] if avec_direct else v["H41"]
        pris = CP_KWH_M3_K * (x["H68"] - v["H41"]) if avec_direct else 0.0                       # kW pris à la source par m3/h d'eau
        debit = (x["H68"] - v["H41"]) / (v["H16"] - fixe("H61") - v["H41"]) if avec_direct else 0.0       # m3 de boucle par m3 d'eau
        if avec_pac:
            cop = fixe("H62") * cop_carnot_chaud(x["H65"], x["H66"], fixe("H60"))
            evaporateur = CP_KWH_M3_K * (x["H65"] - T_in) * (1 - 1 / cop)
            pris += evaporateur
            debit += evaporateur / (CP_KWH_M3_K * (v["H16"] - x["H66"]))
        boucle = P_cond / (CP_KWH_M3_K * (v["H16"] - v["H17"]))
        return math.floor(min(P_cond / pris, boucle / debit) * v["H07"] * 100) / 100

    def monter(y: dict, avec_direct: bool, avec_pac: bool, partiel: float, avec_s2: bool, avec_s3: bool) -> Dossier:
        conception, fin = [], y["H65"] if avec_pac else y["H68"]
        besoins = [b for b in modele["besoins"] if {"eau_nettoyage": v["H40"] > 0, "ecs_vestiaires": v["H42"] > 0, "appoint_chaudiere": y["H39"] > y["H49"]}[b["id"]]]
        servis = [b["id"] for b in besoins if b["type"] == "eau_chaude"]
        if partiel:                                # les deux besoins d'eau sont regroupés, puis coupés en « servi par S1 » et « reste »
            eau = next(b for b in besoins if b["type"] == "eau_chaude")
            besoins = [{**eau, "id": i, "volume": {**eau["volume"], "h": h}} for i, h in (("eau_servie_par_S1", "H77"), ("eau_restante", "H78"))] + [
                b for b in besoins if b["type"] != "eau_chaude"]
            servis = ["eau_servie_par_S1"]
        if avec_direct or avec_pac:
            etages = [e for e, oui in zip(s1["etages"], (avec_direct, avec_pac, fin < v["H47"] - 1e-6)) if oui]
            conception.append({**s1, "etages": etages, "fiche_cee": s1["fiche_cee"] if avec_pac else None, "besoins": servis})
        conception += [s for s, oui in ((s2, avec_s2), (s3, avec_s3)) if oui]
        points = []
        if avec_direct or avec_pac:
            points.append("Haute pression flottante [H16]. Le calcul suppose que la boucle du groupe froid est déjà à cette température toute l'année. Si le groupe "
                          "froid baisse sa condensation par temps froid, la maintenir chaude coûte de l'électricité, non comptée ici, qui peut annuler une grande part du gain.")
            points.append("Stockage [H40 H42]. Si l'eau chaude est tirée par pointes, il faut un ballon. Sa taille, son prix, ses pertes et le risque de légionelles ne sont pas traités.")
        if avec_pac:
            points.append("PAC [H62 H76]. Le COP est une estimation : aucune machine n'a été cherchée pour ces températures.")
        points.append("Montage [H45]. Il vient du cas livré, avec des réglages par règles simples : un ingénieur doit le revoir pour ce site.")
        absents = {t for g, t in FACULTATIFS.items() if not {"groupe_froid": froid, "compresseur_air": air}[t]}
        site = {**modele, "conception": conception, "besoins": besoins,
                "meta": {**modele["meta"], "nom": nom, "fictif": fictif, "version": "", "plages": None, "points_fragiles": points},
                "calendrier": {**modele["calendrier"], "mode_cee": y["H03"]},
                "equipements": [e for e in modele["equipements"] if e["type"] not in absents]}
        registre = _registre(base.registre, v, y, textes)
        valide, _ = valider_site(remplacer(site, {**v, **y, **textes}), registre)
        utiles = {g.h for _, g in valide.grandeurs()} | set(HYPOTHESES_DE_METHODE) | {"H40", "H42"}
        return calculer(valide, {h: z for h, z in registre.items() if h in utiles}, [], base.dossier)

    def essayer(avec_direct: bool, avec_pac: bool, partiel: float, avec_s2: bool, avec_s3: bool) -> Dossier:
        y = dict(x)
        if partiel:
            y |= {"H77": partiel, "H78": float(f"{volume - partiel:.6g}"), "H63": float(f"{max(0.01, x['H63'] * partiel / volume):.6g}")}
        d = monter(y, avec_direct, avec_pac, partiel, avec_s2, avec_s3)
        if avec_s2:                                # l'échangeur est taillé sur le besoin d'appoint qui reste après S1
            besoin = next(r for r in d.resultats if r.id == "S2")["P_besoin"].v
            # arrondi vers le bas : au-dessus, le moteur signalerait un échangeur surdimensionné
            y["H69"] = max(0.001, math.floor(min(1.25 * besoin, v["H20"] * v["H22"]) * 1e4) / 1e4)
            d = monter(y, avec_direct, avec_pac, partiel, avec_s2, avec_s3)
        return d

    s1_possible = "S1" not in retirees
    s2_oui, s3_oui = "S2" not in retirees, "S3" not in retirees
    montages = [(False, False, 0.0)]                                        # (échangeur direct, PAC, m3/j si une partie seulement)
    if "S1" not in retirees:
        for a, b in dict.fromkeys([(direct, pac), (direct, False)]):
            if a or b:
                m3 = volume_possible(a, b)
                montages += [(a, b, 0.0)] if m3 >= volume else [(a, b, m3)] if m3 > 0 else []
    valables, echecs = [], {}
    for m in montages:
        for c, e in dict.fromkeys([(s2_oui, s3_oui), (s2_oui, False), (False, s3_oui), (False, False)]):
            y = essayer(*m, c, e)
            if not y.economie.refus:
                valables.append(((*m, c, e), y))
                break                              # retirer encore une solution ne ferait que baisser le gain
            for i in ("S1", "S2", "S3"):
                echecs.setdefault(i, _raison(y.resultats, i) or _raison(y.resultats, "bilan"))
    total = lambda z, cle: z[1].economie.totaux[cle].v                      # noqa: E731
    # à égalité de gain, le montage le plus complet
    garde = max(valables, key=lambda z: (round(total(z, "economie"), 2), len(z[1].site.conception), z[0][1]))
    choix, d = garde
    gardees = {s.id for s in d.site.conception}
    for i in ("S1", "S2", "S3"):
        if i not in gardees and i not in retirees:
            retirees[i] = echecs.get(i) or "le gain annuel est plus grand sans elle"
    if s1_possible and pac and not choix[1]:
        cle = "PAC de S1" if "S1" in gardees else "S1"
        avec = max((z for z in valables if z[0][1]), key=lambda z: total(z, "economie"), default=None)
        if avec:
            partie = f" en chauffant {avec[0][2]:g} des {volume:g} m3 d'eau par jour" if avec[0][2] else ""
            retirees[cle] = (f"le gain annuel est plus grand sans PAC : {total(garde, 'economie'):.0f} €/an, contre {total(avec, 'economie'):.0f} avec PAC{partie}. "
                             f"Mais les primes seraient de {total(avec, 'prime'):.0f} € avec PAC, contre {total(garde, 'prime'):.0f} sans, versées une seule fois et "
                             "sous réserve : à comparer")
        else:
            retirees[cle] = echecs.get("S1") or "le groupe froid ne fournit pas assez de chaleur"
    if "S1" in retirees:
        retirees.pop("PAC de S1", None)
    remarque = (f"S1 ne chauffe que {choix[2]:g} des {volume:g} m3 d'eau par jour : le groupe froid ne peut pas en chauffer plus avec ce montage. "
                "La vapeur chauffe le reste") if choix[2] else ""
    servent = {g.h for _, g in d.site.grandeurs()}
    alertes = _invraisemblances(v, froid, "S2" not in retirees and usage == "procede_industriel", "S3" not in retirees)
    for c in (c for s in d.resultats for k, c in s.calculs.items() if k.endswith("COP_compresseur") and c.v > COP_DOUTEUX):
        alertes.append(f"le COP calculé pour la PAC ({c.v:.1f}) est trop beau pour être vrai : la formule ne vaut plus pour un si petit écart de température")
    return Etude(d, retirees, alertes, remarque, [(h, regle) for h, (_, regle) in REGLES.items() if h in servent or h == "H03"])
