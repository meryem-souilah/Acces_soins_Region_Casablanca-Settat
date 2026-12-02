"""
05_zones_mal_desservies.py — Où sont les zones mal desservies ?

Résultat principal du projet, issu du calcul réseau (pas du modèle).

  Mal desservi = plus de 30 min à pied du premier recours (norme CSU du référentiel).
  Gravité      = modérée (30-60 min), sévère (60-120), très sévère (> 120).
  Aggravant    = aussi plus de 15 min en voiture du premier recours, ou plus de
                 30 min en voiture d'un hôpital (seuils hypothétiques).
  Priorité     = somme, sur les habitants, des minutes au-delà de 30 (plafonnées à 90) :
                 elle combine le nombre d'habitants et la gravité.
  Foyer        = hexagones contigus à plus de 60 min et d'au moins 100 habitants.
  Fiabilité    = recalcul sans les centres en position approchée.

Sorties : tables zone_h3, zone_commune, zone_foyer ; donnees/zones_mal_desservies.gpkg ;
          preuves/rapport_zones.md, communes_prioritaires.csv, foyers.csv, cartes
"""
from __future__ import annotations

import sys
from datetime import datetime, timezone
from importlib import import_module
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import commun as K  # noqa: E402

import geopandas as gpd  # noqa: E402
import h3  # noqa: E402
import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402

A = import_module("01_accessibilite")

NORME, PLAFOND, FOYER_MIN, FOYER_POP = 30, 120, 60, 100
CLASSES = ["desservi", "modérée", "sévère", "très sévère"]
COULEURS = ["#d9efd3", "#fed976", "#fd8d3c", "#bd0026"]


def hexagones(cx):
    h = gpd.read_postgis("""
        SELECT p.h3_index, p.code_hcp, c.nom AS commune, pr.nom AS province, p.pop_2024 AS population,
               max(t.temps_min) FILTER (WHERE t.code_niveau = 1 AND t.mode = 'marche') AS pied_n1,
               max(t.temps_min) FILTER (WHERE t.code_niveau = 1 AND t.mode = 'voiture') AS auto_n1,
               max(t.temps_min) FILTER (WHERE t.code_niveau = 2 AND t.mode = 'voiture') AS auto_n2,
               max(t.temps_min) FILTER (WHERE t.code_niveau = 3 AND t.mode = 'voiture') AS auto_n3,
               p.geom
        FROM sante.v_maille_pop p JOIN sante.commune c USING (code_hcp) JOIN sante.province pr USING (code_province)
        LEFT JOIN sante.temps_acces t ON t.h3_index = p.h3_index AND t.couverture = 'stricte'
        WHERE p.pop_2024 > 0 GROUP BY p.h3_index, p.code_hcp, c.nom, pr.nom, p.pop_2024, p.geom
        ORDER BY p.h3_index""", K.moteur(), geom_col="geom")
    pied = h["pied_n1"].fillna(np.inf)
    h["gravite"] = np.select([pied <= 30, pied <= 60, pied <= 120], CLASSES[:3], CLASSES[3])
    h["mal_desservi"] = pied > NORME
    h["aussi_loin_en_voiture"] = h["mal_desservi"] & (h["auto_n1"].fillna(np.inf) > 15)
    h["loin_hopital"] = h["auto_n2"].fillna(np.inf) > 30
    h["deficit"] = h["population"] * (pied.clip(upper=PLAFOND) - NORME).clip(lower=0)

    # sans les centres en position approchée : qui perd la desserte ?
    pts, etab = A.points(cx, "marche")
    sur = etab[(etab["code_niveau"] == 1) & (etab["precision_geom"] != "approx_commune")]
    t, _ = A.calculer(A.graphe(cx, "marche"), pts, sur, "marche")
    sans = pd.Series(t, index=pts["h3_index"]).reindex(h["h3_index"]).to_numpy()
    h["desserte_incertaine"] = ~h["mal_desservi"] & (sans > NORME)

    # comparaison : si les cabinets médicaux privés comptaient aussi au premier recours
    pts, etab = A.points(cx, "marche", types_en_plus=("medecin",))
    t, _ = A.calculer(A.graphe(cx, "marche"), pts, etab[etab["code_niveau"] == 1], "marche")
    avec = pd.Series(t, index=pts["h3_index"]).reindex(h["h3_index"]).to_numpy()
    h["mal_desservi_avec_cabinets"] = avec > NORME
    return h


def communes(cx, h):
    def resume(d):
        w = d["population"]
        total = w.sum()
        ordre = np.argsort(d["pied_n1"].to_numpy())
        cumul = w.to_numpy()[ordre].cumsum()
        mediane = d["pied_n1"].to_numpy()[ordre][np.searchsorted(cumul, total / 2)]
        return pd.Series({
            "population": total, "pop_mal_desservie": w[d["mal_desservi"]].sum(),
            "pop_severe": w[d["gravite"].isin(CLASSES[2:])].sum(),
            "pop_aussi_loin_en_voiture": w[d["aussi_loin_en_voiture"]].sum(),
            "pop_loin_hopital": w[d["loin_hopital"]].sum(),
            "pop_desserte_incertaine": w[d["desserte_incertaine"]].sum(),
            "temps_median_pied": mediane, "deficit_hab_min": d["deficit"].sum()})

    c = h.groupby(["code_hcp", "commune", "province"]).apply(resume, include_groups=False).reset_index()
    centres = pd.read_sql("""
        SELECT e.code_hcp, count(*) AS centres_n1,
               count(*) FILTER (WHERE precision_geom = 'approx_commune') AS centres_approches
        FROM sante.etablissement e JOIN sante.type_etablissement t USING (code_type)
        WHERE t.inclus_analyse AND e.code_niveau = 1 GROUP BY 1""", cx)
    c = c.merge(centres, on="code_hcp", how="left").fillna({"centres_n1": 0, "centres_approches": 0})
    c["part_mal_desservie_pct"] = (100 * c["pop_mal_desservie"] / c["population"]).round(1)
    # fiabilité faible : au moins un tiers des centres de la commune placés approximativement
    c["fiabilite"] = np.where(c["centres_approches"] * 3 >= c["centres_n1"].clip(lower=1), "à confirmer", "correcte")
    c = c.sort_values("deficit_hab_min", ascending=False).reset_index(drop=True)
    c.insert(0, "rang", c.index + 1)
    geo = gpd.read_postgis("SELECT code_hcp, geom FROM sante.commune", K.moteur(), geom_col="geom")
    return gpd.GeoDataFrame(c.merge(geo, on="code_hcp"), geometry="geom", crs=K.CRS)


def foyers(h):
    d = h[(h["pied_n1"].fillna(np.inf) > FOYER_MIN) & (h["population"] >= FOYER_POP)]
    reste, groupes = set(d["h3_index"]), {}
    numero = 0
    for depart in d["h3_index"]:
        if depart not in reste:
            continue
        numero += 1
        pile = [depart]
        reste.remove(depart)
        while pile:
            x = pile.pop()
            groupes[x] = numero
            for v in h3.grid_ring(x, 1):
                if v in reste:
                    reste.remove(v)
                    pile.append(v)
    d = d.assign(foyer=d["h3_index"].map(groupes))

    def resume(g):
        par = g.groupby("commune")["population"].sum().sort_values(ascending=False)
        return pd.Series({
            "commune_principale": par.index[0], "autres_communes": ", ".join(par.index[1:4]),
            "province": g.loc[g["commune"] == par.index[0], "province"].iloc[0],
            "population": g["population"].sum(), "hexagones": len(g),
            "temps_moyen_pied": np.average(g["pied_n1"].clip(upper=999), weights=g["population"]),
            "temps_moyen_voiture_n1": np.average(g["auto_n1"].fillna(999), weights=g["population"]),
            "deficit_hab_min": g["deficit"].sum()})

    f = d.groupby("foyer").apply(resume, include_groups=False)
    f = gpd.GeoDataFrame(f, geometry=d.dissolve("foyer").geometry, crs=K.CRS)
    f = f.sort_values("deficit_hab_min", ascending=False).reset_index(drop=True)
    centre = f.geometry.representative_point().to_crs(4326)
    f["lat"], f["lon"] = centre.y.round(5), centre.x.round(5)
    f.insert(0, "rang", f.index + 1)
    return f


def cartes(h, c, f):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.patches as mp
    import matplotlib.pyplot as plt
    prov = gpd.read_postgis("SELECT geom FROM sante.province", K.moteur(), geom_col="geom")
    etab = gpd.read_postgis("""SELECT e.geom FROM sante.etablissement e JOIN sante.type_etablissement t
                               USING (code_type) WHERE t.inclus_analyse AND e.code_niveau = 1""",
                            K.moteur(), geom_col="geom")
    fig, axes = plt.subplots(1, 2, figsize=(18, 9))
    ax = axes[0]
    for classe, couleur in zip(CLASSES, COULEURS):
        h[h["gravite"] == classe].plot(ax=ax, color=couleur, linewidth=0)
    etab.plot(ax=ax, color="black", markersize=3)
    ax.legend(handles=[mp.Patch(color=k, label=n) for k, n in zip(
        COULEURS, ["desservi (≤ 30 min)", "30-60 min", "60-120 min", "> 120 min"])] +
        [plt.Line2D([], [], marker="o", ls="", color="black", markersize=3, label="premier recours")],
        loc="lower left", fontsize=9, frameon=False)
    ax.set_title("Zones mal desservies : temps à pied vers le premier recours (hexagones habités)")
    ax = axes[1]
    c.plot(ax=ax, column="deficit_hab_min", cmap="OrRd", scheme=None, linewidth=0.2, edgecolor="#888",
           norm=matplotlib.colors.PowerNorm(0.5), legend=True,
           legend_kwds={"label": "déficit (habitants × minutes au-delà de 30)", "shrink": 0.6})
    for r in c.head(10).itertuples():
        p = r.geom.representative_point()
        ax.annotate(str(r.rang), (p.x, p.y), ha="center", va="center", fontsize=9, fontweight="bold",
                    bbox=dict(boxstyle="circle", fc="white", ec="black"))
    ax.set_title("Communes prioritaires (numéros : 10 premières)")
    for ax in axes:
        prov.boundary.plot(ax=ax, color="#444", linewidth=0.6)
        ax.set_axis_off()
    fig.tight_layout()
    fig.savefig(K.PREUVES / "carte_zones_mal_desservies.png", dpi=140)
    plt.close(fig)


def rapport(h, c, f):
    n = K.nombre
    pop = h["population"].sum()
    part = lambda m: f"{n(h.loc[m, 'population'].sum())} ({100 * h.loc[m, 'population'].sum() / pop:.1f} %)"  # noqa: E731
    prov = h.groupby("province").apply(lambda d: pd.Series({
        "pop": d["population"].sum(), "mal": d.loc[d["mal_desservi"], "population"].sum(),
        "sev": d.loc[d["gravite"].isin(CLASSES[2:]), "population"].sum(),
        "cab": d.loc[d["mal_desservi_avec_cabinets"], "population"].sum(),
        "hop": d.loc[d["loin_hopital"], "population"].sum()}), include_groups=False).sort_values("mal", ascending=False)
    md = ["# Zones mal desservies en établissements de soins — Casablanca-Settat", "",
          f"Généré le {datetime.now(timezone.utc):%Y-%m-%d %H:%M UTC} par `scripts/05_zones_mal_desservies.py`.", "",
          "**Définition** : un habitant est mal desservi s'il est à plus de 30 min à pied d'un établissement de "
          "premier recours **public** : centre de santé ou dispensaire (norme du référentiel EPPIG 2016). Les "
          "cabinets privés sont donnés en comparaison. Les seuils en voiture sont des hypothèses.", "",
          "## Vue d'ensemble", "",
          *K.tableau(["Situation", "Habitants (part)"], [
              ("Population habitée analysée", n(pop)),
              ("**Mal desservie** (> 30 min à pied)", part(h["mal_desservi"])),
              *[(f"— gravité {k}", part(h["gravite"] == k)) for k in CLASSES[1:]],
              ("Mal desservie et à plus de 15 min en voiture", part(h["aussi_loin_en_voiture"])),
              ("À plus de 30 min en voiture d'un hôpital (niveau 2)", part(h["loin_hopital"])),
              ("Desservie seulement grâce à un centre en position approchée", part(h["desserte_incertaine"])),
              ("Comparaison : mal desservie même en comptant les cabinets privés",
               part(h["mal_desservi_avec_cabinets"]))]), "",
          "Carte : `preuves/carte_zones_mal_desservies.png`.", "",
          "## Par province", "",
          *K.tableau(["Province", "Population", "Mal desservie", "Part", "Dont > 60 min", "Part avec cabinets",
                      "Loin d'un hôpital"],
                     [(i, n(r["pop"]), n(r["mal"]), f"{100 * r['mal'] / r['pop']:.1f} %", n(r["sev"]),
                       f"{100 * r['cab'] / r['pop']:.1f} %", n(r["hop"])) for i, r in prov.iterrows()]), "",
          "## 20 communes prioritaires", "",
          *K.tableau(["Rang", "Commune", "Province", "Mal desservis", "Part", "> 60 min", "Temps médian à pied",
                      "Fiabilité"],
                     [(r.rang, r.commune, r.province, n(r.pop_mal_desservie), f"{r.part_mal_desservie_pct} %",
                       n(r.pop_severe), f"{r.temps_median_pied:.0f} min", r.fiabilite)
                      for r in c.head(20).itertuples()]), "",
          "« À confirmer » : au moins un tiers des centres de premier recours de la commune ont une position "
          "approchée.", "",
          "## 20 principaux foyers", "",
          f"Hexagones contigus à plus de {FOYER_MIN} min à pied et d'au moins {FOYER_POP} habitants : "
          f"{len(f)} foyers, {n(f['population'].sum())} habitants.", "",
          *K.tableau(["Rang", "Commune principale", "Province", "Habitants", "Hexagones", "À pied", "En voiture",
                      "Latitude, longitude"],
                     [(r.rang, r.commune_principale, r.province, n(r.population), r.hexagones,
                       f"{r.temps_moyen_pied:.0f} min", f"{r.temps_moyen_voiture_n1:.0f} min", f"{r.lat}, {r.lon}")
                      for r in f.head(20).itertuples()]), "",
          "## Limites", "",
          "- Établissements : liste du Ministère (2022) complétée par des relevés Google Maps / OpenStreetMap de "
          "novembre 2026 ; des centres peuvent manquer, surtout les cabinets hors de Casablanca.",
          "- Positions approchées pour une partie des centres : vérifier avant toute décision.",
          "- Vitesse à pied uniforme (4,6 km/h), sans relief ni transport collectif.",
          "- La marche seule surestime la difficulté là où le transport motorisé est courant.",
          "- La priorité mesure un déficit d'accès ; elle ne désigne pas à elle seule un site d'implantation."]
    (K.PREUVES / "rapport_zones.md").write_text("\n".join(md) + "\n", encoding="utf-8")
    print("\n".join(md))


def main():
    for dossier in (K.PREUVES, K.DONNEES):
        dossier.mkdir(parents=True, exist_ok=True)
    cx = K.connexion()
    print("[hexagones, fiabilité]")
    h = hexagones(cx)
    print("[communes, foyers]")
    c, f = communes(cx, h), foyers(h)
    sortie = K.DONNEES / "zones_mal_desservies.gpkg"
    sortie.unlink(missing_ok=True)
    with cx, cx.cursor() as cur:
        cur.execute("DROP TABLE IF EXISTS sante.zone_h3, sante.zone_commune, sante.zone_foyer")
    for nom, g in (("zone_h3", h), ("zone_commune", c), ("zone_foyer", f)):
        g.to_file(sortie, layer=nom, driver="GPKG")
        g.to_postgis(nom, K.moteur(), schema="sante", index=False)
    for nom, g in (("communes_prioritaires", c), ("foyers", f)):
        g.drop(columns=g.geometry.name).round(1 if nom == "communes_prioritaires" else 5).to_csv(
            K.PREUVES / f"{nom}.csv", sep=";", index=False, encoding="utf-8-sig")
    cx.close()
    print("[cartes, rapport]")
    cartes(h, c, f)
    rapport(h, c, f)


if __name__ == "__main__":
    main()
