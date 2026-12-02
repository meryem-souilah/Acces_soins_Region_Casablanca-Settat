"""Chiffres clés d'une base, en JSON : sert à comparer un rejeu du pipeline au résultat de référence.

Seuls des chiffres déterministes sont retenus (effectifs, populations arrondies, métriques du modèle à
3 décimales). Aucune date ni durée : deux exécutions identiques donnent un fichier identique.

Usage : python chiffres_cles.py [--sortie fichier.json]     (base : PGDATABASE, « acces_soins » par défaut)
"""
import argparse
import json
import sys
from pathlib import Path

RACINE = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(RACINE / "Phase_3_Traitement_et_GeoAI" / "scripts"))
import commun as K  # noqa: E402


def un(cur, sql):
    cur.execute(sql)
    return cur.fetchone()[0]


def collecter() -> dict:
    cx = K.connexion()
    with cx, cx.cursor() as cur:
        r = {}
        r["etablissements_diffuses_par_niveau"] = {
            str(n): c for n, c in (cur.execute("SELECT niveau, count(*) FROM diffusion.etablissement_pub GROUP BY 1 ORDER BY 1") or cur.fetchall())}
        r["etablissements_en_base"] = un(cur, "SELECT count(*) FROM sante.etablissement")
        r["population_region"] = round(float(un(cur, "SELECT sum(population) FROM sante.zone_commune")))
        r["population_mal_desservie"] = round(float(un(cur, "SELECT sum(pop_mal_desservie) FROM sante.zone_commune")))
        r["part_mal_desservie_pct"] = round(100 * r["population_mal_desservie"] / r["population_region"], 2)
        cur.execute("SELECT province, round(part_mal_desservie_pct::numeric, 1) FROM diffusion.province_zone ORDER BY province")
        r["part_mal_desservie_par_province_pct"] = {p: float(v) for p, v in cur.fetchall()}
        cur.execute("SELECT gravite, count(*) FROM sante.zone_h3 GROUP BY 1 ORDER BY 1")
        r["hexagones_par_gravite"] = dict(cur.fetchall())
        r["foyers"] = un(cur, "SELECT count(*) FROM sante.zone_foyer")
        cur.execute("SELECT nom, round(f1_macro_test::numeric, 3), round(roc_auc_test::numeric, 3) "
                    "FROM sante.modele_geoai WHERE role = 'principal' ORDER BY nom")
        r["modeles_candidats"] = [{"nom": n, "f1_macro_test": float(f), "roc_auc_test": float(a)} for n, f, a in cur.fetchall()]
        cur.execute("SELECT nom, round(f1_macro_test::numeric, 3), round(roc_auc_test::numeric, 3) FROM sante.modele_geoai "
                    "WHERE id_modele IN (SELECT id_modele FROM sante.prediction_h3)")
        r["modele_retenu"] = [{"nom": n, "f1_macro_test": float(f), "roc_auc_test": float(a)} for n, f, a in cur.fetchall()]
        cur.execute("SELECT code, nb_cibles, round(valeur_totale::numeric) FROM diffusion.recommandation ORDER BY rang")
        r["recommandations"] = [{"code": c, "cibles": n, "valeur": float(v)} for c, n, v in cur.fetchall()]
        r["communes_diffusees"] = un(cur, "SELECT count(*) FROM diffusion.commune_zone")
        r["hexagones_diffuses"] = un(cur, "SELECT count(*) FROM diffusion.hexagone_zone")
    cx.close()
    return r


def main() -> int:
    a = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    a.add_argument("--sortie", type=Path)
    a = a.parse_args()
    texte = json.dumps(collecter(), ensure_ascii=False, indent=2, sort_keys=True) + "\n"
    if a.sortie:
        a.sortie.parent.mkdir(parents=True, exist_ok=True)
        a.sortie.write_text(texte, encoding="utf-8")
        print(f"  chiffres clés écrits : {a.sortie}")
    else:
        print(texte)
    return 0


if __name__ == "__main__":
    sys.exit(main())
