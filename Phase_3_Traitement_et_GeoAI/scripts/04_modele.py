"""
04_modele.py — Modèle Geo-AI : apprentissage, évaluation, comparaison, import PostGIS
(Phase 3, étape 2b)

Problème : CLASSIFICATION binaire des hexagones H3 habités.
  cible  hors_norme = 1 si le centre de niveau 1 le plus proche est à plus de 30 min à pied
         (norme CSU du référentiel EPPIG 2016 : 2,3 km / 30 min), calculé à l'étape 1 ;
  entrée variables de contexte territorial (03_features.py), sans lien avec les établissements.
Question : le contexte d'un territoire suffit-il à reconnaître une zone hors norme, et
quels facteurs l'expliquent ? (repérage de zones à risque, appui au choix des sites)

Protocole :
  1. Découpage SPATIAL : 25 % des blocs H3 de résolution 5 (~250 km²) forment le jeu de test,
     tenu à l'écart jusqu'à l'évaluation finale (GroupShuffleSplit, graine fixe).
  2. Modèles : classe majoritaire et régression logistique sur 2 variables (baselines),
     régression logistique complète, forêt aléatoire, extra-trees, gradient boosting.
  3. Hyperparamètres réglés par validation croisée spatiale (GroupKFold, 5 plis) ; la même
     CV avec plis ALÉATOIRES mesure l'optimisme dû à l'autocorrélation spatiale.
  4. Seuil de décision choisi sur les prédictions hors pli de l'entraînement.
  5. Modèle principal : meilleur F1 macro hors pli sur l'entraînement (jamais sur le test).
  6. Apport des variables de bâti (avec / sans) et stabilité sur 10 autres découpages.
  7. Évaluation sur le test, importance par permutation, I de Moran des résidus.
  8. Import PostGIS : sante.modele_geoai (métadonnées), sante.prediction_h3 (couche dérivée).
"""
from __future__ import annotations

import json
import subprocess
import sys
import time
from datetime import datetime, timezone
from importlib import import_module
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import commun as K  # noqa: E402

import h3  # noqa: E402
import joblib  # noqa: E402
import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402
from psycopg2.extras import Json, execute_values  # noqa: E402
from sklearn.base import clone  # noqa: E402
from sklearn.dummy import DummyClassifier  # noqa: E402
from sklearn.ensemble import (ExtraTreesClassifier, HistGradientBoostingClassifier,  # noqa: E402
                              RandomForestClassifier)
from sklearn.inspection import permutation_importance  # noqa: E402
from sklearn.linear_model import LogisticRegression  # noqa: E402
from sklearn.metrics import (average_precision_score, balanced_accuracy_score, confusion_matrix,  # noqa: E402
                             f1_score, precision_score, recall_score, roc_auc_score)
from sklearn.model_selection import (GridSearchCV, GroupKFold, GroupShuffleSplit, KFold,  # noqa: E402
                                     cross_val_predict, cross_val_score)
from sklearn.pipeline import make_pipeline  # noqa: E402
from sklearn.preprocessing import StandardScaler  # noqa: E402

_variables = import_module("03_features")
FEATURES, VARIABLES_BASE = _variables.FEATURES, _variables.VARIABLES_BASE
GRAINE = 42
PART_TEST = 0.25
SEUILS = np.round(np.arange(0.10, 0.91, 0.01), 2)
N_DECOUPAGES = 10
CIBLE = "hors_norme : temps à pied > 30 min vers le centre de niveau 1 le plus proche (scénario N1_MARCHE_30)"
VARIABLES_BASELINE = ["log_pop_k1", "dist_ville_m"]
DECOUPAGE = (f"spatial : {PART_TEST:.0%} des blocs H3 r5 en test (GroupShuffleSplit, graine {GRAINE}) ; "
             "réglage et seuil par GroupKFold 5 plis sur l'entraînement")


def charger():
    # ORDER BY : l'ordre des lignes doit être fixe, sinon la forêt aléatoire (bootstrap) varie
    # d'un rechargement de la base à l'autre malgré la graine
    return pd.read_sql("SELECT * FROM sante.feature_h3 ORDER BY h3_index", K.moteur())


def decouper(df, graine=GRAINE):
    gss = GroupShuffleSplit(n_splits=1, test_size=PART_TEST, random_state=graine)
    i_train, i_test = next(gss.split(df, df["hors_norme"], groups=df["bloc_h3_r5"]))
    return df.iloc[i_train].reset_index(drop=True), df.iloc[i_test].reset_index(drop=True)


def modeles():
    """nom : (rôle, estimateur, grille, variables)."""
    logistique = make_pipeline(StandardScaler(), LogisticRegression(class_weight="balanced", max_iter=5000))
    foret = dict(n_estimators=400, class_weight="balanced", n_jobs=-1, random_state=GRAINE)
    grille_foret = {"max_depth": [8, 16, None], "min_samples_leaf": [5, 20, 50], "max_features": ["sqrt", 0.5]}
    return {
        "classe_majoritaire": ("baseline", DummyClassifier(strategy="most_frequent"), None, ["log_pop"]),
        "logistique_2_variables": ("baseline", logistique, None, VARIABLES_BASELINE),
        "logistique_complete": ("principal", clone(logistique),
                                {"logisticregression__C": [0.01, 0.1, 1, 10]}, FEATURES),
        "foret_aleatoire": ("principal", RandomForestClassifier(**foret), grille_foret, FEATURES),
        "extra_trees": ("principal", ExtraTreesClassifier(**foret), grille_foret, FEATURES),
        "gradient_boosting": ("principal", HistGradientBoostingClassifier(
            class_weight="balanced", early_stopping=False, random_state=GRAINE),
            {"learning_rate": [0.02, 0.05, 0.1], "max_iter": [200, 400], "max_leaf_nodes": [7, 15, 31],
             "min_samples_leaf": [20, 60], "l2_regularization": [0.0, 1.0]}, FEATURES),
    }


def entrainer(est, grille, variables, train):
    """Réglage et choix du seuil, sur l'entraînement seulement."""
    X, y, g = train[variables], train["hors_norme"], train["bloc_h3_r5"]
    gkf = GroupKFold(n_splits=5)
    hp = {}
    if grille:
        gs = GridSearchCV(clone(est), grille, scoring="f1_macro", cv=gkf, n_jobs=-1)
        gs.fit(X, y, groups=g)
        est, hp = gs.best_estimator_, gs.best_params_
    else:
        est = clone(est).fit(X, y)
    hors_pli = cross_val_predict(est, X, y, groups=g, cv=gkf, method="predict_proba")[:, 1]
    scores = [f1_score(y, (hors_pli >= s).astype(int), average="macro", zero_division=0) for s in SEUILS]
    cv_s = cross_val_score(est, X, y, groups=g, cv=gkf, scoring="f1_macro").mean()
    cv_a = cross_val_score(est, X, y, cv=KFold(5, shuffle=True, random_state=GRAINE), scoring="f1_macro").mean()
    return {"estimateur": est, "features": variables,
            "algorithme": type(est[-1] if hasattr(est, "steps") else est).__name__,
            "hyperparametres": {k: (v.item() if isinstance(v, np.generic) else v) for k, v in hp.items()},
            "seuil": float(SEUILS[int(np.argmax(scores))]), "cv_seuil": float(max(scores)),
            "cv_spatial": float(cv_s), "cv_aleatoire": float(cv_a)}


def metriques(y, p, proba, pop):
    vn, fp, fn, vp = confusion_matrix(y, p, labels=[0, 1]).ravel()
    return {
        "precision_test": precision_score(y, p, zero_division=0), "rappel_test": recall_score(y, p, zero_division=0),
        "f1_test": f1_score(y, p, zero_division=0), "f1_desservi_test": f1_score(y, p, pos_label=0, zero_division=0),
        "f1_macro_test": f1_score(y, p, average="macro", zero_division=0),
        "exactitude_equilibree_test": balanced_accuracy_score(y, p),
        "roc_auc_test": roc_auc_score(y, proba) if len(set(proba)) > 1 else 0.5,
        "pr_auc_desservi_test": average_precision_score(1 - y, 1 - proba),
        "rappel_pondere_pop_test": float(pop[(y == 1) & (p == 1)].sum() / pop[y == 1].sum()),
        "matrice_confusion": {"vn": int(vn), "fp": int(fp), "fn": int(fn), "vp": int(vp)},
    }


def evaluer(r, test):
    proba = r["estimateur"].predict_proba(test[r["features"]])[:, 1]
    y, pop = test["hors_norme"].to_numpy(), test["pop_2024"].to_numpy()
    r["metriques"] = metriques(y, (proba >= r["seuil"]).astype(int), proba, pop)
    return r


def stabilite(df, res):
    """Mêmes réglages sur d'autres découpages spatiaux : moyenne et écart-type sur chaque test."""
    out = {}
    for nom, r in res.items():
        f1, auc = [], []
        for graine in range(N_DECOUPAGES):
            train, test = decouper(df, graine)
            est = clone(r["estimateur"]).fit(train[r["features"]], train["hors_norme"])
            proba = est.predict_proba(test[r["features"]])[:, 1]
            y = test["hors_norme"]
            f1.append(f1_score(y, (proba >= r["seuil"]).astype(int), average="macro", zero_division=0))
            auc.append(roc_auc_score(y, proba) if len(set(proba)) > 1 else 0.5)
        out[nom] = (np.mean(f1), np.std(f1), np.mean(auc), np.std(auc))
    return out


def moran_residus(hexs, residus):
    """I de Moran des résidus (voisinage H3 à 1 anneau) : proche de 0 = erreurs sans structure spatiale."""
    idx = {h: i for i, h in enumerate(hexs)}
    z = residus - residus.mean()
    num, w = 0.0, 0
    for i, h in enumerate(hexs):
        for v in h3.grid_ring(h, 1):
            j = idx.get(v)
            if j is not None:
                num += z[i] * z[j]
                w += 1
    return float(len(z) / w * num / (z ** 2).sum()) if w else float("nan")


def version_git():
    try:
        return subprocess.run(["git", "rev-parse", "--short", "HEAD"], cwd=K.DEPOT, capture_output=True,
                              text=True, check=True).stdout.strip()
    except Exception:
        return "inconnue"


# ─────────────────────────────────────────────────────────────────────────────
def figures(res, test, principal, importance):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.patches as mpatches
    import matplotlib.pyplot as plt
    import geopandas as gpd

    fig, axes = plt.subplots(2, 3, figsize=(13, 8))
    for ax, (nom, r) in zip(axes.flat, res.items()):
        m = r["metriques"]["matrice_confusion"]
        mat = np.array([[m["vn"], m["fp"]], [m["fn"], m["vp"]]])
        ax.imshow(mat, cmap="Blues")
        for (i, j), v in np.ndenumerate(mat):
            ax.text(j, i, v, ha="center", va="center", color="white" if v > mat.max() / 2 else "black")
        ax.set_xticks([0, 1], ["prédit desservi", "prédit hors norme"], fontsize=8)
        ax.set_yticks([0, 1], ["desservi", "hors norme"], fontsize=8)
        ax.set_title(f"{nom}\nF1 macro {r['metriques']['f1_macro_test']:.2f}", fontsize=9)
    fig.suptitle("Matrices de confusion — jeu de test spatial")
    fig.tight_layout()
    fig.savefig(K.PREUVES / "matrice_confusion.png", dpi=130)
    plt.close(fig)

    fig, ax = plt.subplots(figsize=(7, 6))
    imp = importance.sort_values("moyenne")
    ax.barh(imp.index, imp["moyenne"], xerr=imp["ecart_type"], color="#4575b4")
    ax.set_xlabel("baisse de ROC-AUC quand la variable est permutée (jeu de test)")
    ax.set_title(f"Importance par permutation — {principal}")
    fig.tight_layout()
    fig.savefig(K.PREUVES / "importance_variables.png", dpi=130)
    plt.close(fig)

    g = gpd.read_postgis("""SELECT p.jeu, p.erreur, p.probabilite, p.geom FROM sante.prediction_h3 p
                            JOIN sante.modele_geoai m USING (id_modele) WHERE m.nom = %(n)s""",
                         K.moteur(), geom_col="geom", params={"n": principal})
    prov = gpd.read_postgis("SELECT geom FROM sante.province", K.moteur(), geom_col="geom")
    fig, axes = plt.subplots(1, 2, figsize=(16, 7.5))
    g.plot(ax=axes[0], column="probabilite", cmap="RdYlGn_r", vmin=0, vmax=1, linewidth=0, legend=True,
           legend_kwds={"label": "probabilité « hors norme »", "shrink": 0.6})
    axes[0].set_title("Probabilité prédite (tous les hexagones habités)")
    pal = {"VP": "#d73027", "VN": "#1a9850", "FP": "#fdae61", "FN": "#4575b4"}
    noms = {"VP": "vrai hors norme", "VN": "vrai desservi", "FP": "faux hors norme", "FN": "hors norme manqué"}
    g[g["jeu"] == "train"].plot(ax=axes[1], color="#e0e0e0", linewidth=0)
    for k, c in pal.items():
        g[(g["jeu"] == "test") & (g["erreur"] == k)].plot(ax=axes[1], color=c, linewidth=0)
    axes[1].legend(handles=[mpatches.Patch(color="#e0e0e0", label="entraînement")] +
                   [mpatches.Patch(color=c, label=noms[k]) for k, c in pal.items()],
                   loc="lower left", fontsize=8, frameon=False)
    axes[1].set_title("Jeu de test spatial : erreurs du modèle")
    for ax in axes:
        prov.boundary.plot(ax=ax, color="#555", linewidth=0.5)
        ax.set_axis_off()
    fig.tight_layout()
    fig.savefig(K.PREUVES / "carte_predictions.png", dpi=130)
    plt.close(fig)


def importer(cx, train, test, res, principal, version):
    cles = ("precision_test", "rappel_test", "f1_test", "f1_desservi_test", "f1_macro_test",
            "exactitude_equilibree_test", "roc_auc_test", "pr_auc_desservi_test", "rappel_pondere_pop_test")
    with cx, cx.cursor() as cur:
        cur.execute((K.SQL / "schema_modele.sql").read_text(encoding="utf-8"))
        ids = {}
        for nom, r in res.items():
            m = r["metriques"]
            cur.execute(f"""
                INSERT INTO sante.modele_geoai (nom, role, algorithme, hyperparametres, features, cible, decoupage,
                    n_train, n_test, seuil_decision, {', '.join(cles)}, matrice_confusion,
                    f1_macro_cv_spatial, f1_macro_cv_aleatoire, version_donnees)
                VALUES ({', '.join(['%s'] * 23)}) RETURNING id_modele""",
                (nom, r["role"], r["algorithme"], Json(r["hyperparametres"]), r["features"], CIBLE, DECOUPAGE,
                 len(train), len(test), r["seuil"], *[float(m[k]) for k in cles], Json(m["matrice_confusion"]),
                 r["cv_spatial"], r["cv_aleatoire"], version))
            ids[nom] = cur.fetchone()[0]
        r, lignes = res[principal], []
        for jeu, d in (("train", train), ("test", test)):
            proba = r["estimateur"].predict_proba(d[r["features"]])[:, 1]
            pred = (proba >= r["seuil"]).astype(int)
            y = d["hors_norme"].to_numpy()
            err = np.where(pred == y, np.where(y == 1, "VP", "VN"), np.where(pred == 1, "FP", "FN"))
            lignes += list(zip(d["h3_index"], [ids[principal]] * len(d), [jeu] * len(d), y.tolist(),
                               pred.tolist(), proba.round(4).tolist(), err.tolist()))
        execute_values(cur, """INSERT INTO sante.prediction_h3 (h3_index, id_modele, jeu, classe_reelle,
                               classe_predite, probabilite, erreur, geom)
                               SELECT v.h, v.m, v.j, v.y, v.p, v.pr, v.e, m.geom
                               FROM (VALUES %s) v(h, m, j, y, p, pr, e) JOIN sante.maille_h3 m ON m.h3_index = v.h""",
                       lignes, page_size=5000)
    return ids


def rapport(df, train, test, res, principal, sans, stab, importance, moran, ids, duree, version):
    pct = lambda s: f"{100 * s.mean():.1f} %"  # noqa: E731
    colonnes = ["F1 macro", "Exactitude équilibrée", "F1 desservi", "F1 hors norme", "ROC-AUC", "PR-AUC desservi",
                "Rappel pondéré population"]
    cles = ("f1_macro_test", "exactitude_equilibree_test", "f1_desservi_test", "f1_test", "roc_auc_test",
            "pr_auc_desservi_test", "rappel_pondere_pop_test")
    tm = lambda m: [f"{m[k]:.3f}" for k in cles]  # noqa: E731
    p = res[principal]
    md = ["# Rapport du modèle Geo-AI — zones hors norme d'accès au premier recours", "",
          f"Exécuté le {datetime.now(timezone.utc):%Y-%m-%d %H:%M UTC} par `scripts/04_modele.py` ({duree:.0f} s), "
          f"code au commit `{version}`.", "",
          "## Formulation", "",
          "| | |", "| --- | --- |",
          "| Tâche | classification binaire supervisée |",
          "| Unité | hexagone H3 habité (résolution 8, ≈ 0,74 km²), EPSG:26191 |",
          f"| Cible | {CIBLE} ; norme du référentiel EPPIG 2016 (CSU : 2,3 km / 30 mn) |",
          "| Classe positive | hors norme (1) ; classe minoritaire : desservi (0) |",
          f"| Variables | {len(FEATURES)} variables de contexte : {', '.join(f'`{f}`' for f in FEATURES)} |",
          "| Exclues (fuite) | toute distance, tout nombre ou temps lié aux établissements, y compris les points "
          "d'intérêt de santé ; la distance de raccordement au réseau ; les coordonnées |", "",
          "## Jeux d'entraînement et de test", "",
          *K.tableau(["Jeu", "Hexagones", "Blocs H3 r5", "Hors norme", "Population 2024"], [
              (n, len(d), d["bloc_h3_r5"].nunique(), pct(d["hors_norme"]), K.nombre(d["pop_2024"].sum()))
              for n, d in (("entraînement", train), ("test", test))]), "",
          f"{DECOUPAGE}.", "",
          "## Résultats sur le jeu de test", "",
          *K.tableau(["Modèle", "Seuil", *colonnes],
                     [(f"**{n}**" if n == principal else n, r["seuil"], *tm(r["metriques"]))
                      for n, r in res.items()]), "",
          "La classe « hors norme » est très majoritaire : son F1 seul est trompeur. Les critères de comparaison "
          "sont le **F1 macro**, l'**exactitude équilibrée** et la **PR-AUC de la classe desservie**.", "",
          "## Validation croisée sur l'entraînement", "",
          *K.tableau(["Modèle", "Spatiale (seuil 0,5)", "Aléatoire (seuil 0,5)", "Optimisme", "Spatiale (seuil choisi)"],
                     [(n, f"{r['cv_spatial']:.3f}", f"{r['cv_aleatoire']:.3f}",
                       f"{r['cv_aleatoire'] - r['cv_spatial']:+.3f}", f"{r['cv_seuil']:.3f}")
                      for n, r in res.items()]), "",
          f"## Modèle principal retenu : `{principal}`", "",
          f"- algorithme : {p['algorithme']} ;",
          f"- hyperparamètres (CV spatiale, F1 macro) : `{json.dumps(p['hyperparametres'])}` ;",
          f"- seuil de décision : {p['seuil']} (choisi hors pli sur l'entraînement, pas sur le test) ;",
          "- retenu pour le meilleur F1 macro hors pli sur l'entraînement ;",
          f"- I de Moran des résidus sur le test : **{moran:.3f}** (0 = erreurs sans structure spatiale).", "",
          "## Apport des variables de bâti, services et chemins", "",
          "Même algorithme, même protocole, même cible.", "",
          *K.tableau(["Variables", *colonnes],
                     [(f"{len(VARIABLES_BASE)} de départ", *tm(sans)),
                      (f"{len(FEATURES)} avec le bâti", *tm(p["metriques"]))]), "",
          f"## Stabilité sur {N_DECOUPAGES} découpages spatiaux", "",
          "Les réglages viennent du découpage principal, dont une partie se retrouve dans ces tests : valeurs "
          "légèrement optimistes.", "",
          *K.tableau(["Modèle", "F1 macro (moyenne ± écart-type)", "ROC-AUC (moyenne ± écart-type)"],
                     [(n, f"{a:.3f} ± {b:.3f}", f"{c:.3f} ± {d:.3f}") for n, (a, b, c, d) in stab.items()]), "",
          "## Importance par permutation (test, baisse de ROC-AUC, 10 répétitions)", "",
          *K.tableau(["Variable", "Importance", "Écart-type"],
                     [(i, f"{r.moyenne:.4f}", f"{r.ecart_type:.4f}")
                      for i, r in importance.sort_values("moyenne", ascending=False).iterrows()]), "",
          "Figures : `matrice_confusion.png`, `importance_variables.png`, `carte_predictions.png`.", "",
          "## PostGIS", "",
          f"- `sante.modele_geoai` : {len(ids)} modèles (date, algorithme, hyperparamètres, variables, découpage, "
          "seuil, métriques, commit) ;",
          f"- `sante.prediction_h3` : prédiction du modèle principal (id {ids[principal]}) pour les {len(df)} "
          "hexagones.", "",
          "## Limites", "",
          "- La cible est calculée, pas observée : elle hérite des hypothèses de l'étape 1 (vitesse uniforme de "
          "4,6 km/h, positions approchées d'une partie des centres, chemins OSM incomplets).",
          "- Le modèle explique des contextes ; la liste des zones mal desservies vient du calcul réseau "
          "(`rapport_zones.md`), pas du modèle.",
          "- Bâtiments et services OSM sont incomplets, surtout en zone rurale.",
          "- WorldPop date de 2020 ; il est recalé sur le RGPH 2024 au niveau communal seulement."]
    return "\n".join(md) + "\n"


def main():
    t0 = time.time()
    for dossier in (K.PREUVES, K.DONNEES):
        dossier.mkdir(parents=True, exist_ok=True)
    df = charger()
    train, test = decouper(df)
    print(f"[découpage] train {len(train)} ({train['bloc_h3_r5'].nunique()} blocs), "
          f"test {len(test)} ({test['bloc_h3_r5'].nunique()} blocs)")
    res = {}
    for nom, (role, est, grille, variables) in modeles().items():
        print(f"[{nom}]", flush=True)
        res[nom] = evaluer({"role": role, **entrainer(est, grille, variables, train)}, test)
        r = res[nom]
        print(f"   CV spatiale {r['cv_spatial']:.3f} | seuil {r['seuil']} : {r['cv_seuil']:.3f} | "
              f"test {r['metriques']['f1_macro_test']:.3f}")

    # choix sur l'entraînement seul
    principal = max((n for n, r in res.items() if r["role"] == "principal"), key=lambda n: res[n]["cv_seuil"])
    r = res[principal]
    print(f"[principal : {principal}] apport des variables de bâti")
    _, est, grille, _ = modeles()[principal]
    sans = evaluer(entrainer(est, grille, VARIABLES_BASE, train), test)["metriques"]
    print("[stabilité]")
    stab = stabilite(df, res)
    print("[importance, Moran]")
    pi = permutation_importance(r["estimateur"], test[FEATURES], test["hors_norme"], scoring="roc_auc",
                                n_repeats=10, random_state=GRAINE, n_jobs=-1)
    importance = pd.DataFrame({"moyenne": pi.importances_mean, "ecart_type": pi.importances_std}, index=FEATURES)
    residus = test["hors_norme"].to_numpy() - r["estimateur"].predict_proba(test[FEATURES])[:, 1]
    moran = moran_residus(test["h3_index"].tolist(), residus)

    joblib.dump({"modele": r["estimateur"], "features": FEATURES, "seuil": r["seuil"]},
                K.DONNEES / "modele_principal.joblib")
    version = version_git()
    cx = K.connexion()
    print("[import PostGIS]")
    ids = importer(cx, train, test, res, principal, version)
    cx.close()
    print("[figures, rapport]")
    figures(res, test, principal, importance)
    md = rapport(df, train, test, res, principal, sans, stab, importance, moran, ids, time.time() - t0, version)
    (K.PREUVES / "rapport_modele.md").write_text(md, encoding="utf-8")
    print(md)


if __name__ == "__main__":
    main()
