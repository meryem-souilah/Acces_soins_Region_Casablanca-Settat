"""
integration_pdf.py — Intégration des établissements des deux PDF (appelé par import_postgis.py)

Règles décidées par le groupe :
  Niveau 1  public : liste du Ministère ; un centre du PDF de même nom dans la même
            commune lui donne sa position ; les centres du PDF sans équivalent sont
            ajoutés. Les cabinets privés restent en base, hors du calcul principal
            (comparaison en Phase 3).
  Niveaux   le PDF remplace les hôpitaux et cliniques OpenStreetMap. Niveau 3 : CHU
  2 et 3    Ibn Rochd et hôpital régional ; niveau 2 : tout le reste, hôpitaux de
            fondation compris. Psychiatrie, esthétique et fertilité hors calcul.
  Nettoyage tout ce qui n'est pas un centre de soins est retiré, ainsi que les points
            génériques répétés. La mention « Fermé » (horaire) n'exclut pas.

Sorties : corrections/pdf_lignes_ecartees.csv, corrections/pdf_appariements.csv
"""
from __future__ import annotations

import re
import unicodedata
from difflib import SequenceMatcher
from pathlib import Path

import config as C

import geopandas as gpd
import pandas as pd

CORRECTIONS = C.RACINE / "corrections"
CRS = "EPSG:26191"

# Points rendus pour des adresses sans rapport entre elles : la position est fausse
POINTS_GENERIQUES = {("33.533296", "-7.583429"), ("33.572288", "-7.586993"), ("33.268687", "-7.584317")}
NON_SOINS = re.compile(
    r"pharmacie|free fire|office regional|transfusion|centre hospitalier|^hopital|delegation|"
    r"district sanitaire|commission medicale|congress|petanque|^residence|^vitalplace|la foret offices|"
    r"^bd afghanistan|^h8fh|espace carrieres|radiodiagnostic|chiropra|anti-poux|laboratoire|\blabo\b|"
    r"medecine alternative|pathologie|dentaire|dentiste|veterinaire|\bkine")
HORS_PERIMETRE = re.compile(r"psychiatr|sante mentale|esthetique|fertilit|sante reproductive|sante sexuelle")
CDTMR = re.compile(r"\bcdtmr\b|tuberculose|maladies respiratoires")
MOTS_VIDES = {"centre", "ctre", "santre", "sante", "de", "du", "la", "le", "urbain", "rural", "niveau", "i", "ii",
              "1", "2", "3", "dispensaire", "cs", "csu", "csr", "dr", "communautaire", "nom", "en", "arabe",
              "sur", "google", "maps"}
SEUIL_NOM = 0.80          # similarité minimale des noms
RAYON_MEME_LIEU = 150     # m : un centre du PDF à cette distance d'un centre connu est le même
DISTANCE_PRECISE = 2000   # m : écart maximal avec une position précise du Ministère
DISTANCE_LIEU = 8000      # m : idem pour une position au douar, hors Casablanca
CASABLANCA = "06.141.01.0"


def normaliser(t) -> str:
    s = unicodedata.normalize("NFKD", str(t or "").lower())
    return "".join(c for c in s if not unicodedata.combining(c))


def coeur(nom) -> str:
    """Partie distinctive d'un nom de centre : « Centre de santé urbain Al Amal » → « al amal »."""
    return " ".join(m for m in re.findall(r"[a-z0-9]+", normaliser(nom)) if m not in MOTS_VIDES)


def _lire(nom, communes, journal) -> gpd.GeoDataFrame:
    d = pd.read_csv(CORRECTIONS / f"{nom}.csv", sep=";", encoding="utf-8-sig", dtype=str).fillna("")
    niveau1 = nom.endswith("1")
    prefixe = "pdf1" if niveau1 else "pdf2"
    d["id_source"] = prefixe + "/" + d["section"].str[:3] + "/" + d["numero"]
    g = gpd.GeoDataFrame(d, geometry=gpd.points_from_xy(d["lon"].astype(float), d["lat"].astype(float)),
                         crs="EPSG:4326").to_crs(CRS)
    if niveau1:
        n = g["nom"].map(normaliser)
        generique = pd.Series([(a, b) in POINTS_GENERIQUES for a, b in zip(g["lat"], g["lon"])], index=g.index)
        autre = n.str.contains(NON_SOINS) | g["type_pdf"].map(normaliser).str.contains("medecine alternati")
        for masque, raison in ((autre, "n'est pas un centre de soins"),
                               (generique & ~autre, "point générique répété : position fausse")):
            journal += [(r.id_source, r.nom, r.lat, r.lon, raison) for r in g[masque].itertuples()]
        g = g[~(autre | generique)]
    # commune qui contient le point, sinon la plus proche à moins de 500 m
    j = gpd.sjoin_nearest(g, communes[["code_hcp", "geometry"]], how="left", max_distance=500)
    j = j[~j.index.duplicated()].drop(columns="index_right")
    hors = j["code_hcp"].isna()
    journal += [(r.id_source, r.nom, r.lat, r.lon, "hors de la région") for r in j[hors].itertuples()]
    return j[~hors]


def _lignes(g, code_type, niveau, secteur, source="gmaps", precision="gmaps", niveau_source="defaut_type"):
    return gpd.GeoDataFrame({
        "id_source": g["id_source"], "source": source, "nom": g["nom"].str[:200], "secteur": secteur,
        "code_type": code_type, "code_niveau": niveau, "niveau_source": niveau_source,
        "precision_geom": precision, "code_hcp": g["code_hcp"]}, geometry=g.geometry, crs=CRS)


def integrer(etab: gpd.GeoDataFrame) -> tuple[gpd.GeoDataFrame, dict]:
    communes = gpd.read_file(C.RACINE / "donnees_propres" / "base_sante.gpkg", layer="commune")
    journal: list[tuple] = []
    n1 = _lire("pdf_niveau1", communes, journal)
    n2 = _lire("pdf_niveau2", communes, journal)
    e = etab.copy()

    # ── Les hôpitaux et cliniques OSM sont remplacés par le PDF ─────────────
    osm = (e["source"] == "osm") & e["code_type"].isin(["hopital", "clinique"])
    e.loc[osm, ["code_type", "code_niveau", "niveau_source"]] = ["osm_remplace", 1, "defaut_type"]

    # ── Niveau 1 public : fusion avec la liste du Ministère ─────────────────
    public = n1[(n1["section"] == "public") & ~n1["nom"].map(normaliser).str.startswith("cabinet")]
    cabinets = n1[~n1.index.isin(public.index)]
    special = public["nom"].map(normaliser).map(lambda s: bool(CDTMR.search(s) or HORS_PERIMETRE.search(s)))
    hors_calcul, public = public[special], public[~special]
    msps = e[(e["source"] == "msps") & e["code_type"].isin(["CSU-1", "CSU-2", "CSR-1", "CSR-2", "DR"])]

    paires = []
    noms_msps = {i: coeur(v) for i, v in msps["nom"].items()}
    par_commune = msps.groupby("code_hcp").groups
    for i, p in public.iterrows():
        a = coeur(p["nom"])
        if len(a) < 3:
            continue
        for k in par_commune.get(p["code_hcp"], []):
            b = noms_msps[k]
            if len(b) < 3:
                continue
            score = SequenceMatcher(None, a, b).ratio()
            if set(a.split()) == set(b.split()):
                score = 1.0
            # un nom proche ne suffit pas si la position connue est loin : Casablanca forme
            # une seule commune et des noms voisins désignent des centres différents
            precision = e.at[k, "precision_geom"]
            limite = (float("inf") if precision == "approx_commune"
                      else DISTANCE_LIEU if precision == "geocodage_lieu" and p["code_hcp"] != CASABLANCA
                      else DISTANCE_PRECISE)
            if p["code_hcp"] == CASABLANCA:
                limite = DISTANCE_PRECISE
            if score >= SEUIL_NOM and p.geometry.distance(e.at[k, "geometry"]) <= limite:
                paires.append((score, -p.geometry.distance(e.at[k, "geometry"]), i, k))
    faits_pdf, faits_msps, appariements = set(), set(), []
    for score, moins_dist, i, k in sorted(paires, reverse=True):
        if i in faits_pdf or k in faits_msps:
            continue
        faits_pdf.add(i)
        faits_msps.add(k)
        appariements.append((e.at[k, "id_source"], e.at[k, "nom"], public.at[i, "id_source"], public.at[i, "nom"],
                             round(score, 2), round(-moins_dist), e.at[k, "precision_geom"]))
        e.loc[k, "geometry"] = public.at[i, "geometry"]
        e.loc[k, "precision_geom"] = "gmaps"

    # centres du PDF sans équivalent : ajoutés, sauf s'ils désignent un lieu déjà connu
    connus = list(e.loc[msps.index].query("precision_geom != 'approx_commune'").geometry)
    nouveaux = []
    for i, p in public[~public.index.isin(faits_pdf)].iterrows():
        if any(p.geometry.distance(g) < RAYON_MEME_LIEU for g in connus):
            journal.append((p["id_source"], p["nom"], p["lat"], p["lon"],
                            f"même lieu qu'un centre déjà compté (< {RAYON_MEME_LIEU} m)"))
            continue
        connus.append(p.geometry)
        nouveaux.append(i)
    nouveaux = public.loc[nouveaux]

    # ── Niveaux 2 et 3 ──────────────────────────────────────────────────────
    texte = (n2["nom"] + " " + n2["type_pdf"]).map(normaliser)
    exclu = texte.str.contains(HORS_PERIMETRE)
    niveau3 = ~exclu & n2["type_pdf"].map(normaliser).str.match(r"chu$|hopital regional")
    hopital = texte.str.contains("hopital|hospital")
    secteur = n2["section"].map({"public": "public", "prive": "prive"})
    blocs = [_lignes(nouveaux, "centre_public", 1, "public"),
             _lignes(hors_calcul, "specialise", 2, "public"),
             _lignes(cabinets, "medecin", 1, "prive")]
    for masque, code, niv, src in ((exclu, "specialise", 2, "defaut_type"),
                                   (niveau3, "hopital", 3, "relecture"),
                                   (~exclu & ~niveau3 & hopital, "hopital", 2, "defaut_type"),
                                   (~exclu & ~niveau3 & ~hopital, "clinique", 2, "defaut_type")):
        blocs.append(_lignes(n2[masque], code, niv, secteur[masque], niveau_source=src))

    e = gpd.GeoDataFrame(pd.concat([e, *blocs], ignore_index=True), geometry="geometry", crs=CRS)
    pd.DataFrame(journal, columns=["id_source", "nom", "lat", "lon", "raison"]).to_csv(
        CORRECTIONS / "pdf_lignes_ecartees.csv", sep=";", index=False, encoding="utf-8-sig")
    pd.DataFrame(appariements, columns=["id_msps", "nom_msps", "id_pdf", "nom_pdf", "similarite",
                                        "deplacement_m", "ancienne_precision"]).to_csv(
        CORRECTIONS / "pdf_appariements.csv", sep=";", index=False, encoding="utf-8-sig")
    stats = {
        "centres Ministère repositionnés": len(appariements),
        "dont anciennes positions approchées": sum(a[-1] == "approx_commune" for a in appariements),
        "centres publics ajoutés": len(nouveaux),
        "publics hors calcul (spécialisés)": len(hors_calcul),
        "cabinets (hors calcul principal)": len(cabinets),
        "hôpitaux et cliniques niveau 2": int((~exclu & ~niveau3).sum()),
        "sites de niveau 3": int(niveau3.sum()),
        "psychiatrie, esthétique, fertilité (hors calcul)": int(exclu.sum()),
        "hôpitaux et cliniques OSM remplacés": int(osm.sum()),
        "lignes des PDF écartées": len(journal),
    }
    return e, stats
