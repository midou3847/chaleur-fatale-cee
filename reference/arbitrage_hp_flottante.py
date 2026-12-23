"""Arbitrage HP flottante : faut-il maintenir la condensation à 38 °C pour alimenter S1 (échangeur direct + PAC) ?

Question : la v0.3 suppose une boucle de condenseur à 35 °C toute l'année (H16). Avec un aéroréfrigérant sec,
laisser la condensation flotter quand il fait froid ferait baisser la consommation du groupe froid. Maintenir 38 °C
a donc un coût électrique. Ce script le chiffre en fourchette et le compare au gain de S1.

Modèle (toutes les températures en kelvins dans les rapports) :
    EER(Tc)  = eta_f x Te / (Tc - Te)                    eta_f calé sur EER = 3,0 à Tc = 38 °C, Te = -5 °C  [H12 H13 H14]
    Tc_flot  = max(Tc_min, T_air + approche)             [H72 H73]
    Tc_fixe  = max(38 °C, Tc_flot)                       l'été, même la consigne fixe est dépassée
    Surcoût  = somme sur les heures de  Q_froid x (1/EER(Tc_fixe) - 1/EER(Tc_flot)) x prix_elec   [H11 H15 H18 H51]
    T_air    = moyenne mensuelle [H70] + écart jour [H71] en production, - écart [H71] hors production

Trois scénarios :
    FIXE      38 °C toute l'année : hypothèse v0.3, situation actuelle (H16)
    HYBRIDE   38 °C pendant la production seulement (les besoins de chaleur n'existent qu'en production),
              flottante la nuit, le week-end et pendant les fermetures
    FLOTTANTE flottante toute l'année : S1 perd sa source à 35 °C (échangeur direct et PAC compromis)

Décision : on garde la consigne fixe en production (HYBRIDE) si
      gain de S1 (gaz évité - électricité PAC) + prime CEE annualisée
    > surcoût électrique du groupe froid PENDANT LA PRODUCTION + ce que rapporterait quand même l'échangeur
      direct sur une boucle flottante (préchauffage jusqu'à T_boucle - 5 K, sans PAC) [H61].
Le surcoût hors production n'est pas imputable à S1 : le mode HYBRIDE le récupère de toute façon.
Limites : climat mensuel (pas horaire), Te constante, EER proportionnel au Carnot, charge constante par période.
"""
import csv
import itertools
import pathlib
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from calculs_v03 import CAS_ACTUEL, calculer  # noqa: E402

K = 273.15
CAS = pathlib.Path(__file__).resolve().parent.parent / "cas" / "laiterie_du_val"
TE, TC_REF, EER_REF = -5.0, 38.0, 3.0                       # [H13 H14 H12]
P_FROID, CH_PROD, CH_HORS = 600.0, 0.70, 0.35               # [H11 H15 H18]
PRIX_ELEC = 150.0                                           # €/MWh [H51]
DUREE_VIE_137 = 14                                          # ans, fiche IND-UT-137
ETA_F = EER_REF * (TC_REF - TE) / (TE + K)                  # = 0,481


def eer(tc):
    return ETA_F * (TE + K) / (tc - TE)


def climat():
    with (CAS / "climat_mensuel.csv").open(encoding="utf-8") as f:
        return [(int(r["mois"]), float(r["T_moyenne_C"]), int(r["jours"])) for r in csv.DictReader(f)]


def heures_par_mois(h_prod_an):
    """Heures de production par mois : 4 semaines de fermeture (3 en août, 1 en décembre) [H04], le reste au prorata."""
    semaines = {m: j / 7 for m, _, j in climat()}
    semaines[8] -= 3
    semaines[12] -= 1
    total = sum(semaines.values())
    return {m: h_prod_an * s / total for m, s in semaines.items()}


def surcouts(approche=12.0, tc_min=22.0, ecart_jour=1.5, h_prod_an=3712):
    """Surcoût électrique (€/an) de la consigne fixe, en production et hors production."""
    hp = heures_par_mois(h_prod_an)
    s_prod = s_hors = 0.0
    for m, t_moy, jours in climat():
        for heures, t_air, charge, cle in ((hp[m], t_moy + ecart_jour, CH_PROD, "prod"),
                                           (jours * 24 - hp[m], t_moy - ecart_jour, CH_HORS, "hors")):
            tc_flot = max(tc_min, t_air + approche)
            tc_fixe = max(TC_REF, tc_flot)
            q = P_FROID * charge * heures / 1000                     # MWh froid
            delta = q * (1 / eer(tc_fixe) - 1 / eer(tc_flot)) * PRIX_ELEC
            if cle == "prod":
                s_prod += delta
            else:
                s_hors += delta
    return s_prod, s_hors


def gain_direct_flottant(approche=12.0, tc_min=22.0, ecart_jour=1.5, h_prod_an=3712, h_jour=16,
                         m3_jour=43.0, pincement_cond=3.0, pincement_ech=5.0, t_eau=CAS_ACTUEL["t_eau"]):
    """Variante FLOTTANTE : échangeur direct seul sur une boucle qui suit la condensation. €/an de gaz évité.
    T_boucle = Tc_flot - 3 K [H60] ; sortie = min(30 °C, T_boucle - 5 K) [H61] ; eau froide t_eau = 13 °C [H41]."""
    cp = 4.186 / 3.6
    hp = heures_par_mois(h_prod_an)
    q = 0.0
    for m, t_moy, _ in climat():
        tc_flot = max(tc_min, t_moy + ecart_jour + approche)
        sortie = min(30.0, tc_flot - pincement_cond - pincement_ech)
        q += m3_jour * cp * max(0.0, sortie - t_eau) * hp[m] / h_jour / 1000          # MWh
    return q / 0.88 * 64.3 * 1.11                                                     # [H31 H50 H53]


def bilan(eta_pac=0.55, **kw):
    r = calculer(eta_pac, **CAS_ACTUEL)
    s_prod, s_hors = surcouts(h_prod_an=r["h_prod"], **kw)
    gain_s1 = r["eco_pac_EUR"]                                       # direct + PAC, net de l'électricité PAC
    prime_an = r["prime_137_EUR"] / DUREE_VIE_137
    repli = gain_direct_flottant(h_prod_an=r["h_prod"], **kw)
    return {"surcout_prod": s_prod, "surcout_hors": s_hors, "gain_S1": gain_s1, "prime_137_an": prime_an,
            "repli_direct_flottant": repli,
            "net_hybride_vs_flottante": gain_s1 + prime_an - s_prod - repli,
            "eligible_137": r["eligible_137"]}


if __name__ == "__main__":
    print(f"eta_f calé = {ETA_F:.3f} ; EER à 22 °C = {eer(22):.2f}, à 38 °C = {eer(38):.2f}")
    print("approche Tc_min eta_PAC | surcoût prod | surcoût hors | gain S1 | prime/an | repli direct | NET hybride")
    for a, t, e in itertools.product((10, 12, 15), (20, 22, 25), (0.50, 0.55)):
        b = bilan(e, approche=a, tc_min=t)
        print(f"{a:5} K {t:4} °C {e:6.2f} | {b['surcout_prod']:10.0f} € | {b['surcout_hors']:10.0f} € |"
              f" {b['gain_S1']:6.0f} € | {b['prime_137_an']:6.0f} € | {b['repli_direct_flottant']:10.0f} € |"
              f" {b['net_hybride_vs_flottante']:9.0f} €")
