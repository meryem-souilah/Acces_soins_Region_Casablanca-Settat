DROP MATERIALIZED VIEW IF EXISTS diffusion.zone_service;
DROP MATERIALIZED VIEW IF EXISTS diffusion.commune_offre;
DROP VIEW IF EXISTS diffusion.controle_rattachement;
DROP MATERIALIZED VIEW IF EXISTS diffusion.etablissement_pub;

-- 1. Établissements comptés dans l'analyse, rattachés à leur commune et à leur province.

CREATE MATERIALIZED VIEW diffusion.etablissement_pub AS
SELECT e.id_etab,
       e.nom,
       t.libelle                        AS type,
       e.code_type,
       e.code_niveau                    AS niveau,
       n.libelle                        AS niveau_libelle,
       e.secteur,
       e.precision_geom,
       (e.precision_geom = 'approx_commune') AS position_approchee,
       c.code_hcp,
       c.nom                            AS commune,
       p.nom                            AS province,
       ST_Transform(e.geom, 4326)::geometry(Point, 4326) AS geom
FROM sante.etablissement e
JOIN sante.type_etablissement t ON t.code_type = e.code_type
JOIN sante.niveau_soin        n ON n.code_niveau = e.code_niveau
JOIN sante.commune            c ON c.code_hcp = e.code_hcp
JOIN sante.province           p ON p.code_province = c.code_province
WHERE t.inclus_analyse;

CREATE UNIQUE INDEX ON diffusion.etablissement_pub (id_etab);
CREATE INDEX ON diffusion.etablissement_pub USING gist (geom);
CREATE INDEX ON diffusion.etablissement_pub (niveau);

-- 2. Contrôle du rattachement : le point est-il bien dans la commune annoncée ?
-- Les positions approchées sont placées dans la commune ; un écart sur une autre position est une anomalie.
CREATE VIEW diffusion.controle_rattachement AS
SELECT e.id_etab, e.nom, e.code_hcp AS commune_declaree, c2.code_hcp AS commune_geometrique,
       e.precision_geom
FROM sante.etablissement e
JOIN sante.type_etablissement t USING (code_type)
LEFT JOIN sante.commune c2 ON ST_Within(e.geom, c2.geom)
WHERE t.inclus_analyse
  AND c2.code_hcp IS DISTINCT FROM e.code_hcp;

-- 3. Offre par commune : nombre d'établissements par niveau et ratio habitants par centre de niveau 1.
CREATE MATERIALIZED VIEW diffusion.commune_offre AS
SELECT z.code_hcp,
       z.commune,
       z.province,
       z.population,
       count(*) FILTER (WHERE e.niveau = 1)                   AS centres_n1,
       count(*) FILTER (WHERE e.niveau = 2)                   AS hopitaux_n2,
       count(*) FILTER (WHERE e.niveau = 3)                   AS chu_n3,
       count(*) FILTER (WHERE e.position_approchee)           AS positions_approchees,
       round((z.population / NULLIF(count(*) FILTER (WHERE e.niveau = 1), 0))::numeric) AS hab_par_centre_n1
FROM diffusion.commune_zone z
LEFT JOIN diffusion.etablissement_pub e ON e.code_hcp = z.code_hcp
GROUP BY z.code_hcp, z.commune, z.province, z.population;

CREATE UNIQUE INDEX ON diffusion.commune_offre (code_hcp);

-- 4. Zone de service : hexagones à 30 min à pied ou moins d'un centre public de niveau 1
-- (norme CSU-1), fusionnés par province. Les hexagones restants sont les zones mal desservies.
CREATE MATERIALIZED VIEW diffusion.zone_service AS
SELECT h.province,
       count(*)                        AS hexagones,
       round(sum(h.population)::numeric) AS population_desservie,
       ST_Multi(ST_Union(h.geom))::geometry(MultiPolygon, 4326) AS geom
FROM diffusion.hexagone_zone h
WHERE NOT h.mal_desservi
GROUP BY h.province;

CREATE INDEX ON diffusion.zone_service USING gist (geom);

ANALYZE diffusion.etablissement_pub;
ANALYZE diffusion.commune_offre;
ANALYZE diffusion.zone_service;
