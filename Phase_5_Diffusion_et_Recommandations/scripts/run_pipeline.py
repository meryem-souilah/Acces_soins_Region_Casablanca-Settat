"""Rejoue le pipeline complet, des données brutes à la webmap, sans aucune intervention manuelle.

    Phase 1  collecte (sources brutes, caches)          Phase 4  contrôle qualité v1 / v2
    Phase 2  nettoyage, géocodage, PDF, import PostGIS  Phase 5  diffusion : vues, recommandations,
    Phase 3  accessibilité, modèle Geo-AI, zones                 service pg_featureserv, webmap

Chaque étape est un script du dépôt lancé dans son dossier. La base cible est donnée par --base
(« acces_soins » par défaut). La base v1 de la comparaison de la Phase 4 est reconstruite à côté,
sous le nom « <base>_avant ». Le journal de chaque étape et un bilan sont écrits dans
preuves/rejeu/<horodatage>/. L'exécution s'arrête à la première étape en échec.

Exemples (Python de l'environnement geodata-sante) :
    python run_pipeline.py --liste                              étapes et durées indicatives
    python run_pipeline.py --base acces_soins_rejeu --port-service 9001
    python run_pipeline.py --de p5_sql --a p5_service           reprise partielle
    python run_pipeline.py --verifier-seulement                 préparation et entrées seulement
"""
from __future__ import annotations

import argparse
import json
import os
import platform
import re
import subprocess
import sys
import time
import urllib.request
from dataclasses import dataclass, field
from datetime import datetime
from pathlib import Path

P5 = Path(__file__).resolve().parents[1]
RACINE = P5.parent
P1 = RACINE / "Phase_1_Acquisition_et_Collecte"
P2 = RACINE / "Phase_2_Pretraitement_et_Geodatabase"
P3 = RACINE / "Phase_3_Traitement_et_GeoAI"
P4 = RACINE / "Phase_4_Controle_Qualite"
REFERENCE = P5 / "references" / "chiffres_attendus.json"
ENTREES_REF = P5 / "references" / "entrees_attendues.json"

# Entrées qui ne viennent pas d'un script du dépôt : sans elles, le pipeline s'arrête dès le départ.
ENTREES = [
    (P1 / "donnees_brutes" / "msps" / "essp_casablanca_settat_2022.xlsx",
     "liste du Ministère de la Santé (2022), fichier fourni"),
    (P1 / "donnees_brutes" / "sante_pdf" / "niveau1.pdf", "PDF des centres de niveau 1 (Google Maps / OSM), fourni"),
    (P1 / "donnees_brutes" / "sante_pdf" / "niveau2.pdf", "PDF des hôpitaux et cliniques (niveaux 2 et 3), fourni"),
    (P1 / "donnees_brutes" / "hcp" / "tableaux_bruts_region.csv", "tableaux du recensement RGPH 2024 (HCP)"),
    (P1 / "donnees_brutes" / "limites" / "limites_casablanca_settat.gpkg", "limites communales (OpenStreetMap, 28/10/2026)"),
    (P1 / "donnees_brutes" / "osm_sante" / "etablissements_sante.gpkg", "établissements de santé OpenStreetMap"),
    (P1 / "donnees_brutes" / "worldpop" / "worldpop_2020_casablanca_settat_26191.tif", "population WorldPop 2020"),
    (P1 / "donnees_brutes" / "osm_routes" / "morocco-latest-free.shp.zip", "archive routière Geofabrik (non versionnée, > 100 Mo)"),
]


@dataclass
class Etape:
    id: str
    phase: str
    libelle: str
    script: str                      # chemin relatif au dossier de travail
    cwd: Path
    args: list[str] = field(default_factory=list)
    base: str = "v2"                 # base visée : "v2" (courante), "v1" (<base>_avant) ou "aucune"
    duree: str = ""                  # indication, pour --liste


def etapes(a) -> list[Etape]:
    p3 = [("00_reseau_pieton.py", "réseau piéton complet", "2 min"),
          ("01_accessibilite.py", "temps d'accès (Dijkstra multi-sources)", "10-20 min"),
          ("02_contraintes_localisation.py", "contraintes de localisation", "2 min"),
          ("03_features.py", "variables explicatives (21)", "3 min"),
          ("04_modele.py", "modèles Geo-AI, validation spatiale", "10-20 min"),
          ("05_zones_mal_desservies.py", "zones, communes et foyers mal desservis", "1 min")]
    e = [
        Etape("p1_controle", "Phase 1", "Contrôle de la collecte (CRS, emprise, volumes)",
              "scripts/controle_collecte.py", P1, [], "aucune", "< 1 min"),
        Etape("p2_nettoyage", "Phase 2", "Nettoyage : géométries, doublons, communes, routes, H3",
              "scripts/nettoyage.py", P2, [], "aucune", "5-15 min"),
        Etape("p2_geocodage", "Phase 2", "Géocodage des centres du Ministère (cache Nominatim)",
              "scripts/geocodage_essp.py", P2, [] if a.reseau else ["--sans-reseau"], "aucune", "1 min"),
        Etape("p2_pdf", "Phase 2", "Extraction des tableaux des deux PDF",
              "scripts/extraction_pdf.py", P2, [], "aucune", "1 min"),
        Etape("p2_import_v1", "Phase 2", "Import PostGIS de la base v1 (sans PDF, pour la comparaison)",
              "scripts/import_postgis.py", P2, ["--sans-pdf"], "v1", "3 min"),
        Etape("p2_import_v2", "Phase 2", "Import PostGIS de la base v2 (avec PDF) et sauvegarde",
              "scripts/import_postgis.py", P2, ["--sauvegarde"], "v2", "3 min"),
    ]
    if a.collecter:   # re-collecte en ligne : les sources évoluent, les résultats peuvent changer
        e.insert(0, Etape("p1_collecte", "Phase 1", "Collecte en ligne : limites, santé, routes, WorldPop, HCP",
                          "scripts/collecte.py", P1, ["--force"] if a.retelecharger else [], "aucune", "5-40 min, réseau"))
    for ver, nom in (("v1", "base v1"), ("v2", "base v2")):
        for f, lib, d in p3:
            if ver == "v1" and f.startswith("05"):
                continue            # les zones ne servent qu'à la v2 ; la v1 sert à la comparaison
            e.append(Etape(f"p3_{ver}_{f[:2]}", "Phase 3", f"{lib} ({nom})", f"scripts/{f}", P3, [], ver, d))
    e += [
        Etape("p4_comparaison", "Phase 4", "Contrôle qualité v1 / v2 et comparaison",
              "scripts/05_comparaison.py", P4, [], "v2", "5-10 min"),
        Etape("p5_sql", "Phase 5", "Vues généralisées, jointures, recommandations (SQL 01 à 03)",
              "scripts/appliquer_sql.py", P5, [str(P5 / "sql" / f) for f in
                                               ("01_generalisation.sql", "02_jointures.sql", "03_recommandations.sql")],
              "v2", "< 1 min"),
        Etape("p5_lecteur", "Phase 5", "Compte en lecture seule pour le service",
              "scripts/creer_lecteur.py", P5, [], "v2", "< 1 min"),
        Etape("p5_note", "Phase 5", "Note de recommandations",
              "scripts/recommandations.py", P5, [], "v2", "< 1 min"),
        Etape("p5_export", "Phase 5", "Export GeoJSON de repli pour la webmap",
              "scripts/export_webmap.py", P5, [], "v2", "< 1 min"),
    ]
    return e


def env_etape(a, e: Etape) -> dict:
    env = os.environ.copy()
    env.update({"PYTHONIOENCODING": "utf-8", "PYTHONDONTWRITEBYTECODE": "1", "PYTHONUTF8": "1", "PYTHONUNBUFFERED": "1"})
    if e.base == "v1":
        env["PGDATABASE"] = a.base + "_avant"
    elif e.base == "v2":
        env["PGDATABASE"] = a.base
    else:
        env.pop("PGDATABASE", None)
    return env


def commande(a, e: Etape) -> list[str]:
    args = list(e.args)
    if e.script.endswith("import_postgis.py"):
        args = ["--base", a.base + ("_avant" if e.base == "v1" else "")] + args
    return [sys.executable, "-X", "utf8", e.script, *args]


# ── préparation ───────────────────────────────────────────────────────────────
def lire_env_fichier() -> None:
    f = RACINE / ".env"
    if f.exists():
        for ligne in f.read_text(encoding="utf-8").splitlines():
            cle, sep, val = ligne.strip().partition("=")
            if sep and cle.strip().startswith("PG"):
                os.environ.setdefault(cle.strip(), val.strip().strip('"').strip("'"))


def preparer(a, importe: bool, docker: bool) -> list[str]:
    """Vérifie l'environnement et les entrées ; renvoie la liste des problèmes (vide si tout va bien)."""
    pb = []
    for mod in ("geopandas", "pandas", "numpy", "sklearn", "psycopg2", "sqlalchemy", "h3", "pdfplumber", "shapely"):
        try:
            __import__(mod)
        except ImportError:
            pb.append(f"module Python « {mod} » absent : utiliser l'environnement conda geodata-sante")
    for chemin, role in ENTREES:
        if not chemin.exists():
            pb.append(f"entrée manquante : {chemin.relative_to(RACINE).as_posix()} ({role})")
    if ENTREES_REF.exists() and not a.accepter_nouvelles_entrees and not a.collecter:
        ref = json.loads(ENTREES_REF.read_text(encoding="utf-8"))
        for chemin, _ in ENTREES:
            cle = chemin.relative_to(RACINE).as_posix()
            if chemin.exists() and cle in ref and sha(chemin) != ref[cle]:
                pb.append(f"donnée brute modifiée depuis la référence : {cle} (les résultats changeraient ; "
                          "restaurer le fichier, ou --accepter-nouvelles-entrees)")
    try:
        import psycopg2
        cx = psycopg2.connect(host=os.environ.get("PGHOST", "localhost"), port=int(os.environ.get("PGPORT", 5432)),
                              user=os.environ.get("PGUSER", "postgres"), dbname="postgres")
        with cx, cx.cursor() as cur:
            cur.execute("SELECT name FROM pg_available_extensions WHERE name = 'postgis'")
            if not cur.fetchone():
                pb.append("l'extension PostGIS n'est pas installée sur le serveur PostgreSQL")
            for base in (a.base, a.base + "_avant"):
                cur.execute("SELECT 1 FROM pg_database WHERE datname = %s", (base,))
                if importe and cur.fetchone() and not a.ecraser:
                    # une base existante est protégée : le schéma est recréé à l'import
                    pb.append(f"la base « {base} » existe déjà : relancer avec --ecraser pour la recréer, "
                              "ou choisir une autre base avec --base")
        cx.close()
    except Exception as ex:  # noqa: BLE001
        pb.append(f"PostgreSQL inaccessible ({type(ex).__name__}: {str(ex).splitlines()[0][:90]}) : "
                  "vérifier le service, PGHOST/PGPORT/PGUSER et le mot de passe du fichier .env")
    if docker:
        r = subprocess.run(["docker", "info"], capture_output=True, text=True)
        if r.returncode:
            pb.append("Docker n'est pas démarré : lancer Docker Desktop, ou utiliser --sans-docker")
    return pb


def sha(chemin: Path) -> str:
    import hashlib
    h = hashlib.sha256()
    with chemin.open("rb") as f:
        for bloc in iter(lambda: f.read(1 << 20), b""):
            h.update(bloc)
    return h.hexdigest()[:12]


TOLERANCE_MODELES = 0.01   # métriques des modèles non retenus : la recherche d'hyperparamètres peut départager
                           # autrement deux réglages quasi à égalité (calcul parallèle, arrondis flottants)


def comparer(att: dict, obt: dict) -> tuple[bool, str]:
    """Compare les chiffres clés d'un rejeu à la référence. Exact partout, sauf les métriques des modèles
    candidats non retenus (tolérance affichée). Renvoie (conforme, texte du bilan)."""
    ecarts = [k for k in att if k != "modeles_candidats" and att[k] != obt.get(k)]
    if ecarts:
        return False, "ÉCARTS sur : " + ", ".join(ecarts)
    notes = []
    retenu = {m["nom"] for m in att.get("modele_retenu", [])}
    for x, y in zip(att.get("modeles_candidats", []), obt.get("modeles_candidats", [])):
        if x == y:
            continue
        if x["nom"] != y["nom"] or x["nom"] in retenu or any(
                abs(x[k] - y[k]) > TOLERANCE_MODELES for k in ("f1_macro_test", "roc_auc_test")):
            return False, f"ÉCART sur le modèle {x['nom']} : {x} -> {y}"
        notes.append(f"{x['nom']} (non retenu) F1 macro {x['f1_macro_test']} -> {y['f1_macro_test']}, "
                     f"ROC-AUC {x['roc_auc_test']} -> {y['roc_auc_test']}")
    if notes:
        return True, ("IDENTIQUES à la référence, modèle retenu compris ; écart toléré (< "
                      f"{TOLERANCE_MODELES}) sur : " + " ; ".join(notes))
    return True, "IDENTIQUES à la référence (references/chiffres_attendus.json)"


# ── service de diffusion ──────────────────────────────────────────────────────
def lancer_service(a, journal: Path) -> tuple[bool, str]:
    env = os.environ.copy()
    env.update({"DB_DIFFUSION": a.base, "PORT_DIFFUSION": str(a.port_service)})
    cmd = ["docker", "compose", "--env-file", str(RACINE / ".env"), "-p", f"acces_soins_{a.base}",
           "up", "-d", "--force-recreate"]
    r = subprocess.run(cmd, cwd=P5 / "service", env=env, capture_output=True, text=True)
    journal.write_text(r.stdout + r.stderr, encoding="utf-8")
    if r.returncode:
        return False, "docker compose a échoué (voir le journal)"
    time.sleep(6)
    base_url = f"http://localhost:{a.port_service}/collections"
    try:
        with urllib.request.urlopen(base_url + ".json", timeout=20) as r1:
            noms = [c["id"] for c in json.load(r1)["collections"]]
        attendues = {f"diffusion.{c}" for c in ("commune_zone", "province_zone", "foyer_zone", "etablissement_pub",
                                                 "recommandation", "recommandation_cible", "zone_service",
                                                 "hexagone_zone")}
        if not attendues <= set(noms):
            return False, f"couches manquantes : {sorted(attendues - set(noms))}"
        with urllib.request.urlopen(base_url + "/diffusion.commune_zone/items.json?limit=1000", timeout=30) as r2:
            n = len(json.load(r2)["features"])
        if n != 153:
            return False, f"{n} communes servies au lieu de 153"
        return True, f"{len(noms)} couches publiées, {n} communes, http://localhost:{a.port_service}/collections"
    except Exception as ex:  # noqa: BLE001
        return False, f"service injoignable : {ex}"


# ── exécution ─────────────────────────────────────────────────────────────────
def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--base", default=os.environ.get("PGDATABASE", "acces_soins"),
                    help="base PostgreSQL cible (créée à l'import) ; « <base>_avant » reçoit la v1")
    ap.add_argument("--liste", action="store_true", help="liste les étapes et quitte")
    ap.add_argument("--de", metavar="ID", help="première étape à lancer")
    ap.add_argument("--a", metavar="ID", help="dernière étape à lancer")
    ap.add_argument("--sauter", nargs="+", default=[], metavar="ID", help="étapes à ne pas lancer")
    ap.add_argument("--ecraser", action="store_true",
                    help="autorise l'écrasement d'une base existante (le schéma est recréé à l'import)")
    ap.add_argument("--reseau", action="store_true", help="géocodage : interroger Nominatim/Overpass (sinon caches)")
    ap.add_argument("--collecter", action="store_true",
                    help="ajoute la collecte en ligne (Phase 1) ; par défaut les données brutes figées sont réutilisées")
    ap.add_argument("--retelecharger", action="store_true", help="avec --collecter : ignorer les caches (long, réseau)")
    ap.add_argument("--figer-entrees", action="store_true",
                    help="enregistre les empreintes des données brutes actuelles comme référence, puis quitte")
    ap.add_argument("--accepter-nouvelles-entrees", action="store_true",
                    help="n'échoue pas si les données brutes diffèrent de la référence (résultats alors différents)")
    ap.add_argument("--sans-docker", action="store_true", help="ne pas lancer le service de diffusion")
    ap.add_argument("--port-service", type=int, default=9000, help="port local du service (9000 par défaut)")
    ap.add_argument("--verifier-seulement", action="store_true", help="préparation et entrées seulement")
    a = ap.parse_args()

    lire_env_fichier()
    if a.figer_entrees:
        manquants = [c for c, _ in ENTREES if not c.exists()]
        if manquants:
            print("entrées manquantes :", *[m.name for m in manquants])
            return 1
        ENTREES_REF.parent.mkdir(parents=True, exist_ok=True)
        ENTREES_REF.write_text(json.dumps({c.relative_to(RACINE).as_posix(): sha(c) for c, _ in ENTREES},
                                          indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
        print(f"empreintes enregistrées : {ENTREES_REF.relative_to(RACINE).as_posix()}")
        return 0
    liste = etapes(a)
    ids = [e.id for e in liste]
    if a.liste:
        print(f"{'étape':<18} {'phase':<8} {'base':<7} {'durée':<20} libellé")
        for e in liste:
            print(f"{e.id:<18} {e.phase:<8} {e.base:<7} {e.duree:<20} {e.libelle}")
        print(f"{'p5_service':<18} {'Phase 5':<8} {'v2':<7} {'< 1 min':<20} Service pg_featureserv (Docker) et contrôle")
        print(f"{'p5_chiffres':<18} {'Phase 5':<8} {'v2':<7} {'< 1 min':<20} Chiffres clés et comparaison à la référence")
        return 0
    for x in [a.de, a.a, *a.sauter]:
        if x and x not in ids + ["p5_service", "p5_chiffres"]:
            print(f"étape inconnue : {x} (voir --liste)")
            return 2

    debut = ids.index(a.de) if a.de in ids else 0
    fin = ids.index(a.a) + 1 if a.a in ids else len(ids)
    if a.de in ("p5_service", "p5_chiffres"):
        debut = len(ids)
    if a.a in ("p5_service", "p5_chiffres"):
        fin = len(ids)
    choisies = [e for e in liste[debut:fin] if e.id not in a.sauter]
    service_prevu = (not a.sans_docker and "p5_service" not in a.sauter and fin == len(ids))

    print(f"Pipeline Accès aux soins : base « {a.base} » (v1 : « {a.base}_avant »)")
    problemes = preparer(a, importe=any(e.id.startswith("p2_import") for e in choisies), docker=service_prevu)
    if problemes:
        print("\nPréparation impossible :")
        for p in problemes:
            print("  -", p)
        return 1
    print("Préparation : environnement, entrées, PostgreSQL et Docker vérifiés.")
    if a.verifier_seulement:
        return 0

    run_id = datetime.now().strftime("%Y%m%d_%H%M%S")
    dossier = P5 / "preuves" / "rejeu" / run_id
    dossier.mkdir(parents=True, exist_ok=True)
    commit = subprocess.run(["git", "rev-parse", "--short", "HEAD"], cwd=RACINE, capture_output=True, text=True).stdout.strip()
    modif = subprocess.run(["git", "status", "--porcelain"], cwd=RACINE, capture_output=True, text=True).stdout.strip()

    resultats: list[dict] = []
    t_total = time.time()
    echec = None
    print(f"\n{len(choisies)} étapes à lancer. Journaux : {dossier.relative_to(RACINE).as_posix()}/\n")
    for i, e in enumerate(choisies, 1):
        cmd = commande(a, e)
        journal = dossier / f"{e.id}.log"
        print(f"[{i:>2}/{len(choisies)}] {e.id:<16} {e.libelle} ...", end=" ", flush=True)
        t0 = time.time()
        with journal.open("w", encoding="utf-8") as f:
            f.write("$ " + " ".join(cmd) + f"\n(dossier : {e.cwd})\n\n")
            f.flush()
            r = subprocess.run(cmd, cwd=e.cwd, env=env_etape(a, e), stdout=f, stderr=subprocess.STDOUT)
        d = time.time() - t0
        resultats.append({"id": e.id, "phase": e.phase, "libelle": e.libelle, "code": r.returncode, "secondes": round(d)})
        if r.returncode:
            print(f"ÉCHEC (code {r.returncode}, {d:.0f} s)")
            fin_log = journal.read_text(encoding="utf-8", errors="replace").splitlines()[-15:]
            print("\n  Fin du journal :\n    " + "\n    ".join(fin_log))
            echec = e.id
            break
        print(f"ok ({d:.0f} s)")

    service_msg = ""
    if not echec and service_prevu:
        print(f"[svc] p5_service      Service pg_featureserv (Docker) ...", end=" ", flush=True)
        t0 = time.time()
        ok, service_msg = lancer_service(a, dossier / "p5_service.log")
        resultats.append({"id": "p5_service", "phase": "Phase 5", "libelle": "Service de diffusion",
                          "code": 0 if ok else 1, "secondes": round(time.time() - t0), "detail": service_msg})
        print("ok" if ok else "ÉCHEC", "-", service_msg)
        if not ok:
            echec = "p5_service"

    comparaison = ""
    if not echec and fin == len(ids) and "p5_chiffres" not in a.sauter:
        chiffres = dossier / "chiffres_cles.json"
        env = env_etape(a, Etape("x", "", "", "", P5, base="v2"))
        r = subprocess.run([sys.executable, "-X", "utf8", "scripts/chiffres_cles.py", "--sortie", str(chiffres)],
                           cwd=P5, env=env, capture_output=True, text=True)
        if r.returncode == 0 and REFERENCE.exists():
            att = json.loads(REFERENCE.read_text(encoding="utf-8"))
            obt = json.loads(chiffres.read_text(encoding="utf-8"))
            _, comparaison = comparer(att, obt)
            print(f"\nChiffres clés : {comparaison}")
        elif r.returncode:
            comparaison = "chiffres clés non calculés"
            print("\nChiffres clés : échec", r.stderr[-300:])

    total = time.time() - t_total
    bilan = {"run_id": run_id, "base": a.base, "commit": commit, "fichiers_modifies_au_lancement": len(modif.splitlines()),
             "python": platform.python_version(), "systeme": platform.platform(), "duree_totale_s": round(total),
             "echec": echec, "etapes": resultats, "service": service_msg, "chiffres_cles": comparaison,
             "entrees": {p.relative_to(RACINE).as_posix(): sha(p) for p, _ in ENTREES if p.exists()}}
    (dossier / "bilan.json").write_text(json.dumps(bilan, ensure_ascii=False, indent=2), encoding="utf-8")
    md = [f"# Rejeu du pipeline — {run_id}", "",
          f"- Base cible : `{a.base}` (v1 : `{a.base}_avant`)",
          f"- Version du dépôt : `{commit}`" + (f", avec {len(modif.splitlines())} fichiers modifiés non commités" if modif else ""),
          f"- Python {platform.python_version()} sur {platform.platform()}",
          f"- Durée totale : {total / 60:.1f} min",
          f"- Résultat : **{'ÉCHEC à ' + echec if echec else 'succès, aucune intervention manuelle'}**", "",
          "| Étape | Phase | Durée | Code |", "| --- | --- | --- | --- |",
          *[f"| `{r['id']}` | {r['phase']} | {r['secondes']} s | {r['code']} |" for r in resultats], ""]
    if service_msg:
        md += [f"Service : {service_msg}", ""]
    if comparaison:
        md += [f"Chiffres clés : {comparaison}", ""]
    md += ["Entrées externes (empreinte SHA-256, 12 premiers caractères) :", ""]
    md += [f"- `{k}` : `{v}`" for k, v in bilan["entrees"].items()]
    (dossier / "bilan.md").write_text("\n".join(md) + "\n", encoding="utf-8")
    print(f"\n{'ÉCHEC à ' + echec if echec else 'Succès'} — {total / 60:.1f} min — bilan : "
          f"{(dossier / 'bilan.md').relative_to(RACINE).as_posix()}")
    return 1 if echec else 0


if __name__ == "__main__":
    sys.exit(main())
