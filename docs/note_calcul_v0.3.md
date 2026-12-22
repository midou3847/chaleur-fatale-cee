# Note de calcul — Laiterie du Val (cas fictif), v0.3

> Remplacée par la [v0.4](note_calcul_v0.4.md) : sortie de la PAC à 45 °C. Gardée pour la méthode et l'historique.

Date : 22/12/2026. Remplace la v0.2, gardée pour l'historique. Tous les chiffres sortent de [calculs_v03.py](../reference/calculs_v03.py) et sont contrôlés par [test_reference_v03.py](../tests/test_reference_v03.py) (9 tests, tous réussis). Les identifiants [Hxx] renvoient à `hypotheses.csv`, désormais complet.

## Ce qui change par rapport à la v0.2
| Point | v0.2 | v0.3 | Cause |
|---|---|---|---|
| Architecture PAC | PAC de 10 à 55 °C (ou deux PAC en série) | Échangeur direct de 10 à 30 °C, puis PAC de 30 à 50 °C sur une boucle de recirculation (entrée condenseur à 43,3 °C), puis finition vapeur de 50 à 60 °C | Condition II.3 j d'IND-UT-137, non remplie en v0.2 |
| Jours de production | 240 | 232 (8 jours fériés ouvrés) [H05] | Vérification |
| Appoint chaudière | 0,6 m³/h fixe, justifié en boucle avec le retour de condensats | Retour de condensats de 69 % comme donnée primaire [H44], appoint proportionnel à la vapeur [H48] : 0,596 m³/h avant projet, 0,536 m³/h après | Vérification |
| Auxiliaires de la PAC | Ignorés | 1,5 kW compris dans E_élec [H63] | La fiche compte les auxiliaires, préexistants ou non |
| IND-UT-103, exemple « refus » | Refus si P_échangeur > P_compresseur | Plafonnement de P à P_compresseur, plus une alerte sur l'attestation | Texte de la fiche |
| Zone climatique | H2b | H2 (zonage CEE) [H01] | Vérification |

## 1. Temps
- (52 − 4) × 5 − 8 = **232 jours** ; × 16 h = **3 712 h** de production ; **5 048 h** hors production.

## 2. Groupe froid
- Chaleur au condenseur = froid produit + électricité : 560 kW en production, 280 kW hors production.
- Énergie annuelle : 560 × 3 712 + 280 × 5 048 = **3 492 MWh/an**, à 35 °C toute l'année [H16].

## 3. Besoins de chaleur (43 m³/j, de 10 à 60 °C)
| Tranche | Calcul | MWh/an | Fournie par |
|---|---|---|---|
| 10 → 30 °C | 43 × 1,163 × 20 × 232 | **232,0** | échangeur direct |
| 30 → 50 °C | idem | **232,0** | PAC |
| 50 → 60 °C | 43 × 1,163 × 10 × 232 | **116,0** | vapeur |
| Total | 43 × 1,163 × 50 × 232 | **580,0** | bilan fermé (test) |

## 4. PAC et conditions d'IND-UT-137
- **Condition j :** boucle de recirculation avec un taux de 2, entrée du condenseur à (30 + 2 × 50) / 3 = **43,3 °C**. C'est plus que 35 °C, la température la plus haute de la chaleur fatale (lecture prudente). Marge : **8,3 K**. La condition est remplie dès que le taux de recirculation r dépasse 1/3 : (30 + 50 r) / (1 + r) > 35 °C donne r > 1/3. Avec r = 2, la marge est confortable.
- **COP de Carnot :** condensation à 53 °C, évaporation à 29 °C (source refroidie de 35 à 32 °C [H66], pincement de 3 K [H60]), soit 326,15 / 24 = **13,59**.
- **Seuil :** ΔT = 50 − 32 = 18 K, inférieur à 30 K, donc **COP minimal de 5,9**.
- **Auxiliaires :** 1,5 kW × 3 712 h = **5,6 MWh/an** [H63].

| Rendement [H62] | COP du compresseur | E_élec (avec auxiliaires) | COP système | Éligible | CEE |
|---|---|---|---|---|---|
| 0,50 | 6,79 | 39,7 MWh | 5,84 | non | 0 |
| **0,55 (base)** | 7,47 | 36,6 MWh | **6,34** | oui | 10,986 × (232,0 − 36,6) = **2 147 MWhc** |
| 0,60 | 8,15 | 34,0 MWh | 6,82 | oui | 2 175 MWhc |

- **Rendement minimal pour être éligible :** **0,506**. Le cas de base a donc une marge de 0,044 seulement, soit 8 %. C'est la donnée fabricant à obtenir en priorité.
- **Prélèvement à l'évaporateur :** 62,5 × (1 − 1/7,47) = **54 kW**, contre 280 kW disponibles au minimum.
- **Variantes écartées :** la PAC seule de 10 à 55 °C et les deux PAC en série. Leur entrée condenseur est à 10 °C, donc la condition j n'est pas remplie. En lecture « série », Q serait limité à la sortie de la dernière PAC.

## 5. Vapeur et appoint
- Débit de vapeur : 1 250 / (2 781 − 440) × 3,6 = **1,92 t/h** [H36 H38]. Appoint avant projet : (1 − 0,69) × 1,92 = **0,596 m³/h**.
- Après S1, la vapeur baisse de 464 / 4 640 = 10 %, donc l'appoint passe à **0,536 m³/h**.
- Besoin d'appoint : 0,536 × 1,163 × 40 = **24,9 kW** ; × 3 712 h = **92,6 MWh/an**. Couvert par les 39,4 kW du compresseur ✓.
- **IND-UT-103 :** P_cee = min(P_échangeur 35, P_compresseur 75) = 35 kW, d'où 25 600 × 35 = **896 MWhc** (usage procédé, 2×8 h). En usage chauffage/ECS, on tomberait à 525 MWhc : le classement de l'usage est à confirmer.

## 6. Gaz évité, dans l'ordre (non-additivité)
| Ordre | Mesure | Calcul | Gaz évité (MWh PCI) |
|---|---|---|---|
| 1 | Échangeur direct + PAC | 464,0 / 0,88 | **527,3** |
| 2 | Compresseur | 92,6 / 0,88 | **105,2** |
| 3 | Économiseur, sur la charge restante | 4 083,4 / 0,88 − 4 083,4 / 0,92 | **201,7** (contre 229,2 en calcul naïf) |
| | **Total** | sur 5 272,7 MWh de gaz consommés | **834,2 (15,8 %)** |

## 7. Économies, CEE et CO₂ (prix [H50 à H53], facteurs [H54 H55])
| Mesure | Économie €/an | Prime CEE (une fois) | CO₂ évité |
|---|---|---|---|
| S1, échangeur direct seul (sans PAC) | 18 820 € | 0 | — |
| S1, direct + PAC, rendement 0,55 | **33 240 €** | 2 147 MWhc ≈ **19 060 €** | **118 t/an** |
| S1, rendement 0,50 | 32 870 € | 0 (COP 5,84 < 5,9) | 118 t/an |
| S2, compresseur | **7 510 €** | 896 MWhc ≈ **7 960 €** | **24 t/an** |
| S3, économiseur | **14 400 €** | 0 (fiche abrogée) | **46 t/an** |

**Lecture :** la PAC ajoute environ 14 400 €/an par rapport à l'échangeur direct seul, plus une prime d'environ 19 000 € si son rendement atteint 0,51. Les investissements, encore non chiffrés, trancheront.

## 8. Limites assumées
- Condensation à 38 °C [H16] : chiffrée au §9 (mode hybride recommandé).
- La lecture de la condition j (comparaison avec 35 °C) est à faire valider par un délégataire CEE.
- Le gaz évité est calculé par Q / 0,88, sans les pertes de distribution vapeur, ce qui va dans le sens prudent.
- La simultanéité de l'appoint (régulation de niveau de la bâche) n'est pas modélisée heure par heure.
- La finition à 60 °C est un choix de conception. La règle légionelle (arrêté du 30/11/2005) n'a pas été vérifiée.
- Les investissements ne sont pas chiffrés.

## 9. Arbitrage HP flottante (ajout du 22/12)
La v0.3 suppose une condensation fixe à 38 °C [H16]. Avec un aéroréfrigérant sec, laisser flotter la condensation par temps froid réduirait la consommation du groupe froid : la consigne fixe a donc un coût. Calcul dans [arbitrage_hp_flottante.py](../reference/arbitrage_hp_flottante.py).

**Formules**
- EER(Tc) = 0,481 × Te / (Tc − Te), avec 0,481 calé sur EER = 3,0 à 38 °C [H12 H13 H14].
- Tc flottante = max(Tc_min, T_air + approche) [H72 H73]. T_air = moyenne mensuelle [H70] ± 1,5 K selon la période [H71].
- Surcoût = Σ Q_froid × (1/EER(38 °C) − 1/EER(Tc flottante)) × 120 €/MWh.

**Trois scénarios**
| Scénario | Condensation | Effet sur S1 |
|---|---|---|
| Fixe (v0.3, situation actuelle) | 38 °C toute l'année | S1 complet |
| **Hybride** | 38 °C en production, flottante la nuit, le week-end et pendant les fermetures | S1 complet |
| Flottante | flottante toute l'année | PAC compromise ; l'échangeur direct préchauffe seulement jusqu'à T_boucle − 5 K |

**Fourchette** (approche de 10 à 15 K, Tc_min de 20 à 25 °C, rendement PAC 0,50 ou 0,55)
| Grandeur | Fourchette | Base (12 K, 22 °C, 0,55) |
|---|---|---|
| Surcoût de la consigne fixe **en production** | 12,4 à 19,7 k€/an | 16,8 k€/an |
| Surcoût **hors production** (récupérable sans toucher à S1) | 9,7 à 14,7 k€/an | 12,7 k€/an |
| Gain de S1 (gaz évité − électricité PAC) | 32,9 à 33,2 k€/an | 33,2 k€/an |
| Prime IND-UT-137 annualisée sur 14 ans | 0 à 1,4 k€/an | 1,4 k€/an |
| Repli : échangeur direct sur boucle flottante | 6,1 à 10,8 k€/an | 7,9 k€/an |
| **Bilan hybride contre flottante** | **+7,1 à +11,4 k€/an** | **+9,9 k€/an** |

**Lecture**
1. Le « ≈ 24 k€/an » de la relecture correspond à peu près au surcoût total, production et hors production confondues (22 à 34 k€/an ici). Ce n'est pas le bon chiffre pour juger S1 : la part hors production se récupère en passant en HP flottante la nuit et le week-end, sans toucher à S1.
2. **Décision :** garder 38 °C pendant la production seulement (mode hybride). S1 rapporte alors 7 à 11 k€/an de plus que la HP flottante intégrale, sur toute la fourchette testée.
3. **Ce qui fait basculer la décision : le rapport des prix de l'électricité et du gaz.** À gaz constant (71,4 €/MWh PCI), le bilan s'annule vers **176 €/MWh d'électricité**, contre 120 dans le cas de base. Au-delà, la HP flottante intégrale devient préférable.
4. La prime CEE pèse peu dans cet arbitrage (1,4 k€/an). Elle aide à financer l'investissement, mais ne décide pas du mode de conduite.

**Limites :** climat mensuel de mémoire, à remplacer par des données Météo-France horaires [H70] ; pas de calcul des jours chauds où même 38 °C n'est pas tenable (la PAC perd alors sa source) ; Te constante ; EER proportionnel au Carnot ; PAC sur boucle flottante non étudiée (COP plus faible, conditions de source d'IND-UT-137 à vérifier) ; investissement de la régulation HP flottante non chiffré.
