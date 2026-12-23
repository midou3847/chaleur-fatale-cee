"""Calculs du cas Laiterie du Val v0.3 (script de vérification, pas encore le code de l'outil).
Chaque constante renvoie à hypotheses.csv [Hxx]. Lancer : python calculs_v03.py"""
K = 273.15
CP = 4.186 / 3.6                      # kWh/(m3.K), eau

def carnot_chaud(t_sortie_eau, t_sortie_source, pincement=3):        # [H60]
    tc, te = t_sortie_eau + pincement + K, t_sortie_source - pincement + K
    return tc / (tc - te)

def cop_min_137(dT, t_sortie_cond=50):
    """Tableau IND-UT-137 vA84-3, colonne sortie condenseur <= 100 °C."""
    table = {30:5.9,31:5.7,32:5.5,33:5.4,34:5.2,35:5.1,36:4.9,37:4.8,38:4.7,39:4.5,40:4.4,41:4.3,42:4.2,43:4.1,44:4.0,
             45:3.9,46:3.9,47:3.8,48:3.7,49:3.6,50:3.5,51:3.5,52:3.4,53:3.3,54:3.3,55:3.2,56:3.2,57:3.1,58:3.1,59:3.0,
             60:3.0,61:2.9,62:2.9,63:2.8,64:2.8,65:2.7,66:2.7,67:2.6,68:2.6,69:2.6,70:2.5}
    assert t_sortie_cond <= 100
    return table[min(max(int(dT + 1e-9), 30), 70)]

CAS_ACTUEL = {"t_pac": 45, "t_eau": 13, "t_appoint": 18}          # v0.6 [H65 H41 H49]


def calculer(eta_pac=0.55, aux_kW=1.5, t_pac=50, t_eau=10, t_appoint=15):
    """t_pac : sortie condenseur de la PAC [H65]. 50 °C = v0.3 ; 45 °C = v0.4 (conception retenue).
    t_eau, t_appoint : eau de réseau [H41] et eau d'appoint [H49]. 10 et 15 °C jusqu'à la v0.5.
    Sans argument : conception v0.3. Cas actuel : calculer(0.55, **CAS_ACTUEL)."""
    r = {}
    # 1. Temps [H03 H04 H05]
    r["jours"] = 48 * 5 - 8
    r["h_prod"] = r["jours"] * 16
    r["h_hors"] = 8760 - r["h_prod"]
    # 2. Groupe froid [H11 H12 H15 H18]
    q_cond = lambda ch: ch * 600 + ch * 600 / 3.0
    r["E_cond_MWh"] = (q_cond(0.70) * r["h_prod"] + q_cond(0.35) * r["h_hors"]) / 1000
    # 3. Compresseur [H20 H21 H22]
    r["P_recup_comp_kW"] = 75 * 0.70 * 0.75
    # 4. Besoins [H39 H40 H41 H42 H47 H49]
    m3j = 40 + 3
    r["E_besoin_60_MWh"] = m3j * CP * (60 - t_eau) * r["jours"] / 1000
    r["Q_direct_MWh"] = m3j * CP * (30 - t_eau) * r["jours"] / 1000        # échangeur direct t_eau -> 30 °C
    r["Q_pac_MWh"] = m3j * CP * (t_pac - 30) * r["jours"] / 1000              # PAC 30 -> t_pac [H65]
    r["Q_finition_MWh"] = m3j * CP * (60 - t_pac) * r["jours"] / 1000         # vapeur t_pac -> 60 °C
    r["P_pac_moy_kW"] = r["Q_pac_MWh"] * 1000 / r["h_prod"]
    # 5. Vapeur [H30 H33 H36 H38 H44]
    P_util = 2500 * 0.50
    r["vapeur_t_h"] = P_util / (2781 - 440) * 3.6
    r["appoint_m3_h_avant"] = (1 - 0.69) * r["vapeur_t_h"]
    r["E_utile_ch_MWh"] = P_util * r["h_prod"] / 1000
    r["E_gaz_MWh"] = r["E_utile_ch_MWh"] / 0.88
    # 6. PAC v0.3 : sortie 50 °C, source 35 -> 32 °C, recirculation r = 2 [H65 H66 H67]
    rec = 2
    r["t_entree_cond_C"] = (30 + rec * t_pac) / (1 + rec)
    r["condition_j_ok"] = r["t_entree_cond_C"] > 35                       # lecture prudente : 35 °C
    r["COP_carnot"] = carnot_chaud(t_pac, 32)
    r["dT_K"] = t_pac - 32
    r["COP_min"] = cop_min_137(r["dT_K"], t_pac)
    r["COP_comp"] = eta_pac * r["COP_carnot"]
    r["E_aux_MWh"] = aux_kW * r["h_prod"] / 1000                           # [H63]
    r["E_elec_pac_MWh"] = r["Q_pac_MWh"] / r["COP_comp"] + r["E_aux_MWh"]
    r["COP_systeme"] = r["Q_pac_MWh"] / r["E_elec_pac_MWh"]
    r["eta_min"] = 1 / (r["COP_carnot"] * (1 / r["COP_min"] - r["E_aux_MWh"] / r["Q_pac_MWh"]))
    r["eligible_137"] = r["condition_j_ok"] and r["COP_systeme"] >= r["COP_min"]
    r["CEE_137_MWhc"] = 10.986 * (r["Q_pac_MWh"] - r["E_elec_pac_MWh"]) if r["eligible_137"] else 0.0
    r["P_evap_kW"] = r["P_pac_moy_kW"] * (1 - 1 / r["COP_comp"])
    # 7. Gaz évité, dans l'ordre : direct + PAC, puis compresseur, puis économiseur
    Q_rempl = r["Q_direct_MWh"] + r["Q_pac_MWh"]
    r["gaz_evite_pac_MWh"] = Q_rempl / 0.88
    reduc = 1 - Q_rempl / r["E_utile_ch_MWh"]                              # [H48]
    r["appoint_m3_h_apres"] = r["appoint_m3_h_avant"] * reduc
    r["P_appoint_kW"] = r["appoint_m3_h_apres"] * CP * (55 - t_appoint)
    r["E_appoint_MWh"] = r["P_appoint_kW"] * r["h_prod"] / 1000
    r["appoint_couvert"] = r["P_recup_comp_kW"] >= r["P_appoint_kW"]
    r["gaz_evite_comp_MWh"] = r["E_appoint_MWh"] / 0.88
    resid = r["E_utile_ch_MWh"] - Q_rempl - r["E_appoint_MWh"]
    r["gaz_evite_eco_MWh"] = resid / 0.88 - resid / 0.92                    # [H34]
    r["gaz_evite_eco_naif_MWh"] = r["E_utile_ch_MWh"] / 0.88 - r["E_utile_ch_MWh"] / 0.92
    # 8. Euros [H50 H51 H52 H53]
    pg, pe, pc = 64.3 * 1.11, 150, 8.88
    r["eco_pac_EUR"] = r["gaz_evite_pac_MWh"] * pg - r["E_elec_pac_MWh"] * pe
    r["eco_direct_seul_EUR"] = r["Q_direct_MWh"] / 0.88 * pg
    r["eco_comp_EUR"] = r["gaz_evite_comp_MWh"] * pg
    r["eco_eco_EUR"] = r["gaz_evite_eco_MWh"] * pg
    r["CEE_103_MWhc"] = 25600 * min(35, 75) / 1000                         # [H45], plafond fiche
    r["prime_137_EUR"] = r["CEE_137_MWhc"] * pc
    r["prime_103_EUR"] = r["CEE_103_MWhc"] * pc
    # 9. CO2 [H54 H55]
    r["CO2_pac_t"] = r["gaz_evite_pac_MWh"] * 0.239 - r["E_elec_pac_MWh"] * 0.052
    r["CO2_comp_t"] = r["gaz_evite_comp_MWh"] * 0.239
    r["CO2_eco_t"] = r["gaz_evite_eco_MWh"] * 0.239
    return r

if __name__ == "__main__":
    for eta in (0.50, 0.55, 0.60):
        r = calculer(eta)
        print(f"--- rendement PAC {eta}")
        for k, v in r.items():
            print(f"{k:24s} {v:.3f}" if isinstance(v, float) else f"{k:24s} {v}")
