# Phase 3 — Traitement et Geo-AI

Projet **Géodata appliquée** · Accès aux soins, région Casablanca-Settat · CRS unique **EPSG:26191**.

> **Question** : quelles zones de la région sont mal desservies en établissements de soins, compte tenu du
> temps d'accès ?

La phase répond en deux temps, à ne pas confondre :

| | Calcul des temps d'accès | Geo-AI (partie B) |
| --- | --- | --- |
| Question | **Où** sont les zones mal desservies ? | Le **contexte** d'un territoire permet-il de les reconnaître ? |
| Méthode | plus court chemin sur le réseau | apprentissage supervisé |
| Connaît la position des centres | oui | **non**, volontairement |
| Résultat | liste et carte officielles | modèle, facteurs associés, limites |

## Sommaire

- **Partie A — Zones mal desservies** : [résultats](#a1-résultats), [référentiel](#a2-règles-métier),
  [chaîne de traitement](#a3-chaîne-de-traitement), [accessibilité](#a4-choix-de-laccessibilité),
  [zones](#a5-définition-des-zones)
- **Partie B — Geo-AI** : [objectif](#b1-objectif), [données et cible](#b2-données-et-cible),
  [variables](#b3-les-21-variables), [découpage](#b4-découpage-entraînement--test),
  [modèles](#b5-les-six-modèles), [entraînement](#b6-entraînement-pas-à-pas), [métriques](#b7-métriques),
  [résultats](#b8-résultats), [interprétation](#b9-ce-que-le-modèle-a-appris), [contrôles](#b10-contrôles),
  [sorties](#b11-sorties-et-réutilisation), [limites](#b12-limites-du-modèle),
  [pistes](#b13-pistes-damélioration)
- [Limites générales](#limites-générales) · [Note technique](#note-technique-windows)

---

# Partie A — Zones mal desservies

## A1. Résultats

**2 443 230 habitants (31,8 %)** sont à plus de 30 min à pied d'un établissement de premier recours
**public** (centre de santé ou dispensaire). Détail : [`rapport_zones.md`](preuves/rapport_zones.md),
[`carte_zones_mal_desservies.png`](preuves/carte_zones_mal_desservies.png). Exécution du 30/11/2026.

| Situation | Habitants | Part |
| --- | --- | --- |
| 30 à 60 min à pied | 1 521 714 | 19,8 % |
| 60 à 120 min | 775 209 | 10,1 % |
| plus de 120 min | 146 308 | 1,9 % |
| mal desservis **et** à plus de 15 min en voiture | 75 656 | 1,0 % |
| à plus de 30 min en voiture d'un hôpital ou d'une clinique | 415 019 | 5,4 % |
| desservis seulement grâce à un centre en position approchée | 131 183 | 1,7 % |
| *comparaison : mal desservis même en comptant les cabinets privés* | *1 704 706* | *22,2 %* |

- Parts les plus élevées : Sidi Bennour (65,9 %), Benslimane (58,3 %), El Jadida (51,0 %), Settat (49,3 %).
- Nombres les plus élevés : El Jadida (465 895) et Settat (321 440).
- Premières communes prioritaires : Moulay Abdellah Amghar, Bouskoura, Casablanca, Chtouka, Saniat Berguig.
- Le déficit est surtout un déficit **à pied** : en voiture, 99 % des habitants atteignent le premier
  recours en 15 min.

## A2. Règles métier

*Référentiel de programmation des équipements publics et privés d'intérêt général* (2016), chapitre 2
« Les équipements de santé », p. 39-41 et 79
([PDF](references/referentiel_EPPIG_2016_sante_uniquement.pdf)), stocké dans la table `norme_referentiel`.

| Équipement | Niveau | Seuil de population | Accessibilité |
| --- | --- | --- | --- |
| Centre de santé urbain CSU-1 / CSU-2 | 1 | 25 000 / 50 000 hab. | **2,3 km / 30 min** |
| Hôpital de proximité | 2 | 70 000 hab. | non fixée |
| Centre hospitalier provincial | 2 | 200 000 hab. | non fixée |
| Centre hospitalier régional | 3 | un par région | non fixée |

Seul le premier recours a une norme de temps. Les seuils en voiture sont des **hypothèses**.

## A3. Chaîne de traitement

Depuis ce dossier, après la Phase 2 (base `acces_soins` chargée), avec le Python de `geodata-sante`
(mot de passe dans `.env`) ; environ 9 minutes au total :

```bat
set PY=C:\Users\pc\anaconda3-pbe\envs\geodata-sante\python.exe
%PY% scripts\00_reseau_pieton.py
%PY% scripts\01_accessibilite.py
%PY% scripts\02_contraintes_localisation.py
%PY% scripts\03_features.py
%PY% scripts\04_modele.py
%PY% scripts\05_zones_mal_desservies.py
```

| Script | Rôle | Tables PostGIS | Preuves |
| --- | --- | --- | --- |
| `00_reseau_pieton.py` | graphe piéton complet | `noeud_pieton`, `troncon_pieton` | `rapport_reseau_pieton.md` |
| `01_accessibilite.py` | normes, scénarios, tampons (`ST_Buffer`, `ST_Union`, `ST_Intersection`), Dijkstra multi-source | `norme_referentiel`, `scenario_acces`, `zone_tampon`, `temps_acces`, vues | `rapport_accessibilite.md`, `carte_temps_acces.png` |
| `02_contraintes_localisation.py` | critères de localisation par superposition | `osm_contrainte`, `contrainte_localisation`, `aptitude_h3` | `rapport_contraintes.md`, `carte_contraintes.png` |
| `03_features.py` | **AI** : variables et cible | `feature_h3` | — |
| `04_modele.py` | **AI** : entraînement, évaluation, import | `modele_geoai`, `prediction_h3` | `rapport_modele.md`, 3 figures |
| `05_zones_mal_desservies.py` | zones, communes prioritaires, foyers | `zone_h3`, `zone_commune`, `zone_foyer` | `rapport_zones.md`, `communes_prioritaires.csv`, `foyers.csv` |

Couches pour QGIS : `donnees/zones_mal_desservies.gpkg`.

## A4. Choix de l'accessibilité

| Choix | Valeur |
| --- | --- |
| Unité de demande | hexagone H3 résolution 8, population WorldPop recalée sur le RGPH 2024 |
| À pied | réseau complet (routes, pistes, chemins, sentiers, escaliers), sans autoroutes, double sens, 4,6 km/h |
| En voiture | graphe routier de la Phase 2, sens uniques, vitesse du tronçon |
| Raccordement | centre de l'hexagone et établissement au nœud le plus proche (4,6 km/h à pied, 20 km/h en voiture) |
| Niveaux | voir ci-dessous |

### Établissements utilisés

| Niveau | Contenu | Sites comptés |
| --- | --- | --- |
| 1 | centres de santé et dispensaires publics : liste du Ministère, complétée par le PDF de niveau 1 | 434 |
| 2 | hôpitaux et cliniques du PDF de niveaux 2-3, hôpitaux de fondation compris | 165 |
| 3 | trois sites du CHU Ibn Rochd et hôpital régional Moulay Youssef | 4 |

Restent en base mais hors calcul : les 2 151 cabinets privés (comparaison seulement), la psychiatrie,
l'esthétique et la fertilité, et tous les points OpenStreetMap. Intégration :
[`integration_pdf.py`](../Phase_2_Pretraitement_et_Geodatabase/scripts/integration_pdf.py).

Les cabinets sont cités au niveau 1 dans le cadrage ; le groupe a choisi de les présenter à part.

## A5. Définition des zones

- **Mal desservi** : plus de 30 min à pied du premier recours.
- **Priorité d'une commune** : somme, sur ses habitants, des minutes au-delà de 30 (plafonnées à 90).
- **Foyer** : hexagones contigus à plus de 60 min et d'au moins 100 habitants.
- **Fiabilité « à confirmer »** : au moins un tiers des centres de la commune ont une position approchée.

Les seuils de 60 min, 100 habitants et un tiers sont des choix de travail, modifiables en tête de script.

---

# Partie B — Geo-AI

Scripts : [`03_features.py`](scripts/03_features.py) puis [`04_modele.py`](scripts/04_modele.py).
Rapport généré : [`rapport_modele.md`](preuves/rapport_modele.md). Chiffres de l'exécution du 30/11/2026.

## B1. Objectif

> Sans connaître la position des centres de santé, peut-on reconnaître une zone mal desservie à partir de
> son contexte, et quelles caractéristiques y sont associées ?

| Élément | Choix |
| --- | --- |
| Type de problème | **classification binaire supervisée** |
| Une observation | un hexagone H3 habité (résolution 8, environ 0,74 km²) |
| Entrée | 21 variables décrivant le territoire |
| Sortie | probabilité « hors norme », puis classe après application d'un seuil |
| Usage | explorer les territoires à risque et les facteurs associés |
| Ce que le modèle **ne fait pas** | il ne mesure pas un temps d'accès et ne choisit pas un site d'implantation |

## B2. Données et cible

```
temps à pied vers le premier recours public (table temps_acces, scénario N1_MARCHE_30)
        > 30 min  →  hors_norme = 1   (classe positive)
        ≤ 30 min  →  hors_norme = 0   (« desservi »)
```

| Classe | Hexagones | Part |
| --- | --- | --- |
| hors norme (1) | 5 735 | 78,7 % |
| desservi (0) | 1 555 | 21,3 % |
| **Total** | **7 290** | 98 blocs spatiaux |

- La cible est **calculée** par le réseau, pas observée sur le terrain.
- Les classes sont **déséquilibrées** : répondre toujours « hors norme » donne déjà une réponse juste dans
  environ 80 % des cas.
- La part de 78,7 % porte sur les **hexagones** ; en **habitants**, elle est de 31,8 %, car les hexagones
  hors norme sont bien moins peuplés.

## B3. Les 21 variables

### Règle anti-fuite

Aucune variable ne doit révéler la réponse. Sont **exclus** :

- toute distance, tout nombre ou temps lié aux établissements de santé ;
- les points d'intérêt OSM de santé (`pharmacy`, `doctors`, `dentist`, `clinic`, `hospital`, `optician`,
  `chemist`, `veterinary`) ;
- la distance de raccordement de l'hexagone au réseau, qui entre dans le calcul de la cible ;
- les coordonnées (le modèle apprendrait la carte au lieu du contexte) ;
- le temps d'accès `temps_min`, conservé dans `feature_h3` pour contrôle mais jamais donné au modèle.

### Liste détaillée

« log » désigne `log(1 + x)`, qui réduit l'écart entre très petites et très grandes valeurs. « Voisinage
1 » : l'hexagone et ses 6 voisins ; « voisinage 2 » : deux anneaux autour de lui.

| Famille | Variable | Définition |
| --- | --- | --- |
| Population | `log_pop` | log de la population de l'hexagone |
| | `log_pop_k1` | log de la population du voisinage 1 |
| | `log_pop_k2` | log de la population du voisinage 2 |
| Commune | `urbaine` | 1 si commune urbaine (code HCP), sinon 0 |
| | `log_pop_commune` | log de la population de la commune |
| | `log_densite_commune` | log de la densité communale (hab./km²) |
| Réseau routier | `long_route_km` | longueur de routes dans l'hexagone (`ST_Intersection`) |
| | `part_piste` | part de cette longueur en pistes |
| | `nb_noeuds` | nombre de nœuds routiers dans l'hexagone |
| | `vitesse_moy` | vitesse moyenne pondérée par la longueur (0 sans route) |
| | `dist_route_principale_m` | distance du centre à une autoroute, voie express, route primaire ou secondaire |
| Urbanisation | `dist_ville_m` | distance à la ville ou au bourg OSM le plus proche |
| | `part_residentielle` | part de l'hexagone en zone résidentielle OSM |
| Référentiel | `nuisance_pct` | part de l'hexagone en zone de nuisance |
| | `pres_grand_axe` | 1 si proche d'un grand axe (2 km) |
| Bâti | `log_nb_batiments` | log du nombre de bâtiments OSM dans l'hexagone |
| | `part_batie` | surface de ces bâtiments rapportée à celle de l'hexagone |
| | `log_batiments_k1` | log du nombre de bâtiments du voisinage 1 |
| Services | `log_services` | log du nombre de points d'intérêt non sanitaires |
| | `log_services_k1` | même chose sur le voisinage 1 |
| Piéton | `long_chemin_pieton_km` | longueur de chemins, sentiers, voies piétonnes et escaliers |

Les 15 premières sont les variables de départ ; les 6 dernières (bâti, services, piéton) sont nouvelles.

## B4. Découpage entraînement / test

Des hexagones voisins se ressemblent. Un tirage au hasard placerait des quasi-copies des deux côtés et
donnerait un score trop flatteur. Le découpage est donc **spatial** :

1. chaque hexagone est rattaché à son bloc H3 de résolution 5 (environ 250 km²) ;
2. 25 % des **blocs** sont tirés pour le test (`GroupShuffleSplit`, graine 42) ;
3. tous les hexagones d'un bloc vont du même côté ;
4. le test ne sert ni au réglage, ni au choix du seuil, ni au choix du modèle.

| Jeu | Hexagones | Blocs | Hors norme | Population 2024 |
| --- | --- | --- | --- | --- |
| entraînement | 5 566 | 73 | 76,9 % | 6 704 735 |
| test | 1 724 | 25 | 84,2 % | 984 233 |

Le test est un peu plus rural que l'entraînement (plus de zones hors norme).

## B5. Les six modèles

| Modèle | Rôle | Principe | Variables |
| --- | --- | --- | --- |
| `classe_majoritaire` | baseline triviale | répond toujours la classe la plus fréquente | aucune utile |
| `logistique_2_variables` | baseline simple | « dense et proche d'une ville = desservi » | `log_pop_k1`, `dist_ville_m` |
| `logistique_complete` | candidat | somme pondérée des variables (variables standardisées) | 21 |
| `foret_aleatoire` | candidat | 400 arbres de décision votent | 21 |
| `extra_trees` | candidat | comme la forêt, avec des coupures plus aléatoires | 21 |
| `gradient_boosting` | candidat | arbres ajoutés un à un pour corriger les erreurs précédentes | 21 |

Tous (sauf la baseline triviale) utilisent `class_weight="balanced"` : une erreur sur la classe rare pèse
davantage. Graine 42 partout. Pas de réseau de neurones : les données sont tabulaires et peu nombreuses.

## B6. Entraînement pas à pas

Fonction `entrainer()` de `04_modele.py`, appliquée à chaque modèle sur l'**entraînement seul**.

### Étape 1 — Réglage des hyperparamètres

`GridSearchCV` avec `GroupKFold` à 5 plis (groupes = blocs), critère F1 macro : chaque combinaison est
apprise sur 4 parts des blocs et évaluée sur la cinquième, à tour de rôle.

| Modèle | Grille testée | Combinaisons | Retenu |
| --- | --- | --- | --- |
| logistique complète | `C` ∈ {0,01 ; 0,1 ; 1 ; 10} | 4 | `C` = 0,01 |
| forêt aléatoire | `max_depth` ∈ {8, 16, illimitée} ; `min_samples_leaf` ∈ {5, 20, 50} ; `max_features` ∈ {racine, 0,5} | 18 | 16 ; 5 ; racine |
| extra-trees | même grille | 18 | 16 ; 5 ; 0,5 |
| gradient boosting | `learning_rate` ∈ {0,02 ; 0,05 ; 0,1} ; `max_iter` ∈ {200, 400} ; `max_leaf_nodes` ∈ {7, 15, 31} ; `min_samples_leaf` ∈ {20, 60} ; `l2_regularization` ∈ {0, 1} | 72 | 0,1 ; 400 ; 7 ; 20 ; 1 |

Les deux baselines n'ont pas de grille.

### Étape 2 — Choix du seuil de décision

Le modèle donne une probabilité. On teste les seuils de 0,10 à 0,90 (pas de 0,01) sur les **prédictions
hors pli** (chaque hexagone prédit par un modèle qui ne l'a pas appris) et on garde celui du meilleur F1
macro.

### Étape 3 — Choix du modèle principal

Meilleur F1 macro hors pli parmi les quatre candidats.

| Modèle | CV spatiale, seuil 0,5 | CV aléatoire, seuil 0,5 | Optimisme | CV spatiale, seuil choisi | Seuil |
| --- | --- | --- | --- | --- | --- |
| classe majoritaire | 0,434 | 0,435 | +0,001 | 0,435 | 0,10 |
| logistique 2 variables | 0,705 | 0,713 | +0,008 | 0,747 | 0,33 |
| logistique complète | 0,735 | 0,748 | +0,013 | 0,756 | 0,36 |
| **forêt aléatoire** | 0,764 | 0,799 | +0,035 | **0,777** | 0,48 |
| extra-trees | 0,763 | 0,797 | +0,034 | 0,772 | 0,50 |
| gradient boosting | 0,762 | 0,802 | +0,039 | 0,774 | 0,49 |

- **Retenu : la forêt aléatoire.** L'avance est très faible (0,777 contre 0,774 et 0,772) : les trois
  modèles à arbres sont équivalents.
- La colonne « optimisme » montre ce qu'une validation aléatoire aurait surestimé.
- La colonne « seuil choisi » est elle-même un peu optimiste, le seuil étant fixé sur ces prédictions.

---

## B7. Métriques

La classe positive est « hors norme ».

| Métrique | Question à laquelle elle répond |
| --- | --- |
| Précision | Parmi les zones annoncées hors norme, combien le sont ? |
| Rappel | Parmi les zones hors norme, combien sont détectées ? |
| F1 | équilibre entre précision et rappel d'une classe |
| **F1 macro** | moyenne des F1 des deux classes, à poids égal (critère principal) |
| Exactitude équilibrée | moyenne des rappels des deux classes |
| ROC-AUC | capacité à classer les zones selon leur risque (0,5 = hasard, 1 = parfait) |
| PR-AUC desservi | qualité de détection de la classe rare |
| Rappel pondéré population | part des **habitants** hors norme détectés |

## B8. Résultats

### Sur le jeu de test (1 724 hexagones jamais vus)

| Modèle | F1 macro | Exact. équilibrée | F1 desservi | F1 hors norme | ROC-AUC | PR-AUC desservi | Rappel pop. |
| --- | --- | --- | --- | --- | --- | --- | --- |
| classe majoritaire | 0,457 | 0,500 | 0,000 | 0,914 | 0,500 | 0,158 | 1,000 |
| logistique 2 variables | 0,668 | 0,649 | 0,425 | 0,910 | 0,784 | 0,451 | 0,645 |
| logistique complète | 0,683 | 0,656 | 0,446 | 0,920 | 0,816 | 0,537 | 0,744 |
| **forêt aléatoire** | **0,736** | **0,726** | **0,550** | 0,921 | 0,840 | 0,616 | 0,679 |
| extra-trees | 0,746 | 0,743 | 0,571 | 0,921 | 0,840 | 0,599 | 0,653 |
| gradient boosting | 0,729 | 0,747 | 0,551 | 0,906 | 0,812 | 0,604 | 0,703 |

Extra-trees obtient un F1 macro un peu supérieur sur le test. Le modèle retenu n'est pas changé pour
autant : le choix se fait sur l'entraînement, sinon le test ne mesurerait plus rien.

### Matrice de confusion du modèle retenu

| Réalité | Prédit hors norme | Prédit desservi | Rappel |
| --- | --- | --- | --- |
| hors norme (1 452) | **1 350** (vrais positifs) | 102 (manqués) | **93,0 %** |
| desservi (272) | 130 (fausses alertes) | **142** (vrais négatifs) | **52,2 %** |

- Précision « hors norme » : 91,2 % (1 350 sur 1 480). Précision « desservi » : 58,2 % (142 sur 244).
- Réponses justes : 86,5 %, contre 84,2 % pour la classe majoritaire.
- En habitants, 67,9 % de la population hors norme du test est détectée.
- **Conclusion** : bonne détection des hexagones hors norme, reconnaissance moyenne des hexagones desservis.

### Erreurs par classe selon le modèle

| Modèle | Hors norme manquées | Zones desservies reconnues (sur 272) |
| --- | --- | --- |
| logistique 2 variables | 95 | 99 |
| logistique complète | 66 | 97 |
| forêt aléatoire | 102 | 142 |
| extra-trees | 111 | 153 |
| gradient boosting | 159 | 164 |

Figures : [`matrice_confusion.png`](preuves/matrice_confusion.png),
[`carte_predictions.png`](preuves/carte_predictions.png).

## B9. Ce que le modèle a appris

### Importance par permutation

On mélange une variable sur le jeu de test et on mesure la baisse de ROC-AUC (10 répétitions). Plus la
baisse est forte, plus le modèle s'appuie sur la variable.

| Rang | Variable | Baisse de ROC-AUC | Écart-type |
| --- | --- | --- | --- |
| 1 | `log_pop_k1` | 0,0478 | 0,0062 |
| 2 | `log_pop_k2` | 0,0431 | 0,0055 |
| 3 | `log_services_k1` | 0,0161 | 0,0026 |
| 4 | `log_pop_commune` | 0,0137 | 0,0031 |
| 5 | `dist_route_principale_m` | 0,0120 | 0,0018 |
| 6 | `vitesse_moy` | 0,0082 | 0,0025 |
| 7 | `log_densite_commune` | 0,0068 | 0,0025 |

Les 14 autres variables font baisser la ROC-AUC de moins de 0,005. Figure :
[`importance_variables.png`](preuves/importance_variables.png).

### Profil médian des deux classes (7 290 hexagones)

| Caractéristique | Desservi | Hors norme |
| --- | --- | --- |
| Population de l'hexagone | 931 | 134 |
| Population du voisinage 1 (environ) | 6 740 | 830 |
| Longueur de routes | 5,0 km | 2,4 km |
| Part de pistes | 14 % | 50 % |
| Nœuds routiers | 24 | 5 |
| Distance à une route principale | 534 m | 1 663 m |
| Distance à une ville ou un bourg | 4,7 km | 9,4 km |

En résumé, les zones desservies sont **plus peuplées, mieux reliées et plus proches des villes**. Ce sont
des associations, pas des causes : les centres de santé sont eux-mêmes implantés là où la population est
nombreuse. Les variables corrélées (population, routes) se partagent l'importance.

## B10. Contrôles

### Apport des 6 nouvelles variables

Même algorithme et même protocole.

| Variables | F1 macro | Exact. équilibrée | F1 desservi | ROC-AUC | PR-AUC desservi | Rappel pop. |
| --- | --- | --- | --- | --- | --- | --- |
| 15 de départ | 0,719 | 0,698 | 0,516 | 0,835 | 0,602 | 0,724 |
| 21 avec le bâti | 0,736 | 0,726 | 0,550 | 0,840 | 0,616 | 0,679 |

**Gain faible** (+0,017 en F1 macro, de l'ordre de la variation entre découpages), avec moins d'habitants
hors norme détectés. Les bâtiments et les chemins OSM sont rares dans la plupart des hexagones.

### Stabilité sur 10 autres découpages spatiaux (graines 0 à 9)

| Modèle | F1 macro | ROC-AUC |
| --- | --- | --- |
| classe majoritaire | 0,441 ± 0,011 | 0,500 ± 0,000 |
| logistique 2 variables | 0,716 ± 0,036 | 0,805 ± 0,028 |
| logistique complète | 0,728 ± 0,035 | 0,831 ± 0,024 |
| forêt aléatoire | 0,754 ± 0,019 | 0,849 ± 0,021 |
| extra-trees | 0,756 ± 0,018 | 0,847 ± 0,020 |
| gradient boosting | 0,749 ± 0,017 | 0,839 ± 0,022 |

Les trois modèles à arbres sont à égalité. Les réglages venant du découpage principal, ces valeurs sont
légèrement optimistes.

### Structure spatiale des erreurs

**I de Moran des résidus : 0,60** (0 = erreurs dispersées au hasard). Les erreurs sont **regroupées** : il
manque au modèle une information locale, vraisemblablement la position des centres.

### Comparaison avec les versions précédentes

| Version | F1 macro | ROC-AUC |
| --- | --- | --- |
| première version (commit `1b5be9c`) | 0,722 | 0,844 |
| réseau piéton complet et 21 variables | 0,731 | 0,849 |
| **nouveaux établissements (actuelle)** | **0,736** | **0,840** |

La cible change d'une version à l'autre : ces scores ne sont pas strictement comparables, et les écarts
sont petits.

## B11. Sorties et réutilisation

| Sortie | Contenu |
| --- | --- |
| table `feature_h3` | une ligne par hexagone : bloc, population, `temps_min`, cible, 21 variables |
| table `modele_geoai` | une ligne par modèle : algorithme, hyperparamètres, variables, découpage, seuil, métriques, matrice, commit |
| table `prediction_h3` | modèle retenu : jeu, classe réelle et prédite, probabilité, type d'erreur (VP/VN/FP/FN), géométrie |
| `donnees/modele_principal.joblib` | modèle entraîné, liste des variables, seuil |

La colonne `version_donnees` enregistre le dernier commit au moment de l'exécution : les modifications non
commitées n'y apparaissent pas.

**Attention** : `prediction_h3` contient aussi les hexagones d'entraînement, dont les prédictions sont
flatteuses (257 erreurs sur 5 566, soit 4,6 %, contre 232 sur 1 724 au test, soit 13,5 %). Pour juger le
modèle, filtrer sur `jeu = 'test'`.

Requêtes de contrôle (pgAdmin) :

```sql
SELECT nom, seuil_decision, f1_macro_test, roc_auc_test, matrice_confusion
FROM sante.modele_geoai ORDER BY f1_macro_test DESC;

SELECT jeu, erreur, count(*) FROM sante.prediction_h3 GROUP BY 1, 2 ORDER BY 1, 2;
```

Réutiliser le modèle (depuis `scripts/`) :

```python
import joblib, commun as K, pandas as pd
paquet = joblib.load(K.DONNEES / "modele_principal.joblib")
donnees = pd.read_sql("SELECT * FROM sante.feature_h3 ORDER BY h3_index", K.moteur())
proba = paquet["modele"].predict_proba(donnees[paquet["features"]])[:, 1]
hors_norme = proba >= paquet["seuil"]
```

Reproductibilité : graine 42 et lecture des variables dans un ordre fixe (`ORDER BY h3_index`).

## B12. Limites du modèle

- La cible est calculée : elle hérite des hypothèses d'accessibilité (4,6 km/h, positions approchées).
- Les zones desservies sont moyennement reconnues (un peu plus d'une sur deux).
- Écart entre entraînement (4,6 % d'erreurs) et test (13,5 %) : signe probable de surapprentissage.
- Erreurs regroupées dans l'espace.
- Le modèle ne remplace pas le calcul réseau, exact quand les établissements sont connus.
- Il n'a été évalué que sur cette région.

## B13. Pistes d'amélioration

Non testées :

- une source de bâtiments plus complète qu'OSM (par exemple des empreintes issues d'imagerie satellite) ;
- des données de transport collectif et de relief ;
- une régularisation plus forte pour réduire l'écart entraînement / test ;
- une validation croisée imbriquée, pour une estimation moins optimiste.

Ajouter la position des centres améliorerait les scores, mais le modèle recopierait alors le calcul
d'accès : ce n'est pas un progrès.

---

## Limites générales

- Les listes des PDF viennent de Google Maps et d'OpenStreetMap (11/2026) : elles ne sont pas officielles ni
  exhaustives, et les conditions d'utilisation de Google Maps limitent la réutilisation de ses données.
- 61 centres publics du PDF sont absents de la liste du Ministère : ajouts ou doublons à confirmer.
- 79 centres du Ministère gardent une position approchée.
- Vitesse à pied uniforme, sans relief ni transport collectif ; chemins OSM incomplets en zone rurale.
- Casablanca est traitée comme une seule commune, sans détail par arrondissement.
- WorldPop date de 2020 ; il est recalé au niveau communal seulement.

## Note technique (Windows)

`Phase_2_Pretraitement_et_Geodatabase/scripts/config.py`, importé en premier, impose
`MKL_THREADING_LAYER` pour éviter un plantage de numpy.
