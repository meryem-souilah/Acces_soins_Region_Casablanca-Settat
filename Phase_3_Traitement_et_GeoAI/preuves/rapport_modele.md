# Rapport du modèle Geo-AI — zones hors norme d'accès au premier recours

Exécuté le 2026-12-02 22:21 UTC par `scripts/04_modele.py` (600 s), code au commit `1b5be9c`.

## Formulation

| | |
| --- | --- |
| Tâche | classification binaire supervisée |
| Unité | hexagone H3 habité (résolution 8, ≈ 0,74 km²), EPSG:26191 |
| Cible | hors_norme : temps à pied > 30 min vers le centre de niveau 1 le plus proche (scénario N1_MARCHE_30) ; norme du référentiel EPPIG 2016 (CSU : 2,3 km / 30 mn) |
| Classe positive | hors norme (1) ; classe minoritaire : desservi (0) |
| Variables | 21 variables de contexte : `log_pop`, `log_pop_k1`, `log_pop_k2`, `urbaine`, `log_pop_commune`, `log_densite_commune`, `long_route_km`, `part_piste`, `nb_noeuds`, `vitesse_moy`, `dist_route_principale_m`, `dist_ville_m`, `part_residentielle`, `nuisance_pct`, `pres_grand_axe`, `log_nb_batiments`, `part_batie`, `log_batiments_k1`, `log_services`, `log_services_k1`, `long_chemin_pieton_km` |
| Exclues (fuite) | toute distance, tout nombre ou temps lié aux établissements, y compris les points d'intérêt de santé ; la distance de raccordement au réseau ; les coordonnées |

## Jeux d'entraînement et de test

| Jeu | Hexagones | Blocs H3 r5 | Hors norme | Population 2024 |
| --- | --- | --- | --- | --- |
| entraînement | 5566 | 73 | 76.9 % | 6 704 735 |
| test | 1724 | 25 | 84.2 % | 984 233 |

spatial : 25% des blocs H3 r5 en test (GroupShuffleSplit, graine 42) ; réglage et seuil par GroupKFold 5 plis sur l'entraînement.

## Résultats sur le jeu de test

| Modèle | Seuil | F1 macro | Exactitude équilibrée | F1 desservi | F1 hors norme | ROC-AUC | PR-AUC desservi | Rappel pondéré population |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| classe_majoritaire | 0.1 | 0.457 | 0.500 | 0.000 | 0.914 | 0.500 | 0.158 | 1.000 |
| logistique_2_variables | 0.33 | 0.668 | 0.649 | 0.425 | 0.910 | 0.784 | 0.451 | 0.645 |
| logistique_complete | 0.36 | 0.683 | 0.656 | 0.446 | 0.920 | 0.816 | 0.537 | 0.744 |
| **foret_aleatoire** | 0.48 | 0.736 | 0.726 | 0.550 | 0.921 | 0.840 | 0.616 | 0.679 |
| extra_trees | 0.5 | 0.746 | 0.743 | 0.571 | 0.921 | 0.840 | 0.599 | 0.653 |
| gradient_boosting | 0.49 | 0.733 | 0.744 | 0.555 | 0.910 | 0.813 | 0.600 | 0.708 |

La classe « hors norme » est très majoritaire : son F1 seul est trompeur. Les critères de comparaison sont le **F1 macro**, l'**exactitude équilibrée** et la **PR-AUC de la classe desservie**.

## Validation croisée sur l'entraînement

| Modèle | Spatiale (seuil 0,5) | Aléatoire (seuil 0,5) | Optimisme | Spatiale (seuil choisi) |
| --- | --- | --- | --- | --- |
| classe_majoritaire | 0.434 | 0.435 | +0.001 | 0.435 |
| logistique_2_variables | 0.705 | 0.713 | +0.008 | 0.747 |
| logistique_complete | 0.735 | 0.748 | +0.013 | 0.756 |
| foret_aleatoire | 0.764 | 0.799 | +0.035 | 0.777 |
| extra_trees | 0.763 | 0.797 | +0.034 | 0.772 |
| gradient_boosting | 0.764 | 0.812 | +0.048 | 0.775 |

## Modèle principal retenu : `foret_aleatoire`

- algorithme : RandomForestClassifier ;
- hyperparamètres (CV spatiale, F1 macro) : `{"max_depth": 16, "max_features": "sqrt", "min_samples_leaf": 5}` ;
- seuil de décision : 0.48 (choisi hors pli sur l'entraînement, pas sur le test) ;
- retenu pour le meilleur F1 macro hors pli sur l'entraînement ;
- I de Moran des résidus sur le test : **0.604** (0 = erreurs sans structure spatiale).

## Apport des variables de bâti, services et chemins

Même algorithme, même protocole, même cible.

| Variables | F1 macro | Exactitude équilibrée | F1 desservi | F1 hors norme | ROC-AUC | PR-AUC desservi | Rappel pondéré population |
| --- | --- | --- | --- | --- | --- | --- | --- |
| 15 de départ | 0.719 | 0.698 | 0.516 | 0.922 | 0.835 | 0.602 | 0.724 |
| 21 avec le bâti | 0.736 | 0.726 | 0.550 | 0.921 | 0.840 | 0.616 | 0.679 |

## Stabilité sur 10 découpages spatiaux

Les réglages viennent du découpage principal, dont une partie se retrouve dans ces tests : valeurs légèrement optimistes.

| Modèle | F1 macro (moyenne ± écart-type) | ROC-AUC (moyenne ± écart-type) |
| --- | --- | --- |
| classe_majoritaire | 0.441 ± 0.011 | 0.500 ± 0.000 |
| logistique_2_variables | 0.716 ± 0.036 | 0.805 ± 0.028 |
| logistique_complete | 0.728 ± 0.035 | 0.831 ± 0.024 |
| foret_aleatoire | 0.754 ± 0.019 | 0.849 ± 0.021 |
| extra_trees | 0.756 ± 0.018 | 0.847 ± 0.020 |
| gradient_boosting | 0.752 ± 0.021 | 0.840 ± 0.022 |

## Importance par permutation (test, baisse de ROC-AUC, 10 répétitions)

| Variable | Importance | Écart-type |
| --- | --- | --- |
| log_pop_k1 | 0.0478 | 0.0062 |
| log_pop_k2 | 0.0431 | 0.0055 |
| log_services_k1 | 0.0161 | 0.0026 |
| log_pop_commune | 0.0137 | 0.0031 |
| dist_route_principale_m | 0.0120 | 0.0018 |
| vitesse_moy | 0.0082 | 0.0025 |
| log_densite_commune | 0.0068 | 0.0025 |
| part_piste | 0.0044 | 0.0019 |
| log_batiments_k1 | 0.0034 | 0.0005 |
| long_route_km | 0.0030 | 0.0019 |
| dist_ville_m | 0.0029 | 0.0025 |
| nb_noeuds | 0.0020 | 0.0024 |
| log_pop | 0.0017 | 0.0017 |
| urbaine | 0.0012 | 0.0006 |
| nuisance_pct | 0.0010 | 0.0007 |
| pres_grand_axe | 0.0008 | 0.0007 |
| part_residentielle | 0.0006 | 0.0009 |
| log_services | 0.0002 | 0.0002 |
| log_nb_batiments | -0.0000 | 0.0001 |
| part_batie | -0.0002 | 0.0002 |
| long_chemin_pieton_km | -0.0003 | 0.0001 |

Figures : `matrice_confusion.png`, `importance_variables.png`, `carte_predictions.png`.

## PostGIS

- `sante.modele_geoai` : 6 modèles (date, algorithme, hyperparamètres, variables, découpage, seuil, métriques, commit) ;
- `sante.prediction_h3` : prédiction du modèle principal (id 4) pour les 7290 hexagones.

## Limites

- La cible est calculée, pas observée : elle hérite des hypothèses de l'étape 1 (vitesse uniforme de 4,6 km/h, positions approchées d'une partie des centres, chemins OSM incomplets).
- Le modèle explique des contextes ; la liste des zones mal desservies vient du calcul réseau (`rapport_zones.md`), pas du modèle.
- Bâtiments et services OSM sont incomplets, surtout en zone rurale.
- WorldPop date de 2020 ; il est recalé sur le RGPH 2024 au niveau communal seulement.
