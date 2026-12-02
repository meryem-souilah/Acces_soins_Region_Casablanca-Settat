"""
01_completude_coherence.py — Complétude et cohérence logique (Phase 4, tâche A)

  1. Complétude : part des valeurs renseignées (ni NULL, ni vide, ni « nan »)
     pour chaque colonne des tables et pour les attributs métier par source.
  2. Cohérence logique : règles vérifiées dans PostGIS. Chaque règle compte les
     entités en infraction ; une règle « bloquante » doit en avoir zéro.

Sorties : preuves/v2/completude.csv ; preuves/v2/coherence.csv
"""
from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import qualite as Q  # noqa: E402

import pandas as pd  # noqa: E402

TABLES = ["province", "commune", "niveau_soin", "type_etablissement", "etablissement", "maille_h3",
          "noeud", "troncon", "temps_acces", "feature_h3", "prediction_h3"]
POP_REGION_HCP = 7_688_967      # total régional publié (RGPH 2024)
HEX = "(SELECT * FROM v_maille_pop WHERE pop_2024 > 0)"

# (code, gravité, dimension, libellé, requête). La requête renvoie une ligne par infraction.
REGLES = [
    # — Géométrie et référence spatiale
    ("G01", "bloquante", "géométrie", "Géométrie invalide ou hors EPSG:26191",
     " UNION ALL ".join(
         f"SELECT '{t}' AS t FROM {t} WHERE NOT ST_IsValid(geom) OR ST_SRID(geom) <> 26191"
         for t in ("province", "commune", "etablissement", "maille_h3", "noeud", "troncon"))),
    ("G02", "bloquante", "géométrie", "Établissement à plus de 500 m de sa commune déclarée",
     "SELECT 1 FROM etablissement e JOIN commune c USING (code_hcp) WHERE NOT ST_DWithin(e.geom, c.geom, 500)"),
    ("G03", "mineure", "géométrie", "Établissement hors du polygone de sa commune (tolérance de 500 m)",
     "SELECT 1 FROM etablissement e JOIN commune c USING (code_hcp) "
     "WHERE NOT ST_Intersects(e.geom, c.geom) AND ST_DWithin(e.geom, c.geom, 500)"),
    ("G04", "mineure", "géométrie", "Longueur du tronçon différente de sa géométrie (> 1 % et > 1 m)",
     "SELECT 1 FROM troncon WHERE abs(longueur_m - ST_Length(geom)) > greatest(1, 0.01 * ST_Length(geom))"),
    # — Population
    ("P01", "bloquante", "population", "Somme des communes différente du total régional HCP",
     f"SELECT 1 FROM commune HAVING sum(pop_2024) <> {POP_REGION_HCP}"),
    ("P02", "bloquante", "population", "Population recalée des hexagones différente du RGPH (> 10 hab. par commune)",
     "SELECT 1 FROM commune c LEFT JOIN v_maille_pop m USING (code_hcp) GROUP BY c.code_hcp "
     "HAVING abs(coalesce(sum(m.pop_2024), 0) - c.pop_2024) > 10"),
    ("P03", "majeure", "population", "Commune où WorldPop et RGPH divergent de plus d'un facteur 1,5",
     "SELECT 1 FROM commune c JOIN maille_h3 m USING (code_hcp) GROUP BY c.code_hcp "
     "HAVING sum(m.population) / c.pop_2024 NOT BETWEEN 1 / 1.5 AND 1.5"),
    # — Offre de soins
    ("E01", "bloquante", "établissements", "Niveau différent du niveau du type sans relecture documentée",
     "SELECT 1 FROM etablissement e JOIN type_etablissement t USING (code_type) "
     "WHERE e.code_niveau <> t.niveau_defaut AND e.niveau_source <> 'relecture'"),
    ("E02", "majeure", "établissements", "Centres du Ministère distincts empilés sur le même point (< 1 m)",
     "SELECT 1 FROM etablissement e WHERE source = 'msps' AND EXISTS (SELECT 1 FROM etablissement f "
     "WHERE f.source = 'msps' AND f.id_etab <> e.id_etab AND ST_DWithin(e.geom, f.geom, 1))"),
    ("E03", "majeure", "établissements", "Centre inclus dans l'analyse avec une position approchée (approx_commune)",
     "SELECT 1 FROM etablissement e JOIN type_etablissement t USING (code_type) "
     "WHERE t.inclus_analyse AND precision_geom = 'approx_commune'"),
    ("E04", "mineure", "établissements", "Type rural du Ministère placé dans une commune urbaine",
     "SELECT 1 FROM etablissement e JOIN type_etablissement t USING (code_type) "
     "WHERE t.milieu = 'rural' AND split_part(e.code_hcp, '.', 3) = '01'"),
    ("E05", "mineure", "établissements", "Doublon probable : même nom et même niveau à moins de 250 m",
     "SELECT 1 FROM etablissement a JOIN etablissement b ON a.id_etab < b.id_etab "
     "AND a.code_niveau = b.code_niveau AND lower(a.nom) = lower(b.nom) AND ST_DWithin(a.geom, b.geom, 250) "
     "JOIN type_etablissement ta ON ta.code_type = a.code_type "
     "JOIN type_etablissement tb ON tb.code_type = b.code_type "
     "WHERE ta.inclus_analyse AND tb.inclus_analyse"),
    ("E06", "majeure", "établissements", "Même nom classé à deux niveaux de soins différents",
     "SELECT lower(a.nom) FROM etablissement a JOIN etablissement b ON lower(a.nom) = lower(b.nom) "
     "AND a.code_niveau < b.code_niveau AND ST_DWithin(a.geom, b.geom, 250) "
     "JOIN type_etablissement ta ON ta.code_type = a.code_type "
     "JOIN type_etablissement tb ON tb.code_type = b.code_type "
     "WHERE ta.inclus_analyse AND tb.inclus_analyse GROUP BY 1"),
    ("E07", "majeure", "établissements", "Hôpital ou clinique de niveau 2 ou 3 sans nom (niveau invérifiable)",
     "SELECT 1 FROM etablissement WHERE code_niveau >= 2 AND coalesce(btrim(nom), '') IN ('', 'nan')"),
    # Pas de règle E08 : les cliniques relèvent du niveau 2 par définition (cadrage, Phase 0)
    ("E09", "mineure", "établissements", "Établissement inclus à plus de 500 m du réseau routier",
     "SELECT 1 FROM etablissement e JOIN type_etablissement t USING (code_type) JOIN noeud n USING (id_noeud) "
     "WHERE t.inclus_analyse AND ST_Distance(e.geom, n.geom) > 500"),
    # — Réseau et accessibilité
    ("R01", "bloquante", "réseau", "Vitesse de tronçon hors de l'intervalle 5-130 km/h",
     "SELECT 1 FROM troncon WHERE vitesse_kmh NOT BETWEEN 5 AND 130"),
    ("A01", "majeure", "accessibilité", "Hexagone habité sans temps d'accès à pied au niveau 1",
     f"SELECT 1 FROM {HEX} h WHERE NOT EXISTS (SELECT 1 FROM temps_acces t WHERE t.h3_index = h.h3_index "
     "AND t.code_niveau = 1 AND t.mode = 'marche' AND t.couverture = 'stricte')"),
    ("A02", "bloquante", "accessibilité", "Couverture non stricte plus lente que la couverture stricte",
     "SELECT 1 FROM temps_acces s JOIN temps_acces n USING (h3_index, code_niveau, mode) "
     "WHERE s.couverture = 'stricte' AND n.couverture = 'non_stricte' AND n.temps_min > s.temps_min + 0.02"),
    ("A03", "bloquante", "accessibilité", "Temps d'accès attribué à un établissement d'un autre niveau",
     "SELECT 1 FROM temps_acces t JOIN etablissement e USING (id_etab) "
     "WHERE (t.couverture = 'stricte' AND e.code_niveau <> t.code_niveau) "
     "OR (t.couverture = 'non_stricte' AND e.code_niveau < t.code_niveau)"),
    # — Modèle
    ("M01", "bloquante", "modèle", "Cible du modèle différente du temps d'accès calculé",
     "SELECT 1 FROM feature_h3 f LEFT JOIN temps_acces t ON t.h3_index = f.h3_index AND t.code_niveau = 1 "
     "AND t.mode = 'marche' AND t.couverture = 'stricte' "
     "WHERE t.h3_index IS NULL OR f.hors_norme::int <> (t.temps_min > 30)::int"),
    ("M02", "bloquante", "modèle", "Hexagone avec variables sans prédiction (ou l'inverse)",
     "SELECT 1 FROM feature_h3 f FULL JOIN prediction_h3 p USING (h3_index) "
     "WHERE f.h3_index IS NULL OR p.h3_index IS NULL"),
]


def completude(cx) -> pd.DataFrame:
    """Une ligne par colonne : effectif, valeurs manquantes, taux de remplissage."""
    colonnes = Q.lire(cx, "SELECT table_name, column_name, udt_name FROM information_schema.columns "
                          "WHERE table_schema = 'sante' AND table_name = ANY(%(t)s) "
                          "ORDER BY table_name, ordinal_position", {"t": TABLES})
    lignes = []
    for table, cols in colonnes.groupby("table_name", sort=False):
        exprs = ["count(*) AS total"]
        for i, c in enumerate(cols.itertuples()):
            vide = f'"{c.column_name}" IS NULL'
            if c.udt_name in ("varchar", "text", "bpchar"):
                vide += f""" OR lower(btrim("{c.column_name}")) IN ('', 'nan', 'null', 'none')"""
            exprs.append(f"count(*) FILTER (WHERE {vide}) AS c{i}")
        r = Q.lire(cx, f"SELECT {', '.join(exprs)} FROM {table}").iloc[0]
        for i, c in enumerate(cols.itertuples()):
            lignes.append(("colonne", table, c.column_name, "toutes", int(r["total"]), int(r[f"c{i}"])))
    # Attributs métier des établissements, détaillés par source et type
    m = Q.lire(cx, """
        SELECT source || ' / ' || code_type AS groupe, count(*) AS total,
               count(*) FILTER (WHERE coalesce(btrim(nom), '') IN ('', 'nan')) AS nom,
               count(*) FILTER (WHERE secteur IS NULL) AS secteur,
               count(*) FILTER (WHERE precision_geom = 'approx_commune') AS position_precise
        FROM etablissement GROUP BY 1 ORDER BY 1""")
    for r in m.itertuples():
        for attr in ("nom", "secteur", "position_precise"):
            lignes.append(("métier", "etablissement", attr, r.groupe, int(r.total), int(getattr(r, attr))))
    df = pd.DataFrame(lignes, columns=["controle", "table", "attribut", "groupe", "total", "manquants"])
    df["taux_remplissage_pct"] = ((1 - df["manquants"] / df["total"].where(df["total"] > 0)) * 100).round(1)
    return df


def coherence(cx) -> pd.DataFrame:
    lignes = []
    for code, gravite, dimension, libelle, sql in REGLES:
        n = int(Q.lire(cx, f"SELECT count(*) AS n FROM ({sql}) x").iloc[0, 0])
        statut = "conforme" if n == 0 else ("ÉCHEC" if gravite == "bloquante" else "à relire")
        lignes.append((code, dimension, libelle, gravite, n, statut))
    return pd.DataFrame(lignes, columns=["code", "dimension", "regle", "gravite", "infractions", "statut"])


def main() -> int:
    cx = Q.connexion()
    c, r = completude(cx), coherence(cx)
    cx.close()
    Q.ecrire_csv(c, Q.PREUVES / "v2" / "completude.csv")
    Q.ecrire_csv(r, Q.PREUVES / "v2" / "coherence.csv")
    print(r.to_string(index=False))
    print("\nColonnes incomplètes :")
    print(c[(c["controle"] == "colonne") & (c["manquants"] > 0)].to_string(index=False))
    # code de sortie 1 si une règle bloquante échoue (utilisable en intégration continue)
    return int((r["statut"] == "ÉCHEC").any())


if __name__ == "__main__":
    sys.exit(main())
