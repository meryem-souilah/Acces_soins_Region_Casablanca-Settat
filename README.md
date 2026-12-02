# Accès aux soins dans la région Casablanca-Settat

Projet du module **Géodata appliquée** — *Geo-AI appliqué à un défi spatial* (élèves ingénieurs 3ᵉ année).

> **Défi spatial :** *Où implanter quel type d'offre de soins dans la région Casablanca-Settat pour maximiser la population couverte dans le temps d'accès adapté à chaque niveau ?*

- **Territoire :** Région Casablanca-Settat (code géographique HCP `06`), **9 provinces et préfectures**, **153 communes** (**19 448 km²**, **7 688 967 habitants** au RGPH 2024).
- **Système de coordonnées unique :** **`EPSG:26191`** (*Merchich / Nord Maroc*).

---

## Organisation du dépôt par phase

Toutes les ressources du projet (documentation, scripts, schémas SQL, données et preuves) sont classées directement dans le dossier de leur phase :

| Phase | Séance | Dossier | Statut | Contenu principal |
|---|---|---|---|---|
| **Phase 0** — Cadrage et audit des sources | Séance 2 | [`Phase_0_Cadrage_et_Audit_Sources/`](Phase_0_Cadrage_et_Audit_Sources/) | ✅ Réalisé | [`README.md`](Phase_0_Cadrage_et_Audit_Sources/README.md) (cadrage complet), [`SOURCES.md`](Phase_0_Cadrage_et_Audit_Sources/SOURCES.md), scripts de test d'accès et échantillons dans [`preuves/`](Phase_0_Cadrage_et_Audit_Sources/preuves/) |
| **Phase 1** — Acquisition et collecte | Séance 3 | [`Phase_1_Acquisition_et_Collecte/`](Phase_1_Acquisition_et_Collecte/) | ✅ Réalisé | [`README.md`](Phase_1_Acquisition_et_Collecte/README.md) (documentation collecte), [`scripts/`](Phase_1_Acquisition_et_Collecte/scripts/) (`collecte.py`, `controle_collecte.py`), [`donnees_brutes/`](Phase_1_Acquisition_et_Collecte/donnees_brutes/) (`manifest.json` SHA-256, couches `EPSG:26191`), [`preuves/`](Phase_1_Acquisition_et_Collecte/preuves/) (`controle_collecte.md`, `carte_controle.png`, projet QGIS), [`uml/`](Phase_1_Acquisition_et_Collecte/uml/) |
| **Phase 2** — Pré-traitement et géodatabase PostGIS | Séance 4 | [`Phase_2_Pretraitement_et_Geodatabase/`](Phase_2_Pretraitement_et_Geodatabase/) | ✅ Réalisé (79 centres comptés en position approchée, documentés) | [`README.md`](Phase_2_Pretraitement_et_Geodatabase/README.md), [`scripts/`](Phase_2_Pretraitement_et_Geodatabase/scripts/) (`nettoyage.py`, `geocodage_essp.py`, `import_postgis.py`), [`modelisation_mcd_mld/MCD_MLD.drawio`](Phase_2_Pretraitement_et_Geodatabase/modelisation_mcd_mld/MCD_MLD.drawio), [`sql/`](Phase_2_Pretraitement_et_Geodatabase/sql/) (`Schema.sql`, `TestContraintes.sql`, `Requetesmétier.sql`), [`preuves/`](Phase_2_Pretraitement_et_Geodatabase/preuves/) (rapports de nettoyage, géocodage et import) |
| **Phase 3** — Traitement et Geo-AI | Séance 5 | [`Phase_3_Traitement_et_GeoAI/`](Phase_3_Traitement_et_GeoAI/) | ✅ Réalisé | [**zones mal desservies**](Phase_3_Traitement_et_GeoAI/preuves/rapport_zones.md), [`README.md`](Phase_3_Traitement_et_GeoAI/README.md) (choix et limites), [`scripts/`](Phase_3_Traitement_et_GeoAI/scripts/) (réseau piéton, accessibilité, contraintes de localisation, variables, modèle, zones), [`sql/`](Phase_3_Traitement_et_GeoAI/sql/), [`preuves/`](Phase_3_Traitement_et_GeoAI/preuves/) (rapports, cartes, matrices de confusion), règles du [référentiel EPPIG 2016](Phase_3_Traitement_et_GeoAI/references/) |
| **Phase 4** — Contrôle qualité | Séance 6 | [`Phase_4_Controle_Qualite/`](Phase_4_Controle_Qualite/) | ✅ Réalisé (sources des PDF à confirmer) | [`README.md`](Phase_4_Controle_Qualite/README.md), [`scripts/`](Phase_4_Controle_Qualite/scripts/) (contrôle, comparaison), [`comparaison_v1_v2.md`](Phase_4_Controle_Qualite/preuves/comparaison_v1_v2.md), [rapport v2](Phase_4_Controle_Qualite/preuves/v2/rapport_qualite.md), [`relecture_metier.csv`](Phase_4_Controle_Qualite/corrections/relecture_metier.csv) |
| **Phase 5** — Diffusion et recommandations | Séance 7 | [`Phase_5_Diffusion_et_Recommandations/`](Phase_5_Diffusion_et_Recommandations/) | ✅ Réalisé | [`README.md`](Phase_5_Diffusion_et_Recommandations/README.md), [**exécuter le pipeline complet**](Phase_5_Diffusion_et_Recommandations/docs/README_pipeline.md) (`run_pipeline.py`), [`sql/`](Phase_5_Diffusion_et_Recommandations/sql/) (généralisation, jointures, recommandations), [`service/`](Phase_5_Diffusion_et_Recommandations/service/) (pg_featureserv, Docker), [`webmap/`](Phase_5_Diffusion_et_Recommandations/webmap/) (MapLibre), [note de recommandations](Phase_5_Diffusion_et_Recommandations/docs/note_recommandations.md), [architecture](Phase_5_Diffusion_et_Recommandations/docs/architecture.png), [preuve de rejeu](Phase_5_Diffusion_et_Recommandations/preuves/rejeu/) |
