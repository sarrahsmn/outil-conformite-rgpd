"""Objet ``Champ`` : valeur + statut + sources, et règles de qualité des données.

Règles (cahier des charges §7) :
- un champ vide a le statut ``manquant`` ;
- ``renseigne`` exige une valeur non vide ;
- ``non_applicable`` est posé uniquement par un humain, avec justification ;
- aucun code ne remplit une valeur : seule une saisie humaine le fait.
"""
from __future__ import annotations

from typing import Any

STATUTS_CHAMP = {"renseigne": "Renseigné", "manquant": "À compléter", "non_applicable": "Non applicable"}
TYPES_CHAMP = {
    "texte_court": "Texte court", "texte_long": "Texte long", "date": "Date", "nombre": "Nombre",
    "booleen": "Oui / Non", "liste": "Liste de choix", "liste_multiple": "Liste à choix multiples",
    "referentiel": "Choix dans un référentiel", "referentiel_multiple": "Choix multiples dans un référentiel",
    "lien": "Lien vers un élément",
}


def est_vide(valeur: Any) -> bool:
    if valeur is None:
        return True
    if isinstance(valeur, str):
        return valeur.strip() == ""
    if isinstance(valeur, (list, tuple, dict)):
        return len(valeur) == 0
    return False


def champ_vide() -> dict:
    return {"valeur": None, "statut": "manquant", "justification": None, "sources": [],
            "origine": "saisie_humaine"}


def normaliser(champ: dict | None) -> dict:
    """Retourne un Champ cohérent : le statut découle de la valeur, sauf non_applicable justifié."""
    base = champ_vide()
    if champ:
        base.update({k: champ.get(k, base[k]) for k in base})
    if base["statut"] == "non_applicable" and not est_vide(base.get("justification")):
        base["valeur"] = None
        return base
    base["statut"] = "manquant" if est_vide(base["valeur"]) else "renseigne"
    if base["statut"] != "non_applicable":
        base["justification"] = None
    return base


def compter(champs: dict, definitions: list[dict]) -> dict:
    """Compte les champs renseignés, manquants et non applicables d'après le modèle."""
    res = {"renseigne": 0, "manquant": 0, "non_applicable": 0, "total": len(definitions),
           "manquants": []}
    for d in definitions:
        c = normaliser(champs.get(d["cle"]))
        res[c["statut"]] += 1
        if c["statut"] == "manquant":
            res["manquants"].append(d)
    return res


def valeur_affichee(champ: dict | None, definition: dict, resoudre=None) -> str:
    """Texte lisible d'une valeur (utilisé à l'écran et dans les exports)."""
    c = normaliser(champ)
    if c["statut"] == "manquant":
        return "Non renseigné"
    if c["statut"] == "non_applicable":
        return f"Non applicable — {c['justification']}"
    v = c["valeur"]
    t = definition.get("type")
    if t == "booleen":
        return "Oui" if v in (True, "oui", "true", "1") else "Non"
    if t in ("referentiel", "referentiel_multiple", "lien") and resoudre:
        ids = v if isinstance(v, list) else [v]
        return ", ".join(resoudre(i) for i in ids)
    if isinstance(v, list):
        return ", ".join(str(x) for x in v)
    return str(v)
