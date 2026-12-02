# Exécuter le pipeline complet

Projet **Géodata appliquée** · Accès aux soins de premier recours, région Casablanca-Settat · CRS de travail **EPSG:26191**, diffusion en **EPSG:4326**.

Une seule commande rejoue tout, des données brutes à la webmap et aux recommandations, sans aucune
intervention manuelle :

```bat
python Phase_5_Diffusion_et_Recommandations\scripts\run_pipeline.py --base acces_soins_rejeu
```

![Architecture du pipeline](architecture.png)

Source du schéma : [`architecture.svg`](architecture.svg).

## 1. Prérequis

| Élément | Version testée | Remarque |
| --- | --- | --- |
| Windows | 11 | Le plantage MKL de numpy est corrigé dans `config.py` des Phases 1 et 2 |
| Python (conda) | 3.11.17, environnement `geodata-sante` | `conda env create -f Phase_1_Acquisition_et_Collecte\environment.yml` |
| PostgreSQL + PostGIS | 16 + PostGIS 3.4 | le compte `postgres` crée les bases ; le mot de passe est dans `.env` |
| Docker Desktop | 29 | seulement pour le service de diffusion (option `--sans-docker`) |
| Navigateur | récent | la webmap utilise MapLibre GL JS 4.7.1 (CDN) |

Le fichier `.env` à la racine (ignoré par Git) contient `PGPASSWORD=...`. Le pipeline y ajoute
`LECTEUR_PASSWORD`, mot de passe aléatoire du compte en lecture seule du service. Les deux ne doivent jamais
être commités.

**Entrées à fournir** (non produites par un script ; le pipeline les vérifie au départ et s'arrête sinon) :

| Fichier | Contenu |
| --- | --- |
| `Phase_1.../donnees_brutes/msps/essp_casablanca_settat_2022.xlsx` | liste des centres du Ministère de la Santé |
| `Phase_1.../donnees_brutes/sante_pdf/niveau1.pdf`, `niveau2.pdf` | centres, hôpitaux et cliniques avec positions (Google Maps / OpenStreetMap, non officiels, ignorés par Git) |
| `Phase_1.../donnees_brutes/hcp/tableaux_bruts_region.csv` | population légale RGPH 2024 |
| `Phase_1.../donnees_brutes/limites/`, `osm_sante/`, `worldpop/`, `osm_routes/` | limites, santé, population, routes (archive Geofabrik de plus de 100 Mo, hors Git) |

## 2. Lancer

Depuis la racine du dépôt, avec le Python de `geodata-sante` :

```bat
set PY=C:\Users\pc\anaconda3-pbe\envs\geodata-sante\python.exe
%PY% Phase_5_Diffusion_et_Recommandations\scripts\run_pipeline.py --liste
%PY% Phase_5_Diffusion_et_Recommandations\scripts\run_pipeline.py --base acces_soins_rejeu --port-service 9001
```

- `--liste` affiche les étapes et leur durée indicative.
- `--base` désigne la base cible. Elle est créée à l'import ; la base `<base>_avant` reçoit la version v1
  nécessaire à la comparaison de la Phase 4. **Une base existante n'est jamais écrasée sans `--ecraser`.**
- Chaque étape écrit son journal dans `Phase_5_Diffusion_et_Recommandations/preuves/rejeu/<horodatage>/`, avec un
  bilan (`bilan.md`, `bilan.json`) : durées, codes de sortie, version du dépôt, empreintes des entrées.
- L'exécution s'arrête à la première étape en échec et affiche la fin de son journal.

| Option | Effet |
| --- | --- |
| `--de ID`, `--a ID`, `--sauter ID...` | reprise ou exécution partielle |
| `--ecraser` | autorise la recréation d'une base existante |
| `--sans-docker` | ne lance pas le service de diffusion |
| `--port-service N` | port local du service (9000 par défaut) |
| `--reseau` | géocodage : interroger Nominatim et Overpass (sinon caches) |
| `--collecter` | ajoute la **collecte en ligne** de la Phase 1 (voir section 5) |
| `--figer-entrees` | enregistre les empreintes SHA-256 des données brutes comme référence |
| `--verifier-seulement` | contrôle l'environnement et les entrées, sans rien exécuter |

## 3. Les étapes

| Phase | Étapes | Scripts | Résultat |
| --- | --- | --- | --- |
| 1 | `p1_controle` | `controle_collecte.py` | contrôle du CRS, de l'emprise et des volumes des données brutes |
| 2 | `p2_nettoyage`, `p2_geocodage`, `p2_pdf`, `p2_import_v1`, `p2_import_v2` | `nettoyage.py`, `geocodage_essp.py`, `extraction_pdf.py`, `integration_pdf.py`, `import_postgis.py` | géométries validées, centres positionnés, PDF intégrés, base PostGIS `sante`, sauvegarde `.backup` |
| 3 | `p3_v1_*` puis `p3_v2_*` (00 à 04, puis 05 pour la v2) | `00_reseau_pieton.py` à `05_zones_mal_desservies.py` | réseau piéton, temps d'accès, variables, 6 modèles, zones, communes et foyers mal desservis |
| 4 | `p4_comparaison` | `05_comparaison.py` (lance `03_rapport_qualite.py` pour v1 et v2) | rapports qualité v1 et v2, comparaison, taux de correction |
| 5 | `p5_sql`, `p5_lecteur`, `p5_note`, `p5_export`, `p5_service`, `p5_chiffres` | `appliquer_sql.py` (SQL 01 à 03), `creer_lecteur.py`, `recommandations.py`, `export_webmap.py`, `run_pipeline.py` | schéma `diffusion`, note de recommandations, GeoJSON de repli, service pg_featureserv, comparaison aux chiffres de référence |

La v1 est exécutée avant la v2 : les fichiers de preuves partagés (rapports, cartes) reflètent ainsi la v2,
la version finale.

## 4. Preuve de reproductibilité

L'étape finale compare les chiffres clés de la base reconstruite à `references/chiffres_attendus.json` :
nombre d'établissements, population mal desservie par province, hexagones par gravité, métriques des modèles,
recommandations. Les valeurs sont déterministes (graines fixées, tri des lectures), sans date ni durée.

Le résultat est dans `bilan.md` : « **IDENTIQUES à la référence** » ou la liste des chiffres qui diffèrent.

La comparaison est **exacte** pour tous les chiffres et pour le modèle retenu. Pour les modèles candidats non retenus, une tolérance de 0,01 sur F1 et ROC-AUC est appliquée et **affichée** dans le bilan : la recherche d'hyperparamètres peut départager autrement deux réglages quasi à égalité (voir le dernier rejeu).

## 5. Ce qui est rejouable, et ce qui ne l'est pas

- **Rejouable à l'identique** : tout ce qui part des données brutes figées. Leurs empreintes SHA-256 sont
  contrôlées avant de commencer ; un fichier modifié arrête le pipeline.
- **Non rejouable à l'identique : la collecte en ligne.** OpenStreetMap, Overpass et Geofabrik évoluent chaque
  jour. Relancer `collecte.py` remplace les données brutes par un extrait du jour et change les résultats. Nous
  l'avons constaté : un lancement imprévu de la collecte a remplacé les limites communales par un extrait plus
  récent (les fichiers ont été restaurés depuis Git). La collecte est donc **désactivée par défaut** ; `--collecter`
  l'active explicitement, et `--figer-entrees` fixe alors une nouvelle référence.
- **Géocodage** : les réponses Nominatim sont mises en cache (`donnees_propres/cache_nominatim.json`). Le pipeline
  les réutilise (`--sans-reseau`) ; `--reseau` interroge de nouveau le service.
- **Décisions humaines versionnées** : `Phase_2.../corrections/` (positions saisies, niveaux relus) est une entrée
  du pipeline, pas une correction faite pendant l'exécution.

## 6. Service de diffusion et webmap

| Élément | Détail |
| --- | --- |
| Service | `pg_featureserv` 1.3.1 dans Docker (image épinglée par empreinte), OGC API Features, `http://localhost:9000/collections` |
| Sécurité | compte `lecteur_diffusion` (SELECT seul sur le schéma `diffusion`), CORS limité à `http://localhost:8080`, schéma `sante` non publié, aucun cabinet privé exposé |
| Couches | communes, provinces, foyers, établissements, recommandations, cibles, zone de service, hexagones |
| Webmap | `webmap/index.html` (MapLibre GL JS), à servir avec `python -m http.server 8080 --bind 127.0.0.1` depuis `webmap/`, puis ouvrir `http://localhost:8080` |
| Repli | `webmap/donnees/*.geojson` (écrits par `export_webmap.py`) : lus automatiquement si le service ne répond pas |

La liste des couches est lue au démarrage du service : après toute relance des scripts SQL, relancer le service
(`docker compose --env-file ../../.env restart`).

## 7. Dépannage

| Symptôme | Cause probable | Remède |
| --- | --- | --- |
| « la base … existe déjà » | protection contre l'écrasement | choisir une autre `--base`, ou `--ecraser` |
| « donnée brute modifiée depuis la référence » | un fichier de `donnees_brutes/` a changé | le restaurer depuis Git ; sinon `--accepter-nouvelles-entrees` (résultats différents) |
| « entrée manquante » | PDF, archive Geofabrik ou liste du Ministère absents | les placer dans `donnees_brutes/` |
| « Docker n'est pas démarré » | Docker Desktop arrêté | le démarrer, ou `--sans-docker` |
| Étape terminée avec le code `3228369023` (`0xC06D007F`) | plantage de numpy avec Intel MKL | vérifier que le script importe `config.py` en premier (variable `MKL_THREADING_LAYER`) |
| Webmap vide, message rouge | service arrêté et export statique absent | `docker compose up -d`, ou `python scripts/export_webmap.py` |
| Webmap : erreur CORS | page ouverte sur `127.0.0.1` | ouvrir `http://localhost:8080` |
| `/collections` vide | géométries sans SRID déclaré, ou service lancé avant les vues | rejouer `p5_sql`, puis relancer le service |

## 8. Limites

- Le pipeline complet est long (voir le dernier bilan) ; la Phase 3 est exécutée deux fois (v1 et v2).
- Les listes PDF viennent de Google Maps et d'OpenStreetMap : non officielles, non exhaustives, conditions
  d'utilisation à vérifier avant réutilisation ; elles contiennent des noms de médecins et ne sont pas versionnées.
- Les tuiles du fond de carte (Esri) et les polices (Google Fonts) exigent une connexion internet.
- Testé sous Windows 11 uniquement.

## 9. Dernier rejeu (2 décembre 2026)

Rejeu complet sur deux bases vides, `acces_soins_rejeu` et `acces_soins_rejeu_avant`, sans toucher à la base de
travail `acces_soins`. Bilan complet : [`preuves/rejeu/20261202_224027/bilan.md`](../preuves/rejeu/20261202_224027/bilan.md).

| Phase | Durée | Étape la plus longue |
| --- | --- | --- |
| 1 contrôle | 1,6 min | contrôle et carte (matplotlib) |
| 2 pré-traitement | 14,1 min | import PostGIS de la v1 : 10,6 min |
| 3 traitement et Geo-AI (v1 puis v2) | 26 min | modèles de la v2 : 10 min |
| 4 qualité | 0,7 min | |
| 5 diffusion | 0,2 min | |
| **Total** | **42,6 min** | 23 étapes, toutes avec le code de sortie 0 |

- **Aucune intervention manuelle** entre le lancement et le bilan.
- **Service** : 8 couches publiées et 153 communes servies (port 9001), contrôlés par le pipeline.
- **Chiffres clés** : tous identiques à la référence (2 443 230 habitants mal desservis, 31,8 %, mêmes parts par
  province, mêmes recommandations, même comparaison v1 / v2 de la Phase 4 : 224 puis 190 infractions), **modèle
  retenu compris** (forêt aléatoire, F1 macro 0,736). **Un écart toléré** : le gradient boosting, non retenu, a
  choisi d'autres hyperparamètres (F1 macro 0,729 puis 0,733), car deux réglages sont quasi à égalité en validation
  croisée. Ce n'est pas une différence de données : c'est une instabilité de la recherche d'hyperparamètres.
- **Version du dépôt** : le rejeu a été lancé avec des fichiers non commités (voir le bilan) ; il prouve le
  fonctionnement du code tel qu'il est dans le dossier de travail.
- **Incident** : le premier essai a relancé la collecte en ligne, ce qui a remplacé des données brutes (voir
  section 5). Les fichiers ont été restaurés depuis Git, la collecte désactivée par défaut et le contrôle d'empreintes
  ajouté. Un autre défaut a été trouvé et corrigé en chemin : le correctif MKL manquait à la Phase 1.
