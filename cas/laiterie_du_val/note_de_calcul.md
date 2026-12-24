<!-- note écrite par chaleurfatale : ne pas modifier à la main -->
# Note de calcul : Laiterie du Val (fictive)

Pré-diagnostic de chaleur fatale et de certificats d'économies d'énergie (CEE). Version 0.6 du cas, projet engagé le 01/03/2027.

> **Cas d'étude fictif.** Le site n'existe pas ; ses données sont des hypothèses, listées en annexe.

## 1. Résultat

**Le projet économiserait environ 48 300 € par an et éviterait environ 173 t de CO₂ par an.** Il éviterait environ 728 MWh PCI de gaz par an, soit 13,8 % du gaz de la chaufferie. Les primes CEE atteindraient environ 22 600 €, versés une seule fois, sous réserve et avant la part du délégataire.

| Solution | Gaz évité (MWh PCI/an) | Économie (€/an) | CO₂ évité (t/an) | Prime (€, une fois) | Fiche CEE |
|---|---|---|---|---|---|
| S1, eau chaude par échangeur direct et PAC | 421,8 | 26 463 | 99,6 | 14 605 | IND-UT-137 : éligible sous réserve |
| S2, récupération de chaleur sur le compresseur d'air (circuit d'huile) | 99,5 | 7 101 | 23,8 | 7 956 | IND-UT-103 : éligible sous réserve |
| S3, économiseur sur les fumées de la chaudière | 206,6 | 14 744 | 49,4 | 0 | IND-UT-104 : refusée |
| **Total** | **727,9** | **48 309** | **172,7** | **22 562** |  |

Les solutions sont calculées dans cet ordre : chacune s'applique à ce qui reste après la précédente. Le tableau garde la précision du calcul, pas celle des données.

### À lire avant d'utiliser ces chiffres

- **Point fragile :** Haute pression flottante [H16]. Le calcul suppose un groupe froid déjà réglé à 38 °C fixes. Si le site réel baisse sa condensation par temps froid, la maintenir à 38 °C coûte environ 21 k€/an en production, ou 37 k€/an toute l'année : il ne resterait qu'environ 27,3 ou 11,3 k€/an. Et si le site est bien à 38 °C fixes, baisser la condensation ferait gagner jusqu'à 37 k€/an : cette piste concurrence S1 et doit être étudiée avec elle.
- **Point fragile :** PAC [H62 H76]. Aucune machine de cette puissance n'a été trouvée à ce régime : le COP est une estimation. L'économie de l'étage 2 de S1 et la prime IND-UT-137 en dépendent.
- **Point fragile :** Stockage [H46]. S1 a besoin d'un ballon d'environ 20 m3, car l'eau de nettoyage est tirée surtout en fin de poste. Son prix, ses pertes et le risque de légionelles d'une eau gardée à 45 °C ne sont pas traités.
- **Sans marge, S1 :** étage 1 pincement (sortie 30 °C ≤ source 35 - 5 K). Le moindre écart défavorable sur H16 H61 H68 fait échouer ce contrôle : le montage est alors à revoir.
- **Fiabilité des données :** 39 hypothèses entrent dans ces totaux, dont 31 de niveau C (hypothèse d'ingénieur), 5 de niveau B et 3 de niveau A (annexe).
- **Dossier CEE :** 18 points restent à justifier (partie 5).
- **Fourchette :** plutôt entre 33 000 et 64 000 € par an, si les erreurs sur les données se compensent en partie ; environ 17 000 € si toutes jouent contre le projet ; dans ce cas, IND-UT-137 refusée pour S1 (COP annuel) (partie 7). Les points fragiles sans plage de variation et les choix du site n'y sont pas : ce n'est donc pas un minimum. À vérifier en premier : prix gaz industriel [H50], charge moyenne chaudière en production (arrêt hors production) [H33], eau de nettoyage [H40].
- **Prime fragile :** deux données défavorables ensemble peuvent suffire à faire refuser une fiche, par exemple H16 à 33 °C et H62 à 0,45 (partie 7).
- **Alerte :** S1 suppose que le groupe froid condense déjà à 38 °C [H14]. Si le site est en HP flottante, déduire le surcoût électrique du groupe froid.
- **Alerte CEE, S1, S2 :** statut de la fiche vérifié le 20/12/2026 : à revérifier au Journal officiel avant l'engagement.
- **Alerte CEE, S1 :** condition II.3 j tenue par la seule recirculation : l'eau arrive à 30 °C, sous les 35 °C de la source. La fiche ne dit pas si ce montage est admis : prime perdue si l'administration le refuse.
- **Alerte CEE, S1 :** prime perdue si l'administration compte la pompe existante en entier : COP 3,08 pour 5,9 exigé. Comptée au prorata du débit, COP 6,15 : la marge n'est plus que de 4 %.
- **Non compté :** l'investissement : l'outil ne donne donc aucun temps de retour.
- **Non compté :** l'entretien, les petites pompes des échangeurs et la perte de charge des fumées.
- **Non compté :** le stockage d'eau chaude et ses pertes : le calcul étale le besoin de la journée sur toutes les heures de production.
- **Non compté :** l'abonnement des énergies : les prix moyens le contiennent, mais le projet ne l'évite pas (gain un peu surestimé).
- **Non compté :** la part de la prime gardée par le délégataire CEE.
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
| Débit appoint chaudiere | (1 - 69 %) × 1,922 | **0,5959** m3/h | H44 |
| E besoin eau nettoyage | 40 × 1,1628 × 47 × 232 / 1000 | **507,2** MWh/an | H09 H40 H41 H47 |
| P moyenne eau nettoyage | 507,16 × 1000 / 3712 | **136,6** kW |  |
| E besoin ecs vestiaires | 3 × 1,1628 × 47 × 232 / 1000 | **38,04** MWh/an | H09 H41 H42 H47 |
| P moyenne ecs vestiaires | 38,04 × 1000 / 3712 | **10,25** kW |  |
| P moyenne appoint chaudiere | 0,596 × 1,1628 × 37 | **25,64** kW | H09 H39 H49 |
| E besoin appoint chaudiere | 25,64 × 3712 / 1000 | **95,17** MWh/an |  |

1,1628 kWh/(m³.K) = 4,186 × 1000 / 3600 : énergie pour chauffer 1 m³ d'eau de 1 K [H09].

### Quelles sources pour quels besoins

Criblage automatique : une aide pour choisir un montage, pas une conception.

| Source | Besoin | Piste | Raison |
|---|---|---|---|
| condenseur du groupe froid | eau nettoyage | direct puis PAC | T source 35 °C - 5 K = 30 °C pour une cible de 60 °C |
| condenseur du groupe froid | ecs vestiaires | direct puis PAC | T source 35 °C - 5 K = 30 °C pour une cible de 60 °C |
| condenseur du groupe froid | appoint chaudiere | direct puis PAC | T source 35 °C - 5 K = 30 °C pour une cible de 55 °C |
| compresseur d'air (circuit d'huile) | eau nettoyage | direct | T source 65 °C - 5 K = 60 °C pour une cible de 60 °C ; la source ne couvre que 29 % de la puissance moyenne |
| compresseur d'air (circuit d'huile) | ecs vestiaires | direct | T source 65 °C - 5 K = 60 °C pour une cible de 60 °C |
| compresseur d'air (circuit d'huile) | appoint chaudiere | direct | T source 65 °C - 5 K = 60 °C pour une cible de 55 °C |

## 3. Solutions, dans l'ordre d'application

### S1, eau chaude par échangeur direct et PAC

Montage supposé : l'eau passe par 3 étage(s) successifs ; chaque étage qui puise dans la source reçoit l'eau à 35 °C (branches parallèles) ; à l'étage 2, l'évaporateur est séparé de la boucle existante par une bouteille de découplage, avec sa pompe dédiée ; 2 volume(s) d'eau déjà chauffée reviennent à l'entrée du condenseur pour 1 volume d'eau neuve.

| Grandeur | Calcul | Résultat | Hypothèses |
|---|---|---|---|
| Étage 1 direct 13 → 30 °C | 43 × 1,1628 × 17 × 232 / 1000 | **197,2** MWh/an | H09 H41 H68 |
| Étage 1 débit pris à la boucle, au minimum | 197,20 × 1000 / 3712 / (1,1628 × (35 - 18)) | **2,688** m3/h | H09 H16 H41 H61 |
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
| COP système si la pompe existante est comptée au prorata | 174,00 / (174,00 / 9,296 + (1,5 + 1,083) × 3712 / 1000) | **6,147** | H57 H63 |
| COP système si la pompe existante est comptée en entier | 174,00 / (174,00 / 9,296 + (1,5 + 8,7) × 3712 / 1000) | **3,075** | H28 H57 H63 |
| Étage 3 finition vapeur 45 → 60 °C | 43 × 1,1628 × 15 × 232 / 1000 | **174** MWh/an | H09 H47 H65 |
| Chaleur retirée à la vapeur | 197,20 + 174,00 | **371,2** MWh/an | H56 |
| E utile chaudiere après S1 | 4640,00 - 371,20 | **4 269** MWh/an |  |

Contrôles tenus :

- besoins homogènes : T d'entrée 13 °C, cible 60 °C : la même pour tous les besoins de la chaîne
- étage 1 pincement : sortie 30 °C ≤ source 35 - 5 K (**marge nulle**)
- étage 1 cible : sortie 30 ≤ cible 60 °C
- étage 1 sens du transfert : sortie 30 > entrée 13 °C
- étage 2 COP supérieur à 1 : COP compresseur 9,30 > 1 : sinon la PAC ne prend rien à la source
- débit de la boucle suffisant : évaporateur 12,0 ≤ boucle 96,3 m3/h : l'évaporateur reçoit l'eau à 35 °C sans mélange
- étage 2 source refroidie : sortie évaporateur 32 < source 35 °C
- étage 2 cible : sortie 45 ≤ cible 60 °C
- étage 2 sens du transfert : sortie 45 > entrée 30 °C
- étage 3 sens du transfert : cible 60 > entrée 45 °C
- cible atteinte : dernier étage à 60 °C pour une cible de 60 °C
- source suffisante : prélèvement moyen 95,0 kW ≤ 560 kW disponibles en production

### S2, récupération de chaleur sur le compresseur d'air (circuit d'huile)

| Grandeur | Calcul | Résultat | Hypothèses |
|---|---|---|---|
| Débit d'appoint après les mesures précédentes | 0,5959 × 4268,80 / 4640,00 | **0,5482** m3/h | H48 |
| Besoin d'appoint | 0,5482 × 1,1628 × 37 | **23,59** kW | H09 H39 H49 |
| Puissance couverte | min(23,59 ; 35 ; 39,38) | **23,59** kW | H69 |
| Chaleur retirée à la vapeur | 23,59 × 3712 / 1000 | **87,55** MWh/an |  |
| E utile chaudiere après S2 | 4268,80 - 87,55 | **4 181** MWh/an |  |

Contrôles tenus :

- simultanéité : source disponible pendant la période « production » du besoin
- pincement : cible 55 ≤ source 65 - 5 K
- chaleur valorisée : 23,6 kW récupérés pour un besoin de 23,6 kW (couverture 100 %)

### S3, économiseur sur les fumées de la chaudière

| Grandeur | Calcul | Résultat | Hypothèses |
|---|---|---|---|
| Gaz sur la charge résiduelle, sans économiseur | 4181,25 / 0,88 | **4 751** MWh PCI/an | H31 |
| Gaz sur la charge résiduelle, avec économiseur | 4181,25 / 0,92 | **4 545** MWh PCI/an | H34 |
| Gaz évité | 4751,42 - 4544,84 | **206,6** MWh PCI/an |  |

Contrôles tenus :

- rendement amélioré : 0,92 > 0,88
- fumées refroidies : 130 < 220 °C
- pincement fumées / eau : fumées 130 °C ≥ eau alimentaire 105 + 20 K
- gain de rendement plausible : +4,0 points ≤ 4,5 points (220 - 130 K / 20 K par point)
- parois au-dessus de la rosée : eau alimentaire 105 °C > rosée ≈ 57 °C : la paroi côté fumées reste sèche (économiseur non condensant)

### Contrôles entre solutions

Contrôles tenus :

- source groupe_froid.condenseur : S1 95,0 = 95,0 kW ≤ 560,0 kW disponibles
- source compresseur_air.huile : S2 23,6 = 23,6 kW ≤ 39,4 kW disponibles
- chaudière chaudiere : charge restante 4181,3 MWh/an ≥ 0
- débit total sur la boucle groupe_froid : 2,69 (S1 étage 1, échangeur) + 11,99 (S1 étage 2, PAC) = 14,68 m3/h au minimum ≤ 96,32 m3/h en circulation, en moyenne pendant la production

## 4. Certificats d'économies d'énergie

### S1, IND-UT-137 vA84-3 : éligible sous réserve

Texte lu : [Ministère — IND-UT-137 vA84-3 à compter du 25-05-2026](https://www.ecologie.gouv.fr/sites/default/files/documents/IND-UT-137%20vA84-3%20%C3%A0%20compter%20du%2025-05-2026.pdf), le 20/12/2026. Durée de vie conventionnelle : 14 ans.

| Condition | Résultat | Détail |
|---|---|---|
| fiche applicable | tenue | version A84-3 applicable à une opération engagée le 01/03/2027 ; engagement à signer avant le 01/01/2031 |
| montage physiquement valide | tenue | contrôles du module 3 |
| nature de la source | tenue | eau produite au condenseur d'un groupe frigorifique (exemple cité par la fiche) |
| puissance chaud | tenue | 47 kW ≤ 5000 kW (moyenne ; la fiche vise le maximum) |
| source ≥ 25 °C | tenue | 35 °C pendant 365 jours par an (source active toute l'année), minimum 90 jours à 25 °C |
| source, moyenne annuelle | tenue | 35 °C > 18 °C, température supposée constante quand la source marche [H16] |
| PRG du fluide | tenue | R1234ze(E) : PRG <1 < 150 |
| condition II.3 j | tenue | entrée condenseur 40,0 °C > chaleur fatale 35 °C (marge 5,0 K) |
| COP annuel | tenue | 7,165 ≥ 5,9 (marge +21,4 % ; écart de 13 K, donc première ligne du tableau, 30 K) |

| Grandeur | Calcul | Résultat | Hypothèses |
|---|---|---|---|
| COP minimal | table(13 K ; 45 °C) | **5,9** | H65 |
| Auxiliaires supplémentaires possibles avant le seuil | (174,00 / 5,9 - 24,285) × 1000 / 3712 | **1,403** kW |  |
| Rendement de Carnot minimal | 174,00 / (174,00 / 5,9 - 5,568) / 16,903 | **0,4303** |  |
| kWh cumac IND-UT-137 | 10,986 × (173,998 - 24,285) × 1000 | **1 644 752** kWh cumac |  |

### S2, IND-UT-103 vA17-2 : éligible sous réserve

Texte lu : [Ministère — IND-UT-103 vA17-2](https://www.ecologie.gouv.fr/sites/default/files/documents/IND-UT-103%20vA17-2.pdf), le 20/12/2026. Durée de vie conventionnelle : 13 ans.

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

Texte lu : [Ministère — IND-UT-104 vA14-1](https://www.ecologie.gouv.fr/sites/default/files/documents/IND-UT-104%20vA14-1.pdf), le 21/12/2026. Durée de vie conventionnelle : 10 ans.

| Condition | Résultat | Détail |
|---|---|---|
| fiche applicable | **REFUS** | abrogée au 29/10/2026 : Arrêté du 26 octobre 2026 (NOR ECOR2621263A), JO du 28 octobre 2026, article 1er : 27 fiches supprimées dont IND-UT-104, 105, 118, 130 |

## 5. Points à justifier avant un dépôt CEE

### S1, IND-UT-137

- [ ] **accord du demandeur CEE :** contribution (rôle actif et incitatif) à prouver par un écrit antérieur à l'engagement : à obtenir AVANT de signer un devis, sinon la prime est perdue
- [ ] **condition II.3 j, en permanence :** exigée quand la PAC fonctionne : n'autoriser son démarrage que si l'entrée du condenseur dépasse déjà la source ; recirculation à faire valider
- [ ] **pompe existante de la boucle :** exclue grâce au découplage (lecture à confirmer) ; comptée au prorata, COP 6,15, au-dessus ; comptée en entier, COP 3,08, EN DESSOUS du minimum 5,9 ; au plus 1,40 kW d'auxiliaires en plus
- [ ] **points de fonctionnement :** 5 à 10 points demandés, dont la puissance maximale ; un seul modélisé [H57]
- [ ] **étude de dimensionnement :** préalable aux travaux, datée et signée, sur une année représentative ; à défaut, campagne de mesures d'au moins 2 mois
- [ ] **preuve de réalisation :** puissance plaquée du ou des compresseurs, puissances thermiques et électriques (auxiliaires neufs compris) à tous les points de fonctionnement ; ou marque et référence, avec un document du fabricant
- [ ] **instrumentation :** électricité, chaleur au condenseur et à l'évaporateur ; mesures conservées 6 ans
- [ ] **pose :** par un professionnel
- [ ] **fraction de chaleur fatale :** ni déjà récupérée, ni déjà valorisée en CEE (sinon joindre les études antérieures) ; non réutilisable pendant 14 ans ; pas de cumul avec IND-UT-103, IND-UT-118, IND-UT-138 ou IND-UT-139 pour la même fraction
- [ ] **origine de la chaleur :** procédé du même site industriel, hors cogénération et hors équipement de secours
- [ ] **type de PAC :** compression de vapeur, moteur électrique
- [ ] **système installé :** chaleur au moins égale et électricité au plus égale à celles de l'étude

### S2, IND-UT-103

- [ ] **accord du demandeur CEE :** contribution (rôle actif et incitatif) à prouver par un écrit antérieur à l'engagement : à obtenir AVANT de signer un devis, sinon la prime est perdue
- [ ] **usage procédé :** sinon forfait chauffage ou ECS, on tomberait à 525 MWh cumac
- [ ] **dimensionnement de l'échangeur :** 35 kW plaqués pour 23,6 kW de besoin ; la règle de 1,25 [H45] donne 29,5 kW. Le forfait porte sur la plaque : un surdimensionnement gonfle les CEE sans économie réelle
- [ ] **origine de la chaleur :** valorisée sur le site industriel, hors régénération interne d'un sécheur d'air
- [ ] **pose :** par un professionnel
- [ ] **puissance de l'échangeur :** sur la preuve de réalisation, la plaque ou la note de dimensionnement

## 6. Euros, CO₂ et primes

### S1

| Grandeur | Calcul | Résultat | Hypothèses |
|---|---|---|---|
| Gaz évité | 371,20 / 0,88 | **421,8** MWh PCI/an | H31 H56 |
| Électricité ajoutée | 24,28 | **24,28** MWh/an |  |
| Économie annuelle | 421,81 × 1,11 × 64,3 - 24,285 × 150 | **26 463** €/an | H50 H51 H53 |
| CO₂ évité | 421,81 × 0,239 - 24,285 × 0,052 | **99,55** tCO2e/an | H54 H55 |
| Prime CEE, versée une fois | 1644752 / 1000 × 8,88 | **14 605** € | H52 |
| Dont étage 1 (échangeur direct), économie | 224,09 × 1,11 × 64,3 | **15 994** €/an | H50 H53 |
| Dont étage 2 (PAC), économie | 197,73 × 1,11 × 64,3 - 24,285 × 150 | **10 470** €/an | H50 H51 H53 |

### S2

| Grandeur | Calcul | Résultat | Hypothèses |
|---|---|---|---|
| Gaz évité | 87,55 / 0,88 | **99,49** MWh PCI/an | H31 H56 |
| Économie annuelle | 99,49 × 1,11 × 64,3 | **7 101** €/an | H50 H53 |
| CO₂ évité | 99,49 × 0,239 | **23,78** tCO2e/an | H54 |
| Prime CEE, versée une fois | 896000 / 1000 × 8,88 | **7 956** € | H52 |

### S3

| Grandeur | Calcul | Résultat | Hypothèses |
|---|---|---|---|
| Gaz évité | 4751,42 - 4544,84 | **206,6** MWh PCI/an |  |
| Économie annuelle | 206,58 × 1,11 × 64,3 | **14 744** €/an | H50 H53 |
| CO₂ évité | 206,58 × 0,239 | **49,37** tCO2e/an | H54 |

Pas de prime : IND-UT-104 refusée.

### Total

| Grandeur | Calcul | Résultat | Hypothèses |
|---|---|---|---|
| Total gaz évité | 421,81 + 99,49 + 206,58 | **727,9** MWh PCI/an |  |
| Total part du gaz évité | 100 × 727,89 / 5272,73 | **13,8** % |  |
| Total électricité ajoutée | 24,28 | **24,28** MWh/an |  |
| Total économie annuelle | 26463,40 + 7100,99 + 14744,49 | **48 309** €/an |  |
| Total CO₂ évité | 99,55 + 23,78 + 49,37 | **172,7** tCO2e/an |  |
| Total primes CEE, sous réserve, versées une fois | 14605,40 + 7956,48 | **22 562** € |  |

### Investissement et temps de retour

Aucun coût n'est proposé par l'outil : il n'y a de temps de retour que si l'utilisateur saisit un CAPEX.

| Poste | Borne | CAPEX (€ HT) | TRB brut | TRB avec prime | TRB sans la prime de la PAC |
|---|---|---|---|---|---|
| S1, échangeur direct |  |  | N/A — renseigner un CAPEX pour calculer le TRB |  |  |
| S1, PAC |  |  | N/A — renseigner un CAPEX pour calculer le TRB |  |  |
| S2, récupération de chaleur |  |  | N/A — renseigner un CAPEX pour calculer le TRB |  |  |
| S3, économiseur |  |  | N/A — renseigner un CAPEX pour calculer le TRB |  |  |
| Total |  |  | N/A — renseigner un CAPEX pour calculer le TRB |  |  |

**CAPEX cible :** coût total, tout compris, à ne pas dépasser pour être remboursé dans le délai.

| Poste | Économie nette (€/an) | Retour en 3 ans (€) | Retour en 4 ans (€) | Retour en 5 ans (€) |
|---|---|---|---|---|
| S1, échangeur direct | 15 994 | 47 982 (aucune prime) | 63 975 (aucune prime) | 79 969 (aucune prime) |
| S1, PAC | 10 470 | 46 014 (sans prime : 31 409) | 56 484 (sans prime : 41 878) | 66 953 (sans prime : 52 348) |
| S2, récupération de chaleur | 7 101 | 29 259 (sans prime : 21 303) | 36 360 (sans prime : 28 404) | 43 461 (sans prime : 35 505) |
| S3, économiseur | 14 744 | 44 233 (aucune prime) | 58 978 (aucune prime) | 73 722 (aucune prime) |
| Total | 48 309 | 167 489 (sans prime : 144 927) | 215 797 (sans prime : 193 236) | 264 106 (sans prime : 241 544) |

- **Entretien non renseigné, donc non déduit :** S1, échangeur direct ; S1, PAC ; S2, récupération de chaleur ; S3, économiseur. Les temps de retour et le CAPEX cible sont trop favorables.
- **Ballon d'eau chaude :** s'il en faut un, le compter dans les réseaux du premier poste de la chaîne d'eau chaude. Son prix n'est pas compté sinon.
- **Incertitude :** l'économie utilisée est la valeur centrale du calcul. Sa propre incertitude s'ajoute à celle des coûts.
- **Alerte :** S1 suppose que le groupe froid condense déjà à 38 °C [H14]. Si le site est en HP flottante, déduire le surcoût électrique du groupe froid.
- **Ordre des postes :** chaque économie suppose les postes précédents déjà faits. L'économie de la PAC est celle de son étage, les solutions suivantes ne changeant pas : sans elle, ces solutions économiseraient un peu plus.
- **Primes :** sous réserve et avant la part du délégataire. La prime de la chaîne d'eau chaude est attribuée à la PAC, s'il y en a une.
- **Temps de retour simple :** ni actualisation, ni évolution des prix, ni impôt.

## 7. Sensibilité : ce qui change le résultat

Chaque hypothèse varie entre deux valeurs plausibles et tout le calcul est refait. Le reste ne bouge pas, sauf les hypothèses qui en dépendent physiquement (notées « avec » dans le dernier tableau). Les plages sont écrites par l'ingénieur, avec leur motif à la fin de cette partie. « Incertitude » : valeur à mesurer ou à faire confirmer. « Choix » : taille du site, horaires ou conception, connus ou décidés avant le projet.

### Effet sur l'économie annuelle (base : 48 309 €/an)

| Hypothèse | Nature | Base | Valeur basse | Écart (€) | Valeur haute | Écart (€) |
|---|---|---|---|---|---|---|
| H50, prix gaz industriel | incertitude | 64,3 €/MWh PCS HT | 51,4 €/MWh PCS HT | -10 423 | 77,2 €/MWh PCS HT | +10 423 |
| H06, jours de production par semaine | choix | 5 jours/semaine |  |  | 6 jours/semaine | +9 995 |
| H33, charge moyenne chaudière en production (arrêt hors production) | incertitude | 0,5 | 0,35 | -7 124 | 0,65 | +7 124 |
| H40, eau de nettoyage | incertitude | 40 m3/jour | 30 m3/jour | -5 706 | 50 m3/jour | +5 717 |
| H30, puissance utile chaudière | choix | 2 500 kW | 2 000 kW | -4 749 | 3 000 kW | +4 749 |
| H44, retour de condensats (donnée primaire) | incertitude | 69 % | 50 % | +3 287 | 85 % | -3 506 |
| H32, T fumées sans économiseur | incertitude | 220 °C | 200 °C | -3 205 | 240 °C | +3 143 |
| H41, T eau de réseau | incertitude | 13 °C | 10 °C | +3 191 | 15 °C | -2 132 |
| H65, T sortie PAC (finition vapeur ensuite jusqu'à H47) | choix | 45 °C | 40 °C | -2 839 | 50 °C | +2 420 |
| H04, fermetures | choix | 4 semaines/an | 3 semaines/an | +1 041 | 6 semaines/an | -2 082 |
| H34, rendement PCI avec économiseur (fumées 220 → 130 °C) | incertitude | 0,92 | 0,915 | -1 773 | 0,925 | +1 753 |
| H59, T fumées après économiseur | choix | 130 °C | 125 °C | +774 | 140 °C | -1 559 |
| H31, rendement PCI sans économiseur | incertitude | 0,88 | 0,86 | +1 543 | 0,9 | -1 461 |
| H51, prix électricité industrielle | incertitude | 150 €/MWh | 120 €/MWh | +729 | 204,9 €/MWh | -1 333 |
| H42, ECS vestiaires | incertitude | 3 m3/jour | 2 m3/jour | -568 | 5 m3/jour | +1 148 |
| H68, T sortie échangeur direct (préchauffage) | choix | 30 °C | 25 °C | -1 097 |  |  |
| H39, T cible préchauffage eau d'appoint chaudière | choix | 55 °C | 50 °C | -918 | 60 °C | +918 |
| H49, T eau d'appoint chaudière avant préchauffage | incertitude | 18 °C | 13 °C | +918 | 23 °C | -918 |
| H16, boucle condenseur 30/35 °C régulée toute l'année (pas de HP flottante aujourd'hui) | incertitude | 35 °C | 33 °C | -765 | 37 °C | +697 |
| H62, rendement exergétique PAC (COP / COP Carnot) | incertitude | 0,55 | 0,45 | -624 | 0,6 | +234 |
| H60, pincement PAC (condenseur et évaporateur) | choix | 3 K | 2 K | +288 | 5 K | -570 |
| H63, auxiliaires PAC (pompe évaporateur + recirculation condenseur) | incertitude | 1,5 kW | 1,1 kW | +223 | 2,5 kW | -557 |

Effet inférieur à 1 % de la base : H05 H37 H53 H61 H66 H67. Aucun effet pour les autres.

### Effet sur les primes CEE (base : 22 562 €, une fois)

| Hypothèse | Nature | Base | Valeur basse | Écart (€) | Valeur haute | Écart (€) |
|---|---|---|---|---|---|---|
| H68, T sortie échangeur direct (préchauffage) | choix | 30 °C | 25 °C | +4 945 |  |  |
| H52, prix CEE classique | incertitude | 8,88 €/MWh cumac | 7 €/MWh cumac | -4 777 | 9,5 €/MWh cumac | +1 575 |
| H65, T sortie PAC (finition vapeur ensuite jusqu'à H47) | choix | 45 °C | 40 °C | -4 638 | 50 °C | +4 365 |
| H40, eau de nettoyage | incertitude | 40 m3/jour | 30 m3/jour | -3 393 | 50 m3/jour | +3 400 |
| H74, usage CEE de la chaleur du compresseur (IND-UT-103) | incertitude | procede industriel | chauffage ou ecs | -3 294 |  |  |
| H06, jours de production par semaine | choix | 5 jours/semaine |  |  | 6 jours/semaine | +3 022 |
| H61, pincement échangeurs eau/eau | choix | 5 K | 3 K | -1 973 | 7 K | +1 980 |
| H16, boucle condenseur 30/35 °C régulée toute l'année (pas de HP flottante aujourd'hui) | incertitude | 35 °C | 33 °C | +1 766 | 37 °C | -1 810 |
| H69, puissance plaquée échangeur compresseur | choix | 35 kW | 28 kW | -1 591 | 40 kW | +1 137 |
| H42, ECS vestiaires | incertitude | 3 m3/jour | 2 m3/jour | -338 | 5 m3/jour | +683 |
| H04, fermetures | choix | 4 semaines/an | 3 semaines/an | +315 | 6 semaines/an | -630 |
| H62, rendement exergétique PAC (COP / COP Carnot) | incertitude | 0,55 | 0,45 | -406 | 0,6 | +152 |
| H75, raccordement de l'évaporateur à la boucle du condenseur | choix | decouple | piquage direct | -392 |  |  |
| H60, pincement PAC (condenseur et évaporateur) | choix | 3 K | 2 K | +187 | 5 K | -371 |
| H63, auxiliaires PAC (pompe évaporateur + recirculation condenseur) | incertitude | 1,5 kW | 1,1 kW | +145 | 2,5 kW | -362 |

Effet inférieur à 1 % de la base : H05 H66 H67. Aucun effet pour les autres.

**CO₂ (base : 172,7 t/an).** Effets les plus forts, en t/an : H06, jours de production par semaine (+35,7) ; H54, facteur CO2 gaz (-27,7) ; H33, charge moyenne chaudière en production (arrêt hors production) (-23,9 / +23,9).

**Fourchette de l'économie : 33 000 à 64 000 €/an.** Elle cumule les seules incertitudes par la racine de la somme des carrés : on suppose qu'elles sont indépendantes et se compensent en partie. Si toutes jouaient du même côté, on irait d'environ 17 000 à 95 000 €/an (cas recalculés). Ce sont des ordres de grandeur, pas des probabilités.

### Ce qui fait basculer une prime ou le chiffrage

Dans les plages choisies, aucune hypothèse ne suffit à elle seule.

Attention aux contrôles sans marge de la partie 1 : ce constat suppose que H16 H61 H68 bougent ensemble, comme indiqué dans les plages. Si l'une bouge et que la conception ne suit pas, plus rien n'est chiffré.

Les lectures de fiche à confirmer (partie 5) ne sont pas des plages : une réponse défavorable de l'administration peut faire perdre une prime quelles que soient les données.

Tiennent tout juste au bout de leur plage : H23 à 60 °C (S2, pincement) ; H25 à 25 K (S3, pincement fumées / eau) ; H34 à 0,925 (S3, gain de rendement plausible) ; H37 à 110 °C (S3, pincement fumées / eau) ; H39 à 60 °C (S2, pincement) ; H59 à 125 °C (S3, pincement fumées / eau).

Deux incertitudes ensemble, donc un risque réel tant qu'elles ne sont pas mesurées :

- **IND-UT-137 refusée pour S1 (COP annuel)**
  - H62 à 0,45, avec H16 à 33 °C ou H63 à 2,5 kW
- **Plus rien n'est chiffré (S3, gain de rendement plausible)**
  - H34 à 0,925, avec H24 à 22 K/point ou H32 à 200 °C
- **Plus rien n'est chiffré (S3, pincement fumées / eau)**
  - H25 à 25 K, avec H37 à 110 °C

Couples avec au moins un choix, donc à éviter par la conception :

- **IND-UT-137 refusée pour S1 (COP annuel)**
  - H75 à piquage direct, avec H16 à 33 °C ou H28 à 15 kW ou H60 à 5 K ou H62 à 0,45 ou H63 à 2,5 kW ou H65 à 50 °C ou H66 à 33 °C
  - H60 à 5 K, avec H16 à 33 °C ou H62 à 0,45 ou H63 à 2,5 kW ou H65 à 50 °C
  - H65 à 50 °C, avec H16 à 33 °C ou H62 à 0,45 ou H63 à 2,5 kW
- **Plus rien n'est chiffré (S2, pincement)**
  - H23 à 60 °C, avec H39 à 60 °C ou H61 à 7 K
  - H39 à 60 °C, avec H61 à 7 K
- **Plus rien n'est chiffré (S3, pincement fumées / eau)**
  - H59 à 125 °C, avec H25 à 25 K ou H37 à 110 °C
- **Plus rien n'est chiffré (S3, gain de rendement plausible)**
  - H34 à 0,925, avec H59 à 140 °C
- **IND-UT-137 refusée pour S1 (condition II.3 j)**
  - H65 à 40 °C, avec H67 à 1 ou H68 à 25 °C
  - H67 à 1, avec H68 à 25 °C

« Plus rien n'est chiffré » : l'outil refuse le montage tel quel, il faudrait le redessiner. Les combinaisons de trois hypothèses ne sont pas testées.

### Plages utilisées

| Id | Nature | Valeur basse | Base | Valeur haute | Motif |
|---|---|---|---|---|---|
| H04 | choix | 3 semaines/an | 4 semaines/an | 6 semaines/an | 3 à 6 semaines de fermeture |
| H05 | choix | 7 jours/an | 8 jours/an | 10 jours/an | selon l'année |
| H06 | choix |  | 5 jours/semaine | 6 jours/semaine | samedi travaillé |
| H11 | choix | 400 kW (avec H28 = 5,8 kW) | 600 kW | 800 kW (avec H28 = 11,6 kW) | taille du site ; la pompe existante de la boucle suit le débit |
| H12 | incertitude | 2,5 (avec H28 = 9,14 kW) | 3 | 3,5 (avec H28 = 8,39 kW) | groupe ancien ou récent ; la pompe existante suit le débit |
| H15 | incertitude | 0,5 (avec H17 = 31,43 °C) | 0,7 | 0,85 (avec H17 = 28,93 °C) | saison et charge du site ; à débit constant, l'écart de la boucle suit la charge |
| H16 | incertitude | 33 °C (avec H14 = 36 °C, H17 = 28 °C, H66 = 30 °C, H68 = 28 °C, H63 = 1,6 kW) | 35 °C | 37 °C (avec H14 = 40 °C, H17 = 32 °C, H66 = 34 °C, H68 = 32 °C, H63 = 1,38 kW) | boucle 2 K plus froide ou plus chaude ; l'échangeur, la PAC, ses pompes et la condensation suivent |
| H17 | incertitude | 28 °C (avec H28 = 6,21 kW) | 30 °C | 32 °C (avec H28 = 14,5 kW) | écart de 3 à 7 K sur la boucle ; plus l'écart est petit, plus la pompe existante débite |
| H18 | incertitude | 0,2 | 0,35 | 0,5 | charge de nuit et de week-end |
| H20 | choix | 55 kW | 75 kW | 90 kW | tailles voisines du catalogue |
| H21 | incertitude | 0,5 | 0,7 | 0,85 | charge du compresseur |
| H22 | incertitude | 0,6 | 0,75 | 0,8 | selon le fabricant |
| H23 | incertitude | 60 °C | 65 °C | 75 °C | selon le réglage de l'huile |
| H24 | incertitude |  | 20 K/point | 22 K/point | autre borne de la règle (1 point par 20 à 22 K) |
| H25 | incertitude | 15 K | 20 K | 25 K | donnée constructeur attendue |
| H28 | incertitude | 5,5 kW | 8,7 kW | 15 kW | pompe petite ou surdimensionnée |
| H30 | choix | 2 000 kW | 2 500 kW | 3 000 kW | taille du site, à charge moyenne égale |
| H31 | incertitude | 0,86 (avec H34 = 0,9) | 0,88 | 0,9 (avec H34 = 0,94) | le gain de l'économiseur reste à 4 points |
| H32 | incertitude | 200 °C (avec H34 = 0,911) | 220 °C | 240 °C (avec H34 = 0,929) | le gain suit la baisse des fumées, à 22,5 K par point comme dans le cas de base |
| H33 | incertitude | 0,35 | 0,5 | 0,65 | 0,15 de plus ou de moins |
| H34 | incertitude | 0,915 | 0,92 | 0,925 | en haut, 1 point par 20 K de fumées [H24] ; en bas, 1 point par 26 K, marge prudente sans source |
| H37 | incertitude | 102 °C (avec H38 = 428 kJ/kg) | 105 °C | 110 °C (avec H38 = 461 kJ/kg) | température usuelle d'un dégazeur ; l'enthalpie de l'eau suit (tables) |
| H39 | choix | 50 °C | 55 °C | 60 °C | 60 °C est la limite permise par une source à 65 °C |
| H40 | incertitude | 30 m3/jour (avec H63 = 1,14 kW) | 40 m3/jour | 50 m3/jour (avec H63 = 1,84 kW) | un quart de plus ou de moins, sans ratio sourcé (il faudrait la production en tonnes) ; les pompes de la PAC suivent |
| H41 | incertitude | 10 °C (avec H49 = 15 °C) | 13 °C | 15 °C (avec H49 = 20 °C) | air à 12,7 °C en moyenne à Nantes (climat_mensuel.csv) ; 10 °C, l'ancienne valeur, est la borne favorable au projet ; bornes sans source ; l'eau d'appoint suit |
| H42 | incertitude | 2 m3/jour (avec H63 = 1,46 kW) | 3 m3/jour | 5 m3/jour (avec H63 = 1,56 kW) | 15 à 40 L par personne ; les pompes de la PAC suivent |
| H44 | incertitude | 50 % | 69 % | 85 % | part de vapeur consommée directement par le procédé |
| H47 | choix | 55 °C | 60 °C | 65 °C | selon le nettoyage |
| H49 | incertitude | 13 °C | 18 °C | 23 °C | eau stockée au chaud ou non, à température de réseau égale |
| H50 | incertitude | 51,4 €/MWh PCS HT | 64,3 €/MWh PCS HT | 77,2 €/MWh PCS HT | 20 % de plus ou de moins ; le prix de la tranche du site n'a pas pu être lu |
| H51 | incertitude | 120 €/MWh | 150 €/MWh | 204,9 €/MWh | en haut, prix SDES de la tranche 0,02 à 0,5 GWh/an, borne prudente car le site dépasse 1 GWh/an ; en bas, 20 % de moins |
| H52 | incertitude | 7 €/MWh cumac | 8,88 €/MWh cumac | 9,5 €/MWh cumac | en bas, environ 20 % gardés par le délégataire (sans source) ; en haut, marché tendu |
| H53 | incertitude | 1,1 | 1,11 | 1,12 | selon la composition du gaz |
| H54 | choix | 0,201 kgCO2e/kWh PCI | 0,239 kgCO2e/kWh PCI |  | autre périmètre : combustion seule, sans l'amont |
| H55 | incertitude | 0,03 kgCO2e/kWh | 0,052 kgCO2e/kWh | 0,079 kgCO2e/kWh | année peu carbonée ; valeur RE2020 du chauffage électrique (connaissance générale) |
| H59 | choix | 125 °C (avec H34 = 0,9222) | 130 °C | 140 °C (avec H34 = 0,9156) | taille de l'économiseur ; le gain suit la baisse des fumées, à 22,5 K par point |
| H60 | choix | 2 K | 3 K | 5 K | échangeurs généreux ou serrés |
| H61 | choix | 3 K (avec H68 = 32 °C, H63 = 1,37 kW) | 5 K | 7 K (avec H68 = 28 °C, H63 = 1,61 kW) | la sortie de l'échangeur direct et les pompes de la PAC suivent |
| H62 | incertitude | 0,45 | 0,55 | 0,6 | élargie vers le bas : 0,55 est ambitieux et aucune machine n'a été trouvée à ce régime |
| H63 | incertitude | 1,1 kW | 1,5 kW | 2,5 kW | calcul des deux pompes sans marge ; pertes de charge plus fortes que prévu |
| H65 | choix | 40 °C (avec H63 = 1,21 kW) | 45 °C | 50 °C (avec H63 = 1,75 kW) | choix de conception ; les pompes de la PAC suivent |
| H66 | choix | 30 °C (avec H63 = 1,13 kW) | 32 °C | 33 °C (avec H63 = 1,94 kW) | choix de conception ; moins la source se refroidit, plus il faut de débit |
| H67 | choix | 1 (avec H63 = 1,29 kW) | 2 | 3 (avec H63 = 1,69 kW) | choix de conception ; la pompe de recirculation suit |
| H68 | choix | 25 °C (avec H63 = 1,79 kW) | 30 °C |  | plus haut, le pincement n'est plus tenu ; la PAC chauffe davantage et ses pompes suivent |
| H69 | choix | 28 kW | 35 kW | 40 kW | tailles voisines ; la règle de 1,25 donne 29,5 kW après S1 |
| H74 | incertitude | chauffage ou ecs | procede industriel |  | autre lecture de la fiche IND-UT-103, à trancher par un délégataire |
| H75 | choix | piquage direct | decouple |  | sans bouteille de découplage, la pompe existante compte dans le COP |

Sans plage, donc non testées : H01 H03 H07 H09 H10 H13 H27 H36 H45 H48 H56 H57 H64 H76. Ne varient qu'avec une autre : H14 H38.

## 8. Limites de la méthode

- Un seul point de fonctionnement : pas de charge partielle, ni de calcul heure par heure.
- Le moteur vérifie un montage, il ne le conçoit pas : le choix des étages et des températures est un choix d'ingénieur.
- La récupération sur l'appoint ne réduit pas à son tour le débit d'appoint : effet de second ordre, négligé.
- Si un seul contrôle de montage échoue, l'ensemble n'est pas chiffré : il faut revoir ou retirer la solution en cause.
- Un verdict « éligible sous réserve » n'est pas un accord : la lecture finale de la fiche revient à l'administration.

## Annexe : hypothèses

Niveaux : A, texte officiel, table de référence ou donnée fabricant ; B, guide ou statistique publiée ; C, hypothèse d'ingénieur.

Rôle : « économie », « CO₂ » ou « prime » si l'hypothèse entre dans la formule de ce total (son effet peut être nul, par exemple dans un min() où une autre valeur est plus petite) ; « contrôle du montage » si elle peut le faire échouer, et alors le montage n'est plus chiffré ; « condition CEE » si elle peut faire refuser ou discuter la fiche.

| Id | Paramètre | Valeur | Niveau | Source | À faire | Rôle |
|---|---|---|---|---|---|---|
| H01 | zone climatique CEE | H2 | B | Pays de la Loire = H2 dans les fiches CEE (H2b est un découpage RE2020) | confirmer avec l'arrêté zones des fiches CEE ; sans effet en usage procédé | condition CEE |
| H03 | horaires : 2x8h, lundi au vendredi, 5 h à 21 h (détaillés par H06 et H07) | 2x8h | C | choix du cas fictif |  | prime |
| H04 | fermetures | 4 semaines/an | C | choix du cas fictif (3 sem. août + 1 sem. Noël) |  | économie, CO₂, prime, contrôle du montage, condition CEE |
| H05 | jours fériés ouvrés hors fermetures | 8 jours/an | C | calendrier : 11 fériés dont ~3 dans les semaines de fermeture ou le week-end | ajuster à une année donnée | économie, CO₂, prime, contrôle du montage, condition CEE |
| H06 | jours de production par semaine | 5 jours/semaine | C | hypothèse (lundi à vendredi), détaille H03 |  | économie, CO₂, prime, contrôle du montage, condition CEE |
| H07 | heures de production par jour | 16 h/jour | C | hypothèse (5 h - 21 h), détaille H03 |  | économie, CO₂, prime, contrôle du montage, condition CEE |
| H09 | chaleur massique de l'eau, prise constante | 4,186 kJ/(kg.K) | A | tables IAPWS-IF97 ; variation < 0,3 % entre 10 et 70 °C ; masse volumique 1000 kg/m3 (983 à 60 °C, écart 1,7 %) |  | économie, CO₂, prime, contrôle du montage, condition CEE |
| H10 | fluide groupe froid | R717 | C | usage courant en agroalimentaire | citer une source sectorielle | information |
| H11 | puissance froid nominale | 600 kW | C | ordre de grandeur pour une laiterie moyenne | ratio kW froid / tonne produite | contrôle du montage, condition CEE |
| H12 | EER moyen | 3,0 | C | 48 % du Carnot à -5/38 °C (contrôle relecteur) | citer une doc fabricant | contrôle du montage, condition CEE |
| H13 | T évaporation | -5 °C | C | eau glacée ~1 °C |  | information |
| H14 | T condensation | 38 °C | C | condenseur à eau 30/35 °C |  | information |
| H15 | charge moyenne groupe froid en production | 0,70 | C | estimation d'ingénieur | sensibilité | contrôle du montage, condition CEE |
| H16 | boucle condenseur 30/35 °C régulée toute l'année (pas de HP flottante aujourd'hui) | 35 °C | C | choix du cas : condensation fixe déjà en place | si le site réel est en HP flottante : maintenir 38 °C coûte environ 21,0 k€/an en production (15,6 à 24,7) et 16,0 k€/an hors production (12,3 à 18,5), calcul de reference/arbitrage_hp_flottante.py à 150 €/MWh | contrôle du montage, condition CEE |
| H17 | T retour boucle condenseur | 30 °C | C | écart 5 K usuel sur une boucle de condenseur | relever sur site | contrôle du montage, condition CEE |
| H18 | charge moyenne groupe froid hors production | 0,35 | C | estimation d'ingénieur | sensibilité | condition CEE |
| H20 | puissance compresseur d'air | 75 kW | C | choix du cas fictif |  | économie, CO₂, prime, contrôle du montage |
| H21 | charge moyenne compresseur | 0,70 | C | estimation d'ingénieur | sensibilité | économie, CO₂, contrôle du montage |
| H22 | part récupérable sur huile | 0,75 | C | documentation fabricants (récupération sur huile) | citer 2 fabricants | économie, CO₂, contrôle du montage |
| H23 | T eau récupérée compresseur | 65 °C | C | documentation fabricants |  | contrôle du montage |
| H24 | règle : baisse des fumées pour 1 point de rendement PCI | 20 K/point | C | ordre de grandeur usuel des économiseurs gaz (1 point par 20 à 22 K) ; borne la plus favorable retenue pour le contrôle | citer un guide (ADEME, ATEE) ou une donnée constructeur | contrôle du montage |
| H25 | pincement minimal fumées sortantes / eau alimentaire | 20 K | C | hypothèse d'ingénieur pour un économiseur non condensant | donnée constructeur | contrôle du montage |
| H27 | point de rosée de l'eau des fumées de gaz naturel | 57 °C | C | ordre de grandeur pour un excès d'air usuel (connaissance générale) | citer une source | contrôle du montage |
| H28 | puissance électrique de la pompe existante de la boucle du condenseur | 8,7 kW | C | estimation : 96 m3/h × 20 mCE / rendement 0,6 ; aucune donnée de site | relever la plaque et le point de fonctionnement | condition CEE |
| H30 | puissance utile chaudière | 2500 kW | C | choix du cas fictif |  | économie, CO₂, contrôle du montage, condition CEE |
| H31 | rendement PCI sans économiseur | 0,88 | C | ordre de grandeur chaudière vapeur | citer une source | économie, CO₂, contrôle du montage |
| H32 | T fumées sans économiseur | 220 °C | C | ordre de grandeur | citer une source | contrôle du montage |
| H33 | charge moyenne chaudière en production (arrêt hors production) | 0,50 | C | estimation d'ingénieur | sensibilité | économie, CO₂, contrôle du montage, condition CEE |
| H34 | rendement PCI avec économiseur (fumées 220 → 130 °C) | 0,92 | C | ~1 point par 20 à 22 K de fumées ; recoupé côté fumées (53,8 kW) | citer une source | économie, CO₂, contrôle du montage |
| H36 | enthalpie vapeur saturée 11 bar abs | 2781 kJ/kg | A | tables vapeur (IAPWS-IF97) | citer la table utilisée | économie, CO₂, contrôle du montage, condition CEE |
| H37 | T eau de bâche | 105 °C | C | valeur usuelle dégazeur thermique |  | contrôle du montage |
| H38 | enthalpie eau alimentaire à 105 °C | 440 kJ/kg | A | tables vapeur (IAPWS-IF97) | citer la table utilisée | économie, CO₂, contrôle du montage, condition CEE |
| H39 | T cible préchauffage eau d'appoint chaudière | 55 °C | C | choix du cas (reste sous la T de bâche H37) |  | économie, CO₂, contrôle du montage, condition CEE |
| H40 | eau de nettoyage | 40 m3/jour | C | estimation | ratio L d'eau / kg produit | économie, CO₂, prime, contrôle du montage, condition CEE |
| H41 | T eau de réseau | 13 °C | C | proche de la moyenne de l'air à Nantes, 12,7 °C (climat_mensuel.csv) ; 10 °C avant le 23/12/2026, sans doute trop froid en moyenne annuelle | mesurer sur site ou demander à l'exploitant du réseau | économie, CO₂, contrôle du montage, condition CEE |
| H42 | ECS vestiaires | 3 m3/jour | C | 120 pers. × 25 L |  | économie, CO₂, prime, contrôle du montage, condition CEE |
| H44 | retour de condensats (donnée primaire) | 69 % | C | choix du cas ; l'appoint en découle (~0,6 m3/h) | plage typique industrie laitière à sourcer | économie, CO₂, contrôle du montage, condition CEE |
| H45 | marge de pointe échangeur compresseur | 1,25 | C | règle de dimensionnement interne | profil horaire d'appoint | condition CEE |
| H46 | volume ballon tampon | 20 m3 | C | NEP tirant ~20 m3 en fin de poste | dimensionner avec un profil horaire | information |
| H47 | T cible eau de nettoyage et ECS | 60 °C | C | choix du cas |  | contrôle du montage |
| H48 | taux d'appoint proportionnel au débit vapeur | oui | C | hypothèse : pertes de condensats proportionnelles | dépend de l'endroit des pertes | économie, CO₂, contrôle du montage, condition CEE |
| H49 | T eau d'appoint chaudière avant préchauffage | 18 °C | C | eau adoucie stockée en local, 5 K de plus que le réseau (H41), écart sans source | mesurer sur site | économie, CO₂, contrôle du montage, condition CEE |
| H50 | prix gaz industriel | 64,3 €/MWh PCS HT | B | SDES, prix du gaz et de l'électricité au 1er semestre 2026, publié le 04/12/2026 : moyenne des entreprises, hors TVA | chercher le prix de la tranche de consommation du site (environ 5 850 MWh PCS/an) | économie |
| H51 | prix électricité industrielle | 150 €/MWh | B | SDES, 1er semestre 2026, publié le 04/12/2026 : moyenne des entreprises, hors TVA ; accise et CTA comprises | prendre la tranche du site : 204,9 €/MWh de 0,02 à 0,5 GWh/an, 72,2 au-delà de 150 GWh ; tranches intermédiaires dans le fichier Excel du SDES | économie |
| H52 | prix CEE classique | 8,88 €/MWh cumac | B | moyenne de novembre 2026, lue chez Opéra Énergie qui cite Emmy (prix moyen pondéré) ; une autre lecture l'attribue à C2E Market (comptant). Aucune des deux n'a été ouverte. Le bénéficiaire en touche une partie | prix effectif à négocier avec le délégataire | prime |
| H53 | rapport PCS/PCI gaz naturel | 1,11 | C | valeur conventionnelle | citer la source | économie |
| H54 | facteur CO2 gaz | 0,239 kgCO2e/kWh PCI | B | Base Empreinte ADEME, gaz naturel, France, 2022, amont et combustion, par kWh PCI (lu dans deux documents qui la citent) | ouvrir la fiche officielle sur la Base Empreinte | CO₂ |
| H55 | facteur CO2 électricité | 0,052 kgCO2e/kWh | B | mix moyen France 2024, Base Empreinte ADEME (sources secondaires) | ouvrir la fiche officielle sur la Base Empreinte | CO₂ |
| H56 | production actuelle de l'eau chaude (nettoyage, ECS) | vapeur | C | eau chaude produite aujourd'hui par la vapeur au rendement H31, pertes de distribution négligées (sens prudent) | vérifier sur site : injection directe, échangeur, ballon ? | économie, CO₂, contrôle du montage, condition CEE |
| H57 | modèle de fonctionnement de la PAC | puissance constante | C | un seul point de fonctionnement sur les heures de production ; la fiche IND-UT-137 demande une étude sur 5 à 10 points | étude de dimensionnement avec le fabricant | économie, CO₂, prime, contrôle du montage, condition CEE |
| H59 | T fumées après économiseur | 130 °C | C | économiseur non condensant usuel, au-dessus du point de rosée (environ 57 °C au gaz naturel) | donnée constructeur | contrôle du montage |
| H60 | pincement PAC (condenseur et évaporateur) | 3 K | C | valeur courante de pré-dimensionnement |  | économie, CO₂, prime, contrôle du montage, condition CEE |
| H61 | pincement échangeurs eau/eau | 5 K | C | valeur courante |  | contrôle du montage |
| H62 | rendement exergétique PAC (COP / COP Carnot) | 0,55 | C | ordre de grandeur PAC industrielles ; plage de sensibilité 0,45 à 0,60 (0,50 en bas avant le module 7) | donnée fabricant à 5-10 points ; 0,55 est ambitieux pour une petite machine à faible écart de température ; aucune PAC de 47 kW trouvée à ce régime | économie, CO₂, prime, contrôle du montage, condition CEE |
| H63 | auxiliaires PAC (pompe évaporateur + recirculation condenseur) | 1,5 kW | C | pompes dédiées seulement : évaporateur 12,0 m3/h × 10 mCE / 0,5 = 0,66 kW ; recirculation condenseur 8,1 m3/h × 10 mCE / 0,5 = 0,44 kW ; total 1,1 kW porté à 1,5 par prudence. Pompe existante exclue grâce au découplage (H28) | chiffrer avec débits et pertes de charge | économie, CO₂, prime, condition CEE |
| H64 | PRG du fluide PAC R1234ze(E) | <1 | C | PRG AR5 (connaissance générale) | citer le règlement F-gas ou la fiche fluide | condition CEE |
| H65 | T sortie PAC (finition vapeur ensuite jusqu'à H47) | 45 °C | C | choix de conception v0.4 (50 en v0.3) : garde un COP au-dessus de 5,9 même si la pompe existante H28 est comptée au prorata (à condition que H62 soit au moins 0,52) |  | économie, CO₂, prime, contrôle du montage, condition CEE |
| H66 | source PAC refroidie de 35 à 32 °C | 32 °C | C | choix de conception v0.3 (débit source plus fort) |  | économie, CO₂, prime, contrôle du montage, condition CEE |
| H67 | taux de recirculation boucle condenseur PAC | 2 | C | choix de conception ; en v0.4 (sortie 45 °C) un taux de 2 donne une entrée à 40 °C ; condition j tenue au-dessus de 0,5 |  | condition CEE |
| H68 | T sortie échangeur direct (préchauffage) | 30 °C | C | T boucle condenseur 35 °C (H16) moins pincement 5 K (H61) |  | économie, CO₂, prime, contrôle du montage, condition CEE |
| H69 | puissance plaquée échangeur compresseur | 35 kW | C | taille fixée quand le besoin d'appoint était de 27,7 kW (eau à 10 °C). Avec l'eau à 13 °C, 1,25 (H45) × 25,6 kW avant projet = 32,0 kW : 35 est généreux, et la prime de S2 suit la plaque | dimensionnement fournisseur ; reprendre la taille au plus près de 1,25 × besoin | économie, CO₂, prime, contrôle du montage, condition CEE |
| H74 | usage CEE de la chaleur du compresseur (IND-UT-103) | procede_industriel | C | lecture du projet : l'eau d'appoint alimente la vapeur du procédé ; classée en chauffage ou ECS, la prime passe de 896 à 525 MWh cumac | à confirmer par un délégataire CEE | prime, condition CEE |
| H75 | raccordement de l'évaporateur à la boucle du condenseur | decouple | C | choix de conception du 22/12/2026 : bouteille de découplage et pompe dédiée ; la pompe existante H28 est exclue du COP (lecture) | à confirmer par un délégataire CEE | prime, condition CEE |
| H76 | fluide frigorigène de la PAC | R1234ze(E) | C | choix de conception : PRG très bas (H64) | à confirmer avec le fabricant : la Carrier 61XWH-ZE limite la sortie évaporateur à 25 °C (ici 32) ; la 61XWHHZE accepte 20 à 55 °C mais semble bien trop puissante | condition CEE |

Au registre mais non utilisées ici : H02 (effectif), H35 (pression vapeur), H70 (températures moyennes mensuelles du site (Nantes)), H71 (écart entre la T moyenne des heures de production (5 h - 21 h) et la moyenne journalière), H72 (approche air → condensation (aéroréfrigérant + boucle + condenseur)), H73 (T de condensation minimale admissible en HP flottante).
