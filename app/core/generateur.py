"""Générateur de mentions d'information à base de règles (sans IA).

Les règles et les trames sont lues dans app/seed/generateur_mentions.json (structure des
articles 13 et 14 du RGPD). Le résultat est une trame à compléter : chaque passage
« [À compléter : …] » doit être rédigé par l'équipe. Rien n'est inventé.
"""
from __future__ import annotations

import json
from functools import lru_cache

from app.config import RACINE

FICHIER = RACINE / "app" / "seed" / "generateur_mentions.json"


@lru_cache(maxsize=1)
def regles() -> dict:
    return json.loads(FICHIER.read_text(encoding="utf-8"))


def _condition(si: dict | None, reponses: dict) -> bool:
    if not si:
        return True
    return all(reponses.get(cle) in valeurs for cle, valeurs in si.items())


def generer(reponses: dict) -> dict:
    r = regles()
    manquantes = [q for q in r["questions"] if not reponses.get(q["cle"])]
    if manquantes:
        return {"complet": False, "manquantes": manquantes, "blocs": []}
    collecte = reponses["collecte"]
    droits = "".join(d["texte"] for d in r["droits_conditionnels"].values() if _condition(d.get("si"), reponses))
    blocs = []
    for b in r["blocs"]:
        if b.get("seulement") and b["seulement"] != collecte:
            continue
        if not _condition(b.get("si"), reponses):
            continue
        texte = b["texte"].replace("{base_legale}", r["bases_legales"][reponses["base_legale"]]).replace("{droits_conditionnels}", droits)
        blocs.append({"id": b["id"], "titre": b["titre"], "reference": f"RGPD {b['reference'][collecte]}", "texte": texte})
    texte = "\n\n".join(f"{b['titre']}\n{b['texte']}" for b in blocs)
    return {"complet": True, "manquantes": [], "blocs": blocs, "texte": texte, "article": "13" if collecte == "directe" else "14",
            "delai": r["delai_indirecte"] if collecte == "indirecte" else None, "a_completer": texte.count("[À compléter"),
            "version_regles": r["version"]}
