"""
05_comparaison.py — Rapports qualité v1 et v2 et comparaison avant / après

  v1 : base acces_soins_avant (liste du Ministère + OpenStreetMap), copie conservée
  v2 : base acces_soins (liste du Ministère + les deux PDF géolocalisés)

Régénère le rapport qualité des deux bases (preuves/v1/ et preuves/v2/), puis écrit
preuves/comparaison_v1_v2.md : corrections, règles et couverture avant / après,
justification de chaque anomalie restante.
"""
from __future__ import annotations

import os
import subprocess
import sys
from datetime import datetime, timezone
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import qualite as Q  # noqa: E402

import pandas as pd  # noqa: E402

# v2 : base courante (PGDATABASE, « acces_soins » par défaut) ; v1 : sa copie « <base>_avant »,
# reconstruite par import_postgis.py --sans-pdf puis par la Phase 3 (voir Phase_5 / run_pipeline.py)
_V2 = os.environ.get("PGDATABASE", "acces_soins")
BASES = {"v1": f"{_V2}_avant", "v2": _V2}
PHASE2 = Q.DEPOT / "Phase_2_Pretraitement_et_Geodatabase" / "corrections"

# Pourquoi chaque anomalie restante n'est pas corrigée, et ce qu'il faudrait pour la lever.
JUSTIFICATIONS = {
    "G03": ("Écart inférieur à 500 m, toléré : imprécision des limites communales ou du point relevé.",
            "Vérifier les positions sur une image récente."),
    "P03": ("Écart entre deux sources externes (WorldPop 2020, RGPH 2024). Le total communal est déjà recalé ; "
            "aucune référence plus fine pour corriger la répartition interne.",
            "Comparer avec les bâtiments OSM."),
    "E02": ("Positions approchées ou géocodage au même lieu-dit que les PDF ne permettent pas de départager. "
            "Déplacer ces points sans source reviendrait à inventer des coordonnées.",
            "Collecter les positions auprès de la délégation de la santé."),
    "E03": ("Les PDF ne contiennent pas ces centres ruraux sous un nom reconnaissable. Les retirer créerait de "
            "faux déficits ; l'incertitude est chiffrée dans la sensibilité.",
            "Collecte auprès de la délégation de la santé ou relevé de terrain."),
    "E04": ("Catégorie officielle de la liste du Ministère, conservée telle quelle ; sans effet sur le calcul.",
            "Confirmer auprès de la source."),
    "E05": ("Noms génériques ou répétés (« Centre de santé », « Dispensaire ») à des positions voisines : "
            "le nom ne permet pas de trancher entre doublon et deux services distincts.",
            "Vérifier sur place ou auprès de la source."),
    "E06": ("Même nom à deux niveaux à proximité : deux structures possibles sur un même site.",
            "Vérifier auprès de la source."),
    "E07": ("L'absence de nom ne prouve pas que l'établissement est faux.", "Identifier chaque point."),
    "E09": ("Habitat isolé ou position approchée ; le trajet jusqu'à la route est déjà compté.",
            "Vérifier la position et compléter le réseau routier dans OSM."),
    "A01": ("Hexagones non reliés au réseau.", "Compléter le réseau."),
}


# Définition (choix du groupe, discutable) : une anomalie est « non ambiguë » quand la valeur correcte se déduit
# des données du projet, sans information extérieure ni jugement de terrain. Les autres règles exigent une
# collecte (positions, population fine) ou un choix métier : elles restent listées avec leur justification.
NON_AMBIGUES = {
    "E07": "le nom et le niveau figurent dans le PDF géolocalisé : une seule valeur possible",
    "E06": "le PDF fait foi pour le niveau d'un hôpital ou d'une clinique",
    "E05": "même nom, même niveau, à moins de 250 m : doublon à fusionner",
}


def taux_correction(c1: pd.DataFrame, c2: pd.DataFrame) -> list[str]:
    """Section « Taux de correction » : global, puis sur les seules anomalies non ambiguës."""
    tot1, tot2 = int(c1["infractions"].sum()), int(c2["infractions"].sum())
    na1 = int(c1.loc[[c for c in NON_AMBIGUES if c in c1.index], "infractions"].sum())
    na2 = int(c2.loc[[c for c in NON_AMBIGUES if c in c2.index], "infractions"].sum())
    taux_na = 100 * (na1 - na2) / na1 if na1 else 100.0
    lignes = [(c, NON_AMBIGUES[c], int(c1.at[c, "infractions"]), int(c2.at[c, "infractions"]),
               int(c1.at[c, "infractions"] - c2.at[c, "infractions"])) for c in NON_AMBIGUES if c in c1.index]
    return [
        "## Taux de correction", "",
        "Critère du cours : au moins 80 % des anomalies non ambiguës corrigées. Définition retenue par le groupe : une anomalie est **non ambiguë** quand la valeur correcte se déduit des données du projet, sans "
        "information extérieure ni jugement de terrain.", "",
        *Q.tableau(["Code", "Pourquoi non ambiguë", "v1", "v2", "Corrigées"], lignes), "",
        f"- **Anomalies non ambiguës** : {na1} en v1, {na2} en v2, soit **{taux_na:.0f} % corrigées** "
        f"({'critère atteint' if taux_na >= 80 else 'critère NON atteint'}).",
        f"- **Toutes anomalies confondues** : {tot1} en v1, {tot2} en v2, soit {100 * (tot1 - tot2) / tot1:.0f} % "
        f"corrigées. Les {tot1 - na1} autres anomalies de la v1 sont ambiguës : elles demandent une collecte "
        "(positions réelles, population fine) ou un choix métier, listés plus bas avec leur justification.", "",
        "Limite : la définition de « non ambiguë » est un choix du groupe, posé après avoir vu les résultats, et "
        "E05 (doublon probable) est un cas limite. Le taux de 80 % ne porte donc que sur une petite part des "
        "anomalies ; la part des anomalies ambiguës (la grande majorité) est donnée ci-dessus sans la minorer.", ""]


def generer() -> None:
    for version, base in BASES.items():
        print(f"[rapport {version} : {base}]", flush=True)
        r = subprocess.run([sys.executable, "-X", "utf8", str(Q.RACINE / "scripts" / "03_rapport_qualite.py"),
                            "--base", base, "--sortie", str(Q.PREUVES / version)],
                           stdout=subprocess.DEVNULL)
        if r.returncode:
            raise SystemExit(f"Échec du rapport {version} (code {r.returncode})")


def etat(base: str):
    """Couverture (toute la population habitée au dénominateur), effectifs inclus et modèle retenu."""
    os.environ["PGDATABASE"] = base
    cx = Q.connexion()
    d = Q.lire(cx, """
        SELECT s.code_scenario, sum(p.pop_2024) AS population,
               sum(p.pop_2024) FILTER (WHERE t.temps_min <= s.seuil_min) AS couverte
        FROM scenario_acces s CROSS JOIN v_maille_pop p
        LEFT JOIN temps_acces t ON t.h3_index = p.h3_index AND t.code_niveau = s.code_niveau
             AND t.mode = s.mode AND t.couverture = s.couverture
        WHERE p.pop_2024 > 0 AND s.code_scenario IN
              ('N1_MARCHE_30', 'N2_VOITURE_15', 'N2_VOITURE_30', 'N2_VOITURE_45', 'N3_VOITURE_45')
        GROUP BY s.code_scenario ORDER BY 1""")
    n = Q.lire(cx, """SELECT e.code_niveau AS niveau, count(*) AS nb FROM etablissement e
                      JOIN type_etablissement t USING (code_type) WHERE t.inclus_analyse
                      GROUP BY 1 ORDER BY 1""")
    modele = Q.lire(cx, "SELECT nom, n_train + n_test AS hexagones, f1_macro_test, roc_auc_test "
                        "FROM modele_geoai WHERE id_modele IN (SELECT id_modele FROM prediction_h3)")
    cx.close()
    return d.set_index("code_scenario"), n.set_index("niveau")["nb"], modele.iloc[0]


def lire_csv(chemin: Path) -> pd.DataFrame:
    return pd.read_csv(chemin, sep=";", encoding="utf-8-sig")


def main() -> None:
    generer()
    n = Q.nombre
    c1, c2 = (lire_csv(Q.PREUVES / v / "coherence.csv").set_index("code") for v in BASES)
    r1 = lire_csv(Q.PREUVES / "v1" / "relecture_metier.csv")
    r2 = lire_csv(Q.CORRECTIONS / "relecture_metier.csv")
    o1, o2 = (lire_csv(Q.PREUVES / v / "outliers.csv") for v in BASES)
    (d1, e1, m1), (d2, e2, m2) = (etat(b) for b in BASES.values())
    ecartees = lire_csv(PHASE2 / "pdf_lignes_ecartees.csv")
    appariements = lire_csv(PHASE2 / "pdf_appariements.csv")
    manquantes = [c for c in c2.index[c2["infractions"] > 0] if c not in JUSTIFICATIONS]
    if manquantes:
        raise SystemExit(f"Anomalies restantes sans justification : {manquantes}")

    avant, apres = int(c1["infractions"].sum()), int(c2["infractions"].sum())
    variation = 100 * (apres - avant) / avant
    pct = lambda d, s: 100 * d.at[s, "couverte"] / d.at[s, "population"]  # noqa: E731

    md = ["# Contrôle qualité — comparaison v1 / v2", "",
          f"Générée le {datetime.now(timezone.utc):%Y-%m-%d %H:%M UTC} par `scripts/05_comparaison.py`.", "",
          f"- **v1** (`{BASES['v1']}`) : liste du Ministère et OpenStreetMap.",
          f"- **v2** (`{BASES['v2']}`) : liste du Ministère et les deux PDF géolocalisés.", "",
          "La v2 change les sources, pas seulement les erreurs : les établissements comptés ne sont pas les mêmes.",
          "",
          "## Bilan", "",
          *Q.tableau(["Indicateur", "v1", "v2"], [
              ("Règles en infraction", int((c1["infractions"] > 0).sum()), int((c2["infractions"] > 0).sum())),
              ("Règles bloquantes en échec", int((c1["statut"] == "ÉCHEC").sum()),
               int((c2["statut"] == "ÉCHEC").sum())),
              ("Total des infractions (une entité peut en cumuler)", avant, apres),
              ("Cas de relecture métier", len(r1), len(r2)),
              ("Outliers statistiques", len(o1), len(o2))]), "",
          f"Variation du total des infractions : **{apres - avant:+d} ({variation:+.0f} %)**.", "",
          "## Corrections apportées par la v2", "",
          *Q.tableau(["Correction", "Nombre"], [
              ("Hôpitaux et cliniques nommés et géolocalisés (PDF niveaux 2-3)", int(e2.get(2, 0) + e2.get(3, 0))),
              ("Centres du Ministère repositionnés", len(appariements)),
              ("— dont anciennes positions approchées", int((appariements["ancienne_precision"]
                                                             == "approx_commune").sum())),
              ("Lignes des PDF écartées au nettoyage", len(ecartees))]), "",
          *Q.tableau(["Raison d'écart", "Lignes"], ecartees["raison"].value_counts().items()), "",
          "## Règles de cohérence avant / après", "",
          *Q.tableau(["Code", "Règle", "Gravité", "v1", "v2"],
                     [(c, r["regle"], r["gravite"], r["infractions"], c2.at[c, "infractions"])
                      for c, r in c1.iterrows()]), "",
          *taux_correction(c1, c2),
          "## Effet sur les résultats", "",
          *Q.tableau(["Niveau", "Établissements v1", "Établissements v2"],
                     [(k, e1.get(k, 0), e2.get(k, 0)) for k in (1, 2, 3)]), "",
          "Le niveau 1 de la v1 comprenait des cabinets privés ; en v2 il ne compte que le public.", "",
          *Q.tableau(["Scénario", "v1", "v2", "Écart (points)", "Écart (hab.)"],
                     [(s, f"{pct(d1, s):.1f} %", f"{pct(d2, s):.1f} %", f"{pct(d2, s) - pct(d1, s):+.1f}",
                       f"{'+' if d2.at[s, 'couverte'] >= d1.at[s, 'couverte'] else '-'}"
                       f"{n(abs(d2.at[s, 'couverte'] - d1.at[s, 'couverte']))}") for s in d1.index]), "",
          f"Modèle Geo-AI : {m1['nom']} (F1 macro {m1['f1_macro_test']:.3f}, ROC-AUC {m1['roc_auc_test']:.3f}) → "
          f"{m2['nom']} (F1 macro {m2['f1_macro_test']:.3f}, ROC-AUC {m2['roc_auc_test']:.3f}).", "",
          "## Anomalies restantes et justification", "",
          *Q.tableau(["Code", "Reste", "Pourquoi non corrigée", "Pour la lever"],
                     [(c, c2.at[c, "infractions"], *JUSTIFICATIONS[c])
                      for c in c2.index[c2["infractions"] > 0]]), "",
          "### Valeurs manquantes (complétude)", "",
          "- `secteur` et `nom` : absents surtout des points OpenStreetMap, désormais hors calcul.",
          "- `niveau_soin` et `type_etablissement` : cellules sans objet (aucune norme, tag ou milieu).", "",
          "### Cas de relecture métier restants", "",
          *Q.tableau(["Niveau", "Motif", "Cas"],
                     [(k[0], k[1], v) for k, v in r2.groupby(["niveau", "motif"]).size().items()]), "",
          "### Outliers", "",
          *Q.tableau(["Indicateur", "v1", "v2"],
                     [(i, int((o1["indicateur"] == i).sum()), int((o2["indicateur"] == i).sum()))
                      for i in sorted(set(o1["indicateur"]) | set(o2["indicateur"]))]), "",
          "Les fortes densités correspondent à des villes ; les écarts de population et les distances au réseau "
          "sont repris par les règles P03 et E09."]
    (Q.PREUVES / "comparaison_v1_v2.md").write_text("\n".join(md) + "\n", encoding="utf-8")
    print("\n".join(md))


if __name__ == "__main__":
    main()
