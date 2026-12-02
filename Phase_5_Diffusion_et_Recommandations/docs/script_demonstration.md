# Soutenance : script de démonstration (25 min) et préparation des questions

Séance 7. Format du cours : 25 min de démonstration live, puis 45 min de revue de code et de questions.
Pas de slides de développement : un écran de terminal, un écran de carte.

## Avant d'entrer (10 min avant)

| À faire | Commande ou action |
| --- | --- |
| Démarrer Docker Desktop | icône verte |
| Lancer le service de diffusion | `cd Phase_5_Diffusion_et_Recommandations/service` puis `docker compose --env-file ../../.env up -d` |
| Servir la webmap | `cd ../webmap` puis `python -m http.server 8080 --bind 127.0.0.1` |
| Ouvrir la webmap | `http://localhost:8080` (pas `127.0.0.1` : l'origine autorisée est `localhost`). Le thème suit le système ; `?theme=clair` ou `?theme=sombre` impose l'un des deux |
| Vérifier le service | `http://localhost:9000/collections` doit lister 8 couches |
| Ouvrir le dernier bilan de rejeu | `preuves/rejeu/<date>/bilan.md` |
| Fermer les fenêtres inutiles | le mot de passe de `.env` ne doit pas apparaître à l'écran |

**Plan B** si Docker ou la base tombent : la webmap lit `webmap/donnees/*.geojson` (bandeau jaune « données de l'export statique »). La démonstration continue.

## Déroulé

| Min | Écran | Ce qu'on dit et ce qu'on montre |
| --- | --- | --- |
| 0-3 | Terminal | **Défi** : où sont les populations à plus de 30 min à pied d'un centre de santé public de premier recours, dans la région Casablanca-Settat ? Utilisateurs : planificateurs de santé, délégations provinciales. Résultat : 2 443 230 habitants sur 7 688 968 (31,8 %). |
| 3-8 | Terminal | **Pipeline rejouable.** `python run_pipeline.py --liste` : 24 étapes, des données brutes à la webmap. Ouvrir le dernier `bilan.md` : date, base vierge `acces_soins_rejeu`, durée, code de sortie 0 à chaque étape, chiffres clés identiques à la référence. Insister : aucune intervention manuelle, les entrées externes sont vérifiées par empreinte SHA-256. |
| 8-12 | Terminal | **Démo live courte** : `python run_pipeline.py --de p5_sql --a p5_export`. Les vues, les recommandations, la note et l'export se régénèrent en moins d'une minute. Montrer `docs/note_recommandations.md` qui vient d'être réécrite. |
| 12-14 | Navigateur, `/collections` | **Service** : OGC API Features (pg_featureserv, conteneur Docker épinglé). 8 couches, compte en lecture seule, schéma `diffusion` seul. Ouvrir `.../diffusion.commune_zone/items.json?limit=2` : du GeoJSON. |
| 14-21 | Webmap | **Parcours** : (0) barre d'outils : recherche d'une commune (taper « Bouskoura »), bascule jour / nuit, vue régionale, fenêtre « Méthode et sources » ; (1) vue régionale, gradient des communes ; (2) clic sur Moulay Abdellah Amghar : 73,6 % mal desservis, position approchée signalée ; (3) bouton R3 : 6 provinces entourées, Sidi Bennour 66 % ; (4) bouton R2 : foyers à plus de 60 min ; (5) case hexagones : détail à Casablanca ; (6) légende et survol. |
| 21-25 | Webmap, panneau | **Recommandations** : lire R1 à R3, puis R4 et R5 avec leurs réserves. Conclure sur les limites : positions approchées, sources non officielles, modèle qui ne remplace pas le calcul réseau. |

## Les 5 recommandations en une phrase

| # | Message | Preuve |
| --- | --- | --- |
| R1 | Cibler 10 communes (792 147 habitants mal desservis, 32 % du total) | `zone_commune`, rang de priorité |
| R2 | Implanter un centre de niveau 1 dans les 20 plus grands foyers à plus de 60 min (241 659 habitants) | `zone_foyer` |
| R3 | Alerte sur 6 provinces au-dessus de 40 % (Sidi Bennour 66 %, Benslimane 58 %, El Jadida 51 %, Settat 49 %, Nouaceur 47 %, Berrechid 40 %) | `province_zone` |
| R4 | Vérifier sur le terrain les positions approchées avant tout investissement (70 849 habitants dans 10 communes) | Phase 4 |
| R5 | Étudier un conventionnement des cabinets privés (592 988 habitants couverts en scénario de comparaison) | `v_effet_cabinets` |

## Questions probables, et la réponse honnête

| Question | Réponse |
| --- | --- |
| Pourquoi Casablanca est-elle dans R1, avec 9,3 % de mal desservis ? | R1 classe par habitants-minutes en excès, donc par volume : 300 408 habitants à plus de 30 min. En proportion, Casablanca est la mieux desservie. C'est écrit dans la note. |
| Pourquoi 30 min à pied ? | Norme CSU-1 du référentiel EPPIG 2016 pour le premier recours. Les autres temps (voiture, niveaux 2 et 3) sont des scénarios de sensibilité. |
| Pourquoi les cabinets privés ne comptent-ils pas ? | Choix du groupe : le résultat principal ne porte que sur le public. Ils sont dans R5 comme comparaison (22,2 % au lieu de 31,8 %). Le tableau des niveaux du cadrage les cite au niveau 1. |
| Que vaut le modèle Geo-AI ? | Il ne remplace pas le calcul réseau. Forêt aléatoire, validation spatiale par blocs : F1 macro 0,736, ROC-AUC 0,840 ; détecte 93 % des hexagones mal desservis, mais seulement 52 % des desservis. Gain modeste sur la classe majoritaire (86,5 % contre 84,2 %). |
| D'où viennent les données ? | OpenStreetMap, WorldPop recalé sur le RGPH 2024, liste du Ministère (2022), deux PDF issus de Google Maps et d'OpenStreetMap : ces deux PDF sont non officiels et soumis à des conditions d'utilisation. |
| Le rejeu donne-t-il exactement les mêmes chiffres ? | Oui pour les données, les zones, les recommandations et le modèle retenu. Un seul écart, affiché dans le bilan : le gradient boosting (non retenu) a choisi d'autres hyperparamètres (F1 0,729 puis 0,733) car deux réglages sont quasi à égalité en validation croisée. |
| Le pipeline est-il vraiment rejouable ? | Oui, depuis les données brutes figées (empreintes SHA-256 vérifiées au départ). Une re-collecte en ligne (`--collecter`) est possible mais change les données, car OpenStreetMap évolue : nous l'avons constaté et l'avons rendue explicite. |
| Pourquoi pg_featureserv et pas GeoServer ? | La consigne accepte les deux. pg_featureserv se déploie en un conteneur et se configure par fichier, donc se rejoue sans clic. Il sert de l'OGC API Features, pas du WMS/WFS. |
| Qualité : avez-vous corrigé 80 % des anomalies ? | Section « Taux de correction » de `Phase_4_Controle_Qualite/preuves/comparaison_v1_v2.md`. Sur les 25 anomalies non ambiguës (E05, E06, E07) : 24 corrigées, soit 96 %. Sur l'ensemble des 224 anomalies de la v1 : 34 corrigées, soit 15 %, car les 199 autres sont ambiguës (positions approchées, empilements, écarts de population) et demandent une collecte. La définition de « non ambiguë » est notre choix et a été posée après les résultats : le dire. |
| Que feriez-vous avec plus de temps ? | Relever sur le terrain les 79 positions approchées ; remplacer la vitesse de marche uniforme par une prise en compte du relief ; ajouter le transport collectif ; valider R2 avec l'aptitude des terrains. |

## Questions à poser à l'autre groupe (2-3, notées)

1. Votre pipeline repart-il des données brutes figées ou d'une re-collecte en ligne, et comment garantissez-vous que les résultats ne dérivent pas quand la source change ?
2. Quelle part de vos anomalies est « non ambiguë » selon votre définition, et sur quoi repose le taux de correction que vous annoncez ?
3. Comment avez-vous évité la fuite d'information entre vos variables explicatives et votre cible dans le modèle Geo-AI ?

## Revue de code : où regarder

| Sujet | Fichier |
| --- | --- |
| Orchestration, préparation, garde-fous | `scripts/run_pipeline.py` |
| Généralisation et agrégation | `sql/01_generalisation.sql` |
| Jointures spatiales, zone de service | `sql/02_jointures.sql` |
| Recommandations calculées | `sql/03_recommandations.sql` |
| Droits du service (lecture seule) | `sql/04_lecteur.sql`, `scripts/creer_lecteur.py` |
| Service | `service/docker-compose.yml`, `service/pg_featureserv.toml` |
| Webmap | `webmap/index.html`, `webmap/style.js` |
