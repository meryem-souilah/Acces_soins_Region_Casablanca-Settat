"""
extraction_pdf.py — Tableaux des deux PDF d'établissements vers CSV

Entrées (Phase_1_Acquisition_et_Collecte/donnees_brutes/sante_pdf/) :
  niveau1.pdf  centres de santé, dispensaires et cabinets médicaux (29/11/2026)
  niveau2.pdf  hôpitaux publics, cliniques et hôpitaux privés (28/11/2026)

Sorties : corrections/pdf_niveau1.csv, corrections/pdf_niveau2.csv (aucun filtrage ici).
"""
from __future__ import annotations

import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import config as C  # noqa: E402

import pandas as pd  # noqa: E402
import pdfplumber  # noqa: E402

PDF = C.DONNEES_BRUTES / "sante_pdf"
SORTIE = C.RACINE / "corrections"
COORD = re.compile(r"^-?\d{1,2}\.\d{6}$")


def net(t) -> str:
    return re.sub(r"\s+", " ", t or "").strip()


def niveau1() -> pd.DataFrame:
    lignes = []
    with pdfplumber.open(PDF / "niveau1.pdf") as pdf:
        for page in pdf.pages:
            for tableau in page.extract_tables():
                for r in tableau:
                    if len(r) == 6 and COORD.match(net(r[4])) and COORD.match(net(r[5])):
                        lignes.append([net(x) for x in r])
    d = pd.DataFrame(lignes, columns=["numero", "nom", "type_pdf", "adresse", "lat", "lon"])
    d["numero"] = d["numero"].astype(int)
    # la numérotation repart à 1 au début de la section « cabinets médicaux »
    debut = d.index[(d["numero"] == 1) & (d.index > 0)]
    d["section"] = "public"
    d.loc[debut[0]:, "section"] = "cabinet"
    return d


def niveau2() -> pd.DataFrame:
    """Tableaux sans traits verticaux : on lit les mots par colonne autour de chaque latitude."""
    lignes, section = [], "public"
    with pdfplumber.open(PDF / "niveau2.pdf") as pdf:
        for page in pdf.pages[1:]:
            mots = page.extract_words(keep_blank_chars=False, use_text_flow=False)
            entetes = {}
            for m in mots:
                if m["text"] in ("N°", "Établissement", "Type", "Localité", "Latitude", "Longitude", "Sources"):
                    entetes.setdefault(m["text"], m["x0"])
            titre = [m["top"] for m in mots if m["text"] == "privés" and m["height"] > 10]
            bornes = [entetes[k] - 2 for k in ("Établissement", "Type", "Localité", "Latitude")]
            for a in (m for m in mots if COORD.match(m["text"]) and abs(m["x0"] - entetes["Latitude"]) < 8):
                y = (a["top"] + a["bottom"]) / 2
                rang = [m for m in mots if abs((m["top"] + m["bottom"]) / 2 - y) <= 7.5]
                col = lambda g, d: net(" ".join(m["text"] for m in sorted(  # noqa: E731
                    (m for m in rang if g <= m["x0"] < d), key=lambda m: (round(m["top"]), m["x0"]))))
                lon = col(entetes["Longitude"] - 8, entetes["Sources"] - 2)
                numero = col(0, bornes[0]).replace(" ", "")
                if titre and a["top"] > titre[0]:
                    section = "prive"
                lignes.append([section, int(numero), col(bornes[0], bornes[1]), col(bornes[1], bornes[2]),
                               col(bornes[2], bornes[3]), a["text"], lon, col(entetes["Sources"] - 2, 1000)])
    return pd.DataFrame(lignes, columns=["section", "numero", "nom", "type_pdf", "localite", "lat", "lon",
                                         "sources"])


def main():
    SORTIE.mkdir(exist_ok=True)
    for nom, d in (("pdf_niveau1", niveau1()), ("pdf_niveau2", niveau2())):
        d.to_csv(SORTIE / f"{nom}.csv", sep=";", index=False, encoding="utf-8-sig")
        print(nom, len(d), d["section"].value_counts().to_dict())
        print("  noms vides :", int((d["nom"] == "").sum()),
              "| numéros en double :", int(d.duplicated(["section", "numero"]).sum()))
        print(d["type_pdf"].value_counts().head(25).to_string())


if __name__ == "__main__":
    main()
