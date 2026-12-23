"""Regroupement des champs en sections, pour l'affichage des fiches et les assistants en étapes.

Proposition d'ergonomie à relire par l'équipe : les sections ne changent ni les champs ni les données.
Un champ absent de la liste (par exemple ajouté par l'administrateur) va dans « Autres informations ».
"""
from __future__ import annotations

SECTIONS: dict[str, list[tuple[str, list[str]]]] = {
    "fiche_traitement": [
        ("Responsables", ["responsable", "responsable_conjoint", "dpo", "service"]),
        ("Finalités et base légale", ["finalites", "finalites_detail", "base_legale"]),
        ("Données et personnes", ["personnes", "donnees"]),
        ("Destinataires et transferts", ["destinataires", "sous_traitants", "transferts"]),
        ("Conservation et sécurité", ["durees", "durees_detail", "mesures", "mesures_detail"]),
    ],
    "aipd": [
        ("Traitement concerné", ["traitement", "description"]),
        ("Nécessité et risques", ["necessite", "risques", "mesures"]),
        ("Avis", ["conseil_dpo", "avis_personnes"]),
    ],
    "demande": [
        ("Réception", ["date_reception", "canal", "reference_demandeur", "verification_identite"]),
        ("Objet de la demande", ["types_droits", "objet", "services", "traitements"]),
        ("Suivi et réponse", ["date_accuse_reception", "echeance", "date_reponse", "reponse"]),
    ],
    "violation": [
        ("Constat", ["date_survenue", "date_connaissance", "heure_connaissance", "faits", "nature"]),
        ("Personnes et données concernées", ["personnes", "nombre_personnes", "donnees", "nombre_enregistrements",
                                             "traitements", "sous_traitants"]),
        ("Conséquences et mesures", ["consequences", "mesures"]),
        ("Décisions", ["decision_notification", "date_notification", "justification_notification",
                       "decision_information", "justification_information"]),
    ],
    "avis": [
        ("Sollicitation", ["service_demandeur", "demandeur", "date_reception", "echeance", "thematiques", "question",
                           "contexte", "traitements"]),
        ("Avis", ["synthese", "analyse", "recommandations", "informations_manquantes"]),
    ],
    "contrat": [
        ("Contrat", ["objet", "parties", "qualification", "date_debut", "date_fin"]),
        ("Données et traitements", ["traitements", "donnees", "sous_traitants", "transferts"]),
    ],
}
AUTRES = "Autres informations"


def grouper(type_: str, champs: list[dict]) -> list[dict]:
    """champs : liste de dicts portant « d » (définition). Renvoie [{titre, champs, renseignes, total}]."""
    par_cle = {f["d"]["cle"]: f for f in champs}
    res, pris = [], set()
    for titre, cles in SECTIONS.get(type_, []):
        fs = [par_cle[c] for c in cles if c in par_cle]
        pris.update(c for c in cles if c in par_cle)
        if fs:
            res.append(_section(titre, fs))
    reste = [f for f in champs if f["d"]["cle"] not in pris]
    if reste:
        res.append(_section(AUTRES if res else "Informations", reste))
    return res


def _section(titre: str, fs: list[dict]) -> dict:
    return {"titre": titre, "champs": fs, "total": len(fs),
            "renseignes": sum(1 for f in fs if f["c"]["statut"] != "manquant")}
