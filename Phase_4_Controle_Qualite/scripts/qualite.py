"""Éléments communs aux scripts de la Phase 4.

La base est ouverte en lecture seule : le contrôle qualité mesure, il ne corrige pas.
"""
from __future__ import annotations

import sys
import warnings
from pathlib import Path

RACINE = Path(__file__).resolve().parent.parent          # Phase_4_Controle_Qualite
DEPOT = RACINE.parent
sys.path.insert(0, str(DEPOT / "Phase_3_Traitement_et_GeoAI" / "scripts"))

import commun as K  # noqa: E402  (correctif PROJ/MKL avant numpy)
import pandas as pd  # noqa: E402

PREUVES = RACINE / "preuves"
CORRECTIONS = RACINE / "corrections"
tableau, nombre = K.tableau, K.nombre

# pandas préfère SQLAlchemy ; la connexion psycopg2 convient pour de simples lectures
warnings.filterwarnings("ignore", message="pandas only supports SQLAlchemy")


def connexion():
    cx = K.connexion()
    cx.set_session(readonly=True, autocommit=True)
    with cx.cursor() as cur:
        cur.execute("SET search_path = sante, public")
    return cx


def lire(cx, sql: str, params=None) -> pd.DataFrame:
    return pd.read_sql(sql, cx, params=params)


def ecrire_csv(df: pd.DataFrame, chemin: Path) -> None:
    """CSV lisible dans Excel (séparateur « ; », UTF-8 avec BOM)."""
    chemin.parent.mkdir(parents=True, exist_ok=True)
    df.to_csv(chemin, sep=";", index=False, encoding="utf-8-sig")
