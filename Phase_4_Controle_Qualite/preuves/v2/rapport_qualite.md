# Rapport qualité — Accès aux soins, Casablanca-Settat

Généré le 2026-12-02 22:25 UTC par `scripts/03_rapport_qualite.py` (commit `1b5be9c`, base `acces_soins` lue sans modification).

## Bilan

| Indicateur | Valeur |
| --- | --- |
| Règles de cohérence | 21 |
| Règles bloquantes en échec | 0 sur 10 |
| Règles à relire | 7 |
| Colonnes avec des valeurs manquantes | 6 sur 92 |
| Outliers statistiques | 35 |
| Cas de relecture métier | 218 (décisions saisies : 0) |

## Les 3 principales anomalies

Classement : nombre d'habitants qui perdent la couverture calculée quand on retire les données douteuses (seuil de 30 min). C'est un test de sensibilité, pas la preuve que ces établissements sont faux.

Le seuil de 30 min du niveau 1 vient du référentiel ; ceux du niveau 2 sont des hypothèses.

| Rang | Anomalie | Habitants dont le résultat change |
| --- | --- | --- |
| 1 | Des centres de santé reposent sur le seul relevé cartographique | 158 580 |
| 2 | Des hôpitaux et cliniques ne sont connus que par une seule source | 138 508 |
| 3 | Des centres de santé sont placés au centre de leur commune, faute de position | 131 183 |

### 1. Des centres de santé reposent sur le seul relevé cartographique

- 61 centres publics viennent du PDF de niveau 1 sans équivalent dans la liste du Ministère : nouveaux centres, noms différents ou doublons.
- **Effet** : Sans eux, la couverture de niveau 1 à pied passe de 68.2 % à 66.2 % (158 580 hab.).
- **Action** : Rapprocher ces centres de la liste du Groupement Sanitaire Territorial.

### 2. Des hôpitaux et cliniques ne sont connus que par une seule source

- 77 établissements de niveau 2 sur 165 sont donnés par Google Maps seul ou OpenStreetMap seul.
- **Effet** : Sans eux, la couverture à 30 min en voiture passe de 94.6 % à 92.8 % (138 508 hab.) et à 15 min de 85.6 % à 79.6 % (458 148 hab.).
- **Action** : Confirmer position et activité auprès d'une seconde source.

### 3. Des centres de santé sont placés au centre de leur commune, faute de position

- 79 établissements inclus dans l'analyse ont une position approchée (règle E03).
- 64 centres du Ministère partagent un point avec un autre (21 points, jusqu'à 10 centres sur le même).
- **Effet** : Sans ces centres, la couverture de niveau 1 à pied passe de 68.2 % à 66.5 % (131 183 hab.). C'est une borne haute : ces centres existent, seule leur position est incertaine. La cible du modèle en dépend.
- **Action** : Positionner en priorité les points qui empilent le plus de centres (`relecture_metier.csv`, motif « position approchée »).

### Point de vigilance hors classement

**WorldPop 2020 et le RGPH 2024 divergent fortement dans certaines communes.** 27 communes sur 153 (1 222 023 hab.) ont un rapport hors de 0,67 à 1,5 : de 0.05 (Rdadna Oulad Malek) à 3.87 (Aïn Harrouda). Le total de chaque commune est recalé sur le RGPH, mais la répartition entre ses hexagones reste celle de WorldPop : elle est incertaine là où les deux sources s'écartent. Effet sur la couverture non mesuré, faute de référence plus fine. Comparer avec les bâtiments OSM ou un autre raster dans les communes concernées.

## A. Complétude

Une valeur est manquante si elle est NULL, vide ou égale à « nan ». Colonnes incomplètes (détail complet : `completude.csv`) :

| Table | Colonne | Total | Manquants | Remplissage |
| --- | --- | --- | --- | --- |
| etablissement | nom | 4 374 | 125 | 97.1 % |
| etablissement | secteur | 4 374 | 1 555 | 64.4 % |
| niveau_soin | seuil_acces_min | 3 | 2 | 33.3 % |
| niveau_soin | pop_cible_par_etab | 3 | 1 | 66.7 % |
| type_etablissement | tags_osm | 18 | 11 | 38.9 % |
| type_etablissement | milieu | 18 | 13 | 27.8 % |

Les colonnes vides de `niveau_soin` (niveaux sans norme) et de `type_etablissement` (tags ou milieu sans objet) sont attendues.

Attributs métier des établissements de santé (valeurs manquantes) :

| Source / type | Total | Sans nom | Sans secteur | Position approchée |
| --- | --- | --- | --- | --- |
| gmaps / centre_public | 61 | 0 | 0 | 0 |
| gmaps / clinique | 122 | 0 | 0 | 0 |
| gmaps / hopital | 47 | 0 | 0 | 0 |
| gmaps / medecin | 2151 | 0 | 0 | 0 |
| msps / CSR-1 | 109 | 0 | 0 | 25 |
| msps / CSR-2 | 23 | 0 | 0 | 3 |
| msps / CSU-1 | 145 | 0 | 0 | 13 |
| msps / CSU-2 | 49 | 0 | 0 | 3 |
| msps / DR | 47 | 0 | 0 | 35 |
| osm / medecin | 58 | 4 | 58 | 0 |

## A. Cohérence logique

| Code | Dimension | Règle | Gravité | Infractions | Statut |
| --- | --- | --- | --- | --- | --- |
| G01 | géométrie | Géométrie invalide ou hors EPSG:26191 | bloquante | 0 | conforme |
| G02 | géométrie | Établissement à plus de 500 m de sa commune déclarée | bloquante | 0 | conforme |
| G03 | géométrie | Établissement hors du polygone de sa commune (tolérance de 500 m) | mineure | 6 | à relire |
| G04 | géométrie | Longueur du tronçon différente de sa géométrie (> 1 % et > 1 m) | mineure | 0 | conforme |
| P01 | population | Somme des communes différente du total régional HCP | bloquante | 0 | conforme |
| P02 | population | Population recalée des hexagones différente du RGPH (> 10 hab. par commune) | bloquante | 0 | conforme |
| P03 | population | Commune où WorldPop et RGPH divergent de plus d'un facteur 1,5 | majeure | 27 | à relire |
| E01 | établissements | Niveau différent du niveau du type sans relecture documentée | bloquante | 0 | conforme |
| E02 | établissements | Centres du Ministère distincts empilés sur le même point (< 1 m) | majeure | 64 | à relire |
| E03 | établissements | Centre inclus dans l'analyse avec une position approchée (approx_commune) | majeure | 79 | à relire |
| E04 | établissements | Type rural du Ministère placé dans une commune urbaine | mineure | 5 | à relire |
| E05 | établissements | Doublon probable : même nom et même niveau à moins de 250 m | mineure | 1 | à relire |
| E06 | établissements | Même nom classé à deux niveaux de soins différents | majeure | 0 | conforme |
| E07 | établissements | Hôpital ou clinique de niveau 2 ou 3 sans nom (niveau invérifiable) | majeure | 0 | conforme |
| E09 | établissements | Établissement inclus à plus de 500 m du réseau routier | mineure | 8 | à relire |
| R01 | réseau | Vitesse de tronçon hors de l'intervalle 5-130 km/h | bloquante | 0 | conforme |
| A01 | accessibilité | Hexagone habité sans temps d'accès à pied au niveau 1 | majeure | 0 | conforme |
| A02 | accessibilité | Couverture non stricte plus lente que la couverture stricte | bloquante | 0 | conforme |
| A03 | accessibilité | Temps d'accès attribué à un établissement d'un autre niveau | bloquante | 0 | conforme |
| M01 | modèle | Cible du modèle différente du temps d'accès calculé | bloquante | 0 | conforme |
| M02 | modèle | Hexagone avec variables sans prédiction (ou l'inverse) | bloquante | 0 | conforme |

## B. Outliers statistiques

z-score robuste (médiane et MAD), seuil |z| > 3.5, sur le logarithme. Un outlier est une valeur à examiner, pas forcément une erreur : une forte densité urbaine est normale. Détail : `outliers.csv`.

| Indicateur | Outliers | Contrôlés | Médiane | Les plus éloignés |
| --- | --- | --- | --- | --- |
| commune : WorldPop 2020 / RGPH 2024 | 8 | 153 | 1 | Rdadna Oulad Malek (0.05 ratio) ; Aïn Harrouda (3.87 ratio) ; Sidi Abdelkrim (0.28 ratio) |
| commune : densité de population | 17 | 153 | 102.67 | Casablanca (14885.8 hab./km²) ; Azemmour (9479.04 hab./km²) ; El Jadida (7939.71 hab./km²) |
| commune urbaine : habitants par centre public | 1 | 36 | 27512.5 | Méchouar de Casablanca (2101 hab./centre) |
| hexagone : distance au réseau routier | 1 | 7290 | 193.08 | Oulad Fares El Halla (5107.68 m) |
| établissement : distance au réseau routier | 8 | 603 | 35.25 | Souakka (2744.18 m) ; El Harcha (970.51 m) ; Mtal (705.04 m) |

## B. Relecture métier

Les propositions sont produites par des règles sur les noms ; **elles ne valent pas décision**. Remplir `decision` et `commentaire` dans `corrections/relecture_metier.csv` : les saisies sont conservées à la relance.

| Niveau | Motif | Cas | Décidés |
| --- | --- | --- | --- |
| 1 | niveau 1 : centre du PDF absent de la liste du Ministère | 61 | 0 |
| 1 | position approchée (centre de la population de la commune) | 79 | 0 |
| 2 | niveau 2-3 : position donnée par une seule source | 77 | 0 |
| 3 | niveau 2-3 : position donnée par une seule source | 1 | 0 |

## Effet des anomalies sur la couverture

Analyse réseau de la Phase 3 recalculée en mémoire. Contrôle de reproductibilité : écart maximal avec la table `temps_acces` = 0.005 min. Même dénominateur que la Phase 3 (hexagones habités ayant un temps d'accès).

| Scénario | Variante | Établissements | Couverture | Habitants qui la perdent |
| --- | --- | --- | --- | --- |
| Niveau 1, 30 min à pied | sans les centres en position approchée | 434 → 355 | 68.2 % → 66.5 % | 131 183 |
| Niveau 1, 30 min à pied | sans les centres ajoutés depuis le PDF | 434 → 373 | 68.2 % → 66.2 % | 158 580 |
| Niveau 2, 15 min en voiture | sans les établissements connus par une seule source | 165 → 88 | 85.6 % → 79.6 % | 458 148 |
| Niveau 2, 30 min en voiture | sans les établissements connus par une seule source | 165 → 88 | 94.6 % → 92.8 % | 138 508 |
| Niveau 2, 45 min en voiture | sans les établissements connus par une seule source | 165 → 88 | 98.7 % → 97.6 % | 82 277 |

## Limites de ce contrôle

- La complétude porte sur les données présentes : aucune source de référence ne permet de compter les établissements absents d'OSM ou de la liste du Ministère de 2022.
- L'exactitude des positions n'est pas vérifiée sur le terrain.
- Les règles sur les noms peuvent manquer des cas ou en signaler à tort.
- Les variantes sont testées une à une ; leurs effets ne s'additionnent pas.
- Le modèle Geo-AI n'est pas réentraîné sur les variantes.
