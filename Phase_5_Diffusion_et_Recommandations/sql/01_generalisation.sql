-- Étape 1 : généralisation cartographique et agrégation

CREATE SCHEMA IF NOT EXISTS diffusion;

DROP TABLE IF EXISTS diffusion.generalisation_bilan;
DROP MATERIALIZED VIEW IF EXISTS diffusion.province_zone CASCADE;
DROP MATERIALIZED VIEW IF EXISTS diffusion.commune_zone CASCADE;
DROP MATERIALIZED VIEW IF EXISTS diffusion.foyer_zone CASCADE;
DROP MATERIALIZED VIEW IF EXISTS diffusion.hexagone_zone CASCADE;

-- Communes : tolérance 100 m (échelle d'affichage 1/100 000 à 1/250 000).
-- ST_SimplifyPreserveTopology évite les trous et les chevauchements créés par la simplification.
CREATE MATERIALIZED VIEW diffusion.commune_zone AS
SELECT z.rang,
       c.code_hcp,
       c.nom                       AS commune,
       z.province,
       z.population,
       z.pop_mal_desservie,
       z.part_mal_desservie_pct,
       z.temps_median_pied,
       z.deficit_hab_min,
       z.centres_n1,
       z.centres_approches,
       z.fiabilite,
       -- géométrie typée (MultiPolygon, 4326) : le service de diffusion en a besoin pour publier la couche
       ST_Multi(ST_Transform(ST_SimplifyPreserveTopology(c.geom, 100), 4326))::geometry(MultiPolygon, 4326) AS geom
FROM sante.commune c
JOIN sante.zone_commune z ON z.code_hcp = c.code_hcp;

-- Provinces : tolérance 500 m (échelle régionale), indicateurs agrégés depuis les communes.
-- La part mal desservie est recalculée sur les sommes, pas une moyenne de pourcentages.
CREATE MATERIALIZED VIEW diffusion.province_zone AS
WITH agr AS (
    SELECT province,
           count(*)                    AS nb_communes,
           sum(population)             AS population,
           sum(pop_mal_desservie)      AS pop_mal_desservie,
           sum(centres_n1)             AS centres_n1,
           sum(centres_approches)      AS centres_approches
    FROM sante.zone_commune
    GROUP BY province
)
SELECT p.code_province,
       p.nom                           AS province,
       a.nb_communes,
       a.population,
       a.pop_mal_desservie,
       round((100 * a.pop_mal_desservie / NULLIF(a.population, 0))::numeric, 1) AS part_mal_desservie_pct,
       a.centres_n1,
       a.centres_approches,
       ST_Multi(ST_Transform(ST_SimplifyPreserveTopology(p.geom, 500), 4326))::geometry(MultiPolygon, 4326) AS geom
FROM sante.province p
JOIN agr a ON a.province = p.nom;

-- Foyers de population à plus de 60 min (blocs d'hexagones contigus) : tolérance 50 m.
CREATE MATERIALIZED VIEW diffusion.foyer_zone AS
SELECT rang,
       commune_principale,
       autres_communes,
       province,
       population,
       hexagones,
       temps_moyen_pied,
       temps_moyen_voiture_n1,
       deficit_hab_min,
       ST_Multi(ST_Transform(ST_SimplifyPreserveTopology(geometry, 50), 4326))::geometry(MultiPolygon, 4326) AS geom
FROM sante.zone_foyer;

-- Hexagones H3 : pas de simplification (6 sommets, déjà à l'échelle utile), seulement la reprojection.
CREATE MATERIALIZED VIEW diffusion.hexagone_zone AS
SELECT h3_index,
       code_hcp,
       commune,
       province,
       round(population::numeric)      AS population,
       round(pied_n1::numeric, 1)      AS pied_n1,
       gravite,
       mal_desservi,
       ST_Multi(ST_Transform(geom, 4326))::geometry(MultiPolygon, 4326) AS geom
FROM sante.zone_h3;

-- Index spatiaux et clés d'accès
CREATE INDEX ON diffusion.commune_zone  USING gist (geom);
CREATE INDEX ON diffusion.province_zone USING gist (geom);
CREATE INDEX ON diffusion.foyer_zone    USING gist (geom);
CREATE INDEX ON diffusion.hexagone_zone USING gist (geom);
CREATE UNIQUE INDEX ON diffusion.commune_zone (code_hcp);
CREATE UNIQUE INDEX ON diffusion.hexagone_zone (h3_index);

-- Bilan de la généralisation : sommets avant et après, pour justifier le choix des tolérances
CREATE TABLE diffusion.generalisation_bilan AS
SELECT 'communes' AS couche, 100 AS tolerance_m,
       (SELECT sum(ST_NPoints(geom)) FROM sante.commune)           AS sommets_avant,
       (SELECT sum(ST_NPoints(geom)) FROM diffusion.commune_zone)  AS sommets_apres
UNION ALL
SELECT 'provinces', 500,
       (SELECT sum(ST_NPoints(geom)) FROM sante.province),
       (SELECT sum(ST_NPoints(geom)) FROM diffusion.province_zone)
UNION ALL
SELECT 'foyers', 50,
       (SELECT sum(ST_NPoints(geometry)) FROM sante.zone_foyer),
       (SELECT sum(ST_NPoints(geom)) FROM diffusion.foyer_zone);

ALTER TABLE diffusion.generalisation_bilan
    ADD COLUMN reduction_pct numeric GENERATED ALWAYS AS
        (round(100.0 * (sommets_avant - sommets_apres) / sommets_avant, 1)) STORED;

ANALYZE diffusion.commune_zone;
ANALYZE diffusion.province_zone;
ANALYZE diffusion.foyer_zone;
ANALYZE diffusion.hexagone_zone;
