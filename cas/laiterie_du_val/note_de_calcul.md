<!-- note écrite par chaleurfatale : ne pas modifier à la main -->
# Note de calcul : Laiterie du Val (fictive)

Pré-diagnostic de chaleur fatale et de certificats d'économies d'énergie (CEE). Version 0.5 du cas, projet engagé le 01/03/2027.

> **Cas d'étude fictif.** Le site n'existe pas ; ses données sont des hypothèses, listées en annexe.

## 1. Résultat

**Le projet économise 51 499 € par an et évite 183,4 t de CO₂ par an.** Il évite 772,6 MWh PCI de gaz par an, soit 14,7 % du gaz de la chaufferie. Les primes CEE atteindraient 22 562 €, versés une seule fois et sous réserve.

| Solution | Gaz évité (MWh PCI/an) | Économie (€/an) | CO₂ évité (t/an) | Prime (€, une fois) | Fiche CEE |
|---|---|---|---|---|---|
| S1, eau chaude par échangeur direct et PAC | 461,4 | 29 286 | 109,0 | 14 605 | IND-UT-137 : éligible sous réserve |
| S2, récupération de chaleur sur le compresseur d'air (circuit d'huile) | 106,7 | 7 614 | 25,5 | 7 956 | IND-UT-103 : éligible sous réserve |
| S3, économiseur sur les fumées de la chaudière | 204,6 | 14 599 | 48,9 | 0 | IND-UT-104 : refusée |
| **Total** | **772,6** | **51 499** | **183,4** | **22 562** |  |

Les solutions sont calculées dans cet ordre : chacune s'applique à ce qui reste après la précédente.

### À lire avant d'utiliser ces chiffres

- **Fiabilité des données :** 40 hypothèses pèsent sur ces totaux, dont 30 de niveau C (hypothèse d'ingénieur), 7 de niveau B et 3 de niveau A (annexe).
- **Dossier CEE :** 15 points restent à justifier (partie 5).
- **Alerte :** S1 suppose que le groupe froid condense déjà à 38 °C [H14]. Si le site est en HP flottante, déduire le surcoût électrique du groupe froid.
- **Alerte CEE, S1, S2 :** statut de la fiche vérifié le 20/12/2026 : à revérifier au Journal officiel avant l'engagement.
- **Non compté :** l'investissement : l'outil ne donne donc aucun temps de retour.
- **Non compté :** l'entretien, les petites pompes des échangeurs et la perte de charge des fumées.
- **Non compté :** la part de la prime gardée par le délégataire CEE : les primes affichées sont un maximum.
- **Non compté :** la ventilation évitée au refroidisseur du groupe froid (gain oublié, donc dans le sens prudent).

## 2. Site : chaleur disponible et besoins

| Grandeur | Calcul | Résultat | Hypothèses |
|---|---|---|---|
| Jours de production | (52 - 4) × 5 - 8 | **232** j/an | H04 H05 H06 |
| Heures de production | 232 × 16 | **3 712** h/an | H07 |
| Heures hors production | 8760 - 3712 | **5 048** h/an |  |
| T disponible groupe froid | donnée | **35** °C | H16 |
| P condenseur groupe froid (production) | 600 × 0,7 × (1 + 1/3) | **560** kW | H11 H12 H15 |
| P condenseur groupe froid (hors production) | 600 × 0,35 × (1 + 1/3) | **280** kW | H11 H12 H18 |
| E condenseur groupe froid | (560,0 × 3712 + 280,0 × 5048) / 1000 | **3 492** MWh/an |  |
| T disponible compresseur air | donnée | **65** °C | H23 |
| P récupérable compresseur air | 75 × 0,7 × 0,75 | **39,38** kW | H20 H21 H22 |
| E récupérable compresseur air | 39,38 × 3712 / 1000 | **146,2** MWh/an |  |
| T fumées chaudiere | donnée | **220** °C | H32 |
| P utile moyenne chaudiere | 2500 × 0,5 | **1 250** kW | H30 H33 |
| E utile chaudiere | 1250 × 3712 / 1000 | **4 640** MWh/an |  |
| Gaz PCI chaudiere | 4640,0 / 0,88 | **5 273** MWh PCI/an | H31 |
| Débit vapeur chaudiere | 1250 / (2781 - 440) × 3,6 | **1,922** t/h | H36 H38 |
| Débit appoint chaudiere | (1 - 69 %) × 1,922 | **0,596** m3/h | H44 |
| E besoin eau nettoyage | 40 × 1,1628 × 50 × 232 / 1000 | **539,5** MWh/an | H09 H40 H41 H47 |
| P moyenne eau nettoyage | 539,53 × 1000 / 3712 | **145,3** kW |  |
| E besoin ecs vestiaires | 3 × 1,1628 × 50 × 232 / 1000 | **40,46** MWh/an | H09 H41 H42 H47 |
| P moyenne ecs vestiaires | 40,46 × 1000 / 3712 | **10,9** kW |  |
| P moyenne appoint chaudiere | 0,596 × 1,1628 × 40 | **27,72** kW | H09 H39 H49 |
| E besoin appoint chaudiere | 27,72 × 3712 / 1000 | **102,9** MWh/an |  |

### Quelles sources pour quels besoins

Criblage automatique : une aide pour choisir un montage, pas une conception.

| Source | Besoin | Piste | Raison |
|---|---|---|---|
| condenseur du groupe froid | eau nettoyage | direct puis PAC | T source 35 °C - 5 K = 30 °C pour une cible de 60 °C |
| condenseur du groupe froid | ecs vestiaires | direct puis PAC | T source 35 °C - 5 K = 30 °C pour une cible de 60 °C |
| condenseur du groupe froid | appoint chaudiere | direct puis PAC | T source 35 °C - 5 K = 30 °C pour une cible de 55 °C |
| compresseur d'air (circuit d'huile) | eau nettoyage | direct | T source 65 °C - 5 K = 60 °C pour une cible de 60 °C ; la source ne couvre que 27 % de la puissance moyenne |
| compresseur d'air (circuit d'huile) | ecs vestiaires | direct | T source 65 °C - 5 K = 60 °C pour une cible de 60 °C |
| compresseur d'air (circuit d'huile) | appoint chaudiere | direct | T source 65 °C - 5 K = 60 °C pour une cible de 55 °C |

## 3. Solutions, dans l'ordre d'application

### S1, eau chaude par échangeur direct et PAC

| Grandeur | Calcul | Résultat | Hypothèses |
|---|---|---|---|
| Étage 1 direct 10 → 30 °C | 43 × 1,1628 × 20 × 232 / 1000 | **232** MWh/an | H09 H41 H68 |
| Étage 2 PAC 30 → 45 °C | 43 × 1,1628 × 15 × 232 / 1000 | **174** MWh/an | H09 H65 H68 |
| P moyenne PAC | 174,00 × 1000 / 3712 | **46,87** kW | H57 |
| T entrée condenseur | (30 + 2 × 45) / (1 + 2) | **40** °C | H65 H67 H68 |
| Écart sortie condenseur - sortie évaporateur | 45 - 32 | **13** K | H65 H66 |
| COP de Carnot | (45 + 3 + 273,15) / (13 + 2 × 3) | **16,9** | H60 H65 H66 |
| COP compresseur | 0,55 × 16,903 | **9,296** | H62 |
| Prélèvement à l'évaporateur | 46,87 × (1 - 1/9,296) | **41,83** kW |  |
| Débit à l'évaporateur | 41,83 / (1,1628 × 3) | **11,99** m3/h | H09 H16 H66 |
| Débit de la boucle du condenseur | 560,0 / (1,1628 × 5) | **96,32** m3/h | H09 H16 H17 |
| Part de la pompe existante au prorata du débit | 8,7 × 11,99 / 96,32 | **1,083** kW | H28 |
| Électricité auxiliaires | 1,5 × 3712 / 1000 | **5,568** MWh/an | H57 H63 H75 |
| Électricité PAC | 174,00 / 9,296 + 5,568 | **24,28** MWh/an |  |
| Électricité ajoutée par la PAC | 174,00 / 9,296 + 1,5 × 3712 / 1000 | **24,28** MWh/an | H57 H63 |
| COP système | 174,00 / 24,285 | **7,165** |  |
| COP système si la pompe existante est comptée au prorata | 174,00 / 28,305 | **6,147** | H57 H63 |
| COP système si la pompe existante est comptée en entier | 174,00 / 56,579 | **3,075** | H28 H57 H63 |
| Étage 3 finition vapeur 45 → 60 °C | 43 × 1,1628 × 15 × 232 / 1000 | **174** MWh/an | H09 H47 H65 |
| Chaleur retirée à la vapeur | 232,00 + 174,00 | **406** MWh/an | H56 |
| E utile chaudiere après S1 | 4640,00 - 406,00 | **4 234** MWh/an |  |

Contrôles tenus :

- besoins homogènes : T d'entrée [10,0] et cibles [60,0] identiques pour tous les besoins de la chaîne
- étage 1 pincement : sortie 30 °C ≤ source 35 - 5 K
- étage 1 cible : sortie 30 ≤ cible 60 °C
- étage 1 sens du transfert : sortie 30 > entrée 10 °C
- débit de la boucle suffisant : évaporateur 12,0 ≤ boucle 96,3 m3/h : l'évaporateur reçoit l'eau à 35 °C sans mélange
- étage 2 source refroidie : sortie évaporateur 32 < source 35 °C
- étage 2 cible : sortie 45 ≤ cible 60 °C
- étage 2 sens du transfert : sortie 45 > entrée 30 °C
- étage 3 sens du transfert : cible 60 > entrée 45 °C
- cible atteinte : dernier étage à 60 °C pour une cible de 60 °C
- source suffisante : prélèvement moyen 104,3 kW ≤ 560 kW disponibles en production

### S2, récupération de chaleur sur le compresseur d'air (circuit d'huile)

| Grandeur | Calcul | Résultat | Hypothèses |
|---|---|---|---|
| Débit d'appoint après les mesures précédentes | 0,5959 × 4234,00 / 4640,00 | **0,544** m3/h | H48 |
| Besoin d'appoint | 0,5438 × 1,1628 × 40 | **25,29** kW | H09 H39 H49 |
| Puissance couverte | min(25,29 ; 35 ; 39,38) | **25,29** kW | H69 |
| Chaleur retirée à la vapeur | 25,29 × 3712 / 1000 | **93,88** MWh/an |  |
| E utile chaudiere après S2 | 4234,00 - 93,88 | **4 140** MWh/an |  |

Contrôles tenus :

- simultanéité : source disponible pendant la période « production » du besoin
- pincement : cible 55 ≤ source 65 - 5 K
- chaleur valorisée : 25,3 kW récupérés pour un besoin de 25,3 kW (couverture 100 %)

### S3, économiseur sur les fumées de la chaudière

| Grandeur | Calcul | Résultat | Hypothèses |
|---|---|---|---|
| Gaz sur la charge résiduelle, sans économiseur | 4140,13 / 0,88 | **4 705** MWh PCI/an | H31 |
| Gaz sur la charge résiduelle, avec économiseur | 4140,13 / 0,92 | **4 500** MWh PCI/an | H34 H59 |
| Gaz évité | 4704,69 - 4500,14 | **204,6** MWh PCI/an |  |

Contrôles tenus :

- rendement amélioré : 0,92 > 0,88
- fumées refroidies : 130 < 220 °C
- pincement fumées / eau : fumées 130 °C ≥ eau alimentaire 105 + 20 K
- gain de rendement plausible : +4,0 points ≤ 4,5 points (220 - 130 K / 20 K par point)
- parois au-dessus de la rosée : eau alimentaire 105 °C > rosée ≈ 57 °C : la paroi côté fumées reste sèche (économiseur non condensant)

### Contrôles entre solutions

Contrôles tenus :

- source groupe_froid.condenseur : S1 104,3 = 104,3 kW ≤ 560,0 kW disponibles
- source compresseur_air.huile : S2 25,3 = 25,3 kW ≤ 39,4 kW disponibles
- chaudière chaudiere : charge restante 4140,1 MWh/an ≥ 0

## 4. Certificats d'économies d'énergie

### S1, IND-UT-137 vA84-3 : éligible sous réserve

| Condition | Résultat | Détail |
|---|---|---|
| fiche applicable | tenue | version A84-3 applicable à une opération engagée le 01/03/2027 |
| montage physiquement valide | tenue | contrôles du module 3 |
| nature de la source | tenue | eau produite au condenseur d'un groupe frigorifique (exemple cité par la fiche) |
| puissance chaud | tenue | 47 kW ≤ 5000 kW (moyenne ; la fiche vise le maximum) |
| source ≥ 25 °C | tenue | 35 °C pendant 365 jours par an (source active toute l'année), minimum 90 jours à 25 °C |
| source, moyenne annuelle | tenue | 35 °C > 18 °C, température supposée constante quand la source marche [H16] |
| PRG du fluide | tenue | R1234ze(E) : PRG <1 < 150 |
| condition II.3 j | tenue | entrée condenseur 40,0 °C > chaleur fatale 35 °C (marge 5,0 K) |
| COP annuel | tenue | 7,165 ≥ 5,9 (marge +21,4 %) |

| Grandeur | Calcul | Résultat | Hypothèses |
|---|---|---|---|
| COP minimal | table(13 K ; 45 °C) | **5,9** | H65 |
| Auxiliaires supplémentaires possibles avant le seuil | (174,00 / 5,9 - 24,285) × 1000 / 3712 | **1,403** kW |  |
| Rendement de Carnot minimal | 174,00 / (174,00 / 5,9 - 5,568) / 16,903 | **0,43** |  |
| kWh cumac IND-UT-137 | 10,986 × (173,998 - 24,285) × 1000 | **1 644 752** kWh cumac |  |

### S2, IND-UT-103 vA17-2 : éligible sous réserve

| Condition | Résultat | Détail |
|---|---|---|
| fiche applicable | tenue | version A17-2 applicable à une opération engagée le 01/03/2027 |
| montage physiquement valide | tenue | contrôles du module 3 |
| nature de la source | tenue | compresseur d'air |

| Grandeur | Calcul | Résultat | Hypothèses |
|---|---|---|---|
| Puissance retenue | min(35 ; 75) | **35** kW | H20 H69 |
| kWh cumac IND-UT-103 | 25600 × 35 | **896 000** kWh cumac | H03 H74 |

### S3, IND-UT-104 vA14-1 : refusée

| Condition | Résultat | Détail |
|---|---|---|
| fiche applicable | **REFUS** | abrogée au 29/10/2026 : Arrêté du 26 octobre 2026 (NOR ECOR2621263A), JO du 28 octobre 2026, article 1er : 27 fiches supprimées dont IND-UT-104, 105, 118, 130 |

## 5. Points à justifier avant un dépôt CEE

### S1, IND-UT-137

- [ ] **condition II.3 j, en permanence :** exigée quand la PAC fonctionne : n'autoriser son démarrage que si l'entrée du condenseur dépasse déjà la source ; recirculation à faire valider
- [ ] **pompe existante de la boucle :** exclue grâce au découplage (lecture à confirmer) ; comptée au prorata, COP 6,15, au-dessus ; comptée en entier, COP 3,08, EN DESSOUS du minimum 5,9 ; au plus 1,40 kW d'auxiliaires en plus
- [ ] **points de fonctionnement :** 5 à 10 points demandés, dont la puissance maximale ; un seul modélisé [H57]
- [ ] **étude de dimensionnement :** préalable aux travaux, datée et signée
- [ ] **instrumentation :** électricité, chaleur au condenseur et à l'évaporateur ; mesures conservées 6 ans
- [ ] **pose :** par un professionnel
- [ ] **fraction de chaleur fatale :** ni déjà récupérée, ni déjà valorisée en CEE (sinon joindre les études antérieures)
- [ ] **origine de la chaleur :** procédé du même site industriel, hors cogénération et hors équipement de secours
- [ ] **type de PAC :** compression de vapeur, moteur électrique
- [ ] **système installé :** chaleur au moins égale et électricité au plus égale à celles de l'étude

### S2, IND-UT-103

- [ ] **usage procédé :** sinon forfait chauffage ou ECS, on tomberait à 525 MWh cumac
- [ ] **dimensionnement de l'échangeur :** 35 kW plaqués pour 25,3 kW de besoin ; la règle de 1,25 [H45] donne 31,6 kW. Le forfait porte sur la plaque : un surdimensionnement gonfle les CEE sans économie réelle
- [ ] **origine de la chaleur :** valorisée sur le site industriel, hors régénération interne d'un sécheur d'air
- [ ] **pose :** par un professionnel
- [ ] **puissance de l'échangeur :** sur la preuve de réalisation, la plaque ou la note de dimensionnement

## 6. Euros, CO₂ et primes

### S1

| Grandeur | Calcul | Résultat | Hypothèses |
|---|---|---|---|
| Gaz évité | 406,00 / 0,88 | **461,4** MWh PCI/an | H31 H56 |
| Électricité ajoutée | 24,28 | **24,28** MWh/an |  |
| Économie annuelle | 461,36 × 1,11 × 64,3 - 24,285 × 150 | **29 286** €/an | H50 H51 H53 |
| CO₂ évité | 461,36 × 0,239 - 24,285 × 0,052 | **109** tCO2e/an | H54 H55 |
| Prime CEE, versée une fois | 1644752 / 1000 × 8,88 | **14 605** € | H52 |
| Dont étage 1 (échangeur direct), économie | 263,63 × 1,11 × 64,3 | **18 816** €/an | H50 H53 |
| Dont étage 2 (PAC), économie | 197,73 × 1,11 × 64,3 - 24,285 × 150 | **10 470** €/an | H50 H51 H53 |

### S2

| Grandeur | Calcul | Résultat | Hypothèses |
|---|---|---|---|
| Gaz évité | 93,88 / 0,88 | **106,7** MWh PCI/an | H31 H56 |
| Économie annuelle | 106,68 × 1,11 × 64,3 | **7 614** €/an | H50 H53 |
| CO₂ évité | 106,68 × 0,239 | **25,5** tCO2e/an | H54 |
| Prime CEE, versée une fois | 896000 / 1000 × 8,88 | **7 956** € | H52 |

### S3

| Grandeur | Calcul | Résultat | Hypothèses |
|---|---|---|---|
| Gaz évité | 4704,69 - 4500,14 | **204,6** MWh PCI/an |  |
| Économie annuelle | 204,55 × 1,11 × 64,3 | **14 599** €/an | H50 H53 |
| CO₂ évité | 204,55 × 0,239 | **48,89** tCO2e/an | H54 |

Pas de prime : IND-UT-104 refusée.

### Total

| Grandeur | Calcul | Résultat | Hypothèses |
|---|---|---|---|
| Total gaz évité | 461,36 + 106,68 + 204,55 | **772,6** MWh PCI/an |  |
| Total part du gaz évité | 100 × 772,59 / 5272,73 | **14,65** % |  |
| Total électricité ajoutée | 24,28 | **24,28** MWh/an |  |
| Total économie annuelle | 29285,85 + 7614,16 + 14599,46 | **51 499** €/an |  |
| Total CO₂ évité | 109,00 + 25,50 + 48,89 | **183,4** tCO2e/an |  |
| Total primes CEE, sous réserve, versées une fois | 14605,40 + 7956,48 | **22 562** € |  |

## 7. Limites de la méthode

- Un seul point de fonctionnement : pas de charge partielle, ni de calcul heure par heure.
- Le moteur vérifie un montage, il ne le conçoit pas : le choix des étages et des températures est un choix d'ingénieur.
- Un verdict « éligible sous réserve » n'est pas un accord : la lecture finale de la fiche revient à l'administration.

## Annexe : hypothèses

Niveaux : A, texte officiel ou donnée fabricant ; B, guide ou statistique publiée ; C, hypothèse d'ingénieur.

| Id | Paramètre | Valeur | Niveau | Source | À faire | Pèse sur |
|---|---|---|---|---|---|---|
| H01 | zone climatique CEE | H2 | B | Pays de la Loire = H2 dans les fiches CEE (H2b est un découpage RE2020) | confirmer avec l'arrêté zones des fiches CEE ; sans effet en usage procédé | contrôle ou information |
| H03 | horaires : 2x8h, lundi au vendredi, 5 h à 21 h (détaillés par H06 et H07) | 2x8h | C | choix du cas fictif |  | prime |
| H04 | fermetures | 4 semaines/an | C | choix du cas fictif (3 sem. août + 1 sem. Noël) |  | économie, CO₂, prime |
| H05 | jours fériés ouvrés hors fermetures | 8 jours/an | C | calendrier : 11 fériés dont ~3 dans les semaines de fermeture ou le week-end | ajuster à une année donnée | économie, CO₂, prime |
| H06 | jours de production par semaine | 5 jours/semaine | C | hypothèse (lundi à vendredi), détaille H03 |  | économie, CO₂, prime |
| H07 | heures de production par jour | 16 h/jour | C | hypothèse (5 h - 21 h), détaille H03 |  | économie, CO₂, prime |
| H09 | chaleur massique de l'eau, prise constante | 4,186 kJ/(kg.K) | A | tables IAPWS-IF97 ; variation < 0,3 % entre 10 et 70 °C ; masse volumique 1000 kg/m3 (983 à 60 °C, écart 1,7 %) |  | économie, CO₂, prime |
| H10 | fluide groupe froid | R717 | B | usage courant en agroalimentaire | citer une source sectorielle | contrôle ou information |
| H11 | puissance froid nominale | 600 kW | C | ordre de grandeur pour une laiterie moyenne | ratio kW froid / tonne produite | contrôle ou information |
| H12 | EER moyen | 3,0 | C | 48 % du Carnot à -5/38 °C (contrôle relecteur) | citer une doc fabricant | contrôle ou information |
| H13 | T évaporation | -5 °C | B | eau glacée ~1 °C |  | contrôle ou information |
| H14 | T condensation | 38 °C | B | condenseur à eau 30/35 °C |  | contrôle ou information |
| H15 | charge moyenne groupe froid en production | 0,70 | C | estimation d'ingénieur | sensibilité | contrôle ou information |
| H16 | boucle condenseur 30/35 °C régulée toute l'année (pas de HP flottante aujourd'hui) | 35 °C | C | choix du cas : condensation fixe déjà en place | si le site réel est en HP flottante : maintenir 38 °C coûte environ 21,0 k€/an en production (15,6 à 24,7) et 16,0 k€/an hors production (12,3 à 18,5), calcul de reference/arbitrage_hp_flottante.py à 150 €/MWh | contrôle ou information |
| H17 | T retour boucle condenseur | 30 °C | C | écart 5 K usuel sur une boucle de condenseur | relever sur site | contrôle ou information |
| H18 | charge moyenne groupe froid hors production | 0,35 | C | estimation d'ingénieur | sensibilité | contrôle ou information |
| H20 | puissance compresseur d'air | 75 kW | C | choix du cas fictif |  | économie, CO₂, prime |
| H21 | charge moyenne compresseur | 0,70 | C | estimation d'ingénieur | sensibilité | économie, CO₂ |
| H22 | part récupérable sur huile | 0,75 | C | documentation fabricants (récupération sur huile) | citer 2 fabricants | économie, CO₂ |
| H23 | T eau récupérée compresseur | 65 °C | C | documentation fabricants |  | contrôle ou information |
| H24 | règle : baisse des fumées pour 1 point de rendement PCI | 20 K/point | C | ordre de grandeur usuel des économiseurs gaz (1 point par 20 à 22 K) ; borne la plus favorable retenue pour le contrôle | citer un guide (ADEME, ATEE) ou une donnée constructeur | contrôle ou information |
| H25 | pincement minimal fumées sortantes / eau alimentaire | 20 K | C | hypothèse d'ingénieur pour un économiseur non condensant | donnée constructeur | contrôle ou information |
| H27 | point de rosée de l'eau des fumées de gaz naturel | 57 °C | C | ordre de grandeur pour un excès d'air usuel (connaissance générale) | citer une source | contrôle ou information |
| H28 | puissance électrique de la pompe existante de la boucle du condenseur | 8,7 kW | C | estimation : 96 m3/h × 20 mCE / rendement 0,6 ; aucune donnée de site | relever la plaque et le point de fonctionnement | contrôle ou information |
| H30 | puissance utile chaudière | 2500 kW | C | choix du cas fictif |  | économie, CO₂ |
| H31 | rendement PCI sans économiseur | 0,88 | C | ordre de grandeur chaudière vapeur | citer une source | économie, CO₂ |
| H32 | T fumées sans économiseur | 220 °C | C | ordre de grandeur | citer une source | contrôle ou information |
| H33 | charge moyenne chaudière en production (arrêt hors production) | 0,50 | C | estimation d'ingénieur | sensibilité | économie, CO₂ |
| H34 | rendement PCI avec économiseur (fumées 220 -> 130 °C) | 0,92 | C | ~1 point par 20 à 22 K de fumées ; recoupé côté fumées (53,8 kW) | citer une source | économie, CO₂ |
| H36 | enthalpie vapeur saturée 11 bar abs | 2781 kJ/kg | A | tables vapeur (IAPWS-IF97) | citer la table utilisée | économie, CO₂ |
| H37 | T eau de bâche | 105 °C | C | valeur usuelle dégazeur thermique |  | contrôle ou information |
| H38 | enthalpie eau alimentaire à 105 °C | 440 kJ/kg | A | tables vapeur (IAPWS-IF97) | citer la table utilisée | économie, CO₂ |
| H39 | T cible préchauffage eau d'appoint chaudière | 55 °C | C | choix du cas (reste sous la T de bâche H37) |  | économie, CO₂ |
| H40 | eau de nettoyage | 40 m3/jour | C | estimation | ratio L d'eau / kg produit | économie, CO₂, prime |
| H41 | T eau de réseau | 10 °C | B | moyenne annuelle courante |  | économie, CO₂ |
| H42 | ECS vestiaires | 3 m3/jour | C | 120 pers. × 25 L |  | économie, CO₂, prime |
| H44 | retour de condensats (donnée primaire) | 69 % | C | choix du cas ; l'appoint en découle (~0,6 m3/h) | plage typique industrie laitière à sourcer | économie, CO₂ |
| H45 | marge de pointe échangeur compresseur | 1,25 | C | règle de dimensionnement interne | profil horaire d'appoint | contrôle ou information |
| H47 | T cible eau de nettoyage et ECS | 60 °C | C | choix du cas |  | contrôle ou information |
| H48 | taux d'appoint proportionnel au débit vapeur | oui | C | hypothèse : pertes de condensats proportionnelles | dépend de l'endroit des pertes | économie, CO₂ |
| H49 | T eau d'appoint chaudière avant préchauffage | 15 °C | C | eau adoucie stockée en local, légèrement plus chaude que le réseau (H41) | mesurer sur site | économie, CO₂ |
| H50 | prix gaz industriel | 64,3 €/MWh PCS HT | B | SDES, prix du gaz et de l'électricité au 1er semestre 2026, publié le 04/12/2026 : moyenne des entreprises, hors TVA | chercher le prix de la tranche de consommation du site (environ 5 850 MWh PCS/an) | économie |
| H51 | prix électricité industrielle | 150 €/MWh | B | SDES, 1er semestre 2026, publié le 04/12/2026 : moyenne des entreprises, hors TVA ; accise et CTA a priori comprises | prendre la tranche du site : 204,9 €/MWh de 0,02 à 0,5 GWh/an, 72,2 au-delà de 150 GWh ; tranches intermédiaires dans le fichier Excel du SDES | économie |
| H52 | prix CEE classique | 8,88 €/MWh cumac | B | C2E Market, moyenne au comptant de novembre 2026 ; prix de marché, le bénéficiaire en touche une partie | prix effectif à négocier avec le délégataire | prime |
| H53 | rapport PCS/PCI gaz naturel | 1,11 | B | valeur conventionnelle | citer la source | économie |
| H54 | facteur CO2 gaz | 0,239 kgCO2e/kWh PCI | B | Base Empreinte ADEME, gaz naturel, France, 2022, amont et combustion, par kWh PCI (lu dans deux documents qui la citent) | ouvrir la fiche officielle sur la Base Empreinte | CO₂ |
| H55 | facteur CO2 électricité | 0,052 kgCO2e/kWh | B | mix moyen France 2024, Base Empreinte ADEME (sources secondaires) | ouvrir la fiche officielle sur la Base Empreinte | CO₂ |
| H56 | production actuelle de l'eau chaude (nettoyage, ECS) | vapeur | C | eau chaude produite aujourd'hui par la vapeur au rendement H31, pertes de distribution négligées (sens prudent) | vérifier sur site : injection directe, échangeur, ballon ? | économie, CO₂ |
| H57 | modèle de fonctionnement de la PAC | puissance constante | C | un seul point de fonctionnement sur les heures de production ; la fiche IND-UT-137 demande une étude sur 5 à 10 points | étude de dimensionnement avec le fabricant | économie, CO₂, prime |
| H59 | T fumées après économiseur | 130 °C | C | économiseur non condensant usuel, au-dessus du point de rosée (environ 57 °C au gaz naturel) | donnée constructeur | économie, CO₂ |
| H60 | pincement PAC (condenseur et évaporateur) | 3 K | C | valeur courante de pré-dimensionnement |  | économie, CO₂, prime |
| H61 | pincement échangeurs eau/eau | 5 K | C | valeur courante |  | contrôle ou information |
| H62 | rendement exergétique PAC (COP / COP Carnot) | 0,55 | C | ordre de grandeur PAC industrielles ; plage de sensibilité 0,50 à 0,60 | donnée fabricant à 5-10 points ; 0,55 est ambitieux pour une petite machine à faible écart de température ; aucune PAC de 47 kW trouvée à ce régime | économie, CO₂, prime |
| H63 | auxiliaires PAC (pompe évaporateur + recirculation condenseur) | 1,5 kW | C | pompes dédiées seulement : évaporateur 12,0 m3/h × 10 mCE / 0,5 = 0,66 kW ; recirculation condenseur 8,1 m3/h × 10 mCE / 0,5 = 0,44 kW ; total 1,1 kW porté à 1,5 par prudence. Pompe existante exclue grâce au découplage (H28) | chiffrer avec débits et pertes de charge | économie, CO₂, prime |
| H64 | PRG du fluide PAC R1234ze(E) | <1 | B | PRG AR5 (connaissance générale) | citer le règlement F-gas ou la fiche fluide | contrôle ou information |
| H65 | T sortie PAC (finition vapeur ensuite jusqu'à H47) | 45 °C | C | choix de conception v0.4 (50 en v0.3) : garde un COP au-dessus de 5,9 même si la pompe existante H28 est comptée au prorata |  | économie, CO₂, prime |
| H66 | source PAC refroidie de 35 à 32 °C | 32 °C | C | choix de conception v0.3 (débit source plus fort) |  | économie, CO₂, prime |
| H67 | taux de recirculation boucle condenseur PAC | 2 | C | choix de conception ; en v0.4 (sortie 45 °C) un taux de 2 donne une entrée à 40 °C ; condition j tenue au-dessus de 0,5 |  | contrôle ou information |
| H68 | T sortie échangeur direct (préchauffage) | 30 °C | C | T boucle condenseur 35 °C (H16) moins pincement 5 K (H61) |  | économie, CO₂, prime |
| H69 | puissance plaquée échangeur compresseur | 35 kW | C | 1,25 (H45) × besoin d'appoint avant projet 27,7 kW, arrondi | dimensionnement fournisseur | économie, CO₂, prime |
| H74 | usage CEE de la chaleur du compresseur (IND-UT-103) | procede_industriel | C | lecture du projet : l'eau d'appoint alimente la vapeur du procédé ; classée en chauffage ou ECS, la prime passe de 896 à 525 MWh cumac | à confirmer par un délégataire CEE | prime |
| H75 | raccordement de l'évaporateur à la boucle du condenseur | decouple | C | choix de conception du 22/12/2026 : bouteille de découplage et pompe dédiée ; la pompe existante H28 est exclue du COP (lecture) | à confirmer par un délégataire CEE | prime |
| H76 | fluide frigorigène de la PAC | R1234ze(E) | C | choix de conception : PRG très bas (H64) | à confirmer avec le fabricant : la Carrier 61XWH-ZE limite la sortie évaporateur à 25 °C (ici 32) ; la 61XWHHZE accepte 20 à 55 °C mais semble bien trop puissante | contrôle ou information |

Au registre mais non utilisées ici : H02 (effectif), H35 (pression vapeur), H46 (volume ballon tampon), H70 (températures moyennes mensuelles du site (Nantes)), H71 (écart entre la T moyenne des heures de production (5 h - 21 h) et la moyenne journalière), H72 (approche air → condensation (aéroréfrigérant + boucle + condenseur)), H73 (T de condensation minimale admissible en HP flottante).
