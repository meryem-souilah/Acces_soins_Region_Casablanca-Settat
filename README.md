# Accès aux soins dans la région Casablanca-Settat

Projet du module **Géodata appliquée** — *Geo-AI appliqué à un défi spatial* (élèves ingénieurs 3ᵉ année).

> **Défi spatial :** *Où implanter quel type d'offre de soins dans la région Casablanca-Settat pour maximiser la population couverte dans le temps d'accès adapté à chaque niveau ?*

| | |
| --- | --- |
| **Territoire** | Région Casablanca-Settat (code HCP `06`) : 9 provinces et préfectures, 153 communes, 19 448 km², 7 688 967 habitants (RGPH 2024) |
| **CRS de travail** | `EPSG:26191` (*Merchich / Nord Maroc*) ; diffusion web en `EPSG:4326` |
| **Outils** | Python 3.11 (conda `geodata-sante`), PostgreSQL 16 + PostGIS 3.4, QGIS, scikit-learn, pg_featureserv (Docker), MapLibre GL JS |
| **Reproductibilité** | une commande rejoue tout le projet, des données brutes à la webmap (42,6 min, dernier rejeu du 2 décembre 2026) |

---

## Résultats clés

- **2 443 230 habitants (31,8 %)** vivent à plus de **30 min à pied** du centre de santé public de premier recours le plus proche (norme CSU-1 du référentiel EPPIG 2016, marche à 4,6 km/h).
- Le déficit est surtout **piéton** : en voiture, 99 % des habitants atteignent le premier recours en 15 min.
- Provinces les plus touchées en part de population : **Sidi Bennour (65,9 %)**, Benslimane (58,3 %), El Jadida (51,0 %), Settat (49,3 %).
- Les **10 communes prioritaires** (Moulay Abdellah Amghar, Bouskoura, Casablanca, Chtouka, Saniat Berguig…) regroupent 792 147 habitants mal desservis, soit 32 % du total.
- **Geo-AI** : une forêt aléatoire reconnaît les zones mal desservies à partir de 21 variables de contexte, sans connaître la position des centres (F1 macro 0,736 sur le jeu de test, 6 modèles comparés).
- **Contrôle qualité** : la base v2 passe de 224 à 190 infractions aux règles de cohérence par rapport à la v1.

<p align="center">
  <img src="Phase_3_Traitement_et_GeoAI/preuves/carte_zones_mal_desservies.png" alt="Carte des zones mal desservies de la région Casablanca-Settat" width="720">
</p>

Détails : [rapport des zones mal desservies](Phase_3_Traitement_et_GeoAI/preuves/rapport_zones.md) · [rapport du modèle](Phase_3_Traitement_et_GeoAI/preuves/rapport_modele.md) · [note de recommandations](Phase_5_Diffusion_et_Recommandations/docs/note_recommandations.md).

---

## Démarrage rapide

### 1. Prérequis

| Élément | Version testée |
| --- | --- |
| Windows | 11 (seul système testé) |
| Anaconda / Miniconda | Python 3.11 |
| PostgreSQL + PostGIS | 16 + 3.4 |
| Docker Desktop | facultatif, pour le service de diffusion |

### 2. Installer l'environnement

```bat
git clone https://github.com/meryem-souilah/Acces_soins_Region_Casablanca-Settat.git
cd Acces_soins_Region_Casablanca-Settat
conda env create -f Phase_1_Acquisition_et_Collecte\environment.yml
conda activate geodata-sante
```

Créer à la racine un fichier `.env` (ignoré par Git) contenant le mot de passe PostgreSQL :

```ini
PGPASSWORD=votre_mot_de_passe
```

### 3. Fournir les entrées non versionnées

Certaines entrées ne sont pas dans le dépôt (taille ou conditions d'utilisation) ; le pipeline les vérifie au départ et s'arrête si elles manquent :

| Fichier (dans `Phase_1_Acquisition_et_Collecte/donnees_brutes/`) | Contenu |
| --- | --- |
| `msps/essp_casablanca_settat_2022.xlsx` | liste des centres du Ministère de la Santé |
| `sante_pdf/niveau1.pdf`, `sante_pdf/niveau2.pdf` | établissements géolocalisés (relevés Google Maps / OpenStreetMap, non officiels) |
| `osm_routes/` | archive routière Geofabrik (plus de 100 Mo) |

### 4. Lancer le pipeline complet

```bat
python Phase_5_Diffusion_et_Recommandations\scripts\run_pipeline.py --verifier-seulement
python Phase_5_Diffusion_et_Recommandations\scripts\run_pipeline.py --base acces_soins_rejeu
```

Options, étapes, dépannage et limites : [**README du pipeline**](Phase_5_Diffusion_et_Recommandations/docs/README_pipeline.md).

### 5. Ouvrir la webmap

```bat
cd Phase_5_Diffusion_et_Recommandations\webmap
python -m http.server 8080 --bind 127.0.0.1
```

Puis ouvrir **http://localhost:8080** (et non `127.0.0.1`, à cause du CORS). Sans le service Docker, la webmap lit l'export statique `webmap/donnees/`.

---

## Architecture

<p align="center">
  <img src="Phase_5_Diffusion_et_Recommandations/docs/architecture.png" alt="Architecture du pipeline, des données brutes à la webmap" width="720">
</p>

```
Sources (HCP, OSM, WorldPop, Ministère, PDF)
   └─ Phase 1  collecte, découpe, reprojection EPSG:26191, manifeste SHA-256
       └─ Phase 2  nettoyage, géocodage, géodatabase PostGIS (schéma sante)
           └─ Phase 3  réseau piéton, temps d'accès, zones mal desservies, modèles Geo-AI
               └─ Phase 4  contrôle qualité automatique, comparaison v1 / v2
                   └─ Phase 5  schéma diffusion, pg_featureserv, webmap, recommandations
```

---

## Organisation du dépôt

Chaque phase a son dossier, avec sa documentation, ses scripts, son SQL, ses données et ses preuves.

| Phase | Séance | Dossier | Contenu principal |
| --- | --- | --- | --- |
| **0** — Cadrage et audit des sources | 2 | [`Phase_0_Cadrage_et_Audit_Sources/`](Phase_0_Cadrage_et_Audit_Sources/) | [cadrage](Phase_0_Cadrage_et_Audit_Sources/README.md) (question, niveaux de soins, CRS, méthode), [`SOURCES.md`](Phase_0_Cadrage_et_Audit_Sources/SOURCES.md), tests d'accès aux sources |
| **1** — Acquisition et collecte | 3 | [`Phase_1_Acquisition_et_Collecte/`](Phase_1_Acquisition_et_Collecte/) | [documentation de la collecte](Phase_1_Acquisition_et_Collecte/README.md), `collecte.py`, `controle_collecte.py`, [`donnees_brutes/`](Phase_1_Acquisition_et_Collecte/donnees_brutes/) (`manifest.json` SHA-256), carte et projet QGIS de contrôle |
| **2** — Pré-traitement et géodatabase PostGIS | 4 | [`Phase_2_Pretraitement_et_Geodatabase/`](Phase_2_Pretraitement_et_Geodatabase/) | [README](Phase_2_Pretraitement_et_Geodatabase/README.md), nettoyage, géocodage, intégration des PDF, [MCD / MLD](Phase_2_Pretraitement_et_Geodatabase/modelisation_mcd_mld/MCD_MLD.drawio), [`sql/`](Phase_2_Pretraitement_et_Geodatabase/sql/) (schéma, tests de contraintes, requêtes métier) |
| **3** — Traitement et Geo-AI | 5 | [`Phase_3_Traitement_et_GeoAI/`](Phase_3_Traitement_et_GeoAI/) | [README](Phase_3_Traitement_et_GeoAI/README.md) (choix et limites), réseau piéton, accessibilité, 21 variables, 6 modèles, [zones mal desservies](Phase_3_Traitement_et_GeoAI/preuves/rapport_zones.md), [référentiel EPPIG 2016](Phase_3_Traitement_et_GeoAI/references/) |
| **4** — Contrôle qualité | 6 | [`Phase_4_Controle_Qualite/`](Phase_4_Controle_Qualite/) | [README](Phase_4_Controle_Qualite/README.md), complétude, 21 règles de cohérence, outliers, [rapport v2](Phase_4_Controle_Qualite/preuves/v2/rapport_qualite.md), [comparaison v1 / v2](Phase_4_Controle_Qualite/preuves/comparaison_v1_v2.md) |
| **5** — Diffusion et recommandations | 7 | [`Phase_5_Diffusion_et_Recommandations/`](Phase_5_Diffusion_et_Recommandations/) | [README](Phase_5_Diffusion_et_Recommandations/README.md), [pipeline complet](Phase_5_Diffusion_et_Recommandations/docs/README_pipeline.md), service pg_featureserv, webmap MapLibre, [recommandations](Phase_5_Diffusion_et_Recommandations/docs/note_recommandations.md), [preuve de rejeu](Phase_5_Diffusion_et_Recommandations/preuves/rejeu/) |

---

## Sources de données

| Donnée | Producteur | Usage |
| --- | --- | --- |
| Limites communales (ADM3) | HCP, via OCHA / HDX | unité d'analyse, jointures |
| Population légale RGPH 2024 | HCP | population par commune |
| Population maillée 100 m (2020) | WorldPop | répartition de la demande dans les hexagones H3 |
| Établissements de santé, réseau routier | OpenStreetMap (Overpass, Geofabrik) | offre de soins, graphe piéton et routier |
| Liste des ESSP 2022 | Ministère de la Santé | centres publics de premier recours |
| Listes PDF de niveaux 1 à 3 | relevés Google Maps / OpenStreetMap (nov. 2026) | positions des centres, hôpitaux et cliniques |
| Normes d'accessibilité | Référentiel EPPIG 2016 | seuil de 30 min à pied pour le premier recours |

Inventaire complet, licences et URL : [`SOURCES.md`](Phase_1_Acquisition_et_Collecte/SOURCES.md).

---

## Limites

- Les listes PDF ne sont **pas officielles** ni exhaustives ; 79 centres sont en position approchée (centre de population de leur commune).
- Le modèle Geo-AI **ne remplace pas** le calcul réseau : il sert à comprendre les facteurs associés au déficit.
- La collecte en ligne n'est pas rejouable à l'identique (OSM évolue) ; le pipeline travaille donc sur des données brutes figées et contrôlées par empreinte.
- Testé uniquement sous Windows 11.

Détails : section « Limites » de chaque README de phase.
