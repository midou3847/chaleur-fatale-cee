"""Pompe à chaleur : COP de Carnot et COP réel par un rendement constant.

    COP_Carnot = Tc / (Tc - Te)       en kelvins
    Tc = T sortie eau chaude + pincement ; Te = T sortie source - pincement
    COP_réel = rendement x COP_Carnot  (rendement typique 0,45 à 0,60 pour une PAC industrielle)

Limite : un rendement constant ne représente ni la charge partielle ni le glissement des températures.
La fiche IND-UT-137 demande un COP annuel justifié par 5 à 10 points de fonctionnement.
"""
K = 273.15


def cop_carnot_chaud(T_sortie_eau: float, T_sortie_source: float, pincement: float) -> float:
    tc = T_sortie_eau + pincement + K
    te = T_sortie_source - pincement + K
    if tc <= te:
        raise ValueError("condensation plus froide que l'évaporation")
    return tc / (tc - te)


def temperature_entree_condenseur(T_eau_neuve: float, T_sortie: float, recirculation: float) -> float:
    """Mélange de l'eau neuve et de l'eau recirculée en sortie : (T_neuve + r x T_sortie) / (1 + r)."""
    return (T_eau_neuve + recirculation * T_sortie) / (1 + recirculation)
