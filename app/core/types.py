"""Registre des types d'éléments métier gérés par le moteur générique d'enregistrements.

Chaque type décrit : son préfixe d'identifiant, sa rubrique de navigation, son
référentiel de statuts, ses formats d'export et, le cas échéant, un tableau de
lignes structurées (``lignes``) édité dans la fiche.
"""
from __future__ import annotations

from dataclasses import dataclass, field


@dataclass(frozen=True)
class Colonne:
    cle: str
    libelle: str
    type: str = "texte"  # texte | texte_long | liste | booleen | lien_clause
    options: tuple[tuple[str, str], ...] = ()


@dataclass(frozen=True)
class TypeEnregistrement:
    code: str
    prefixe: str
    libelle: str          # singulier
    libelle_pluriel: str
    rubrique: str         # clé de navigation
    statuts: str | None = None              # code du référentiel de statuts
    parent: str | None = None               # type parent (analyse -> contrat)
    lignes_titre: str | None = None
    lignes: tuple[Colonne, ...] = ()
    exports: tuple[str, ...] = ("pdf", "docx", "json")
    registre: tuple[str, ...] = ()          # formats d'export de la liste complète (registre)
    registre_titre: str | None = None
    fonctions_agent: tuple[str, ...] = ()   # boutons grisés « Prévu en phase 2 »
    versions_validees: bool = True
    confidentiel_par_defaut: bool = False
    aide: str = ""
    sous_types: tuple[str, ...] = field(default_factory=tuple)


CONSTATS = (("presente", "Présente"), ("manquante", "Manquante"),
            ("insuffisante", "Insuffisante"), ("a_clarifier", "À clarifier"))
TYPES_REPONSE = (("texte_court", "Texte court"), ("texte_long", "Texte long"), ("date", "Date"),
                 ("booleen", "Oui / Non"), ("liste", "Liste de choix"))

TYPES: dict[str, TypeEnregistrement] = {t.code: t for t in [
    TypeEnregistrement(
        "fiche_traitement", "ft", "Fiche de traitement", "Fiches de traitement", "documentation",
        statuts="statuts_documentation", registre=("pdf", "docx", "xlsx", "json"),
        registre_titre="Registre des traitements",
        fonctions_agent=("Construire la fiche depuis la documentation", "Identifier la nécessité d'une AIPD"),
        aide="Une fiche par traitement. Les champs viennent du modèle « Fiche de traitement »."),
    TypeEnregistrement(
        "aipd", "aipd", "AIPD", "Analyses d'impact (AIPD)", "documentation",
        statuts="statuts_documentation", fonctions_agent=("Renseigner l'AIPD depuis les sources",),
        aide="Liez l'AIPD à la fiche de traitement concernée."),
    TypeEnregistrement(
        "politique", "pol", "Politique de confidentialité", "Politiques de confidentialité", "documentation",
        statuts="statuts_documentation", fonctions_agent=("Proposer des modifications",)),
    TypeEnregistrement(
        "mention", "men", "Mention d'information", "Mentions d'information", "documentation",
        statuts="statuts_documentation", fonctions_agent=("Proposer des mentions",)),
    TypeEnregistrement(
        "demande", "dem", "Demande d'exercice de droits", "Demandes d'exercice de droits", "droits",
        statuts="statuts_demande", registre=("pdf", "docx", "xlsx", "json"),
        registre_titre="Registre des demandes d'exercice de droits",
        fonctions_agent=("Accuser réception", "Qualifier la demande", "Transférer aux métiers"),
        confidentiel_par_defaut=True,
        aide="Aucun accusé de réception ni transfert n'est envoyé par l'outil."),
    TypeEnregistrement(
        "violation", "vio", "Violation de données", "Violations de données", "violations",
        statuts="statuts_violation", registre=("pdf", "xlsx", "json"),
        registre_titre="Registre des violations de données", confidentiel_par_defaut=True,
        aide="Registre interne (art. 33.5 RGPD). L'outil ne notifie rien et n'évalue pas le risque."),
    TypeEnregistrement(
        "avis", "avis", "Avis RGPD", "Avis RGPD", "avis", statuts="statuts_avis",
        fonctions_agent=("Analyser la sollicitation", "Proposer un projet d'avis"),
        aide="Sollicitation, instruction et avis rédigé à la main, soumis à validation."),
    TypeEnregistrement(
        "contrat", "ctr", "Contrat", "Contrats", "contrats", statuts="statuts_contrat",
        aide="Fiche du contrat et contexte de la relation. Le fichier du contrat est rangé dans la GED."),
    TypeEnregistrement(
        "analyse_contrat", "anc", "Analyse contractuelle", "Analyses contractuelles", "contrats",
        statuts="statuts_documentation", parent="contrat",
        lignes_titre="Tableau d'analyse",
        lignes=(Colonne("point", "Point examiné"), Colonne("extrait", "Extrait du contrat", "texte_long"),
                Colonne("constat", "Constat", "liste", CONSTATS),
                Colonne("references", "Références juridiques"),
                Colonne("observation", "Observation", "texte_long"),
                Colonne("recommandation", "Recommandation", "texte_long"),
                Colonne("clause_id", "Clause proposée", "lien_clause")),
        exports=("pdf", "docx", "xlsx", "json"),
        fonctions_agent=("Analyser le contrat", "Proposer des clauses"),
        aide="Tableau rempli à la main. La grille des points à examiner est vide au départ."),
    TypeEnregistrement(
        "clause", "cl", "Clause type", "Bibliothèque de clauses", "contrats", statuts="statuts_documentation",
        aide="Bibliothèque vide au départ : aucune clause n'est fournie par l'outil."),
    TypeEnregistrement(
        "redaction_contrat", "red", "Rédaction de clauses", "Rédactions de clauses", "contrats",
        statuts="statuts_documentation", parent="contrat",
        lignes_titre="Clauses retenues",
        lignes=(Colonne("clause_id", "Clause de la bibliothèque", "lien_clause"),
                Colonne("adaptation", "Texte adapté au contexte", "texte_long")),
        fonctions_agent=("Proposer des clauses adaptées",),
        aide="Assemblage manuel de clauses de la bibliothèque pour un contrat."),
    TypeEnregistrement(
        "campagne_sensibilisation", "cps", "Campagne de sensibilisation", "Campagnes de sensibilisation",
        "sensibilisation", statuts="statuts_campagne", fonctions_agent=("Accompagner la conception",)),
    TypeEnregistrement(
        "contenu_sensibilisation", "ctn", "Contenu de sensibilisation", "Contenus de sensibilisation",
        "sensibilisation", statuts="statuts_documentation", parent="campagne_sensibilisation",
        lignes_titre="Quiz (si le format est un quiz)",
        lignes=(Colonne("question", "Question", "texte_long"), Colonne("reponses", "Réponses proposées", "texte_long"),
                Colonne("bonne_reponse", "Bonne réponse"), Colonne("explication", "Explication", "texte_long")),
        exports=("pdf", "docx", "xlsx", "json"),
        fonctions_agent=("Proposer un contenu pédagogique", "Adapter au public")),
    TypeEnregistrement(
        "questionnaire", "qst", "Questionnaire", "Questionnaires", "audits", statuts="statuts_documentation",
        lignes_titre="Questions",
        lignes=(Colonne("rubrique", "Rubrique"), Colonne("libelle", "Question", "texte_long"),
                Colonne("type_reponse", "Type de réponse", "liste", TYPES_REPONSE),
                Colonne("options", "Choix possibles (séparés par ;)"),
                Colonne("obligatoire", "Obligatoire", "booleen"), Colonne("aide", "Aide")),
        exports=("pdf", "docx", "xlsx", "json"),
        aide="Aucun référentiel d'audit n'est fourni : les questions sont rédigées par l'équipe."),
    TypeEnregistrement(
        "campagne_audit", "caud", "Campagne d'audit", "Campagnes d'audit", "audits", statuts="statuts_campagne",
        exports=("pdf", "docx", "xlsx", "json"),
        fonctions_agent=("Évaluer la conformité", "Identifier les éléments manquants"),
        aide="Un questionnaire adressé à un ou plusieurs services. Le rapport réunit les réponses."),
]}

RUBRIQUES = {
    "documentation": "Registre et documentation",
    "droits": "Exercice des droits",
    "violations": "Violations de données",
    "avis": "Avis RGPD",
    "contrats": "Contrats",
    "sensibilisation": "Sensibilisation",
    "audits": "Audits de conformité",
}


def type_ou_404(code: str) -> TypeEnregistrement:
    from fastapi import HTTPException

    if code not in TYPES:
        raise HTTPException(404, "Type d'élément inconnu")
    return TYPES[code]
