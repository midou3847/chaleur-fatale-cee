# chaleur-fatale-cee

Outil de pré-diagnostic de la chaleur fatale d'un site industriel et des certificats d'économies d'énergie (CEE) associés.

> En construction. Projet personnel, cas d'étude **fictif** (Laiterie du Val).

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

## Arborescence
```
fiches/      fiches CEE versionnées (YAML) et registre
cas/         cas d'étude : site.yaml + hypotheses.csv
src/         moteur (bibliothèque Python)
reference/   script de référence v0.3, résultats à retrouver
tests/       tests pytest
docs/        note de calcul, validation
```

## Lancer les tests
```
pip install -e .[dev]
pytest
```
