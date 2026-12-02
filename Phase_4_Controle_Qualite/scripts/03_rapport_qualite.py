"""
03_rapport_qualite.py — Rapport qualité et synthèse des anomalies (Phase 4, tâches C et D)

  1. Relance les contrôles de 01 (complétude, cohérence) et de 02 (outliers, relecture).
  2. Mesure l'effet de chaque anomalie sur la couverture : l'analyse réseau de la
     Phase 3 est recalculée en mémoire sans les établissements douteux (la base
     n'est pas modifiée).
  3. Classe les anomalies selon la population dont le résultat change et retient
     les trois premières.

Sorties (dossier --sortie, preuves/v2 par défaut) : rapport_qualite.md ;
          synthese_anomalies.md ; sensibilite.csv ; sorties de 01 et 02
Durée : quelques minutes (graphe routier de 316 000 tronçons).
"""
from __future__ import annotations

import argparse
import importlib
import os
import subprocess
import sys
from datetime import datetime, timezone
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import qualite as Q  # noqa: E402

import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402

controles = importlib.import_module("01_completude_coherence")
revue = importlib.import_module("02_outliers")
acces = importlib.import_module("01_accessibilite")      # Phase 3 : graphe et Dijkstra

# (niveau, mode, seuil en minutes, libellé)
SCENARIOS = [(1, "marche", 30, "Niveau 1, 30 min à pied"),
             (2, "voiture", 15, "Niveau 2, 15 min en voiture"),
             (2, "voiture", 30, "Niveau 2, 30 min en voiture"),
             (2, "voiture", 45, "Niveau 2, 45 min en voiture")]


def hypotheses(relecture: pd.DataFrame) -> list[dict]:
    """Variantes testées : chaque variante retire des établissements du calcul."""
    def ids(debut):
        return set(relecture.loc[relecture["motif"].str.startswith(debut), "id_source"])

    return [
        {"code": "N1_APPROX", "famille": "POSITION", "niveau": 1,
         "libelle": "sans les centres en position approchée", "retire": ids("position approchée")},
        {"code": "N1_AJOUTES", "famille": "N1", "niveau": 1,
         "libelle": "sans les centres ajoutés depuis le PDF", "retire": ids("niveau 1 : centre du PDF")},
        {"code": "N2_UNE_SOURCE", "famille": "N2", "niveau": 2,
         "libelle": "sans les établissements connus par une seule source", "retire": ids("niveau 2-3")},
    ]


def sensibilite(cx, variantes) -> tuple[pd.DataFrame, float]:
    """Population couverte avant et après retrait ; renvoie aussi l'écart maximal (min)
    entre la référence recalculée et la table temps_acces (contrôle de reproductibilité)."""
    habites = Q.lire(cx, "SELECT h3_index, pop_2024 FROM v_maille_pop WHERE pop_2024 > 0 ORDER BY h3_index")
    # nœuds et distances de raccordement dans chaque graphe (le piéton diffère du routier)
    donnees = {}
    for m in ("marche", "voiture"):
        h, e = acces.points(cx, m)
        h = habites.merge(h, on="h3_index", how="left").fillna({"id_noeud": -1, "d": 0})
        donnees[m] = (acces.graphe(cx, m), h, e)
    officiel = Q.lire(cx, "SELECT h3_index, code_niveau, mode, temps_min FROM temps_acces "
                          "WHERE couverture = 'stricte'").set_index(["code_niveau", "mode", "h3_index"]).sort_index()

    def temps(niveau, mode, retire):
        graphe, h, etab = donnees[mode]
        e = etab[(etab["code_niveau"] == niveau) & ~etab["id_source"].isin(retire)]
        return acces.calculer(graphe, h, e, mode)[0], len(e)

    lignes, ecart, references = [], 0.0, {}
    for var in variantes:
        for niveau, mode, seuil, libelle in SCENARIOS:
            if niveau != var["niveau"]:
                continue
            if (niveau, mode) not in references:
                t0, n0 = temps(niveau, mode, set())
                ref = officiel.loc[(niveau, mode)]["temps_min"].reindex(habites["h3_index"]).to_numpy()
                ok = ~np.isnan(ref)           # même dénominateur que la Phase 3
                ecart = max(ecart, float(np.nanmax(np.abs(t0[ok] - ref[ok]))))
                references[(niveau, mode)] = (t0, n0, ok)
            t0, n0, ok = references[(niveau, mode)]
            t1, n1 = temps(niveau, mode, var["retire"])
            pop = habites["pop_2024"].to_numpy()[ok]
            avant, apres = t0[ok] <= seuil, t1[ok] <= seuil
            lignes.append({
                "code": var["code"], "famille": var["famille"], "variante": var["libelle"],
                "scenario": libelle, "seuil_min": seuil, "etab_avant": n0, "etab_apres": n1,
                "couverture_avant_pct": round(100 * pop[avant].sum() / pop.sum(), 1),
                "couverture_apres_pct": round(100 * pop[apres].sum() / pop.sum(), 1),
                "pop_qui_perd_la_couverture": round(pop[avant & ~apres].sum())})
    return pd.DataFrame(lignes), ecart


def synthese(cx, coherence, relecture, sens) -> list[str]:
    """Trois anomalies, classées par population dont le résultat change."""
    n = Q.nombre
    infractions = coherence.set_index("code")["infractions"]
    motifs = relecture.groupby(["niveau", "motif"]).size()

    def effet(code, seuil):
        return sens[(sens["code"] == code) & (sens["seuil_min"] == seuil)].iloc[0]

    def compte(niveau, debut):
        return int(sum(v for (niv, m), v in motifs.items() if niv == niveau and m.startswith(debut)))

    e15, e30 = effet("N2_UNE_SOURCE", 15), effet("N2_UNE_SOURCE", 30)
    p = effet("N1_APPROX", 30)
    s = effet("N1_AJOUTES", 30)
    empiles = Q.lire(cx, """
        SELECT count(*) AS groupes, coalesce(max(k), 0) AS maxi FROM (
          SELECT count(*) AS k FROM etablissement WHERE source = 'msps'
          GROUP BY ST_SnapToGrid(geom, 1) HAVING count(*) > 1) g""").iloc[0]
    retires = lambda r: int(r["etab_avant"] - r["etab_apres"])  # noqa: E731

    anomalies = [
        {"nombre": retires(p), "impact": int(p["pop_qui_perd_la_couverture"]),
         "titre": "Des centres de santé sont placés au centre de leur commune, faute de position",
         "constat": [
             f"{retires(p)} établissements inclus dans l'analyse ont une position approchée (règle E03).",
             f"{infractions['E02']} centres du Ministère partagent un point avec un autre "
             f"({int(empiles['groupes'])} points, jusqu'à {int(empiles['maxi'])} centres sur le même)."],
         "effet": f"Sans ces centres, la couverture de niveau 1 à pied passe de {p['couverture_avant_pct']} % à "
                  f"{p['couverture_apres_pct']} % ({n(p['pop_qui_perd_la_couverture'])} hab.). C'est une borne "
                  "haute : ces centres existent, seule leur position est incertaine. La cible du modèle en dépend.",
         "action": "Positionner en priorité les points qui empilent le plus de centres "
                   "(`relecture_metier.csv`, motif « position approchée »)."},
        {"nombre": retires(s), "impact": int(s["pop_qui_perd_la_couverture"]),
         "titre": "Des centres de santé reposent sur le seul relevé cartographique",
         "constat": [f"{retires(s)} centres publics viennent du PDF de niveau 1 sans équivalent dans la liste du "
                     "Ministère : nouveaux centres, noms différents ou doublons."],
         "effet": f"Sans eux, la couverture de niveau 1 à pied passe de {s['couverture_avant_pct']} % à "
                  f"{s['couverture_apres_pct']} % ({n(s['pop_qui_perd_la_couverture'])} hab.).",
         "action": "Rapprocher ces centres de la liste du Groupement Sanitaire Territorial."},
        {"nombre": retires(e30), "impact": int(e30["pop_qui_perd_la_couverture"]),
         "titre": "Des hôpitaux et cliniques ne sont connus que par une seule source",
         "constat": [f"{retires(e30)} établissements de niveau 2 sur {int(e30['etab_avant'])} sont donnés par "
                     "Google Maps seul ou OpenStreetMap seul."],
         "effet": f"Sans eux, la couverture à 30 min en voiture passe de {e30['couverture_avant_pct']} % à "
                  f"{e30['couverture_apres_pct']} % ({n(e30['pop_qui_perd_la_couverture'])} hab.) et à 15 min de "
                  f"{e15['couverture_avant_pct']} % à {e15['couverture_apres_pct']} % "
                  f"({n(e15['pop_qui_perd_la_couverture'])} hab.).",
         "action": "Confirmer position et activité auprès d'une seconde source."},
    ]
    anomalies = [a for a in anomalies if a["nombre"] > 0]     # absente de la base contrôlée

    # Divergence des sources de population : la population concernée, pas un changement de couverture
    pop = Q.lire(cx, """
        SELECT c.nom, c.pop_2024, sum(m.population) / c.pop_2024 AS ratio
        FROM commune c JOIN maille_h3 m USING (code_hcp) GROUP BY c.code_hcp""")
    d = pop[(pop["ratio"] < 1 / 1.5) | (pop["ratio"] > 1.5)]
    bas, haut = d.loc[d["ratio"].idxmin()], d.loc[d["ratio"].idxmax()]
    population = {
        "titre": "WorldPop 2020 et le RGPH 2024 divergent fortement dans certaines communes",
        "constat": [f"{len(d)} communes sur {len(pop)} ({n(d['pop_2024'].sum())} hab.) ont un rapport hors de "
                    f"0,67 à 1,5 : de {bas['ratio']:.2f} ({bas['nom']}) à {haut['ratio']:.2f} ({haut['nom']})."],
        "effet": "Le total de chaque commune est recalé sur le RGPH, mais la répartition entre ses hexagones reste "
                 "celle de WorldPop : elle est incertaine là où les deux sources s'écartent. Effet sur la couverture "
                 "non mesuré, faute de référence plus fine.",
        "action": "Comparer avec les bâtiments OSM ou un autre raster dans les communes concernées."}

    anomalies.sort(key=lambda a: a["impact"], reverse=True)
    md = ["## Les 3 principales anomalies", "",
          "Classement : nombre d'habitants qui perdent la couverture calculée quand on retire les données "
          "douteuses (seuil de 30 min). C'est un test de sensibilité, pas la preuve que ces établissements "
          "sont faux.", "",
          "Le seuil de 30 min du niveau 1 vient du référentiel ; ceux du niveau 2 sont des hypothèses.", "",
          *Q.tableau(["Rang", "Anomalie", "Habitants dont le résultat change"],
                     [(i, a["titre"], n(a["impact"])) for i, a in enumerate(anomalies, 1)]), ""]
    for i, a in enumerate(anomalies, 1):
        md += [f"### {i}. {a['titre']}", "", *[f"- {c}" for c in a["constat"]],
               f"- **Effet** : {a['effet']}", f"- **Action** : {a['action']}", ""]
    md += ["### Point de vigilance hors classement", "",
           f"**{population['titre']}.** {population['constat'][0]} {population['effet']} "
           f"{population['action']}", ""]
    return md


def rapport(base, completude, coherence, outliers, relecture, sens, ecart, bloc_synthese) -> str:
    commit = subprocess.run(["git", "rev-parse", "--short", "HEAD"], cwd=Q.DEPOT,
                            capture_output=True, text=True).stdout.strip() or "inconnu"
    n = Q.nombre
    echecs = int((coherence["statut"] == "ÉCHEC").sum())
    nb_bloquantes = int((coherence["gravite"] == "bloquante").sum())
    cols = completude[completude["controle"] == "colonne"]
    metier = completude[(completude["controle"] == "métier")
                        & completude["groupe"].str.contains("hopital|clinique|medecin|centre_public|CS|DR")]
    traites = int((relecture["decision"].astype(str).str.strip() != "").sum())

    md = ["# Rapport qualité — Accès aux soins, Casablanca-Settat", "",
          f"Généré le {datetime.now(timezone.utc):%Y-%m-%d %H:%M UTC} par `scripts/03_rapport_qualite.py` "
          f"(commit `{commit}`, base `{base}` lue sans modification).", "",
          "## Bilan", "",
          *Q.tableau(["Indicateur", "Valeur"], [
              ("Règles de cohérence", len(coherence)),
              ("Règles bloquantes en échec", f"{echecs} sur {nb_bloquantes}"),
              ("Règles à relire", int((coherence["statut"] == "à relire").sum())),
              ("Colonnes avec des valeurs manquantes", f"{int((cols['manquants'] > 0).sum())} sur {len(cols)}"),
              ("Outliers statistiques", len(outliers)),
              ("Cas de relecture métier", f"{len(relecture)} (décisions saisies : {traites})")]), "",
          *bloc_synthese,
          "## A. Complétude", "",
          "Une valeur est manquante si elle est NULL, vide ou égale à « nan ». Colonnes incomplètes "
          "(détail complet : `completude.csv`) :", "",
          *Q.tableau(["Table", "Colonne", "Total", "Manquants", "Remplissage"],
                     [(r.table, r.attribut, n(r.total), n(r.manquants), f"{r.taux_remplissage_pct} %")
                      for r in cols[cols["manquants"] > 0].itertuples()]), "",
          "Les colonnes vides de `niveau_soin` (niveaux sans norme) et de `type_etablissement` (tags ou milieu "
          "sans objet) sont attendues.", "",
          "Attributs métier des établissements de santé (valeurs manquantes) :", "",
          *Q.tableau(["Source / type", "Total", "Sans nom", "Sans secteur", "Position approchée"],
                     [(g, int(d["total"].iloc[0]),
                       *[int(d.loc[d["attribut"] == a, "manquants"].iloc[0])
                         for a in ("nom", "secteur", "position_precise")])
                      for g, d in metier.groupby("groupe")]), "",
          "## A. Cohérence logique", "",
          *Q.tableau(["Code", "Dimension", "Règle", "Gravité", "Infractions", "Statut"],
                     coherence.itertuples(index=False)), "",
          "## B. Outliers statistiques", "",
          f"z-score robuste (médiane et MAD), seuil |z| > {revue.SEUIL_Z}, sur le logarithme. Un outlier est une "
          "valeur à examiner, pas forcément une erreur : une forte densité urbaine est normale. "
          "Détail : `outliers.csv`.", ""]
    lignes = []
    for ind, d in outliers.groupby("indicateur", sort=False):
        pires = d.reindex(d["z_robuste"].abs().sort_values(ascending=False).index).head(3)
        lignes.append((ind, len(d), int(d["effectif_controle"].iloc[0]), f"{d['mediane'].iloc[0]:g}",
                       " ; ".join(f"{r.libelle} ({r.valeur:g} {r.unite})" for r in pires.itertuples())))
    md += [*Q.tableau(["Indicateur", "Outliers", "Contrôlés", "Médiane", "Les plus éloignés"], lignes), "",
           "## B. Relecture métier", "",
           "Les propositions sont produites par des règles sur les noms ; **elles ne valent pas décision**. "
           "Remplir `decision` et `commentaire` dans `corrections/relecture_metier.csv` : les saisies sont "
           "conservées à la relance.", "",
           *Q.tableau(["Niveau", "Motif", "Cas", "Décidés"],
                      [(niv, m, len(d), int((d["decision"].astype(str).str.strip() != "").sum()))
                       for (niv, m), d in relecture.groupby(["niveau", "motif"])]), "",
           "## Effet des anomalies sur la couverture", "",
           f"Analyse réseau de la Phase 3 recalculée en mémoire. Contrôle de reproductibilité : écart maximal "
           f"avec la table `temps_acces` = {ecart:.3f} min. Même dénominateur que la Phase 3 (hexagones habités "
           "ayant un temps d'accès).", "",
           *Q.tableau(["Scénario", "Variante", "Établissements", "Couverture", "Habitants qui la perdent"],
                      [(r.scenario, r.variante, f"{r.etab_avant} → {r.etab_apres}",
                        f"{r.couverture_avant_pct} % → {r.couverture_apres_pct} %",
                        n(r.pop_qui_perd_la_couverture)) for r in sens.itertuples()]), "",
           "## Limites de ce contrôle", "",
           "- La complétude porte sur les données présentes : aucune source de référence ne permet de compter "
           "les établissements absents d'OSM ou de la liste du Ministère de 2022.",
           "- L'exactitude des positions n'est pas vérifiée sur le terrain.",
           "- Les règles sur les noms peuvent manquer des cas ou en signaler à tort.",
           "- Les variantes sont testées une à une ; leurs effets ne s'additionnent pas.",
           "- Le modèle Geo-AI n'est pas réentraîné sur les variantes."]
    return "\n".join(md) + "\n"


def main() -> int:
    arg = argparse.ArgumentParser(description="Rapport qualité")
    arg.add_argument("--base", default="acces_soins", help="base PostgreSQL contrôlée")
    arg.add_argument("--sortie", type=Path, default=Q.PREUVES / "v2", help="dossier des sorties")
    a = arg.parse_args()
    os.environ["PGDATABASE"] = a.base
    Q.PREUVES = a.sortie.resolve()
    Q.PREUVES.mkdir(parents=True, exist_ok=True)
    if a.base != "acces_soins":     # la fiche à remplir par le groupe concerne la base courante
        revue.RELECTURE = Q.PREUVES / "relecture_metier.csv"
    cx = Q.connexion()
    print("[A. complétude et cohérence]")
    completude, coherence = controles.completude(cx), controles.coherence(cx)
    print("[B. outliers et relecture]")
    outliers, relecture = revue.outliers(cx), revue.relecture(cx)
    print("[effet sur la couverture : Dijkstra]")
    sens, ecart = sensibilite(cx, hypotheses(relecture))
    print("[C. rapport, D. synthèse]")
    bloc = synthese(cx, coherence, relecture, sens)
    md = rapport(a.base, completude, coherence, outliers, relecture, sens, ecart, bloc)
    cx.close()
    for df, chemin in ((completude, Q.PREUVES / "completude.csv"), (coherence, Q.PREUVES / "coherence.csv"),
                       (outliers, Q.PREUVES / "outliers.csv"), (sens, Q.PREUVES / "sensibilite.csv"),
                       (relecture, revue.RELECTURE)):
        Q.ecrire_csv(df, chemin)
    (Q.PREUVES / "rapport_qualite.md").write_text(md, encoding="utf-8")
    entete = ["# Synthèse qualité — Accès aux soins, Casablanca-Settat", "",
              f"Générée le {datetime.now(timezone.utc):%Y-%m-%d %H:%M UTC}. Détail : "
              "[`rapport_qualite.md`](rapport_qualite.md).", ""]
    (Q.PREUVES / "synthese_anomalies.md").write_text("\n".join(entete + bloc) + "\n", encoding="utf-8")
    print("\n".join(bloc))
    print(sens.to_string(index=False))
    print(f"écart maximal avec temps_acces : {ecart:.4f} min")
    return int((coherence["statut"] == "ÉCHEC").any())


if __name__ == "__main__":
    sys.exit(main())
