CREATE EXTENSION IF NOT EXISTS postgis;

DROP SCHEMA IF EXISTS sante CASCADE;
CREATE SCHEMA sante;
SET search_path = sante, public;


-- 1. Référentiels et tables sans dépendance


CREATE TABLE province (
    code_province  varchar(10)  PRIMARY KEY,
    nom            varchar(100) NOT NULL,
    type_province  varchar(20)  NOT NULL,
    geom           geometry(MultiPolygon, 26191) NOT NULL,
    CONSTRAINT province_type CHECK (type_province IN ('province', 'prefecture')),
    CONSTRAINT province_geom_valide CHECK (ST_IsValid(geom))
);

CREATE TABLE niveau_soin (
    code_niveau                smallint    PRIMARY KEY,
    libelle                    varchar(80) NOT NULL,
    seuil_acces_min            smallint,
    pop_cible_par_etab         integer,
    source_norme               text,
    couvre_niveaux_inferieurs  boolean     NOT NULL DEFAULT false,
    CONSTRAINT niveau_seuil_positif CHECK (seuil_acces_min IS NULL OR seuil_acces_min > 0),
    CONSTRAINT niveau_pop_positive  CHECK (pop_cible_par_etab IS NULL OR pop_cible_par_etab > 0),
    
    CONSTRAINT niveau_seuil_source  CHECK (
        (seuil_acces_min IS NULL AND pop_cible_par_etab IS NULL) OR source_norme IS NOT NULL)
);


CREATE TABLE type_etablissement (
    code_type       varchar(20) PRIMARY KEY,
    libelle         varchar(80) NOT NULL,
    tags_osm        text,
    milieu          varchar(10),
    inclus_analyse  boolean     NOT NULL DEFAULT true,
    niveau_defaut   smallint    NOT NULL
        REFERENCES niveau_soin (code_niveau) ON UPDATE CASCADE ON DELETE RESTRICT,
    CONSTRAINT type_milieu CHECK (milieu IS NULL OR milieu IN ('urbain', 'rural'))
);

CREATE TABLE noeud (
    id_noeud  bigint PRIMARY KEY,
    geom      geometry(Point, 26191) NOT NULL
);


-- 2. Tables qui dépendent des précédentes

CREATE TABLE commune (
    code_hcp       varchar(20)  PRIMARY KEY,
    nom            varchar(150) NOT NULL,
    pop_2024       integer,
    code_province  varchar(10)  NOT NULL
        REFERENCES province (code_province) ON UPDATE CASCADE ON DELETE RESTRICT,
    geom           geometry(MultiPolygon, 26191) NOT NULL,
    CONSTRAINT commune_pop_positive CHECK (pop_2024 IS NULL OR pop_2024 >= 0),
    CONSTRAINT commune_geom_valide  CHECK (ST_IsValid(geom))
);


CREATE TABLE troncon (
    id_troncon     bigserial   PRIMARY KEY,
    type_voie      varchar(30) NOT NULL,
    longueur_m     real        NOT NULL,
    vitesse_kmh    smallint    NOT NULL,
    sens_unique    boolean     NOT NULL DEFAULT false,
    noeud_depart   bigint      NOT NULL REFERENCES noeud (id_noeud) ON DELETE CASCADE,
    noeud_arrivee  bigint      NOT NULL REFERENCES noeud (id_noeud) ON DELETE CASCADE,
    geom           geometry(LineString, 26191) NOT NULL,
    CONSTRAINT troncon_longueur_positive CHECK (longueur_m > 0),
    CONSTRAINT troncon_vitesse_positive  CHECK (vitesse_kmh > 0),
    CONSTRAINT troncon_pas_de_boucle     CHECK (noeud_depart <> noeud_arrivee)
);


-- 3. L'offre (établissements) et la demande (hexagones H3)

CREATE TABLE etablissement (
    id_etab         serial       PRIMARY KEY,
    id_source       varchar(40)  NOT NULL UNIQUE,
    source          varchar(10)  NOT NULL,
    nom             varchar(200),
    secteur         varchar(20),
    code_type       varchar(20)  NOT NULL
        REFERENCES type_etablissement (code_type) ON UPDATE CASCADE ON DELETE RESTRICT,
    code_niveau     smallint     NOT NULL
        REFERENCES niveau_soin (code_niveau) ON UPDATE CASCADE ON DELETE RESTRICT,
    niveau_source   varchar(15)  NOT NULL DEFAULT 'defaut_type',
    precision_geom  varchar(25)  NOT NULL,
    code_hcp        varchar(20)  NOT NULL
        REFERENCES commune (code_hcp) ON UPDATE CASCADE ON DELETE RESTRICT,
    id_noeud        bigint
        REFERENCES noeud (id_noeud) ON DELETE SET NULL,
    geom            geometry(Point, 26191) NOT NULL,
    CONSTRAINT etab_source         CHECK (source IN ('msps', 'osm', 'gmaps')),
    CONSTRAINT etab_precision_geom CHECK (precision_geom IN
        ('osm', 'geocodage_etablissement', 'geocodage_lieu', 'approx_commune', 'manuel', 'gmaps')),

    CONSTRAINT etab_precision_source CHECK ((source = 'osm') = (precision_geom = 'osm')),
    CONSTRAINT etab_niveau_source  CHECK (niveau_source IN ('defaut_type', 'relecture')),
    CONSTRAINT etab_secteur        CHECK (secteur IS NULL OR secteur IN ('public', 'prive', 'associatif'))
);


CREATE TABLE maille_h3 (
    h3_index    varchar(15) PRIMARY KEY,
    resolution  smallint    NOT NULL DEFAULT 8,
    population  real        NOT NULL DEFAULT 0,
    code_hcp    varchar(20) NOT NULL
        REFERENCES commune (code_hcp) ON UPDATE CASCADE ON DELETE RESTRICT,
    id_noeud    bigint
        REFERENCES noeud (id_noeud) ON DELETE SET NULL,
    geom        geometry(Polygon, 26191) NOT NULL,
    CONSTRAINT maille_resolution       CHECK (resolution BETWEEN 0 AND 15),
    CONSTRAINT maille_pop_positive     CHECK (population >= 0),
    CONSTRAINT maille_geom_valide      CHECK (ST_IsValid(geom))
);


-- 4. Index

CREATE INDEX province_geom_gist       ON province      USING gist (geom);
CREATE INDEX commune_geom_gist        ON commune       USING gist (geom);
CREATE INDEX noeud_geom_gist          ON noeud         USING gist (geom);
CREATE INDEX troncon_geom_gist        ON troncon       USING gist (geom);
CREATE INDEX etablissement_geom_gist  ON etablissement USING gist (geom);
CREATE INDEX maille_h3_geom_gist      ON maille_h3     USING gist (geom);

CREATE INDEX commune_province_idx     ON commune            (code_province);
CREATE INDEX type_niveau_idx          ON type_etablissement (niveau_defaut);
CREATE INDEX troncon_depart_idx       ON troncon            (noeud_depart);
CREATE INDEX troncon_arrivee_idx      ON troncon            (noeud_arrivee);
CREATE INDEX etablissement_type_idx   ON etablissement      (code_type);
CREATE INDEX etablissement_niveau_idx ON etablissement      (code_niveau);
CREATE INDEX etablissement_hcp_idx    ON etablissement      (code_hcp);
CREATE INDEX etablissement_noeud_idx  ON etablissement      (id_noeud);
CREATE INDEX maille_h3_hcp_idx        ON maille_h3          (code_hcp);
CREATE INDEX maille_h3_noeud_idx      ON maille_h3          (id_noeud);


-- 5. Données de référence

INSERT INTO niveau_soin (code_niveau, libelle) VALUES
    (1, 'Soins de proximité (premier recours)'),
    (2, 'Hôpital de référence (provincial / préfectoral)'),
    (3, 'Hôpital régional ou CHU');

INSERT INTO type_etablissement (code_type, libelle, tags_osm, milieu, inclus_analyse, niveau_defaut) VALUES
    ('CSU-1', 'Centre de santé urbain niveau 1', NULL, 'urbain', true,  1),
    ('CSU-2', 'Centre de santé urbain niveau 2', NULL, 'urbain', true,  1),
    ('CSR-1', 'Centre de santé rural niveau 1',  NULL, 'rural',  true,  1),
    ('CSR-2', 'Centre de santé rural niveau 2',  NULL, 'rural',  true,  1),
    ('DR',    'Dispensaire rural',               NULL, 'rural',  true,  1),
    ('LSP',   'Laboratoire de santé publique',   NULL, NULL,     false, 1),
    ('CRSR',  'Centre de référence en santé de reproduction', NULL, NULL, false, 1),
    ('CDTMR', 'Centre de diagnostic et de traitement des maladies respiratoires', NULL, NULL, false, 1);

INSERT INTO type_etablissement (code_type, libelle, tags_osm, milieu, inclus_analyse, niveau_defaut) VALUES
    ('hopital',      'Hôpital',                       'amenity=hospital ; healthcare=hospital',      NULL, true,  2),
    ('clinique',     'Clinique',                      'amenity=clinic ; healthcare=clinic',          NULL, true,  2),
    ('centre_sante', 'Centre de santé (OSM)',         'healthcare=centre ; nom « centre de santé »', NULL, false, 1),
    -- Cabinet médical : niveau 1, mais hors du calcul principal (public seul) ; comparaison en Phase 3
    ('medecin',      'Cabinet médical',               'amenity=doctors ; healthcare=doctor',         NULL, false, 1),
    ('centre_public','Centre de santé ou dispensaire (hors liste du Ministère)', NULL,               NULL, true,  1),
    ('specialise',   'Établissement spécialisé écarté (psychiatrie, esthétique, fertilité…)', NULL,  NULL, false, 2),
    ('osm_remplace', 'Hôpital ou clinique OSM remplacé par la liste de référence', NULL,             NULL, false, 1),
    ('dentiste',     'Cabinet dentaire',              'amenity=dentist ; healthcare=dentist',        NULL, false, 1),
    ('pharmacie',    'Pharmacie',                     'amenity=pharmacy ; healthcare=pharmacy',      NULL, false, 1),
    ('autre',        'Autre / non classé',            'tout autre tag healthcare (laboratoire, kiné…)', NULL, false, 1);


-- 6. Commentaires stockés dans la base (pgAdmin et QGIS les affichent)

COMMENT ON TABLE province            IS 'Provinces et préfectures de la région, reconstituées à partir des communes HCP';
COMMENT ON TABLE commune             IS 'Communes HCP (COD-AB, HDX) de la région Casablanca-Settat';
COMMENT ON TABLE niveau_soin         IS 'Niveaux de soin et paramètres de l''analyse. Couverture stricte : un établissement ne couvre que son niveau';
COMMENT ON TABLE type_etablissement  IS 'Catégories du Ministère (CSU, CSR, DR…) et types déduits des tags OSM, avec le niveau par défaut';
COMMENT ON TABLE etablissement       IS 'Établissements de santé : liste du Ministère (2022), listes PDF géolocalisées (11/2026) et OpenStreetMap';
COMMENT ON TABLE maille_h3           IS 'Hexagones H3 de résolution 8 avec la population WorldPop 2020';
COMMENT ON TABLE noeud               IS 'Nœuds du réseau routier OSM';
COMMENT ON TABLE troncon             IS 'Tronçons du réseau routier OSM entre deux nœuds';

COMMENT ON COLUMN niveau_soin.seuil_acces_min            IS 'Temps d''accès cible en minutes. Vide tant qu''aucune norme n''est sourcée';
COMMENT ON COLUMN niveau_soin.couvre_niveaux_inferieurs  IS 'false : un CHU ne compte pas comme soin de proximité';
COMMENT ON COLUMN type_etablissement.inclus_analyse      IS 'false : gardé en base mais exclu du calcul d''accès';
COMMENT ON COLUMN etablissement.niveau_source            IS 'defaut_type : niveau du type. relecture : corrigé à la main';
COMMENT ON COLUMN etablissement.id_source                IS 'Identifiant d''origine : msps2022/<ligne du fichier> ou node|way|relation/<id OSM>';
COMMENT ON COLUMN etablissement.precision_geom           IS 'Origine de la position : osm, geocodage_etablissement, geocodage_lieu, approx_commune ou manuel';
COMMENT ON COLUMN type_etablissement.milieu              IS 'urbain ou rural pour les catégories du Ministère, vide pour les types OSM';
COMMENT ON COLUMN etablissement.id_noeud                 IS 'Nœud routier le plus proche, calculé après l''import';
COMMENT ON COLUMN maille_h3.id_noeud                     IS 'Nœud routier le plus proche du centre de l''hexagone, calculé après l''import';
COMMENT ON COLUMN troncon.vitesse_kmh                    IS 'maxspeed OSM, sinon vitesse par défaut selon le type de voie';
