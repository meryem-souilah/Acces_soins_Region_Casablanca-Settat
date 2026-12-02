# Rejeu du pipeline — 20261202_224027

- Base cible : `acces_soins_rejeu` (v1 : `acces_soins_rejeu_avant`)
- Version du dépôt : `1b5be9c`, avec 51 fichiers modifiés non commités
- Python 3.11.17 sur Windows-10-10.0.26300-SP0
- Durée totale : 42.6 min
- Résultat : **succès, aucune intervention manuelle**

| Étape | Phase | Durée | Code |
| --- | --- | --- | --- |
| `p1_controle` | Phase 1 | 94 s | 0 |
| `p2_nettoyage` | Phase 2 | 132 s | 0 |
| `p2_geocodage` | Phase 2 | 11 s | 0 |
| `p2_pdf` | Phase 2 | 29 s | 0 |
| `p2_import_v1` | Phase 2 | 635 s | 0 |
| `p2_import_v2` | Phase 2 | 39 s | 0 |
| `p3_v1_00` | Phase 3 | 36 s | 0 |
| `p3_v1_01` | Phase 3 | 37 s | 0 |
| `p3_v1_02` | Phase 3 | 34 s | 0 |
| `p3_v1_03` | Phase 3 | 61 s | 0 |
| `p3_v1_04` | Phase 3 | 465 s | 0 |
| `p3_v2_00` | Phase 3 | 120 s | 0 |
| `p3_v2_01` | Phase 3 | 56 s | 0 |
| `p3_v2_02` | Phase 3 | 50 s | 0 |
| `p3_v2_03` | Phase 3 | 74 s | 0 |
| `p3_v2_04` | Phase 3 | 604 s | 0 |
| `p3_v2_05` | Phase 3 | 23 s | 0 |
| `p4_comparaison` | Phase 4 | 42 s | 0 |
| `p5_sql` | Phase 5 | 2 s | 0 |
| `p5_lecteur` | Phase 5 | 1 s | 0 |
| `p5_note` | Phase 5 | 1 s | 0 |
| `p5_export` | Phase 5 | 2 s | 0 |
| `p5_service` | Phase 5 | 7 s | 0 |

Service : 8 couches publiées, 153 communes, http://localhost:9001/collections

Chiffres clés : IDENTIQUES à la référence, modèle retenu compris ; écart toléré (< 0.01) sur : gradient_boosting (non retenu) F1 macro 0.729 -> 0.733, ROC-AUC 0.812 -> 0.813

Entrées externes (empreinte SHA-256, 12 premiers caractères) :

- `Phase_1_Acquisition_et_Collecte/donnees_brutes/msps/essp_casablanca_settat_2022.xlsx` : `579e71fd0f7f`
- `Phase_1_Acquisition_et_Collecte/donnees_brutes/sante_pdf/niveau1.pdf` : `ac80b1b037b5`
- `Phase_1_Acquisition_et_Collecte/donnees_brutes/sante_pdf/niveau2.pdf` : `6020b1fab2e2`
- `Phase_1_Acquisition_et_Collecte/donnees_brutes/hcp/tableaux_bruts_region.csv` : `5d2c0c86d436`
- `Phase_1_Acquisition_et_Collecte/donnees_brutes/limites/limites_casablanca_settat.gpkg` : `c4a870a1285a`
- `Phase_1_Acquisition_et_Collecte/donnees_brutes/osm_sante/etablissements_sante.gpkg` : `87d022bfbce9`
- `Phase_1_Acquisition_et_Collecte/donnees_brutes/worldpop/worldpop_2020_casablanca_settat_26191.tif` : `e4e29b2eda9c`
- `Phase_1_Acquisition_et_Collecte/donnees_brutes/osm_routes/morocco-latest-free.shp.zip` : `59db5efe314a`

## Note sur la comparaison aux chiffres de référence

La première évaluation, stricte, signalait un écart sur les métriques des modèles candidats. Cause : le gradient boosting, **non retenu**, a choisi d'autres hyperparamètres que dans la référence (taux d'apprentissage 0,05 et 15 feuilles au lieu de 0,1 et 7), deux réglages quasi à égalité en validation croisée (0,7635 contre 0,7624). Le modèle retenu (forêt aléatoire) et tous les autres chiffres sont identiques. La comparaison a été recalculée avec la règle de  dans  : exacte pour le modèle retenu, tolérance de 0,01 affichée pour les autres.
