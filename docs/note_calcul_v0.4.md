# Note de calcul — Laiterie du Val (cas fictif), v0.4

Date : 22/12/2026. Ce document ne décrit que les changements par rapport à la [v0.3](note_calcul_v0.3.md) ; le reste (calendrier, besoins, vapeur, méthode) est identique. Les chiffres viennent de `calculer(0.55, t_pac=45)` et du moteur, comparés par les tests.

## Ce qui change
1. **Évaporateur découplé** de la boucle du condenseur (bouteille de découplage, pompe dédiée).
2. **Sortie de la PAC à 45 °C** au lieu de 50 °C [H65]. La vapeur finit de 45 à 60 °C.

**Raison :** IND-UT-137 compte les pompes qui alimentent l'évaporateur, « préexistantes ou non ». À 50 °C, si un contrôleur compte au prorata la pompe existante [H28], le COP tombe à 5,55, sous le minimum de 5,9. À 45 °C, il reste à 6,15.

## PAC
| Grandeur | v0.3 (50 °C) | v0.4 (45 °C) |
|---|---|---|
| Chaleur fournie Q | 232,0 MWh | 174,0 MWh |
| Finition vapeur | 116,0 MWh | 174,0 MWh |
| Entrée condenseur (condition j : > 35 °C) | 43,3 °C | 40,0 °C |
| ΔT, COP minimal | 18 K, 5,9 | 13 K, 5,9 |
| COP de Carnot, COP compresseur | 13,59 ; 7,47 | 16,90 ; 9,30 |
| Électricité, auxiliaires compris | 36,6 MWh | 24,3 MWh |
| **COP système, pompe existante exclue** | 6,34 | **7,16** |
| **COP système, pompe au prorata** | 5,55 (refusé) | **6,15 (accepté)** |
| COP système, pompe entière | 3,37 (refusé) | 3,08 (refusé) |
| Rendement minimal, pompe exclue | 0,506 | 0,430 |
| Rendement minimal, pompe au prorata | sans objet | 0,517 |
| CEE, pompe exclue | 2 147 MWhc | **1 645 MWhc** |
| CEE, pompe au prorata | 0 | 1 601 MWhc |

## Bilan annuel
| Mesure | Gaz évité (MWh PCI) | Économie (€/an) | Prime CEE | CO₂ évité |
|---|---|---|---|---|
| S1, échangeur direct + PAC | 461,4 | 30 010 | 14 610 € | 103,5 t |
| S2, compresseur | 106,7 | 7 610 | 7 960 € | 24,2 t |
| S3, économiseur | 204,6 | 14 600 | 0 (fiche abrogée) | 46,4 t |
| **Total** | **772,6 (14,7 %)** | **52 230** | **22 560 €** | **174,1 t** |

Par rapport à la v0.3, S1 perd 3 230 €/an et 4 460 € de prime. S2 et S3 gagnent un peu, car la chaudière garde plus de charge.

## Arbitrage HP flottante, mis à jour
Le mode hybride garde l'avantage sur la HP flottante intégrale : **+5,1 à +7,9 k€/an** (base +6,3), contre +7,1 à +11,4 en v0.3. Le point mort descend à environ **159 €/MWh d'électricité** (176 en v0.3).

**À relativiser :** ce calcul prend 120 €/MWh [H51]. Au prix moyen publié par le SDES pour le 1er semestre 2026 (150 €/MWh hors TVA), l'avantage de base tombe de 6,3 à environ 1,4 k€/an. L'arbitrage est donc presque neutre, pas gagnant.

## Limites propres à la v0.4
- **Le COP compresseur de 9,3 est élevé.** Il vient d'un rendement constant de 0,55 appliqué à un très faible écart de température. Une machine réelle a souvent un rendement plus bas dans cette zone. C'est le premier chiffre à confirmer avec un fabricant : à moins de 0,517, la lecture au prorata fait de nouveau perdre l'éligibilité.
- La pompe existante (8,7 kW) est estimée, aucune donnée de site.
- Si la pompe existante était comptée en entier, la PAC resterait refusée. Seul un condenseur dédié sur le groupe froid, avec sa propre boucle, écarterait cette lecture. Variante non chiffrée.
- La lecture finale du texte appartient à l'administration.
