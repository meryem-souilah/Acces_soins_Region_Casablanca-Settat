-- Étape 3 du sujet : compte en lecture seule pour le service de diffusion.
REVOKE ALL ON SCHEMA sante FROM lecteur_diffusion;
REVOKE ALL ON ALL TABLES IN SCHEMA sante FROM lecteur_diffusion;

DO $$ BEGIN EXECUTE format('GRANT CONNECT ON DATABASE %I TO lecteur_diffusion', current_database()); END $$;
GRANT USAGE ON SCHEMA diffusion TO lecteur_diffusion;
GRANT SELECT ON ALL TABLES IN SCHEMA diffusion TO lecteur_diffusion;   -- tables, vues et vues matérialisées

-- Objets recréés plus tard par les scripts 01 à 03 (propriétaire : le compte qui exécute le pipeline)
ALTER DEFAULT PRIVILEGES IN SCHEMA diffusion GRANT SELECT ON TABLES TO lecteur_diffusion;
