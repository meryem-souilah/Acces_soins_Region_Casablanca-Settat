"""
02_outliers.py — Détection des outliers et préparation de la relecture métier
(Phase 4, tâche B)

  1. Outliers statistiques : z-score robuste (médiane et écart absolu médian, MAD),
     seuil |z| > 3,5 (Iglewicz et Hoaglin, 1993), sur le logarithme des grandeurs
     très asymétriques.
  2. Contrôles métier : positions approchées et établissements connus par une seule source.
  3. Fichier de relecture : une ligne par cas, avec une proposition automatique.
     La décision reste humaine ; les colonnes « decision » et « commentaire » déjà
     remplies sont conservées d'une exécution à l'autre.

Sorties : preuves/v2/outliers.csv ; corrections/relecture_metier.csv
"""
from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import qualite as Q  # noqa: E402

import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402

SEUIL_Z = 3.5
RELECTURE = Q.CORRECTIONS / "relecture_metier.csv"

def z_robuste(x: pd.Series) -> pd.Series:
    med = x.median()
    mad = (x - med).abs().median()
    return 0.6745 * (x - med) / mad if mad > 0 else pd.Series(0.0, index=x.index)


def _extremes(df, indicateur, valeur, unite, log=True, sens="deux"):
    """Retient les lignes de df (colonnes id, libelle, population) dont |z| > seuil."""
    x = df[valeur].astype(float)
    z = z_robuste(np.log(x.clip(lower=1e-3)) if log else x)
    garde = z.abs() > SEUIL_Z if sens == "deux" else z > SEUIL_Z
    d = df[garde].assign(indicateur=indicateur, valeur=x[garde].round(2), unite=unite,
                         mediane=round(float(x.median()), 2), z_robuste=z[garde].round(1),
                         effectif_controle=len(df))
    return d[["indicateur", "id", "libelle", "valeur", "unite", "mediane", "z_robuste",
              "population", "effectif_controle"]]


def outliers(cx) -> pd.DataFrame:
    communes = Q.lire(cx, """
        SELECT c.code_hcp AS id, c.nom AS libelle, c.pop_2024 AS population,
               sum(m.population) / c.pop_2024 AS ratio_pop,
               c.pop_2024 / (ST_Area(c.geom) / 1e6) AS densite
        FROM commune c JOIN maille_h3 m USING (code_hcp) GROUP BY c.code_hcp""")
    capacite = Q.lire(cx, """
        SELECT code_hcp AS id, nom AS libelle, pop_2024 AS population, hab_par_centre
        FROM v_capacite_commune WHERE urbaine AND nb_niveau1 > 0""")
    hexagones = Q.lire(cx, """
        SELECT m.h3_index AS id, c.nom AS libelle, m.pop_2024 AS population,
               m.pop_2024 / (ST_Area(m.geom) / 1e6) AS densite,
               ST_Distance(ST_Centroid(m.geom), n.geom) AS dist_reseau
        FROM v_maille_pop m JOIN commune c USING (code_hcp)
        JOIN maille_h3 h USING (h3_index) JOIN noeud n ON n.id_noeud = h.id_noeud
        WHERE m.pop_2024 > 0""")
    etabs = Q.lire(cx, """
        SELECT e.id_source AS id, coalesce(e.nom, '(sans nom)') AS libelle, NULL::real AS population,
               ST_Distance(e.geom, n.geom) AS dist_reseau
        FROM etablissement e JOIN type_etablissement t USING (code_type) JOIN noeud n USING (id_noeud)
        WHERE t.inclus_analyse""")
    return pd.concat([
        _extremes(communes, "commune : WorldPop 2020 / RGPH 2024", "ratio_pop", "ratio"),
        _extremes(communes, "commune : densité de population", "densite", "hab./km²"),
        _extremes(capacite, "commune urbaine : habitants par centre public", "hab_par_centre", "hab./centre"),
        _extremes(hexagones, "hexagone : densité de population", "densite", "hab./km²", sens="haut"),
        _extremes(hexagones, "hexagone : distance au réseau routier", "dist_reseau", "m", sens="haut"),
        _extremes(etabs, "établissement : distance au réseau routier", "dist_reseau", "m", sens="haut"),
    ], ignore_index=True)


def sources_niveau2() -> dict:
    """Établissements du PDF de niveaux 2-3 connus par une seule carte en ligne."""
    chemin = Q.DEPOT / "Phase_2_Pretraitement_et_Geodatabase" / "corrections" / "pdf_niveau2.csv"
    d = pd.read_csv(chemin, sep=";", encoding="utf-8-sig", dtype=str)
    d = d[d["sources"] != "OSM+GM"]
    return {f"pdf2/{r.section[:3]}/{r.numero}": r.sources for r in d.itertuples()}


def proposer(r, une_source: dict) -> list[tuple[str, str]]:
    """Cas à relire pour un établissement inclus dans l'analyse : (motif, proposition)."""
    cas = []
    if r.code_niveau >= 2 and r.id_source in une_source:
        cas.append(("niveau 2-3 : position donnée par une seule source",
                    "vérifier la position et le niveau auprès d'une seconde source"))
    if r.code_type == "centre_public":
        cas.append(("niveau 1 : centre du PDF absent de la liste du Ministère",
                    "confirmer qu'il s'agit d'un centre de santé public distinct"))
    if r.precision_geom == "approx_commune":
        cas.append(("position approchée (centre de la population de la commune)",
                    "saisir lat/lon dans Phase_2/corrections/positions_essp_*.csv"))
    return cas


def relecture(cx) -> pd.DataFrame:
    e = Q.lire(cx, """
        SELECT e.id_source, e.nom, e.source, e.code_type, e.code_niveau, e.niveau_source, e.precision_geom,
               c.nom AS commune, round(ST_Y(ST_Transform(e.geom, 4326))::numeric, 6) AS lat,
               round(ST_X(ST_Transform(e.geom, 4326))::numeric, 6) AS lon
        FROM etablissement e JOIN type_etablissement t USING (code_type) JOIN commune c USING (code_hcp)
        WHERE t.inclus_analyse ORDER BY e.id_source""")
    une_source = sources_niveau2()
    lignes = [(r.id_source, r.nom, r.commune, r.code_type, r.code_niveau, motif, prop, r.lat, r.lon)
              for r in e.itertuples() for motif, prop in proposer(r, une_source)]
    df = pd.DataFrame(lignes, columns=["id_source", "nom", "commune", "type", "niveau", "motif",
                                       "proposition", "lat", "lon"])
    df["decision"], df["commentaire"] = "", ""
    if RELECTURE.exists():
        ancien = pd.read_csv(RELECTURE, sep=";", encoding="utf-8-sig", dtype=str).fillna("")
        saisi = ancien.set_index(["id_source", "motif"])[["decision", "commentaire"]]
        cles = pd.MultiIndex.from_frame(df[["id_source", "motif"]])
        df[["decision", "commentaire"]] = saisi.reindex(cles).fillna("").to_numpy()
    return df.sort_values(["niveau", "motif", "commune"], ascending=[False, True, True])


def main() -> None:
    cx = Q.connexion()
    o, r = outliers(cx), relecture(cx)
    cx.close()
    Q.ecrire_csv(o, Q.PREUVES / "v2" / "outliers.csv")
    Q.ecrire_csv(r, RELECTURE)
    print(o.groupby("indicateur").size().to_string())
    print(r.groupby(["niveau", "motif"]).size().to_string())


if __name__ == "__main__":
    main()
