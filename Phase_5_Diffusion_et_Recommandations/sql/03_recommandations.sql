-- Étape 4 du sujet : recommandations priorisées, calculées depuis la base .


DROP TABLE IF EXISTS diffusion.recommandation;
DROP TABLE IF EXISTS diffusion.recommandation_cible;

-- Écart de population mal desservie si les cabinets privés comptent comme premier recours.
DROP VIEW IF EXISTS diffusion.v_effet_cabinets;
CREATE VIEW diffusion.v_effet_cabinets AS
SELECT code_hcp,
       sum(population) FILTER (WHERE mal_desservi)                                AS mal_sans_cabinets,
       sum(population) FILTER (WHERE mal_desservi_avec_cabinets)                  AS mal_avec_cabinets,
       sum(population) FILTER (WHERE mal_desservi AND NOT mal_desservi_avec_cabinets) AS gain_cabinets
FROM sante.zone_h3
GROUP BY code_hcp;

-- Cibles : une ligne par commune, foyer ou province visée par une recommandation.
CREATE TABLE diffusion.recommandation_cible AS
-- R1 : communes à plus forte priorité (déficit en habitants-minutes)
SELECT 'R1' AS code_reco, 'commune' AS type_cible, z.commune AS libelle, z.province,
       z.rang::int AS ordre, z.pop_mal_desservie AS valeur, 'habitants mal desservis' AS unite, z.geom
FROM diffusion.commune_zone z
WHERE z.rang <= 10
UNION ALL
-- R2 : foyers à plus de 60 min les plus importants (déficit en habitants-minutes)
SELECT 'R2', 'foyer', f.commune_principale, f.province,
       f.rang::int, f.population, 'habitants à plus de 60 min', f.geom
FROM diffusion.foyer_zone f
WHERE f.rang <= 20
UNION ALL
-- R3 : provinces au-dessus du seuil d'alerte ou de vigilance
SELECT 'R3', 'province', p.province, p.province,
       (row_number() OVER (ORDER BY p.part_mal_desservie_pct DESC))::int,
       p.part_mal_desservie_pct, '% de la population à plus de 30 min', p.geom
FROM diffusion.province_zone p
WHERE p.part_mal_desservie_pct >= 40
UNION ALL
-- R4 : communes « à confirmer » dont le résultat dépend de positions approchées
SELECT 'R4', 'commune', q.commune, q.province,
       (row_number() OVER (ORDER BY q.pop_desserte_incertaine DESC))::int,
       q.pop_desserte_incertaine, 'habitants dont le résultat dépend d''une position approchée', q.geom
FROM (SELECT z.commune, z.province, zc.pop_desserte_incertaine, z.geom
      FROM diffusion.commune_zone z
      JOIN sante.zone_commune zc USING (code_hcp)
      WHERE zc.fiabilite = 'à confirmer' AND zc.pop_desserte_incertaine > 0
      ORDER BY zc.pop_desserte_incertaine DESC LIMIT 10) q
UNION ALL
-- R5 : communes où les cabinets privés comblent le plus l'écart
SELECT 'R5', 'commune', q.commune, q.province,
       (row_number() OVER (ORDER BY q.gain_cabinets DESC))::int,
       q.gain_cabinets, 'habitants couverts si les cabinets privés comptent', q.geom
FROM (SELECT z.commune, z.province, v.gain_cabinets, z.geom
      FROM diffusion.commune_zone z
      JOIN diffusion.v_effet_cabinets v USING (code_hcp)
      WHERE v.gain_cabinets > 0
      ORDER BY v.gain_cabinets DESC LIMIT 10) q;

-- Géométrie typée (MultiPolygon, 4326), nécessaire à la publication par le service de diffusion
ALTER TABLE diffusion.recommandation_cible
    ALTER COLUMN geom TYPE geometry(MultiPolygon, 4326) USING ST_Multi(geom);

CREATE INDEX ON diffusion.recommandation_cible USING gist (geom);
CREATE INDEX ON diffusion.recommandation_cible (code_reco);

-- Recommandations : texte et chiffres calculés ; géométrie = emprise des cibles (pour le zoom de la webmap).
CREATE TABLE diffusion.recommandation AS
WITH tot AS (
    SELECT sum(population) AS pop, sum(pop_mal_desservie) AS mal FROM diffusion.commune_zone
),
r AS (
    SELECT code_reco,
           count(*)                                  AS nb_cibles,
           sum(valeur)                               AS valeur_totale,
           string_agg(libelle, ', ' ORDER BY ordre)  AS liste,
           ST_Envelope(ST_Collect(geom))             AS geom
    FROM diffusion.recommandation_cible
    GROUP BY code_reco
)
SELECT r.code_reco AS code,
       CASE r.code_reco WHEN 'R1' THEN 1 WHEN 'R2' THEN 2 WHEN 'R3' THEN 3 WHEN 'R4' THEN 4 ELSE 5 END AS rang,
       CASE r.code_reco WHEN 'R1' THEN 'haute' WHEN 'R2' THEN 'haute' WHEN 'R3' THEN 'haute'
                        WHEN 'R4' THEN 'moyenne' ELSE 'moyenne' END AS priorite,
       CASE r.code_reco
         WHEN 'R1' THEN 'Cibler en priorité les 10 communes les plus déficitaires'
         WHEN 'R2' THEN 'Implanter un centre de santé de niveau 1 dans les 20 plus grands foyers éloignés'
         WHEN 'R3' THEN 'Déclencher une alerte sur les provinces où plus de 40 % de la population est mal desservie'
         WHEN 'R4' THEN 'Vérifier sur le terrain les positions approchées avant tout investissement'
         ELSE 'Associer les cabinets privés au premier recours dans les communes où ils comblent le plus l''écart'
       END AS titre,
       CASE r.code_reco
         WHEN 'R1' THEN 'Programmer la construction ou le renforcement de centres de niveau 1 dans : ' || r.liste || '.'
         WHEN 'R2' THEN 'Prévoir l''implantation d''un centre de niveau 1 dans chacun de ces foyers, après vérification de l''aptitude du terrain (couche contraintes de localisation) : ' || r.liste || '.'
         WHEN 'R3' THEN 'Seuil d''alerte à 50 %, de vigilance à 40 % de la population à plus de 30 min à pied. Provinces concernées : ' || r.liste || '.'
         WHEN 'R4' THEN 'Faire relever sur le terrain la position des centres approchés des communes marquées « à confirmer » : ' || r.liste || '.'
         ELSE 'Étudier un conventionnement des cabinets privés (premier recours) dans : ' || r.liste || '.'
       END AS action,
       CASE r.code_reco
         WHEN 'R1' THEN format('Ces %s communes regroupent %s habitants mal desservis, soit %s %% des %s habitants mal desservis de la région.',
                               r.nb_cibles, replace(to_char(r.valeur_totale, 'FM999,999,999'), ',', ' '),
                               round(100 * r.valeur_totale / tot.mal), replace(to_char(tot.mal, 'FM999,999,999'), ',', ' '))
         WHEN 'R2' THEN format('Ces %s foyers rassemblent %s habitants à plus de 60 min à pied du premier recours.',
                               r.nb_cibles, replace(to_char(r.valeur_totale, 'FM999,999,999'), ',', ' '))
         WHEN 'R3' THEN format('%s provinces dépassent 40 %% ; la région compte %s habitants mal desservis sur %s.',
                               r.nb_cibles, replace(to_char(tot.mal, 'FM999,999,999'), ',', ' '),
                               replace(to_char(tot.pop, 'FM999,999,999'), ',', ' '))
         WHEN 'R4' THEN format('%s habitants de ces communes ont un résultat qui dépend d''une position approchée (contrôle qualité, Phase 4).',
                               replace(to_char(r.valeur_totale, 'FM999,999,999'), ',', ' '))
         ELSE format('Si les cabinets privés comptaient comme premier recours, %s habitants de ces communes passeraient sous le seuil de 30 min (comparaison, hors résultat principal).',
                     replace(to_char(r.valeur_totale, 'FM999,999,999'), ',', ' '))
       END AS justification,
       CASE r.code_reco
         WHEN 'R3' THEN 'province_zone' WHEN 'R2' THEN 'foyer_zone' ELSE 'commune_zone'
       END AS couche,
       r.nb_cibles,
       -- R3 : la valeur d'une cible est un pourcentage ; on totalise donc les habitants mal desservis
       round((CASE WHEN r.code_reco = 'R3'
                   THEN (SELECT sum(pop_mal_desservie) FROM diffusion.province_zone WHERE part_mal_desservie_pct >= 40)
                   ELSE r.valeur_totale END)::numeric, 1) AS valeur_totale,
       r.geom
FROM r CROSS JOIN tot
ORDER BY rang;

ALTER TABLE diffusion.recommandation
    ALTER COLUMN geom TYPE geometry(Polygon, 4326) USING ST_Envelope(geom);

CREATE INDEX ON diffusion.recommandation USING gist (geom);
ANALYZE diffusion.recommandation;
ANALYZE diffusion.recommandation_cible;
