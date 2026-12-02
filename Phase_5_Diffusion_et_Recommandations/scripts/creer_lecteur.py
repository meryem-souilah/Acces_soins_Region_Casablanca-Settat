"""Crée (ou met à jour) le rôle PostgreSQL en lecture seule utilisé par pg_featureserv.

Le mot de passe est lu dans la variable LECTEUR_PASSWORD du fichier .env à la racine du dépôt (ignoré par
Git). S'il est absent, un mot de passe aléatoire est généré et ajouté à .env : rien n'est écrit dans le
dépôt versionné.

Usage (Python de geodata-sante) :
    python creer_lecteur.py
"""
import os
import secrets
import sys
from pathlib import Path

RACINE = Path(__file__).resolve().parents[2]
SQL = Path(__file__).resolve().parents[1] / "sql" / "04_lecteur.sql"
ENV = RACINE / ".env"

sys.path.insert(0, str(RACINE / "Phase_3_Traitement_et_GeoAI" / "scripts"))
import commun as K  # noqa: E402  (connexion à la base, comme les autres phases)


def mot_de_passe() -> str:
    texte = ENV.read_text(encoding="utf-8") if ENV.exists() else ""
    for ligne in texte.splitlines():
        if ligne.startswith("LECTEUR_PASSWORD="):
            return ligne.split("=", 1)[1].strip()
    mdp = secrets.token_urlsafe(18)
    with ENV.open("a", encoding="utf-8") as f:
        f.write(("\n" if texte and not texte.endswith("\n") else "") + f"LECTEUR_PASSWORD={mdp}\n")
    print("Mot de passe généré et ajouté à .env (LECTEUR_PASSWORD).")
    return mdp


def main() -> None:
    mdp = mot_de_passe()
    # Le mot de passe passe par un paramètre : il n'est jamais assemblé dans le texte SQL par concaténation.
    with K.moteur().begin() as cx:
        existe = cx.exec_driver_sql("SELECT 1 FROM pg_roles WHERE rolname = 'lecteur_diffusion'").first()
        verbe = "ALTER" if existe else "CREATE"
        cx.exec_driver_sql(
            "DO $$ BEGIN EXECUTE format('" + verbe + " ROLE lecteur_diffusion LOGIN PASSWORD %%L', %(mdp)s); END $$",
            {"mdp": mdp},
        )
        cx.exec_driver_sql(SQL.read_text(encoding="utf-8").replace("%", "%%"))
    print("Rôle lecteur_diffusion prêt (lecture seule sur le schéma diffusion).")


if __name__ == "__main__":
    main()
