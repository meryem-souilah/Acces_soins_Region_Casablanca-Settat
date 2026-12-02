# Note de recommandations

Accès aux soins de premier recours, région Casablanca-Settat.
Générée le 2026-12-02 22:25 UTC par `scripts/recommandations.py` (base `acces_soins`).

**Destinataires** : planificateurs et décideurs de la santé de la région (délégations provinciales, direction régionale, collectivités).

**Constat** : 2 443 230 habitants sur 7 688 968 (31.8 %) sont à plus de 30 min à pied du centre de santé public de premier recours le plus proche (norme CSU-1, vitesse de marche 4,6 km/h).

Chaque recommandation est calculée par `sql/03_recommandations.sql` ; les seuils (nombre de communes, 40 % et 50 %) sont modifiables en tête de ce fichier. Les zones visées sont affichées sur la webmap.

## R1 — Cibler en priorité les 10 communes les plus déficitaires

- **Priorité** : haute
- **Action suggérée** : Programmer la construction ou le renforcement de centres de niveau 1 dans : Moulay Abdellah Amghar, Bouskoura, Casablanca, Chtouka, Saniat Berguig, Dar Bouazza, Aïn Tizgha, Oulad Sbaïta, Sidi Hajjaj Oued Hassar, Oulad Hcine.
- **Justification** : Ces 10 communes regroupent 792 147 habitants mal desservis, soit 32 % des 2 443 230 habitants mal desservis de la région.

| Rang | Zone | Province | Valeur |
| --- | --- | --- | --- |
| 1 | Moulay Abdellah Amghar | El Jadida | 76 488 |
| 2 | Bouskoura | Nouaceur | 117 326 |
| 3 | Casablanca | Casablanca | 300 408 |
| 4 | Chtouka | El Jadida | 37 210 |
| 5 | Saniat Berguig | Sidi Bennour | 27 417 |
| 6 | Dar Bouazza | Nouaceur | 107 239 |
| 7 | Aïn Tizgha | Benslimane | 20 660 |
| 8 | Oulad Sbaïta | Sidi Bennour | 23 530 |
| 9 | Sidi Hajjaj Oued Hassar | Médiouna | 62 217 |
| 10 | Oulad Hcine | El Jadida | 19 652 |

_Valeur : habitants mal desservis._

## R2 — Implanter un centre de santé de niveau 1 dans les 20 plus grands foyers éloignés

- **Priorité** : haute
- **Action suggérée** : Prévoir l'implantation d'un centre de niveau 1 dans chacun de ces foyers, après vérification de l'aptitude du terrain (couche contraintes de localisation) : Moulay Abdellah Amghar, Oulad Aïssa, Bouskoura, Ouled Ghanem, Jabria, Chtouka, Chtouka, Oulad Hcine, Moualine el Oued, Moulay Abdellah Amghar, Oulad Sbaïta, Ziaïda, Saniat Berguig, Lamharza Essahel, Bouskoura, Tamda, Aïn Tizgha, Mettouh, Aïn Tizgha, Sidi Eddahbi.
- **Justification** : Ces 20 foyers rassemblent 241 659 habitants à plus de 60 min à pied du premier recours.

| Rang | Zone | Province | Valeur |
| --- | --- | --- | --- |
| 1 | Moulay Abdellah Amghar | El Jadida | 39 960 |
| 2 | Oulad Aïssa | El Jadida | 20 765 |
| 3 | Bouskoura | Nouaceur | 25 401 |
| 4 | Ouled Ghanem | El Jadida | 13 431 |
| 5 | Jabria | Sidi Bennour | 15 028 |
| 6 | Chtouka | El Jadida | 16 333 |
| 7 | Chtouka | El Jadida | 13 857 |
| 8 | Oulad Hcine | El Jadida | 6 830 |
| 9 | Moualine el Oued | Benslimane | 9 260 |
| 10 | Moulay Abdellah Amghar | El Jadida | 13 718 |
| 11 | Oulad Sbaïta | Sidi Bennour | 7 338 |
| 12 | Ziaïda | Benslimane | 5 082 |
| 13 | Saniat Berguig | Sidi Bennour | 9 671 |
| 14 | Lamharza Essahel | El Jadida | 7 528 |
| 15 | Bouskoura | Nouaceur | 9 303 |
| 16 | Tamda | Sidi Bennour | 4 903 |
| 17 | Aïn Tizgha | Benslimane | 6 344 |
| 18 | Mettouh | El Jadida | 6 138 |
| 19 | Aïn Tizgha | Benslimane | 4 884 |
| 20 | Sidi Eddahbi | Settat | 5 883 |

_Valeur : habitants à plus de 60 min._

## R3 — Déclencher une alerte sur les provinces où plus de 40 % de la population est mal desservie

- **Priorité** : haute
- **Action suggérée** : Seuil d'alerte à 50 %, de vigilance à 40 % de la population à plus de 30 min à pied. Provinces concernées : Sidi Bennour, Benslimane, El Jadida, Settat, Nouaceur, Berrechid.
- **Justification** : 6 provinces dépassent 40 % ; la région compte 2 443 230 habitants mal desservis sur 7 688 968.

| Rang | Zone | Province | Valeur |
| --- | --- | --- | --- |
| 1 | Sidi Bennour | Sidi Bennour | 65.9 % |
| 2 | Benslimane | Benslimane | 58.3 % |
| 3 | El Jadida | El Jadida | 51 % |
| 4 | Settat | Settat | 49.3 % |
| 5 | Nouaceur | Nouaceur | 46.7 % |
| 6 | Berrechid | Berrechid | 40.3 % |

_Valeur : % de la population à plus de 30 min._

## R4 — Vérifier sur le terrain les positions approchées avant tout investissement

- **Priorité** : moyenne
- **Action suggérée** : Faire relever sur le terrain la position des centres approchés des communes marquées « à confirmer » : Chellalate, Tit Mellil, Benslimane, Loulad, Soualem Trifiya, N'khila, Lmechrek, Boulaouane, Sidi Abdelkrim, Kasbat Ben Mchich.
- **Justification** : 70 849 habitants de ces communes ont un résultat qui dépend d'une position approchée (contrôle qualité, Phase 4).

| Rang | Zone | Province | Valeur |
| --- | --- | --- | --- |
| 1 | Chellalate | Mohammedia | 29 234 |
| 2 | Tit Mellil | Médiouna | 10 833 |
| 3 | Benslimane | Benslimane | 8 621 |
| 4 | Loulad | Settat | 5 772 |
| 5 | Soualem Trifiya | Berrechid | 5 539 |
| 6 | N'khila | Settat | 3 237 |
| 7 | Lmechrek | Sidi Bennour | 2 848 |
| 8 | Boulaouane | El Jadida | 1 754 |
| 9 | Sidi Abdelkrim | Settat | 1 634 |
| 10 | Kasbat Ben Mchich | Berrechid | 1 377 |

_Valeur : habitants dont le résultat dépend d'une position approchée._

## R5 — Associer les cabinets privés au premier recours dans les communes où ils comblent le plus l'écart

- **Priorité** : moyenne
- **Action suggérée** : Étudier un conventionnement des cabinets privés (premier recours) dans : Casablanca, Dar Bouazza, Bouskoura, Bni Yakhlef, El Jadida, Chellalate, Mohammédia, Sidi Hajjaj Oued Hassar, Moulay Abdellah Amghar, Oulad Azzouz.
- **Justification** : Si les cabinets privés comptaient comme premier recours, 592 988 habitants de ces communes passeraient sous le seuil de 30 min (comparaison, hors résultat principal).

| Rang | Zone | Province | Valeur |
| --- | --- | --- | --- |
| 1 | Casablanca | Casablanca | 264 538 |
| 2 | Dar Bouazza | Nouaceur | 67 930 |
| 3 | Bouskoura | Nouaceur | 50 413 |
| 4 | Bni Yakhlef | Mohammedia | 44 057 |
| 5 | El Jadida | El Jadida | 42 410 |
| 6 | Chellalate | Mohammedia | 32 648 |
| 7 | Mohammédia | Mohammedia | 26 004 |
| 8 | Sidi Hajjaj Oued Hassar | Médiouna | 24 026 |
| 9 | Moulay Abdellah Amghar | El Jadida | 23 250 |
| 10 | Oulad Azzouz | Nouaceur | 17 711 |

_Valeur : habitants couverts si les cabinets privés comptent._

## Réserves à connaître avant de décider

- **Une commune très peuplée peut figurer en tête sans être mal desservie en proportion** : Casablanca est dans R1 par son volume d'habitants (le classement mesure des habitants-minutes en excès), alors que moins de 10 % de sa population est à plus de 30 min.
- **Les foyers de R2 sont des zones, pas des sites** : la position d'un futur centre doit être validée avec les contraintes de localisation (Phase 3, `aptitude_h3`) et une visite de terrain.
- **R5 est un scénario de comparaison** : le résultat principal ne compte que les centres publics. Les cabinets privés viennent d'une source non officielle.
- **Positions approchées** (R4) : le résultat de certains centres dépend de la position du centre de la commune, pas de l'adresse réelle ; voir le rapport de la Phase 4.
- **Sources non officielles** : les listes PDF proviennent de Google Maps et d'OpenStreetMap, sans garantie d'exhaustivité, avec des conditions d'utilisation à vérifier avant toute réutilisation.
- **Temps de marche théoriques** : vitesse uniforme, sans relief ni transport collectif.
