"""
00_reseau_pieton.py — Réseau piéton complet (Phase 3, étape préalable)

La Phase 2 avait retiré les chemins, sentiers, voies piétonnes et escaliers (non
circulables en voiture), ce qui allongeait les trajets à pied. On reconstruit un
graphe piéton avec toutes les voies sauf autoroutes, pistes cyclables, voies
cavalières et voies de bus, avec la même découpe aux croisements qu'en Phase 2.

Sorties : tables sante.noeud_pieton, sante.troncon_pieton ; colonne id_noeud_pieton
des établissements et des hexagones ; preuves/rapport_reseau_pieton.md
"""
from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import commun as K  # noqa: E402

import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402
from scipy.sparse import coo_matrix  # noqa: E402
from scipy.sparse.csgraph import connected_components  # noqa: E402

import nettoyage as N  # noqa: E402  (Phase 2 : découpe des lignes en graphe)

EXCLUES = {"motorway", "motorway_link", "cycleway", "bridleway", "busway"}
CHEMINS = ("footway", "path", "pedestrian", "steps")


def construire(cx):
    import geopandas as gpd
    region = gpd.read_postgis("SELECT ST_Buffer(ST_Union(geom), 2000) AS geom FROM sante.commune",
                              K.moteur(), geom_col="geom").geometry.iloc[0]
    lignes = K.couche_osm("gis_osm_roads_free_1", ["fclass", "oneway", "maxspeed"])
    lignes = lignes.iloc[np.sort(lignes.sindex.query(region, predicate="intersects"))].reset_index(drop=True)
    N.lire = lambda *_: lignes
    N.VOIES_EXCLUES = EXCLUES
    tr, nd, _, _ = N._routes_geofabrik(None, N.Trace())
    tr["longueur_m"] = tr.geometry.length
    tr = tr[(tr["u"] != tr["v"]) & (tr["longueur_m"] > 0)]
    # plus grande composante connexe : un îlot isolé ne mène à aucun établissement
    ids = pd.Index(pd.unique(pd.concat([tr["u"], tr["v"]])))
    iu, iv = ids.get_indexer(tr["u"]), ids.get_indexer(tr["v"])
    m = coo_matrix((np.ones(len(tr)), (iu, iv)), shape=(len(ids), len(ids)))
    n_comp, etiq = connected_components(m, directed=False)
    garde = etiq[iu] == np.bincount(etiq).argmax()
    km_hors = tr.loc[~garde, "longueur_m"].sum() / 1000
    tr = tr[garde]
    nd = nd[nd["id"].isin(pd.unique(pd.concat([tr["u"], tr["v"]])))].drop_duplicates("id")
    return tr, nd, int(n_comp), float(km_hors)


def charger(cx, tr, nd):
    import io
    with cx, cx.cursor() as cur:
        cur.execute("""
            DROP TABLE IF EXISTS sante.troncon_pieton, sante.noeud_pieton CASCADE;
            CREATE TABLE sante.noeud_pieton (id_noeud bigint PRIMARY KEY, geom geometry(Point, 26191) NOT NULL);
            CREATE TABLE sante.troncon_pieton (
                id_troncon bigserial PRIMARY KEY, type_voie varchar(30) NOT NULL,
                longueur_m real NOT NULL CHECK (longueur_m > 0),
                noeud_depart bigint NOT NULL REFERENCES sante.noeud_pieton ON DELETE CASCADE,
                noeud_arrivee bigint NOT NULL REFERENCES sante.noeud_pieton ON DELETE CASCADE,
                geom geometry(LineString, 26191) NOT NULL);""")

        def copier(table, colonnes, df):
            tampon = io.StringIO()
            df.to_csv(tampon, sep="\t", header=False, index=False)
            tampon.seek(0)
            cur.copy_expert(f"COPY sante.{table} ({colonnes}) FROM STDIN", tampon)

        hexa = lambda g: [f"SRID=26191;{w}" for w in g.to_wkt(rounding_precision=2)]  # noqa: E731
        copier("noeud_pieton", "id_noeud, geom",
               pd.DataFrame({"i": nd["id"].to_numpy(), "g": hexa(nd.geometry)}))
        copier("troncon_pieton", "type_voie, longueur_m, noeud_depart, noeud_arrivee, geom",
               pd.DataFrame({"t": tr["type_voie"].to_numpy(), "l": tr["longueur_m"].round(2).to_numpy(),
                             "u": tr["u"].to_numpy(), "v": tr["v"].to_numpy(), "g": hexa(tr.geometry)}))
        cur.execute("""
            CREATE INDEX noeud_pieton_gist ON sante.noeud_pieton USING gist (geom);
            CREATE INDEX troncon_pieton_gist ON sante.troncon_pieton USING gist (geom);
            ALTER TABLE sante.etablissement ADD COLUMN IF NOT EXISTS id_noeud_pieton bigint;
            ALTER TABLE sante.maille_h3 ADD COLUMN IF NOT EXISTS id_noeud_pieton bigint;
            ANALYZE sante.noeud_pieton;
            UPDATE sante.etablissement e SET id_noeud_pieton = (
                SELECT n.id_noeud FROM sante.noeud_pieton n ORDER BY n.geom <-> e.geom LIMIT 1);
            UPDATE sante.maille_h3 m SET id_noeud_pieton = (
                SELECT n.id_noeud FROM sante.noeud_pieton n ORDER BY n.geom <-> ST_Centroid(m.geom) LIMIT 1);""")


def main():
    K.PREUVES.mkdir(parents=True, exist_ok=True)
    cx = K.connexion()
    print("[lignes OSM, découpe, composante principale]")
    tr, nd, n_comp, km_hors = construire(cx)
    print("[chargement PostGIS]")
    charger(cx, tr, nd)
    cx.close()
    par = tr.groupby(tr["type_voie"].where(tr["type_voie"].isin(CHEMINS), "routes et pistes"))["longueur_m"]
    md = ["# Réseau piéton", "",
          f"{K.nombre(len(tr))} tronçons, {K.nombre(len(nd))} nœuds, {K.nombre(tr['longueur_m'].sum() / 1000)} km. "
          f"{n_comp} composantes avant filtrage ; {K.nombre(km_hors)} km d'îlots isolés retirés.", "",
          *K.tableau(["Voies", "Tronçons", "km"],
                     [(i, K.nombre(d.size), K.nombre(d.sum() / 1000)) for i, d in par]), "",
          f"Voies exclues : {', '.join(sorted(EXCLUES))}."]
    (K.PREUVES / "rapport_reseau_pieton.md").write_text("\n".join(md) + "\n", encoding="utf-8")
    print("\n".join(md))


if __name__ == "__main__":
    main()
