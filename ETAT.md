# État du projet

À lire en premier, au début de chaque étape. **Ce fichier est un résumé, pas une preuve** : lire un fichier avant de le modifier, et vérifier tout ce qui touche aux CEE sur la source officielle. Les chiffres clés et le statut des fiches écrits ici sont comparés au calcul par `tests/test_textes.py`.

Mis à jour le 24/12/2026. Cas v0.6. `main` contient les modules 1 à 8, l'interface Streamlit (en ligne : https://chaleur-fatale-cee.streamlit.app) et le rapport PDF court.

## 1. Objectif
Outil open source de pré-diagnostic : à partir d'un fichier décrivant un site industriel, il calcule la chaleur fatale récupérable, le gaz évité, les euros, le CO₂ et les primes CEE, avec la formule et les hypothèses de chaque chiffre.

- **La valeur du projet est l'outil** (cadrage de Mehdi, 23/12/2026). La laiterie sert de test et de démonstration pour l'entretien. Rapport, page de présentation et textes parlent d'abord de l'outil : ce qu'on y entre, ce qui en sort, ses contrôles, son domaine, sa vérification.
- Projet personnel de Mehdi, réalisé avec Claude. Il n'a pas à suivre chaque formule pendant le développement : une revue complète, ensemble et à son rythme, est prévue à la fin, avant toute présentation du projet (partie 11).
- Cas d'étude **fictif** : Laiterie du Val, près de Nantes. Toujours l'écrire. Aucun gain inventé, limites affichées.
- Outils gratuits seulement. Périmètre réduit : agroalimentaire d'abord ; stockage (IND-UT-139) et data center en extension facultative.
- L'outil **vérifie** un montage choisi par l'ingénieur, il ne l'invente pas.

**Vocabulaire.** Chaleur fatale : chaleur rejetée par le site sans être utilisée. COP : chaleur produite divisée par l'électricité consommée. kWh cumac : énergie économisée, cumulée et actualisée sur la durée de vie de la fiche ; la prime vaut MWh cumac × prix. Délégataire : entreprise qui monte le dossier CEE et verse la prime. PNCEE : service de l'État qui contrôle. Hxx : numéro d'une hypothèse du registre. S1, S2, S3 : les trois solutions.

**Accès.** Dépôt `midou3847/chaleur-fatale-cee`, public (constaté le 24/12/2026). Tout doit être envoyé sur GitHub avant la fin d'un fil : le suivant repart d'une copie neuve.

## 2. Résultat actuel (cas v0.6)
| Solution | Montage | Économie | Prime (une fois) | Fiche |
|---|---|---|---|---|
| S1 | condenseur du groupe froid (35 °C) : échangeur direct 13 → 30 °C, puis PAC 30 → 45 °C, finition vapeur à 60 °C | 26 463 €/an | 14 605 € | IND-UT-137, sous réserve |
| S2 | huile du compresseur d'air (65 °C) → eau d'appoint de la chaudière, 18 → 55 °C | 7 101 €/an | 7 956 € | IND-UT-103, sous réserve |
| S3 | économiseur sur les fumées de la chaudière, 220 → 130 °C | 14 744 €/an | 0 € | IND-UT-104, abrogée : test de refus |
| **Total** | gaz évité 727,9 MWh PCI/an | **48 309 €/an** | **22 562 €** | CO₂ évité : **172,7 t/an** |

Fourchette 33 000 à 64 000 €/an si les erreurs se compensent en partie ; 17 000 € si toutes jouent contre, et la prime IND-UT-137 tombe alors aussi. Investissement non chiffré : aucun temps de retour, seulement un CAPEX cible (module 8).

## 3. Architecture
Le calcul suit l'ordre des modules. Un seul point d'entrée : `dossier.etudier(site.yaml)`.

| Module (`src/chaleurfatale/`) | Rôle |
|---|---|
| 1. `site.py`, `registre.py` | lit `site.yaml` et `hypotheses.csv` ; refuse unité, renvoi Hxx, valeur divergente ou incohérence physique |
| 2. `inventaire.py`, `thermo/eau.py` | puissances et énergies des sources et des besoins, état initial de la chaudière |
| 3. `appariement.py`, `thermo/pac.py` | criblage ; calcul et contrôles des montages, appliqués dans l'ordre S1, S2, S3 |
| 4. `cee/fiches.py`, `cee/moteur.py` | fiche applicable à la date du projet, conditions avec marges, kWh cumac, non-cumul |
| 5. `economie.py` | gaz évité sur ce qui reste après la solution précédente, électricité, euros, CO₂, primes |
| 6. `trace.py`, `note.py` | formule et hypothèses de chaque chiffre ; écrit `note_de_calcul.md` |
| 7. `sensibilite.py` | fait varier chaque hypothèse dans sa plage ; classement, fourchette, cas extrêmes, seuils, couples |
| 8. `investissement.py` | temps de retour brut, avec prime et, au total, sans la prime de la PAC, à partir de coûts saisis (onglet Investissement ou `--couts`) ; CAPEX cible à 3, 4 et 5 ans. Échangeur direct et PAC de S1 séparés |
| `__main__.py` | ligne de commande |
| `autre_site.py` | étudie un autre site saisi dans l'interface : montage du cas livré, réglages déduits par `REGLES`, toujours la variante valable au plus grand gain annuel (complète, sans PAC, une partie de l'eau, ou sans une solution), avec la raison et la prime abandonnée |
| `interface.py`, lancé par `app.py` | interface Streamlit : appelle `etudier`, `analyser`, `varier`, `rentabilite` et `rediger`, sans aucun calcul propre ; second écran « Un autre site » avec `etudier_autre` |

| Dossier | Contenu |
|---|---|
| `cas/laiterie_du_val/` | `site.yaml` (données et conception), `hypotheses.csv` (registre), `plages.csv` (sensibilité), `climat_mensuel.csv`, `note_de_calcul.md` (écrite par l'outil, ne pas modifier à la main) |
| `fiches/` | une fiche CEE par fichier YAML ; `registre_fiches.csv` est un index pour le lecteur, l'outil lit les YAML |
| `reference/` | calcul écrit à part, sans le moteur, que les tests comparent au moteur ; `CAS_ACTUEL` y porte les valeurs de la v0.6. `arbitrage_hp_flottante.py` : coût de la condensation fixe |
| `rapport/` | `rapport_outil.py` écrit `rapport_outil.pdf` (3 pages, pour un recruteur) : l'outil d'abord, la laiterie en démonstration ; chiffres du moteur, phrases propres à ce cas ; `--auteur "Nom"` change le nom affiché |
| `presentation/` | page de présentation pour un recruteur, publiée à https://claude.ai/artifact/KNjPKbjM96eeS8oueKm5D9 (privée). `donnees.py` écrit `donnees.js` à partir du moteur ; `page.js` en tire les graphiques et les trois réglages ; `index.html` porte les textes, `style.css` la mise en forme. `tests/test_presentation.py` compare `donnees.js` et les principaux chiffres des textes au calcul |
| `requirements.txt` | versions installées par l'hébergeur de l'appli (Streamlit Community Cloud, Python 3.12) ; `app.py` lit le paquet dans `src/` |
| `docs/` | notes par version (v0.3 à v0.6 : la plus récente fait foi), conception v0.4 (document d'époque), `validation.md` |
| `tests/` | un fichier par module, plus `test_reference_v03.py`, `test_arbitrage_hp.py`, `test_rapport.py` et `test_textes.py` |

Commandes :
```
pip install -e .[dev]
python -m chaleurfatale cas/laiterie_du_val/site.yaml --note cas/laiterie_du_val/note_de_calcul.md
python rapport/rapport_outil.py   # rapport PDF court
python presentation/donnees.py       # chiffres de la page de présentation
streamlit run app.py                 # interface, dans le navigateur
pytest -q tests/test_economie.py     # pendant le développement : la partie modifiée
pytest -q                            # avant chaque fusion : tout, environ 30 s
```
Un test échoue si la note ou le rapport PDF du dépôt n'a pas été régénéré après un changement. GitHub Actions relance tout à chaque envoi.

## 4. Fait et testé
- Modules 1 à 7, cas v0.6 et interface Streamlit : fusionnés dans `main` avec l'accord de Mehdi (le 23/12/2026 pour le module 7, la v0.6 et l'interface Streamlit).
- Le cas v0.3 avec le module 1, puis chaque module de 3 à 7, ont été relus par un agent indépendant qui refait les calculs avec son propre code. Rapports : dossier `verification/` des fichiers du projet Claude, hors du dépôt. Dernière relecture le 23/12/2026 sur le commit 832be28 : écart nul, trois textes périmés, corrigés depuis. Interface et saisie d'un autre site : quatre relectures le 23/12/2026, la dernière sur le commit 63716ce : écarts d'arrondi seulement, défauts du choix du montage corrigés depuis. Ces dernières corrections n'ont pas été relues par l'agent, mais comparées à son calcul séparé sur 12 189 sites au hasard, après y avoir ajouté la limite du débit total de la boucle : le montage gardé est toujours celui au plus grand gain.
- Interface Streamlit : neuf curseurs (H50, H51, H52, H33, H40, H41, H62, H65, H69), et saisie d'un autre site (demande de Mehdi du 23/12/2026 : un recruteur doit pouvoir essayer ses données). Avec les données de la laiterie, `etudier_autre` redonne le cas livré, sauf la prime de S2, car l'échangeur est taillé à 1,25 x besoin (29,5 kW au lieu de 35). En ligne depuis le 24/12/2026 : https://chaleur-fatale-cee.streamlit.app, sur Streamlit Community Cloud, compte de Mehdi, Python 3.12, branche `main` : toute fusion met l'appli à jour. L'hébergeur recharge alors le code sans redémarrer : `CHARGEMENT` (`interface.py`) force un nouveau calcul, sinon l'appli tombe en erreur (arrivé le 24/12/2026, testé depuis). En cas d'erreur après une fusion : « Reboot » sur share.streamlit.io.
- Contrôle du débit total de la boucle du groupe froid, dans le moteur (`appariement.py`, bilan) : échangeurs et évaporateurs en parallèle ne peuvent pas prendre plus d'eau que la boucle n'en fait circuler, sinon rien n'est chiffré. Il vaut aussi pour un site décrit dans un fichier. Laiterie : 14,7 m3/h pour 96,3, aucun chiffre changé. L'écran « Un autre site » donne les mêmes résultats qu'avant sur 600 sites tirés au hasard. Relu par l'agent indépendant le 23/12/2026 (commit 04d041c) : mêmes verdicts que son calcul séparé sur 2 000 sites ; petits défauts corrigés ensuite, sans nouvelle relecture (COP sous 1 désormais refusé, groupe froid à puissance nulle refusé sans plantage, messages plus précis).
- Rapport PDF court : première version, centrée sur la laiterie, fusionnée avec l'accord de Mehdi le 23/12/2026. Version centrée sur l'outil : fusionnée avec son accord le même jour. Les deux versions ont été relues par l'agent indépendant le 23/12/2026 : aucun chiffre faux ; phrases inexactes ou trop larges corrigées ensuite, sans nouvelle relecture. `verifier_le_cas` refuse d'écrire si une phrase deviendrait fausse. Restent écrits à la main dans le rapport : nombre de tests, 12 189 sites et 0,11 %, sources, tableau « Pour quels sites ».
- Temps de retour (module 8), 24/12/2026 : champs vides par défaut dans l'onglet Investissement et fichier `docs/couts_modele.yaml` pour la ligne de commande. Aucun autre chiffre du cas ne change. Relu par l'agent indépendant le 24/12/2026 (commit d003995, rapport `verification/module8/`) : aucun écart sur 444 combinaisons de coûts ; lecture du fichier de coûts et phrases corrigées ensuite, sans nouvelle relecture. L'économie de la PAC est celle de son étage (10 470 €/an) ; retirer la PAC du projet ferait perdre 9 579 €/an, car S2 et S3 économiseraient plus.
- Page de présentation : refaite le 24/12/2026 à la demande de Mehdi, pour un lecteur qui ne connaît ni les CEE ni le cas : outil, problème, CEE, étapes, laiterie, hypothèses, limites. Mise en page sobre, sans couleurs de température ; un graphique seulement s'il aide à comprendre. Le bouton « Essayer l'outil » mène à l'appli en ligne ; trois réglages restent dans la page (125 combinaisons calculées d'avance par le moteur). Écrits à la main sans test : 27 données, 300 tests, 12 189 sites et 0,11 %, sources, potentiel de 109,5 TWh, description des CEE, caractéristiques du site, calcul de la prime (14 605 €), plages affichées des cinq données sensibles, captures. Le comparatif du groupe froid (`reference/arbitrage_hp_flottante.py`) et les budgets maximaux à 3, 4 et 5 ans sont testés. La capture montre la laiterie, pas la brasserie, pour ne pas mêler deux sites. Page, rapport et appli relus par l'agent indépendant le 24/12/2026 (commit 5c91326, rapport `verification/page_pr8/`) : aucun écart de calcul ; phrases corrigées ensuite, sans nouvelle relecture.
- Ce que les tests ne voient pas : la mise en page du rapport PDF et de l'interface et le comportement des champs dans un vrai navigateur ; une plage de `plages.csv` changée par erreur puis suivie d'une note régénérée ; les chiffres écrits à la main dans les anciennes notes ; les combinaisons de trois incertitudes ; l'installation par `pip install -e .` hors GitHub Actions.

## 5. Décisions et raisons
| Décision | Raison |
|---|---|
| PAC de 30 à 45 °C, finition à la vapeur [H65] | à 50 °C, la prime tombait dès que la pompe existante était comptée au prorata |
| Échangeur direct avant la PAC [H68] | les premiers degrés sont gratuits, sans électricité |
| Recirculation au condenseur, taux 2 [H67] | condition II.3 j : l'eau doit entrer au condenseur plus chaude que la source (40 °C > 35 °C) |
| Bouteille de découplage et pompe dédiée [H75] | la fiche compte les pompes préexistantes ; en entier, le COP tombe à 3,08 pour 5,9 exigé |
| Usage « procédé » pour IND-UT-103 [H74] | l'eau d'appoint alimente la vapeur du procédé ; en « chauffage ou ECS », 525 MWh cumac au lieu de 896 |
| IND-UT-104 gardée | montre que l'outil refuse une fiche abrogée ; le gain d'énergie reste compté, sans prime |
| Boucle du condenseur à 35 °C fixe [H16] | choix du cas ; en haute pression (HP) flottante, tout l'intérêt de S1 est à revoir (partie 8) |
| Eau de réseau à 13 °C au lieu de 10 [H41], donc appoint à 18 °C au lieu de 15 [H49] | 13 °C décidé par Mehdi le 23/12/2026 : l'air fait 12,7 °C en moyenne à Nantes. L'appoint garde son écart de 5 K avec le réseau. Économie réduite de 3 191 €/an |
| Plages classées « incertitude » ou « choix » | seules les incertitudes entrent dans la fourchette ; un choix se décide |
| Aucun coût proposé, champs vides par défaut (accord de Mehdi, 24/12/2026) | aucun coût fiable trouvé à cette échelle ; le coefficient 1,5 à 2,5 sur le matériel n'a pas de source. L'outil et la page donnent à la place un CAPEX cible, avec et sans prime ; le budget maximal de la page est la valeur avec prime (demande de Mehdi, 24/12/2026) |
| Échangeur direct et PAC de S1 séparés, prime de S1 attribuée à la PAC | ensemble, l'échangeur cacherait la faiblesse de la PAC ; IND-UT-137 ne porte que sur elle |
| CAPEX calculé seulement si les trois briques sont remplies (0 accepté), total seulement si tous les postes le sont | un prix de matériel n'est pas un coût installé ; un total partiel serait trompeur |
| Entretien déduit de l'économie, et signalé s'il manque | sinon le temps de retour est trop favorable |
| Curseurs limités aux plages de `plages.csv`, hypothèses liées déplacées du même pas (`sensibilite.varier`) | sans suivi, le montage deviendrait incohérent |
| Fourchette de l'interface : toujours celle du cas de base | les plages et leurs suivis sont écrits autour de ces valeurs |
| Une valeur essayée passe en niveau C, « sans source », dans la note d'une variante | la source d'origine ne la justifie plus |
| Autre site : aucune fourchette, exemple de départ fictif (brasserie) | les plages sont propres à chaque site ; rien ne doit passer pour un cas réel |
| Une erreur sur S3 bloque aussi S1 et S2 (cas livré). Pour un site saisi, l'outil garde la meilleure variante qui tient, avec la raison | l'outil ne chiffre pas un ensemble incohérent |

## 6. Hypothèses et fiabilité
Le registre complet est `hypotheses.csv` : valeur, unité, niveau, source, action. Niveau A : texte officiel ou table de référence. B : source publiée. C : hypothèse d'ingénieur. **39 hypothèses entrent dans les totaux : 3 A, 5 B, 31 C.**

| Hypothèse | Valeur | Niveau | Fragilité |
|---|---|---|---|
| H50 prix du gaz | 64,3 €/MWh PCS | B | premier effet, ±10 423 €/an ; moyenne nationale SDES, pas la tranche du site |
| H33 charge de la chaudière | 0,50 | C | ±7 124 €/an ; aucune source |
| H40 eau de nettoyage | 40 m³/j | C | ±5 700 €/an environ ; aucun ratio par tonne produite |
| H62 rendement de Carnot de la PAC | 0,55 | C | prime perdue sous 0,430 ; aucune PAC de 47 kW trouvée à ce régime |
| H16 boucle à 35 °C | 35 °C | C | marge nulle sur le pincement de l'échangeur direct, avec H61 et H68 |
| H69 échangeur du compresseur | 35 kW | C | généreux : la règle de 1,25 donne 29,5 à 32 kW, et la prime suit la plaque |
| H41, H49 températures d'eau | 13 et 18 °C | C | bornes et écart de 5 K sans source |
| H51 prix de l'électricité | 150 €/MWh | B | moyenne nationale SDES, 1er semestre 2026 |
| H52 prix des CEE | 8,88 €/MWh cumac | B | attribué à Emmy par une source, à C2E Market par une autre ; ni l'une ni l'autre ouverte |
| H54, H55 facteurs CO₂ | 0,239 et 0,052 kg/kWh | B | Base Empreinte lue dans des documents qui la citent |

## 7. Fiches CEE
Projet supposé engagé le 01/03/2027. PDF de 137 et 103 relus le 23/12/2026 ; pour les autres, la date de lecture est dans le YAML. Catalogue du ministère mis à jour le 14/12/2026, sans version plus récente de 137 ni de 103.

| Fiche | Version, date | Statut | Usage | Source officielle |
|---|---|---|---|---|
| IND-UT-137, PAC sur chaleur fatale | A84-3, au 25/05/2026 ; engagement avant le 01/01/2031 | en vigueur | S1 : 10,986 × (Q − E élec), COP ≥ 5,9, 14 ans | [PDF du ministère](https://www.ecologie.gouv.fr/sites/default/files/documents/IND-UT-137%20vA84-3%20%C3%A0%20compter%20du%2025-05-2026.pdf) |
| IND-UT-103, compresseur d'air | A17-2, date absente du texte ; partie A au 01/07/2026 | en vigueur | S2 : 25 600 × min(35 ; 75) kW, 13 ans | [PDF du ministère](https://www.ecologie.gouv.fr/sites/default/files/documents/IND-UT-103%20vA17-2.pdf) |
| IND-UT-139, stockage | A73-2, au 01/11/2025 ; engagement avant le 01/09/2030 | en vigueur | extension, non calculée | [PDF du ministère](https://www.ecologie.gouv.fr/sites/default/files/documents/IND-UT-139%20vA73-2%20%C3%A0%20compter%20du%2001-11-2025_0.pdf) |
| IND-UT-104, économiseur | A14-1 | **abrogée** au 29/10/2026 (arrêté du 26/10/2026, NOR ECOR2621263A) | test de refus | [PDF du ministère](https://www.ecologie.gouv.fr/sites/default/files/documents/IND-UT-104%20vA14-1.pdf), liste des 27 fiches sur [AIDA](https://aida.ineris.fr/node/46686) |
| IND-UT-117, groupe froid | A35-4, à vérifier | **abrogée** au 01/08/2025 (arrêté du 27/06/2025) | test de refus | [AIDA](https://aida.ineris.fr/reglementation/arrete-270625-modifiant-larrete-22-decembre-2014-definissant-operations), pas de PDF du ministère |

- Catalogue à consulter avant tout changement : [opérations standardisées](https://www.ecologie.gouv.fr/politiques-publiques/operations-standardisees-deconomies-denergie). Il peut tarder à retirer une fiche abrogée : vérifier aussi le Journal officiel.
- Légifrance n'est pas accessible depuis les sessions de Claude : les deux arrêtés n'ont pas été lus à la source.
- **Lectures à faire confirmer par un délégataire ou l'administration** : la recirculation suffit-elle pour la condition II.3 j ? Le découplage exclut-il la pompe existante ? Au prorata, il resterait 4 % de marge sur le COP (6,15) ; en entier, la prime est perdue. L'usage « procédé » est-il admis pour l'eau d'appoint ?

## 8. Problèmes ouverts
1. **HP flottante** : si le site réel baisse sa condensation par temps froid, garder 38 °C coûte environ 21 k€/an en production, 37 toute l'année. L'arbitrage est neutre : +1,4 k€/an pour le montage hybride (de -0,9 à +4,0), point mort à 158 €/MWh d'électricité.
2. **PAC** : COP de 9,3 au compresseur sans donnée de fabricant ; la Carrier 61XWH-ZE limite la sortie d'évaporateur à 25 °C, contre 32 ici.
3. **Ballon** d'environ 20 m³ nécessaire à S1 : prix, pertes et légionelles non traités.
4. **Investissements** : aucun devis pour la laiterie, donc aucun temps de retour ; les champs existent (module 8). Les bornes bas et haut ne portent que sur les coûts, pas sur l'incertitude de l'économie. Tranche de prix du gaz et de l'électricité du site non trouvée.
5. **Taille de l'échangeur S2** (35 kW) à reprendre ou à justifier : décision de Mehdi.
6. Mails à l'ATEE ou au PNCEE et à un fabricant de PAC : **à la fin du projet, à la demande de Mehdi. Ne pas relancer avant.**
7. **Autre site, limites connues** : S3 est gardée même pour un gain infime ; le mode horaire suit des paliers (24 h un jour par semaine compte comme un 3x8h) ; les seuils des alertes de saisie sont des ordres de grandeur sans source (rendement déduit des fumées à +0,03 ou -0,15 près, EER à 75 % de Carnot, COP de 12). Le contrôle du débit total de la boucle prend l'échangeur au mieux (eau rendue à l'entrée + pincement) et des débits moyens : un vrai échangeur en demande plus, et les pointes ne sont pas vues. Le débit en circulation est déduit de la puissance moyenne et de l'écart aller/retour : sur un site réel, le mesurer.

## 9. Pièges déjà rencontrés
- **Streamlit** : un volet se replie en cours de saisie si le nombre d'éléments affichés avant lui change ; grouper ces éléments dans un `st.container()`. Pour remettre un champ à sa valeur de départ, l'écrire dans `session_state`. L'effacer laisse l'ancienne position dans le navigateur, et les tests ne le voient pas.
- **Gains non additifs** : chaque solution s'applique à ce qui reste. S2 placée avant S1 surestimait le total ; l'ordre est contrôlé au chargement.
- **PCI et PCS** : gaz évité en PCI, prix en PCS. Facteur 1,11 [H53].
- **Prime de S2** : le forfait suit la puissance plaquée, plafonnée à celle du compresseur. Grossir l'échangeur gonfle la prime sans économie réelle.
- **Changer une donnée** touche `site.yaml`, `hypotheses.csv` (la valeur et les textes), `plages.csv` (base, bornes, suivis, motifs), `CAS_ACTUEL` dans `reference/`, `meta.points_fragiles`, une nouvelle note dans `docs/`, la version du cas, la note et le rapport PDF régénérés (relire ses phrases), la page de présentation (`python presentation/donnees.py`, textes et captures, puis la republier) et ce fichier. Le passage à 13 °C avait laissé trois textes périmés.
- **Hypothèses liées** : faire varier H16 sans H68, ou un débit sans sa pompe, donne un faux échec. Écrire les suivis dans `plages.csv`.
- **Cas extrême** : le recalculer. Additionner les écarts est faux, car ils se multiplient.
- **Fourchette** : ne jamais la présenter comme un minimum. HP flottante et lectures de fiches n'y sont pas.
- **Prix des primes** : la valeur affichée est avant la part gardée par le délégataire.
- **Date du projet** : elle choisit la version des fiches. La changer peut faire perdre ou revenir une prime.
- **Virgule dans un CSV** : mettre le texte entre guillemets et écrire les nombres avec un point.
- **Valeurs aussi écrites dans le code** (H09, H27, H45) : l'outil refuse un registre qui diverge.
- **Tests trop dépendants de la note** : la comparaison avec la note du dépôt ne voit plus rien une fois la note régénérée. Tester aussi les valeurs directement.
- **Sources lues par un résumé d'outil** : une valeur exacte peut porter une mauvaise source (cas de H52).

## 10. Méthode de travail
- Un fil par étape. Il commence par ce fichier, puis les fichiers concernés, et cherche tous les endroits touchés par un changement.
- Une branche par étape. **Rien n'est fusionné dans `main` sans l'accord de Mehdi.**
- Pendant le développement, tests de la partie modifiée avec une sortie courte, mais le message complet de tout échec. Suite complète avant chaque fusion, sans exception.
- Vérificateur indépendant aux jalons et dès qu'un calcul, une hypothèse ou une fiche CEE change. Il ne reçoit pas les conclusions déjà tirées.
- Aucun test supprimé ni affaibli. Si une valeur attendue change avec une donnée, le dire et garder l'ancien cas testé quand c'est possible.
- Comptes rendus courts et simples : le résultat, ce qui change, ce que Mehdi doit décider. Le détail va dans les fichiers.
- À la fin de l'étape : écrire ici les décisions prises, envoyer la branche, puis prévenir Mehdi qu'un nouveau fil peut s'ouvrir.

## 11. Prochaine étape
**Pause levée par Mehdi le 23/12/2026 : il demande de tout finaliser.**

1. Contrôle du débit total de la boucle du groupe froid et page de présentation : faits.
2. **Revue finale avec Mehdi, à son rythme, avant de présenter ou de publier** : reprendre chaque module, chaque formule et chaque hypothèse importante jusqu'à ce qu'il puisse les expliquer seul. Étape obligatoire, à ne pas sauter.
3. **Avant tout envoi du rapport PDF ou de la page de présentation** : remplacer « Rapport X », mention provisoire voulue par Mehdi, par son nom complet (`--auteur "Nom"`), et adapter la valeur par défaut `PROVISOIRE`, `tests/test_rapport.py`, le PDF du dépôt et la page de présentation.
4. Mise en ligne de l'interface : faite le 24/12/2026, à la demande de Mehdi.
