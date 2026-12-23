"""Générateur de mentions d'information à base de règles (sans IA).

Les règles et les trames sont lues dans app/seed/generateur_mentions.json (structure des
articles 13 et 14 du RGPD).

- Les questions à choix sélectionnent les éléments d'information exigés.
- Les « précisions » (facultatives) remplacent chaque passage « [À compléter : …] » par la
  réponse saisie. Leur valeur peut être proposée à partir des paramètres de l'établissement ou
  d'une fiche de traitement, mais elle reste visible et modifiable avant la génération.
- Un passage sans réponse reste « [À compléter : …] » : rien n'est inventé.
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


def precisions_applicables(reponses: dict) -> list[dict]:
    """Précisions à demander compte tenu des réponses aux questions à choix."""
    r = regles()
    collecte = reponses.get("collecte")
    res = []
    for p in r.get("precisions", []):
        if p.get("seulement") and p["seulement"] != collecte:
            continue
        if not _condition(p.get("si"), reponses):
            continue
        res.append(p)
    return res


def generer(reponses: dict, precisions: dict | None = None) -> dict:
    r = regles()
    manquantes = [q for q in r["questions"] if not reponses.get(q["cle"])]
    if manquantes:
        return {"complet": False, "manquantes": manquantes, "blocs": []}
    precisions = {k: (v or "").strip() for k, v in (precisions or {}).items()}
    remplacements = {p["remplace"]: precisions[p["cle"]] for p in precisions_applicables(reponses)
                     if precisions.get(p["cle"])}
    collecte = reponses["collecte"]
    droits = "".join(d["texte"] for d in r["droits_conditionnels"].values() if _condition(d.get("si"), reponses))
    blocs = []
    for b in r["blocs"]:
        if b.get("seulement") and b["seulement"] != collecte:
            continue
        if not _condition(b.get("si"), reponses):
            continue
        texte = b["texte"].replace("{base_legale}", r["bases_legales"][reponses["base_legale"]]).replace("{droits_conditionnels}", droits)
        for avant, apres in remplacements.items():
            texte = texte.replace(avant, apres)
        blocs.append({"id": b["id"], "titre": b["titre"], "reference": f"RGPD {b['reference'][collecte]}", "texte": texte})
    texte = "\n\n".join(f"{b['titre']}\n{b['texte']}" for b in blocs)
    return {"complet": True, "manquantes": [], "blocs": blocs, "texte": texte, "article": "13" if collecte == "directe" else "14",
            "delai": r["delai_indirecte"] if collecte == "indirecte" else None, "a_completer": texte.count("[À compléter"),
            "version_regles": r["version"], "precisions_utilisees": sorted(k for k, v in precisions.items() if v)}
