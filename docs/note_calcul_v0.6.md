# Note de calcul v0.6, Laiterie du Val (cas fictif)

Date : 23/12/2026. La conception est celle de la [v0.4](note_calcul_v0.4.md), les prix et facteurs ceux de la [v0.5](note_calcul_v0.5.md). Seule la température de l'eau change.

## Données mises à jour
| Donnée | v0.5 | v0.6 | Raison |
|---|---|---|---|
| Eau de réseau [H41] | 10 °C | **13 °C** | l'air fait 12,7 °C en moyenne à Nantes et l'eau de réseau en est en général proche ; hypothèse d'ingénieur, à mesurer |
| Eau d'appoint de la chaudière [H49] | 15 °C | **18 °C** | gardée 5 K au-dessus du réseau |

## Bilan annuel
| Mesure | Gaz évité (MWh PCI) | Économie (€/an) | Prime CEE | CO₂ évité |
|---|---|---|---|---|
| S1, échangeur direct + PAC | 421,8 | 26 460 | 14 610 € | 99,6 t |
| S2, compresseur | 99,5 | 7 100 | 7 960 € | 23,8 t |
| S3, économiseur | 206,6 | 14 740 | 0 (fiche abrogée) | 49,4 t |
| **Total** | **727,9 (13,8 %)** | **48 310** | **22 560 €** | **172,7 t** |

- Une eau moins froide demande moins de chaleur : l'échangeur direct de S1 tombe de 18 820 à 15 990 €/an.
- La PAC ne change pas (10 470 €/an) : elle travaille toujours de 30 à 45 °C. Le COP et la prime IND-UT-137 non plus.
- S3 gagne un peu, car S1 et S2 lui laissent plus de vapeur à produire.
- L'échangeur du compresseur (35 kW plaqués) est un peu plus surdimensionné : le besoin passe de 25,3 à 23,6 kW, et la règle de 1,25 [H45] donne 29,5 kW.

## Arbitrage HP flottante : toujours neutre
Le mode hybride garde +1,4 k€/an dans le cas de base, comme en v0.5, car l'échangeur direct perd autant dans les deux montages. La fourchette va de -0,9 à +4,0 k€/an et le point mort reste d'environ 158 €/MWh d'électricité.
