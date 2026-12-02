# Phase 4 — Contrôle qualité

Projet **Géodata appliquée** · Accès aux soins, région Casablanca-Settat · CRS unique **EPSG:26191**.

Cette phase compare la qualité de deux bases : **v1** (`acces_soins_avant`, liste du Ministère et
OpenStreetMap) et **v2** (`acces_soins`, liste du Ministère et les deux PDF géolocalisés). Elle les lit sans
les modifier.

## Lancer le contrôle

Le pipeline complet ([`run_pipeline.py`](../Phase_5_Diffusion_et_Recommandations/docs/README_pipeline.md)) reconstruit lui-même les deux bases ; pour les relancer à la main, après les phases 2 et 3, depuis ce dossier, avec le Python de `geodata-sante` (mot de passe dans `.env`) :

```bat
set PY=C:\Users\pc\anaconda3-pbe\envs\geodata-sante\python.exe
%PY% scripts\05_comparaison.py
```

Moins d'une minute : les deux rapports et la comparaison sont régénérés. La base `acces_soins_avant` est une
copie locale faite le 30/11/2026 avant l'import des PDF ; elle n'est pas dans le dépôt.

| Tâche | Script | Contenu | Sorties |
| --- | --- | --- | --- |
| **A.** Complétude et cohérence logique | `scripts/01_completude_coherence.py` | taux de remplissage ; 21 règles de cohérence | `preuves/v1/` et `v2/` : `completude.csv`, `coherence.csv` |
| **B.** Outliers et relecture métier | `scripts/02_outliers.py` | z-score robuste ; contrôle des noms et des positions | `outliers.csv`, [`relecture_metier.csv`](corrections/relecture_metier.csv) |
| **C.** Rapport qualité automatique | `scripts/03_rapport_qualite.py` | assemble A et B, mesure l'effet sur la couverture | [rapport v1](preuves/v1/rapport_qualite.md), [rapport v2](preuves/v2/rapport_qualite.md) |
| **D.** Les 3 principales anomalies | idem | classement par population dont le résultat change | [synthèse v1](preuves/v1/synthese_anomalies.md), [synthèse v2](preuves/v2/synthese_anomalies.md) |
| Avant / après | `scripts/05_comparaison.py` | comparaison, **taux de correction** et justification des anomalies restantes | [`comparaison_v1_v2.md`](preuves/comparaison_v1_v2.md) |

Les scripts `01` et `03` renvoient le code de sortie 1 si une règle **bloquante** échoue.
Support de séance : [`presentation_seance6.md`](presentation_seance6.md).

## Corrections et relecture métier

Les corrections de la v2 sont faites à l'import, en Phase 2 ; les lignes écartées et les appariements sont
listés dans
[`pdf_lignes_ecartees.csv`](../Phase_2_Pretraitement_et_Geodatabase/corrections/pdf_lignes_ecartees.csv) et
[`pdf_appariements.csv`](../Phase_2_Pretraitement_et_Geodatabase/corrections/pdf_appariements.csv).

[`relecture_metier.csv`](corrections/relecture_metier.csv) liste les cas restants de la v2. La proposition
automatique **ne vaut pas décision**. Les colonnes `decision` et `commentaire` sont conservées à la relance,
mais pas appliquées automatiquement.

## Niveaux de soins (cadrage, Phase 0)

| Niveau | Libellé | Exemples |
| --- | --- | --- |
| 1 | Soins de proximité (premier recours) | centres de santé, dispensaires, cabinets médicaux |
| 2 | Hôpital de référence | hôpitaux provinciaux et préfectoraux, cliniques |
| 3 | Hôpital régional ou CHU | CHU Ibn Rochd, hôpital régional |

Une clinique au niveau 2 est donc conforme. Pour le calcul, le groupe retient au niveau 1 le public seul (cabinets en comparaison) et écarte la psychiatrie, l'esthétique et la fertilité.

## Méthode

- **Valeur manquante** : NULL, texte vide, « nan », « null » ou « none ».
- **Gravité des règles** : `bloquante` (doit être conforme), `majeure` (peut changer un résultat),
  `mineure` (à examiner).
- **Outlier** : |z robuste| > 3,5 (médiane et écart absolu médian), sur le logarithme. Seules les valeurs
  hautes sont retenues pour les distances et la densité des hexagones.
- **Effet d'une anomalie** : le calcul réseau de la Phase 3 est refait en mémoire sans les établissements
  douteux ; on compte les habitants qui ne sont plus couverts.

Limites : voir la fin du [rapport qualité](preuves/v2/rapport_qualite.md).
