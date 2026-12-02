# Phase 5 — Diffusion, recommandations et intégration finale

Projet **Géodata appliquée** · Accès aux soins, région Casablanca-Settat.

> Où sont les populations à plus de 30 min à pied d'un centre de santé public de premier recours, et que faire
> en priorité ? **2 443 230 habitants sur 7 688 968 (31,8 %)** sont concernés.

| Livrable | Où |
| --- | --- |
| **Exécuter le pipeline complet** (prérequis, commande, dépannage, limites) | [`docs/README_pipeline.md`](docs/README_pipeline.md) |
| Schéma d'architecture | [`docs/architecture.png`](docs/architecture.png) ([SVG](docs/architecture.svg)) |
| Note de recommandations (5, priorisées, justifiées) | [`docs/note_recommandations.md`](docs/note_recommandations.md) |
| Script de démonstration et questions probables | [`docs/script_demonstration.md`](docs/script_demonstration.md) |
| Preuve de rejeu (journaux et bilan) | [`preuves/rejeu/`](preuves/rejeu/) |
| Service de diffusion (pg_featureserv, Docker) | [`service/`](service/) |
| Webmap MapLibre | [`webmap/`](webmap/) |

## Contenu

| Dossier | Rôle |
| --- | --- |
| [`sql/`](sql/) | `01_generalisation` (simplification, agrégation), `02_jointures` (commune, province, zone de service), `03_recommandations`, `04_lecteur` (droits en lecture seule) |
| [`scripts/`](scripts/) | `run_pipeline.py` (orchestration), `appliquer_sql.py`, `creer_lecteur.py`, `recommandations.py`, `export_webmap.py`, `chiffres_cles.py` |
| [`references/`](references/) | chiffres clés attendus et empreintes des données brutes, pour prouver qu'un rejeu donne le même résultat |

## Démarrage rapide

```bat
set PY=C:\Users\pc\anaconda3-pbe\envs\geodata-sante\python.exe
cd Phase_5_Diffusion_et_Recommandations\service
docker compose --env-file ../../.env up -d
cd ..\webmap
%PY% -m http.server 8080 --bind 127.0.0.1
```

Puis ouvrir **http://localhost:8080** (pas `127.0.0.1`). La barre d'outils propose la recherche d'une commune, la vue régionale, la fenêtre « Méthode et sources » et la bascule jour / nuit (le thème suit le système, ou `?theme=clair` / `?theme=sombre`). Si le service est arrêté, la webmap lit l'export
statique `webmap/donnees/`.

## Réserves

Sources PDF non officielles (Google Maps / OpenStreetMap), positions approchées pour 79 centres, modèle Geo-AI qui
ne remplace pas le calcul réseau : voir la note de recommandations et le README du pipeline.
