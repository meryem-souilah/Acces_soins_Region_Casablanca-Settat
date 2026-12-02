# Synthèse qualité — Accès aux soins, Casablanca-Settat

Générée le 2026-12-02 22:25 UTC. Détail : [`rapport_qualite.md`](rapport_qualite.md).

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

