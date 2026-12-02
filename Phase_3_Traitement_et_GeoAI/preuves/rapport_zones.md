# Zones mal desservies en établissements de soins — Casablanca-Settat

Généré le 2026-12-02 22:22 UTC par `scripts/05_zones_mal_desservies.py`.

**Définition** : un habitant est mal desservi s'il est à plus de 30 min à pied d'un établissement de premier recours **public** : centre de santé ou dispensaire (norme du référentiel EPPIG 2016). Les cabinets privés sont donnés en comparaison. Les seuils en voiture sont des hypothèses.

## Vue d'ensemble

| Situation | Habitants (part) |
| --- | --- |
| Population habitée analysée | 7 688 968 |
| **Mal desservie** (> 30 min à pied) | 2 443 230 (31.8 %) |
| — gravité modérée | 1 521 714 (19.8 %) |
| — gravité sévère | 775 209 (10.1 %) |
| — gravité très sévère | 146 308 (1.9 %) |
| Mal desservie et à plus de 15 min en voiture | 75 656 (1.0 %) |
| À plus de 30 min en voiture d'un hôpital (niveau 2) | 415 019 (5.4 %) |
| Desservie seulement grâce à un centre en position approchée | 131 183 (1.7 %) |
| Comparaison : mal desservie même en comptant les cabinets privés | 1 704 706 (22.2 %) |

Carte : `preuves/carte_zones_mal_desservies.png`.

## Par province

| Province | Population | Mal desservie | Part | Dont > 60 min | Part avec cabinets | Loin d'un hôpital |
| --- | --- | --- | --- | --- | --- | --- |
| El Jadida | 914 367 | 465 895 | 51.0 % | 270 616 | 41.0 % | 144 207 |
| Settat | 652 292 | 321 440 | 49.3 % | 201 628 | 47.7 % | 190 292 |
| Nouaceur | 672 324 | 313 662 | 46.7 % | 42 102 | 24.1 % | 0 |
| Casablanca | 3 218 037 | 300 408 | 9.3 % | 0 | 1.1 % | 0 |
| Sidi Bennour | 451 930 | 297 947 | 65.9 % | 190 553 | 64.4 % | 68 351 |
| Berrechid | 640 657 | 257 872 | 40.3 % | 90 664 | 34.5 % | 306 |
| Mohammedia | 514 057 | 197 194 | 38.4 % | 12 707 | 16.9 % | 0 |
| Benslimane | 279 517 | 162 828 | 58.3 % | 93 025 | 50.8 % | 11 863 |
| Médiouna | 345 787 | 125 984 | 36.4 % | 20 221 | 23.1 % | 0 |

## 20 communes prioritaires

| Rang | Commune | Province | Mal desservis | Part | > 60 min | Temps médian à pied | Fiabilité |
| --- | --- | --- | --- | --- | --- | --- | --- |
| 1 | Moulay Abdellah Amghar | El Jadida | 76 488 | 73.6 % | 48 478 | 55 min | à confirmer |
| 2 | Bouskoura | Nouaceur | 117 326 | 58.6 % | 25 423 | 35 min | correcte |
| 3 | Casablanca | Casablanca | 300 408 | 9.3 % | 0 | 12 min | correcte |
| 4 | Chtouka | El Jadida | 37 210 | 97.9 % | 32 665 | 78 min | à confirmer |
| 5 | Saniat Berguig | Sidi Bennour | 27 417 | 96.7 % | 25 606 | 83 min | correcte |
| 6 | Dar Bouazza | Nouaceur | 107 239 | 35.4 % | 6 126 | 21 min | correcte |
| 7 | Aïn Tizgha | Benslimane | 20 660 | 97.2 % | 19 334 | 103 min | à confirmer |
| 8 | Oulad Sbaïta | Sidi Bennour | 23 530 | 93.3 % | 20 017 | 85 min | correcte |
| 9 | Sidi Hajjaj Oued Hassar | Médiouna | 62 217 | 81.5 % | 12 936 | 41 min | correcte |
| 10 | Oulad Hcine | El Jadida | 19 652 | 54.6 % | 15 116 | 57 min | correcte |
| 11 | Sahel Oulad H'riz | Berrechid | 35 610 | 81.3 % | 18 719 | 50 min | à confirmer |
| 12 | Ziaïda | Benslimane | 13 982 | 99.2 % | 13 982 | 158 min | correcte |
| 13 | Jabria | Sidi Bennour | 21 071 | 100.0 % | 18 126 | 99 min | correcte |
| 14 | Ouled Ghanem | El Jadida | 20 546 | 73.7 % | 13 004 | 55 min | correcte |
| 15 | Oulad Aïssa | El Jadida | 17 952 | 70.8 % | 14 633 | 79 min | correcte |
| 16 | Lgharbia | Sidi Bennour | 17 056 | 75.4 % | 13 405 | 79 min | à confirmer |
| 17 | El Majjatia Ouled Taleb | Médiouna | 51 493 | 53.9 % | 7 285 | 32 min | correcte |
| 18 | Haouzia | El Jadida | 31 164 | 87.1 % | 14 166 | 55 min | à confirmer |
| 19 | Laghdira | El Jadida | 25 448 | 97.2 % | 14 303 | 61 min | correcte |
| 20 | Dar Chaffaï | Settat | 15 108 | 86.8 % | 11 391 | 81 min | à confirmer |

« À confirmer » : au moins un tiers des centres de premier recours de la commune ont une position approchée.

## 20 principaux foyers

Hexagones contigus à plus de 60 min à pied et d'au moins 100 habitants : 818 foyers, 851 338 habitants.

| Rang | Commune principale | Province | Habitants | Hexagones | À pied | En voiture | Latitude, longitude |
| --- | --- | --- | --- | --- | --- | --- | --- |
| 1 | Moulay Abdellah Amghar | El Jadida | 39 960 | 44 | 104 min | 13 min | 33.09997, -8.62002 |
| 2 | Oulad Aïssa | El Jadida | 20 765 | 29 | 88 min | 9 min | 32.97753, -8.73078 |
| 3 | Bouskoura | Nouaceur | 25 401 | 13 | 73 min | 7 min | 33.47756, -7.60071 |
| 4 | Ouled Ghanem | El Jadida | 13 431 | 33 | 117 min | 10 min | 32.80033, -8.94667 |
| 5 | Jabria | Sidi Bennour | 15 028 | 8 | 95 min | 10 min | 32.56725, -8.2885 |
| 6 | Chtouka | El Jadida | 16 333 | 31 | 86 min | 8 min | 33.37198, -8.24816 |
| 7 | Chtouka | El Jadida | 13 857 | 24 | 84 min | 8 min | 33.31984, -8.15077 |
| 8 | Oulad Hcine | El Jadida | 6 830 | 1 | 141 min | 12 min | 33.00943, -8.57979 |
| 9 | Moualine el Oued | Benslimane | 9 260 | 11 | 96 min | 9 min | 33.48783, -7.37665 |
| 10 | Moulay Abdellah Amghar | El Jadida | 13 718 | 19 | 73 min | 8 min | 33.18124, -8.492 |
| 11 | Oulad Sbaïta | Sidi Bennour | 7 338 | 10 | 103 min | 9 min | 32.64914, -8.77377 |
| 12 | Ziaïda | Benslimane | 5 082 | 3 | 170 min | 17 min | 33.47198, -6.98881 |
| 13 | Saniat Berguig | Sidi Bennour | 9 671 | 7 | 76 min | 9 min | 32.61651, -8.57003 |
| 14 | Lamharza Essahel | El Jadida | 7 528 | 12 | 88 min | 6 min | 33.4321, -8.08255 |
| 15 | Bouskoura | Nouaceur | 9 303 | 21 | 77 min | 7 min | 33.46207, -7.70518 |
| 16 | Tamda | Sidi Bennour | 4 903 | 6 | 121 min | 10 min | 32.40191, -8.40757 |
| 17 | Aïn Tizgha | Benslimane | 6 344 | 10 | 98 min | 9 min | 33.65233, -7.23742 |
| 18 | Mettouh | El Jadida | 6 138 | 18 | 96 min | 10 min | 32.94099, -8.15359 |
| 19 | Aïn Tizgha | Benslimane | 4 884 | 10 | 120 min | 10 min | 33.73557, -7.04039 |
| 20 | Sidi Eddahbi | Settat | 5 883 | 17 | 90 min | 10 min | 33.07051, -7.10741 |

## Limites

- Établissements : liste du Ministère (2022) complétée par des relevés Google Maps / OpenStreetMap de novembre 2026 ; des centres peuvent manquer, surtout les cabinets hors de Casablanca.
- Positions approchées pour une partie des centres : vérifier avant toute décision.
- Vitesse à pied uniforme (4,6 km/h), sans relief ni transport collectif.
- La marche seule surestime la difficulté là où le transport motorisé est courant.
- La priorité mesure un déficit d'accès ; elle ne désigne pas à elle seule un site d'implantation.
