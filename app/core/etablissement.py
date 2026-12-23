"""Paramètres de l'établissement : informations communes reprises dans les mentions et la politique.

Ces valeurs sont saisies par l'équipe dans l'interface (jamais écrites dans le code). Chacune garde
qui l'a saisie et quand, pour que les textes qui la reprennent puissent citer leur source.
"""
from __future__ import annotations

from sqlalchemy.orm import Session

from app.core import services as sv
from app.models import ParametreEtablissement, Utilisateur, maintenant

PARAMETRES = {
    "responsable": ("Responsable du traitement : identité et coordonnées",
                    "Nom de l'établissement, adresse postale, moyen de contact."),
    "dpo": ("Délégué à la protection des données : coordonnées", "Adresse électronique ou postale du DPO."),
    "modalites_droits": ("Modalités d'exercice des droits",
                         "Comment une personne exerce ses droits : adresse, formulaire, courriel."),
    "autorite": ("Autorité de contrôle et coordonnées",
                 "Autorité auprès de laquelle une réclamation peut être introduite, et ses coordonnées."),
}


def lire(db: Session) -> dict[str, ParametreEtablissement]:
    return {p.cle: p for p in db.query(ParametreEtablissement).all() if p.cle in PARAMETRES}


def valeurs(db: Session) -> dict[str, str]:
    return {k: p.valeur for k, p in lire(db).items() if p.valeur}


def source(p: ParametreEtablissement, nom: str) -> dict:
    return {"type": "saisie_directe", "ref_id": None, "localisation": None,
            "extrait": f"Paramètres de l'établissement, saisis par {nom} le {p.modifie_le:%d/%m/%Y}",
            "ajoute_le": maintenant().isoformat()}


def enregistrer(db: Session, u: Utilisateur, saisies: dict[str, str]) -> list[dict]:
    actuels = lire(db)
    diff = []
    for cle in PARAMETRES:
        nouvelle = (saisies.get(cle) or "").strip()[:2000] or None
        p = actuels.get(cle)
        ancienne = p.valeur if p else None
        if nouvelle == ancienne:
            continue
        if p is None:
            p = ParametreEtablissement(cle=cle)
            db.add(p)
        p.valeur, p.modifie_le, p.modifie_par = nouvelle, maintenant(), u.id
        diff.append({"champ": cle, "avant": ancienne, "apres": nouvelle})
    if diff:
        sv.journaliser(db, "modification", u.id, "etablissement", "parametres", changements=diff)
    return diff
