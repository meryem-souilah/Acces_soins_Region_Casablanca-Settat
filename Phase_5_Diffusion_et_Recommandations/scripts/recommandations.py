"""Écrit la note de recommandations (docs/note_recommandations.md) à partir des tables diffusion.recommandation
et diffusion.recommandation_cible. Aucun chiffre n'est saisi ici : tout vient de la base, produite par
sql/03_recommandations.sql à partir des Phases 2 à 4.

Usage : python recommandations.py        (base : PGDATABASE, « acces_soins » par défaut)
"""
import sys
from datetime import datetime, timezone
from pathlib import Path

RACINE = Path(__file__).resolve().parents[2]
SORTIE = Path(__file__).resolve().parents[1] / "docs" / "note_recommandations.md"
sys.path.insert(0, str(RACINE / "Phase_3_Traitement_et_GeoAI" / "scripts"))
import commun as K  # noqa: E402


def espaces(x) -> str:
    return f"{round(float(x)):,}".replace(",", " ")


def main() -> int:
    cx = K.connexion()
    with cx, cx.cursor() as cur:
        cur.execute("SELECT current_database()")
        base = cur.fetchone()[0]
        cur.execute("SELECT sum(population), sum(pop_mal_desservie) FROM sante.zone_commune")
        pop, mal = cur.fetchone()
        cur.execute("SELECT code, rang, priorite, titre, action, justification, nb_cibles "
                    "FROM diffusion.recommandation ORDER BY rang")
        recos = cur.fetchall()
        cur.execute("SELECT code_reco, ordre, libelle, province, valeur, unite "
                    "FROM diffusion.recommandation_cible ORDER BY code_reco, ordre")
        cibles = {}
        for code, ordre, libelle, province, valeur, unite in cur.fetchall():
            cibles.setdefault(code, []).append((ordre, libelle, province, float(valeur), unite))
    cx.close()

    md = [
        "# Note de recommandations",
        "",
        "Accès aux soins de premier recours, région Casablanca-Settat.",
        f"Générée le {datetime.now(timezone.utc):%Y-%m-%d %H:%M UTC} par `scripts/recommandations.py` "
        f"(base `{base}`).",
        "",
        "**Destinataires** : planificateurs et décideurs de la santé de la région (délégations provinciales, "
        "direction régionale, collectivités).",
        "",
        f"**Constat** : {espaces(mal)} habitants sur {espaces(pop)} ({100 * float(mal) / float(pop):.1f} %) "
        "sont à plus de 30 min à pied du centre de santé public de premier recours le plus proche "
        "(norme CSU-1, vitesse de marche 4,6 km/h).",
        "",
        "Chaque recommandation est calculée par `sql/03_recommandations.sql` ; les seuils (nombre de communes, "
        "40 % et 50 %) sont modifiables en tête de ce fichier. Les zones visées sont affichées sur la webmap.",
        "",
    ]
    for code, rang, priorite, titre, action, justification, nb in recos:
        md += [f"## {code} — {titre}", "",
               f"- **Priorité** : {priorite}",
               f"- **Action suggérée** : {action}",
               f"- **Justification** : {justification}", ""]
        lignes = cibles.get(code, [])
        if lignes:
            md += ["| Rang | Zone | Province | Valeur |", "| --- | --- | --- | --- |"]
            for ordre, libelle, province, valeur, unite in lignes:
                v = f"{valeur:g} %" if "%" in unite else espaces(valeur)
                md.append(f"| {ordre} | {libelle} | {province} | {v} |")
            md += ["", f"_Valeur : {lignes[0][4]}._", ""]
    md += [
        "## Réserves à connaître avant de décider",
        "",
        "- **Une commune très peuplée peut figurer en tête sans être mal desservie en proportion** : "
        "Casablanca est dans R1 par son volume d'habitants (le classement mesure des habitants-minutes en excès), "
        "alors que moins de 10 % de sa population est à plus de 30 min.",
        "- **Les foyers de R2 sont des zones, pas des sites** : la position d'un futur centre doit être validée avec "
        "les contraintes de localisation (Phase 3, `aptitude_h3`) et une visite de terrain.",
        "- **R5 est un scénario de comparaison** : le résultat principal ne compte que les centres publics. "
        "Les cabinets privés viennent d'une source non officielle.",
        "- **Positions approchées** (R4) : le résultat de certains centres dépend de la position du centre de la "
        "commune, pas de l'adresse réelle ; voir le rapport de la Phase 4.",
        "- **Sources non officielles** : les listes PDF proviennent de Google Maps et d'OpenStreetMap, sans garantie "
        "d'exhaustivité, avec des conditions d'utilisation à vérifier avant toute réutilisation.",
        "- **Temps de marche théoriques** : vitesse uniforme, sans relief ni transport collectif.",
        "",
    ]
    SORTIE.parent.mkdir(parents=True, exist_ok=True)
    SORTIE.write_text("\n".join(md), encoding="utf-8")
    print(f"  note écrite : {SORTIE.relative_to(RACINE).as_posix()} ({len(recos)} recommandations)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
