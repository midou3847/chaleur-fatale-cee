# Note de calcul v0.5, Laiterie du Val (cas fictif)

> **Température de l'eau de réseau mise à jour dans la [note v0.6](note_calcul_v0.6.md).** Les énergies, les euros et le CO₂ ci-dessous sont dépassés. Les prix et facteurs restent valables.

Date : 23/12/2026. La conception est celle de la [v0.4](note_calcul_v0.4.md) : seules des données d'entrée changent.

## Données mises à jour
| Donnée | v0.4 | v0.5 | Source |
|---|---|---|---|
| Prix de l'électricité [H51] | 120 €/MWh | **150 €/MWh** hors TVA | SDES, 1er semestre 2026, moyenne des entreprises |
| Facteur CO₂ du gaz [H54] | 0,227 kg/kWh PCI | **0,239 kg/kWh PCI** | Base Empreinte, millésime 2022, amont compris (sources secondaires) |
| Températures mensuelles de Nantes [H70] | de mémoire | normales 1991 à 2020 | relais de données Météo-France |

Le prix du gaz (64,3 €/MWh PCS) et le prix du CEE (8,88 €/MWh cumac) sont confirmés et ne changent pas.
Les énergies, le COP, les kWh cumac et les primes ne changent pas non plus.

## Bilan annuel
| Mesure | Gaz évité (MWh PCI) | Économie (€/an) | Prime CEE | CO₂ évité |
|---|---|---|---|---|
| S1, échangeur direct + PAC | 461,4 | 29 290 | 14 610 € | 109,0 t |
| S2, compresseur | 106,7 | 7 610 | 7 960 € | 25,5 t |
| S3, économiseur | 204,6 | 14 600 | 0 (fiche abrogée) | 48,9 t |
| **Total** | **772,6 (14,7 %)** | **51 500** | **22 560 €** | **183,4 t** |

Dans S1, l'échangeur direct rapporte 18 820 €/an et la PAC 10 470 €/an.

## Arbitrage HP flottante : la conclusion change
La question ne se pose que si le site réel est en HP flottante (le cas suppose une condensation fixe [H16]).

- Maintenir 38 °C pendant la production coûte environ 21,0 k€/an d'électricité au groupe froid (15,6 à 24,7).
- Le mode hybride (38 °C en production, flottante sinon) ne garde que **+1,4 k€/an** d'avantage sur la HP flottante intégrale avec échangeur direct seul. La fourchette va de **-0,6 à +4,0 k€/an** : elle contient zéro.
- Le point mort reste d'environ 158 €/MWh d'électricité, tout près du prix moyen.

En v0.4, l'hybride gagnait dans tous les cas testés. **Ce n'est plus vrai : l'arbitrage est neutre**, avant même de compter l'investissement de la PAC. Sur un site en HP flottante, l'échangeur direct seul serait donc à étudier en premier.

## Limites
- 150 €/MWh est une moyenne de toutes les entreprises. Le prix dépend de la tranche du site : 204,9 de 0,02 à 0,5 GWh/an, 72,2 au-delà de 150 GWh.
- COP compresseur de 9,3 : toujours sans donnée fabricant. Aucune PAC d'environ 47 kW n'a été trouvée à ce régime. La Carrier 61XWH-ZE limite la sortie d'évaporateur à 25 °C, contre 32 °C ici.
- La fiche IND-UT-137 compte les pompes préexistantes et ne prévoit pas de prorata. Le découplage reste une lecture à faire valider.
