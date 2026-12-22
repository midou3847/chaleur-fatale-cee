"""Propriétés de l'eau liquide utilisées pour les bilans.

On garde une valeur constante, suffisante pour un pré-diagnostic entre 10 et 70 °C :
    cp = 4,186 kJ/(kg.K) et masse volumique 1 000 kg/m3.
Sur cette plage, cp varie de moins de 0,3 % et la masse volumique de moins de 2,5 % (983 kg/m3 à 60 °C) :
l'erreur va dans le sens d'une légère surestimation des besoins. Source : tables IAPWS-IF97.
"""
CP_KJ_KG_K = 4.186
RHO_KG_M3 = 1000.0
CP_KWH_M3_K = CP_KJ_KG_K * RHO_KG_M3 / 3600      # 1,1628 kWh/(m3.K)


def energie_eau_kWh(volume_m3: float, dT_K: float) -> float:
    """Énergie pour chauffer un volume d'eau de dT : Q = V x rho x cp x dT."""
    return volume_m3 * CP_KWH_M3_K * dT_K


def puissance_eau_kW(debit_m3_h: float, dT_K: float) -> float:
    """Puissance pour chauffer un débit d'eau de dT : P = qv x rho x cp x dT."""
    return debit_m3_h * CP_KWH_M3_K * dT_K
