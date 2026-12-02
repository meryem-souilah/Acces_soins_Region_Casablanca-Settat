"""Applique, dans l'ordre, des fichiers SQL à la base courante (variable PGDATABASE, « acces_soins » par défaut).

Les paramètres de connexion (PGHOST, PGPORT, PGUSER, mot de passe du .env) sont ceux des autres phases.
Chaque fichier est exécuté dans une seule transaction : en cas d'erreur, rien n'est appliqué.

Usage : python appliquer_sql.py ../sql/01_generalisation.sql ../sql/02_jointures.sql
"""
import sys
import time
from pathlib import Path

RACINE = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(RACINE / "Phase_3_Traitement_et_GeoAI" / "scripts"))
import commun as K  # noqa: E402


def main(fichiers: list[str]) -> int:
    if not fichiers:
        print(__doc__)
        return 2
    cx = K.connexion()
    try:
        for f in fichiers:
            t0 = time.time()
            with cx, cx.cursor() as cur:          # une transaction par fichier
                cur.execute(Path(f).read_text(encoding="utf-8"))
            print(f"  {Path(f).name} : appliqué ({time.time() - t0:.1f} s)", flush=True)
    finally:
        cx.close()
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
