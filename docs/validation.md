# Validation — points vérifiés et points ouverts (mise à jour du 23/12/2026, cas v0.6)

## Vérifié sur un texte officiel
| Point | Source | Résultat |
|---|---|---|
| IND-UT-137 : formule | PDF ministère vA84-3 (à compter du 25/05/2026), §5 | kWh cumac = 10,986 × (Q − E_élec) |
| IND-UT-137 : archivage des mesures | même PDF, §3 | **6 ans** à compter de l'achèvement |
| IND-UT-137 : COP minimal | même PDF, tableau | 5,9 pour ΔT ≤ 30 K (sortie condenseur ≤ 100 °C) |
| IND-UT-103 : forfaits et plafond | PDF ministère vA17-2 | P limitée dans tous les cas à la P électrique nominale du compresseur |
| IND-UT-139 : archivage | PDF ministère vA73-2 | **9 ans**. C'est probablement l'origine de la confusion 6 ans / 9 ans : ce sont deux fiches différentes |
| IND-UT-137 : condition II.3 j | même PDF, §3 II.3 j | entrée condenseur côté besoin **en permanence** > moyenne des T de chaleur fatale. Respectée en v0.4 (40 °C > 35 °C) |
| IND-UT-137 : auxiliaires | même PDF, §3 | préexistants ou non, inclus dans E_élec |
| IND-UT-137 : montage série | même PDF, §3 | Q = sortie de la dernière PAC |

## Abrogations (texte republié par AIDA/INERIS, Légifrance non accessible depuis cet environnement)
- IND-UT-117 et IND-BA-112 : arrêté du 27/06/2025, NOR ECOR2517481A, JO du 08/07/2025, effet au 01/08/2025
- IND-UT-104 (avec 105, 118 et 130) : arrêté du 26/10/2026, NOR ECOR2621263A, JO n° 252 du 28/10/2026, effet au 29/10/2026

## Règles de calcul figées (v0.2, toujours valables en v0.3)
- **P_cee pour IND-UT-103** = min(P_échangeur plaquée, P_compresseur nominale). Si P_échangeur > P_compresseur : plafonnement et alerte « attestation partie A non conforme ». Ici min(35, 75) = 35 kW → 25 600 × 35 = **896 MWh cumac**.
  - Les 1 280 MWhc de l'audit précédent correspondaient à l'échangeur de 50 kW de la v0.1, abandonné en v0.2 car surdimensionné par rapport au besoin (27,9 kW en v0.2 ; en v0.4, 27,7 kW avant S1 et 25,3 kW après S1 ; en v0.6, 25,6 puis 23,6 kW).
  - Les 75 kW sont un **plafond**, pas la valeur à utiliser.
  - Dimensionnement de l'échangeur : 1,25 × besoin moyen [H45].
- **Condition j d'IND-UT-137** : vérifiée par le code (t_entree_condenseur_min_c > t_moyenne_chaleur_fatale_c).
- **Seuil de COP pour IND-UT-137** : ΔT = T sortie condenseur (côté besoin) − T sortie évaporateur (côté source). Pour ΔT ≤ 30 K, le seuil reste 5,9.
  - Abaisser la sortie de 60 à 55 °C, avec une source à 30 °C, fait passer ΔT de 30 à 25 K **sans changer le seuil**. Cela ne fait que relever le COP réel.
- **Statut des fiches** : voir `fiches/registre_fiches.csv`. Une fiche `abrogee` déclenche un refus du calcul CEE, mais le gain énergétique reste calculé.

## Ouvert
- Lecture de la condition j (référence 35 °C ou moyenne 32,5 °C de la boucle 35/30 °C) et validité d'une boucle de recirculation → délégataire CEE
- Rendement de la PAC : minimum 0,430 si la pompe existante est exclue, 0,517 si elle est comptée au prorata, base 0,55 (COP compresseur de 9,3 à confirmer) → données fabricant à 5 à 10 points de fonctionnement
- Auxiliaires réels de la PAC (1,5 kW supposés ; il reste 1,40 kW avant de passer sous le COP minimal de 5,9)
- Pompe existante de la boucle du condenseur : découplage hydraulique et pompe dédiée retenus le 22/12/2026, donc pompe existante non comptée. Un délégataire doit confirmer cette lecture. Comptée au prorata du débit, elle ramène le COP à 6,15 : PAC toujours éligible en v0.4 (sortie à 45 °C). Comptée en entier : 3,08, inéligible
- Usage « procédé » pour IND-UT-103 (sinon 525 MWhc au lieu de 896)
- Coût de la condensation fixe si le site réel est en HP flottante
- Gain de rendement de l'économiseur (+4 points), enthalpies de vapeur, facteurs CO₂, prix → sources datées
- Investissements : non chiffrés pour la laiterie, faute de devis ; l'utilisateur peut saisir les siens (module 8)
