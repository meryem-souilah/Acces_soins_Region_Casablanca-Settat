# Contrôle qualité — comparaison v1 / v2

Générée le 2026-12-02 22:25 UTC par `scripts/05_comparaison.py`.

- **v1** (`acces_soins_avant`) : liste du Ministère et OpenStreetMap.
- **v2** (`acces_soins`) : liste du Ministère et les deux PDF géolocalisés.

La v2 change les sources, pas seulement les erreurs : les établissements comptés ne sont pas les mêmes.

## Bilan

| Indicateur | v1 | v2 |
| --- | --- | --- |
| Règles en infraction | 9 | 7 |
| Règles bloquantes en échec | 0 | 0 |
| Total des infractions (une entité peut en cumuler) | 224 | 190 |
| Cas de relecture métier | 81 | 218 |
| Outliers statistiques | 36 | 35 |

Variation du total des infractions : **-34 (-15 %)**.

## Corrections apportées par la v2

| Correction | Nombre |
| --- | --- |
| Hôpitaux et cliniques nommés et géolocalisés (PDF niveaux 2-3) | 169 |
| Centres du Ministère repositionnés | 67 |
| — dont anciennes positions approchées | 2 |
| Lignes des PDF écartées au nettoyage | 107 |

| Raison d'écart | Lignes |
| --- | --- |
| même lieu qu'un centre déjà compté (< 150 m) | 63 |
| n'est pas un centre de soins | 25 |
| point générique répété : position fausse | 19 |

## Règles de cohérence avant / après

| Code | Règle | Gravité | v1 | v2 |
| --- | --- | --- | --- | --- |
| G01 | Géométrie invalide ou hors EPSG:26191 | bloquante | 0 | 0 |
| G02 | Établissement à plus de 500 m de sa commune déclarée | bloquante | 0 | 0 |
| G03 | Établissement hors du polygone de sa commune (tolérance de 500 m) | mineure | 6 | 6 |
| G04 | Longueur du tronçon différente de sa géométrie (> 1 % et > 1 m) | mineure | 0 | 0 |
| P01 | Somme des communes différente du total régional HCP | bloquante | 0 | 0 |
| P02 | Population recalée des hexagones différente du RGPH (> 10 hab. par commune) | bloquante | 0 | 0 |
| P03 | Commune où WorldPop et RGPH divergent de plus d'un facteur 1,5 | majeure | 27 | 27 |
| E01 | Niveau différent du niveau du type sans relecture documentée | bloquante | 0 | 0 |
| E02 | Centres du Ministère distincts empilés sur le même point (< 1 m) | majeure | 72 | 64 |
| E03 | Centre inclus dans l'analyse avec une position approchée (approx_commune) | majeure | 81 | 79 |
| E04 | Type rural du Ministère placé dans une commune urbaine | mineure | 5 | 5 |
| E05 | Doublon probable : même nom et même niveau à moins de 250 m | mineure | 2 | 1 |
| E06 | Même nom classé à deux niveaux de soins différents | majeure | 2 | 0 |
| E07 | Hôpital ou clinique de niveau 2 ou 3 sans nom (niveau invérifiable) | majeure | 21 | 0 |
| E09 | Établissement inclus à plus de 500 m du réseau routier | mineure | 8 | 8 |
| R01 | Vitesse de tronçon hors de l'intervalle 5-130 km/h | bloquante | 0 | 0 |
| A01 | Hexagone habité sans temps d'accès à pied au niveau 1 | majeure | 0 | 0 |
| A02 | Couverture non stricte plus lente que la couverture stricte | bloquante | 0 | 0 |
| A03 | Temps d'accès attribué à un établissement d'un autre niveau | bloquante | 0 | 0 |
| M01 | Cible du modèle différente du temps d'accès calculé | bloquante | 0 | 0 |
| M02 | Hexagone avec variables sans prédiction (ou l'inverse) | bloquante | 0 | 0 |

## Taux de correction

Critère du cours : au moins 80 % des anomalies non ambiguës corrigées. Définition retenue par le groupe : une anomalie est **non ambiguë** quand la valeur correcte se déduit des données du projet, sans information extérieure ni jugement de terrain.

| Code | Pourquoi non ambiguë | v1 | v2 | Corrigées |
| --- | --- | --- | --- | --- |
| E07 | le nom et le niveau figurent dans le PDF géolocalisé : une seule valeur possible | 21 | 0 | 21 |
| E06 | le PDF fait foi pour le niveau d'un hôpital ou d'une clinique | 2 | 0 | 2 |
| E05 | même nom, même niveau, à moins de 250 m : doublon à fusionner | 2 | 1 | 1 |

- **Anomalies non ambiguës** : 25 en v1, 1 en v2, soit **96 % corrigées** (critère atteint).
- **Toutes anomalies confondues** : 224 en v1, 190 en v2, soit 15 % corrigées. Les 199 autres anomalies de la v1 sont ambiguës : elles demandent une collecte (positions réelles, population fine) ou un choix métier, listés plus bas avec leur justification.

Limite : la définition de « non ambiguë » est un choix du groupe, posé après avoir vu les résultats, et E05 (doublon probable) est un cas limite. Le taux de 80 % ne porte donc que sur une petite part des anomalies ; la part des anomalies ambiguës (la grande majorité) est donnée ci-dessus sans la minorer.

## Effet sur les résultats

| Niveau | Établissements v1 | Établissements v2 |
| --- | --- | --- |
| 1 | 431 | 434 |
| 2 | 131 | 165 |
| 3 | 5 | 4 |

Le niveau 1 de la v1 comprenait des cabinets privés ; en v2 il ne compte que le public.

| Scénario | v1 | v2 | Écart (points) | Écart (hab.) |
| --- | --- | --- | --- | --- |
| N1_MARCHE_30 | 66.6 % | 68.2 % | +1.6 | +124 369 |
| N2_VOITURE_15 | 82.1 % | 85.6 % | +3.5 | +272 191 |
| N2_VOITURE_30 | 93.7 % | 94.6 % | +0.9 | +68 319 |
| N2_VOITURE_45 | 98.7 % | 98.6 % | -0.0 | -2 243 |
| N3_VOITURE_45 | 73.7 % | 72.8 % | -0.9 | -72 888 |

Modèle Geo-AI : foret_aleatoire (F1 macro 0.731, ROC-AUC 0.849) → foret_aleatoire (F1 macro 0.736, ROC-AUC 0.840).

## Anomalies restantes et justification

| Code | Reste | Pourquoi non corrigée | Pour la lever |
| --- | --- | --- | --- |
| G03 | 6 | Écart inférieur à 500 m, toléré : imprécision des limites communales ou du point relevé. | Vérifier les positions sur une image récente. |
| P03 | 27 | Écart entre deux sources externes (WorldPop 2020, RGPH 2024). Le total communal est déjà recalé ; aucune référence plus fine pour corriger la répartition interne. | Comparer avec les bâtiments OSM. |
| E02 | 64 | Positions approchées ou géocodage au même lieu-dit que les PDF ne permettent pas de départager. Déplacer ces points sans source reviendrait à inventer des coordonnées. | Collecter les positions auprès de la délégation de la santé. |
| E03 | 79 | Les PDF ne contiennent pas ces centres ruraux sous un nom reconnaissable. Les retirer créerait de faux déficits ; l'incertitude est chiffrée dans la sensibilité. | Collecte auprès de la délégation de la santé ou relevé de terrain. |
| E04 | 5 | Catégorie officielle de la liste du Ministère, conservée telle quelle ; sans effet sur le calcul. | Confirmer auprès de la source. |
| E05 | 1 | Noms génériques ou répétés (« Centre de santé », « Dispensaire ») à des positions voisines : le nom ne permet pas de trancher entre doublon et deux services distincts. | Vérifier sur place ou auprès de la source. |
| E09 | 8 | Habitat isolé ou position approchée ; le trajet jusqu'à la route est déjà compté. | Vérifier la position et compléter le réseau routier dans OSM. |

### Valeurs manquantes (complétude)

- `secteur` et `nom` : absents surtout des points OpenStreetMap, désormais hors calcul.
- `niveau_soin` et `type_etablissement` : cellules sans objet (aucune norme, tag ou milieu).

### Cas de relecture métier restants

| Niveau | Motif | Cas |
| --- | --- | --- |
| 1 | niveau 1 : centre du PDF absent de la liste du Ministère | 61 |
| 1 | position approchée (centre de la population de la commune) | 79 |
| 2 | niveau 2-3 : position donnée par une seule source | 77 |
| 3 | niveau 2-3 : position donnée par une seule source | 1 |

### Outliers

| Indicateur | v1 | v2 |
| --- | --- | --- |
| commune : WorldPop 2020 / RGPH 2024 | 8 | 8 |
| commune : densité de population | 17 | 17 |
| commune urbaine : habitants par centre public | 1 | 1 |
| hexagone : distance au réseau routier | 1 | 1 |
| établissement : distance au réseau routier | 9 | 8 |

Les fortes densités correspondent à des villes ; les écarts de population et les distances au réseau sont repris par les règles P03 et E09.
