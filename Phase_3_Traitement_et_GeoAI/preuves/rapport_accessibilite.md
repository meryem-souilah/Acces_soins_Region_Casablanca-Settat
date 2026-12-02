# Rapport d'accessibilité — règles du référentiel, géotraitement et réseau

Exécuté le 2026-12-02 22:09 UTC par `scripts/01_accessibilite.py`. Couches en EPSG:26191.

## Règles métier

Source : *Référentiel de programmation des équipements publics et privés d'intérêt général (2016), ch. 2 Les équipements de santé* (`references/referentiel_EPPIG_2016_sante_uniquement.pdf`), table `norme_referentiel`.

| Norme | Équipement | Niveau | Seuil de population | Accessibilité | Page |
| --- | --- | --- | --- | --- | --- |
| CSU-1 | Centre de santé urbain niveau 1 | 1 | 25 000 | 2.3 km / 30 min | p. 39-40, 79 |
| CSU-2 | Centre de santé urbain niveau 2 | 1 | 50 000 | 2.3 km / 30 min | p. 40, 79 |
| HPROX | Hôpital de proximité (ancien hôpital local) | 2 | 70 000 | non fixée | p. 39, 41, 79 |
| CHP | Centre hospitalier provincial ou préfectoral | 2 | 200 000 | non fixée | p. 39-40, 79 |
| CHR | Centre hospitalier régional | 3 | — | non fixée | p. 39, 41, 79 |
| CHI | Centre hospitalier interrégional | 3 | 2 000 000 | non fixée | p. 41, 79 |

**Conséquence** : seul le premier recours a une norme d'accès (2,3 km / 30 min, sous-entendu à pied : 4,6 km/h). Pour les hôpitaux, le référentiel raisonne en population desservie (province, région), pas en temps : les seuils en voiture restent des hypothèses, signalées comme telles.

## Scénarios

| Scénario | Niveau | Mode | Seuil | Rayon du tampon | Couverture | Statut |
| --- | --- | --- | --- | --- | --- | --- |
| N1_VOITURE_15 | 1 | voiture | 15 min | 10 km | stricte | hypothèse |
| N1_MARCHE_30 | 1 | marche | 30 min | 2.3 km | stricte | **normatif** |
| N1_MARCHE_30_NS | 1 | marche | 30 min | 2.3 km | non stricte | comparaison (cadrage) |
| N2_VOITURE_15 | 2 | voiture | 15 min | 10 km | stricte | hypothèse |
| N2_VOITURE_30 | 2 | voiture | 30 min | 20 km | stricte | hypothèse |
| N2_VOITURE_45 | 2 | voiture | 45 min | 30 km | stricte | hypothèse |
| N2_VOITURE_30_NS | 2 | voiture | 30 min | 20 km | non stricte | comparaison (cadrage) |
| N3_VOITURE_15 | 3 | voiture | 15 min | 10 km | stricte | hypothèse |
| N3_VOITURE_30 | 3 | voiture | 30 min | 20 km | stricte | hypothèse |
| N3_VOITURE_45 | 3 | voiture | 45 min | 30 km | stricte | hypothèse |

Raccordement centre d'hexagone → route et route → établissement : 4.6 km/h à pied, 20 km/h en voiture. Couverture stricte (règle du cadrage) : un établissement ne couvre que son niveau. Couverture non stricte (comparaison prévue au cadrage) : les établissements de niveau supérieur couvrent aussi le niveau étudié.

Niveau 1 = centres de santé et dispensaires publics (Ministère, complétés par le PDF de niveau 1) ; les cabinets privés sont comparés à part (`rapport_zones.md`). Niveaux 2 et 3 = hôpitaux et cliniques du PDF de niveau 2. Les centres de santé OSM restent exclus pour ne pas compter deux fois les centres du Ministère.

## Géotraitement vectoriel (PostGIS)

`ST_Buffer` (rayon du scénario) → `ST_Union` par scénario → `ST_Intersection` avec la région : table `zone_tampon` (0 s). Couverture à vol d'oiseau : centre de l'hexagone dans la zone.

## Analyse réseau

| Mode | Nœuds | Arcs | Règles |
| --- | --- | --- | --- |
| voiture | 228 054 | 590 094 | sens uniques respectés, vitesse du tronçon |
| marche | 248 977 | 692 902 | réseau piéton complet (chemins, sentiers, escaliers), sans autoroutes, double sens, 4.6 km/h |

Dijkstra multi-source (graphe inversé, super-nœud relié aux établissements) : 38 s. Table `temps_acces` : temps et établissement le plus proche par hexagone, niveau et mode.

| Niveau | Mode | Couverture | Établissements | Hexagones injoignables |
| --- | --- | --- | --- | --- |
| 1 | voiture | stricte | 434 | 5 |
| 2 | voiture | stricte | 165 | 5 |
| 3 | voiture | stricte | 4 | 5 |
| 2 | voiture | non stricte | 169 | 5 |
| 1 | marche | stricte | 434 | 0 |
| 1 | marche | non stricte | 603 | 0 |

## Population couverte (population 2024 : 7 688 968)

| Scénario | Normatif | Couverte (tampon) | Couverte (réseau) | Non couverte (réseau) | Dans le tampon mais hors d'atteinte par le réseau |
| --- | --- | --- | --- | --- | --- |
| N1_VOITURE_15 | non | 98.7 % | 99.0 % | 74 351 | 58 872 |
| N1_MARCHE_30 | oui | 79.3 % | 68.2 % | 2 443 230 | 890 751 |
| N1_MARCHE_30_NS | non | 80.4 % | 70.0 % | 2 304 308 | 847 905 |
| N2_VOITURE_15 | non | 82.4 % | 85.6 % | 1 104 985 | 27 850 |
| N2_VOITURE_30 | non | 90.7 % | 94.6 % | 413 715 | 12 979 |
| N2_VOITURE_45 | non | 95.4 % | 98.7 % | 102 692 | 6 080 |
| N2_VOITURE_30_NS | non | 90.7 % | 94.6 % | 413 715 | 12 979 |
| N3_VOITURE_15 | non | 33.7 % | 46.3 % | 4 126 930 | 697 |
| N3_VOITURE_30 | non | 54.6 % | 66.9 % | 2 548 240 | 1 850 |
| N3_VOITURE_45 | non | 64.9 % | 72.8 % | 2 090 416 | 0 |

La dernière colonne mesure l'erreur d'une analyse à vol d'oiseau. Les scénarios _NS (couverture non stricte) mesurent l'effet de la règle de couverture stricte du cadrage.

## Par province — scénario normatif N1_MARCHE_30

| Province | Population | Hors norme (> 30 min à pied) | Part | Temps moyen pondéré |
| --- | --- | --- | --- | --- |
| El Jadida | 914 367 | 465 895 | 51.0 % | 46 min |
| Settat | 652 292 | 321 440 | 49.3 % | 45 min |
| Nouaceur | 672 324 | 313 662 | 46.7 % | 31 min |
| Casablanca | 3 218 037 | 300 408 | 9.3 % | 14 min |
| Sidi Bennour | 451 930 | 297 947 | 65.9 % | 56 min |
| Berrechid | 640 657 | 257 872 | 40.3 % | 32 min |
| Mohammedia | 514 057 | 197 194 | 38.4 % | 26 min |
| Benslimane | 279 517 | 162 828 | 58.3 % | 50 min |
| Médiouna | 345 787 | 125 984 | 36.4 % | 27 min |

## Équilibre des classes (hexagones habités) — choix de la cible du modèle

| Scénario | Hexagones habités | Zones blanches (réseau) | Part |
| --- | --- | --- | --- |
| N1_VOITURE_15 | 7288 | 258 | 3.5 % |
| N1_MARCHE_30 | 7290 | 5735 | 78.7 % |
| N1_MARCHE_30_NS | 7290 | 5682 | 77.9 % |
| N2_VOITURE_15 | 7288 | 3514 | 48.2 % |
| N2_VOITURE_30 | 7288 | 1323 | 18.2 % |
| N2_VOITURE_45 | 7288 | 376 | 5.2 % |
| N2_VOITURE_30_NS | 7288 | 1323 | 18.2 % |
| N3_VOITURE_15 | 7288 | 6866 | 94.2 % |
| N3_VOITURE_30 | 7288 | 5700 | 78.2 % |
| N3_VOITURE_45 | 7288 | 4511 | 61.9 % |

Carte : `preuves/carte_temps_acces.png`.
