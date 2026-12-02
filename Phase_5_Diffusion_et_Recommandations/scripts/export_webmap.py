"""Exporte les couches du schéma diffusion en fichiers GeoJSON (webmap/donnees/).

Ces fichiers sont un repli : si le service pg_featureserv ne répond pas (Docker arrêté, pas de base sur le
poste de démonstration), la webmap les lit à la place. Même contenu que le service, mêmes noms de colonnes.
Ne contiennent que le schéma diffusion : ni cabinets privés, ni tables de travail.

Usage : python export_webmap.py        (base : PGDATABASE, « acces_soins » par défaut)
"""
import sys
from pathlib import Path

RACINE = Path(__file__).resolve().parents[2]
SORTIE = Path(__file__).resolve().parents[1] / "webmap" / "donnees"
sys.path.insert(0, str(RACINE / "Phase_3_Traitement_et_GeoAI" / "scripts"))
import commun as K  # noqa: E402

COUCHES = ["commune_zone", "province_zone", "foyer_zone", "etablissement_pub",
           "recommandation", "recommandation_cible", "zone_service", "hexagone_zone"]

REQUETE = """
SELECT jsonb_build_object('type', 'FeatureCollection', 'features', coalesce(jsonb_agg(
         jsonb_build_object('type', 'Feature',
                            'geometry', ST_AsGeoJSON(t.geom, 6)::jsonb,
                            'properties', to_jsonb(t) - 'geom')), '[]'::jsonb))::text
FROM diffusion.{couche} t
"""


def main() -> int:
    SORTIE.mkdir(parents=True, exist_ok=True)
    cx = K.connexion()
    with cx, cx.cursor() as cur:
        for c in COUCHES:
            cur.execute(REQUETE.format(couche=c))
            texte = cur.fetchone()[0]
            (SORTIE / f"{c}.geojson").write_text(texte, encoding="utf-8")
            print(f"  {c}.geojson : {len(texte) / 1e6:.2f} Mo", flush=True)
    cx.close()
    return 0


if __name__ == "__main__":
    sys.exit(main())
