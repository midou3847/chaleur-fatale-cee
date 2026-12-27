# chaleur-fatale-cee

Outil de pré-diagnostic de la chaleur fatale d'un site industriel et des certificats d'économies d'énergie (CEE) associés.

> Outil de récupération de chaleur fatale fait par Bensalah Mehdi. En construction, cas d'étude **fictif** (Laiterie du Val).

## Principe
Un site est décrit dans un fichier YAML (sources de chaleur fatale, besoins, horaires). Le moteur :
1. contrôle les données et le registre d'hypothèses ;
2. fait l'inventaire des sources et des besoins ;
3. teste la compatibilité de température et de simultanéité de chaque couple ;
4. applique les fiches CEE **en vigueur à la date du projet** (version, conditions, formule) et refuse les fiches abrogées ;
5. calcule le gaz évité dans l'ordre (non-additivité), les euros, le CO₂ et les primes ;
6. trace chaque chiffre (formule, entrées, hypothèses).

## Limite assumée
Le moteur **vérifie** une architecture, il ne l'**invente** pas : le choix du montage (par exemple une boucle de recirculation pour respecter la condition II.3 j d'IND-UT-137) reste une décision d'ingénieur.

## Avancement
| Module | Rôle | État |
|---|---|---|
| 1. `site.py`, `registre.py` | lire le site, contrôler unités, renvois Hxx et cohérence physique | fait |
| 2. `inventaire.py` | puissances et énergies des sources et des besoins, état initial de la chaudière | fait |
| 3. `appariement.py` | criblage source/besoin ; vérification des montages saisis, appliqués dans l'ordre | fait |
| 4. `cee/` | fiche applicable à la date du projet, conditions avec marges, kWh cumac, non-cumul | fait |
| 5. `economie.py` | gaz évité dans l'ordre, électricité ajoutée, euros, CO₂, primes (sans investissement) | fait |
| 6. `trace.py`, `note.py` | formule, entrées et hypothèses de chaque chiffre ; note de calcul écrite automatiquement | fait |
| 7. `sensibilite.py` | chaque hypothèse varie dans une plage écrite : classement par effet, fourchette, seuils et couples qui font perdre une prime | fait |
| 8. `investissement.py` | temps de retour brut et avec prime, à partir de coûts saisis par l'utilisateur ; CAPEX cible à 3, 4 et 5 ans | fait |
| `interface.py`, `app.py` | interface Streamlit : affiche, laisse essayer des valeurs, donne la note à télécharger | fait |
| `autre_site.py` | étudie un autre site à partir de ses données principales, avec le montage du cas livré réglé par des règles simples | fait |

## Format d'entrée
Chaque grandeur du site s'écrit `{v: valeur, u: unité, h: renvoi au registre}`, par exemple
`P_froid: {v: 600, u: kW, h: H11}`. Le chargement refuse le fichier, en listant tous les problèmes, si un champ est inconnu,
si une unité n'est pas celle attendue (aucune conversion silencieuse), si un renvoi Hxx manque au registre,
si la valeur du site ne correspond plus à celle du registre, ou si une valeur est physiquement incohérente.

## Arborescence
```
fiches/      fiches CEE versionnées (YAML) et registre
cas/         cas d'étude : site.yaml, hypotheses.csv, plages.csv et note_de_calcul.md (écrite par l'outil)
src/         moteur (bibliothèque Python) et interface
app.py       lance l'interface
rapport/     rapport PDF court sur l'outil et le script qui l'écrit
presentation/ page de présentation (HTML, CSS, JS) ; donnees.py écrit ses chiffres à partir du moteur
reference/   script de référence, résultats à retrouver
tests/       tests pytest
docs/        notes de conception par version, validation
```

## Essayer
```
pip install -e .
python -m chaleurfatale cas/laiterie_du_val/site.yaml
```
Chaque ligne affiche le chiffre, sa formule avec les valeurs et les hypothèses dont il dépend, par exemple :
```
E condenseur groupe_froid = (560.0 x 3712 + 280.0 x 5048) / 1000 = 3492 MWh/an  [H04 H05 H06 H07 H11 H12 H15 H18]
```

Pour écrire la [note de calcul](cas/laiterie_du_val/note_de_calcul.md) complète :
```
python -m chaleurfatale cas/laiterie_du_val/site.yaml --note cas/laiterie_du_val/note_de_calcul.md
```

`meta.points_fragiles`, dans le site, liste ce que l'ingénieur veut faire lire en première page avant les chiffres,
avec ses renvois [Hxx].

`meta.plages` nomme le fichier des valeurs basses et hautes (`plages.csv`) ; la note contient alors l'analyse de sensibilité.

## Temps de retour
L'outil ne propose aucun coût. Copiez [docs/couts_modele.yaml](docs/couts_modele.yaml), remplissez-le avec vos devis, puis :
```
python -m chaleurfatale cas/laiterie_du_val/site.yaml --couts mes_couts.yaml
```
Chaque poste a trois briques (matériel, réseaux et génie civil, ingénierie), en valeurs basse, médiane et haute, et un entretien annuel.
Sans coût saisi, l'outil affiche « N/A — renseigner un CAPEX pour calculer le TRB » et donne seulement le CAPEX cible, c'est-à-dire
le coût à ne pas dépasser pour un retour en 3, 4 ou 5 ans. L'interface a les mêmes champs, dans l'onglet Investissement.

## Interface
En ligne : https://chaleur-fatale-cee.streamlit.app (hébergement gratuit : après une période sans visite, un bouton la réveille). En local :
```
pip install -e .[interface]
streamlit run app.py
```
La page montre le résultat, l'investissement, les points fragiles, la fourchette, les conditions CEE, les hypothèses et les calculs. Neuf curseurs changent une
valeur dans sa plage plausible ; tout est recalculé par le moteur, puis la note se télécharge. L'interface ne fait aucun calcul elle-même.

Un second écran, « Un autre site », part de vos propres données : horaires, chaudière, eau chaude, groupe froid, compresseur d'air, prix.
Le montage du cas livré est alors réglé par des règles simples, affichées à l'écran, et l'outil garde la meilleure
variante qui tient : sans PAC, avec une partie de l'eau, ou sans une solution, avec la raison (`autre_site.py`). C'est un premier tri, avec les limites de format du moteur : gaz naturel, eau chaude produite par la vapeur, besoins en production.

## Rapport court
Le [rapport PDF](rapport/rapport_outil.pdf) présente l'outil en 3 pages, avec la laiterie comme démonstration. Ses chiffres viennent du moteur ; ses phrases sont écrites pour ce cas seulement.
```
pip install -e .[rapport]
python rapport/rapport_outil.py
```
Police : Fira Sans, licence OFL (`rapport/polices/`).

## Lancer les tests
```
pip install -e .[dev]
pytest
```
