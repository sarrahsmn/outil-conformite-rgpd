"""Contenu initial des référentiels et des modèles de champs.

Règles appliquées :
- chaque entrée issue d'une source publique cite cette source et reste « brouillon à valider » ;
- les propositions de travail sans source publique sont signalées comme telles ;
- les référentiels propres à l'EFREI (services, finalités, sous-traitants…) restent vides ;
- aucun champ n'est pré-rempli dans les fiches : seuls les modèles (structure) sont fournis.
"""
from __future__ import annotations

CONSULTE_LE = "2026-12-21"
RGPD = {"titre": "Règlement (UE) 2016/679 (RGPD)", "url": "https://eur-lex.europa.eu/eli/reg/2016/679/oj",
        "consulte_le": CONSULTE_LE}
CNIL_REGISTRE = {"titre": "CNIL – Modèle de registre RGPD (registre_rgpd_basique.pdf)",
                 "url": "https://www.cnil.fr/sites/default/files/atoms/files/registre_rgpd_basique.pdf",
                 "consulte_le": CONSULTE_LE}
DEMANDE_EQUIPE = {"titre": "Demande de l'équipe RGPD (cahier des charges, 21/12/2026)", "url": None,
                  "consulte_le": CONSULTE_LE}
PROPOSITION = {"titre": "Proposition de travail, sans source publique : à adapter par l'équipe", "url": None,
               "consulte_le": CONSULTE_LE}


def _src(base: dict, reference: str | None = None) -> dict:
    d = dict(base)
    d["reference"] = reference
    return d


# (code, libellé, groupe, description, attributs, [entrées])
# entrée : (libellé, description, attributs, source)
REFERENTIELS: list[tuple] = [
    ("services", "Services", "metier", "Services de l'établissement. Propre à l'EFREI : vide au départ.",
     [{"cle": "responsable", "libelle": "Responsable", "type": "texte"},
      {"cle": "contact", "libelle": "Contact", "type": "texte"}], []),
    ("finalites", "Finalités", "metier", "Propre à l'EFREI : vide au départ.", [], []),
    ("categories_donnees", "Catégories de données", "metier",
     "Catégories du modèle de registre de la CNIL et catégories particulières de l'article 9.1 du RGPD.",
     [{"cle": "particuliere", "libelle": "Catégorie particulière (art. 9) ou infractions (art. 10)", "type": "booleen"}],
     [(l, ex, {"particuliere": False}, _src(CNIL_REGISTRE, "Catégories de données")) for l, ex in [
         ("État-civil, identité, données d'identification, images", "Nom, prénom, adresse, photographie, date et lieu de naissance"),
         ("Vie personnelle", "Habitudes de vie, situation familiale"),
         ("Vie professionnelle", "CV, situation professionnelle, scolarité, formation, diplômes"),
         ("Informations d'ordre économique et financier", "Revenus, situation financière, données bancaires"),
         ("Données de connexion", "Adresses IP, logs, identifiants de terminaux et de connexion, horodatage"),
         ("Données de localisation", "Déplacements, données GPS, GSM"),
         ("Internet", "Cookies, traceurs, données de navigation, mesures d'audience"),
     ]] + [(l, None, {"particuliere": True}, _src(RGPD, ref)) for l, ref in [
         ("Origine raciale ou ethnique", "art. 9.1"),
         ("Opinions politiques", "art. 9.1"),
         ("Convictions religieuses ou philosophiques", "art. 9.1"),
         ("Appartenance syndicale", "art. 9.1"),
         ("Données génétiques", "art. 9.1"),
         ("Données biométriques aux fins d'identifier une personne physique de manière unique", "art. 9.1"),
         ("Données concernant la santé", "art. 9.1"),
         ("Données concernant la vie sexuelle ou l'orientation sexuelle", "art. 9.1"),
         ("Condamnations pénales et infractions", "art. 10"),
     ]] + [("Numéro d'identification national unique (NIR ou numéro de sécurité sociale)", None,
            {"particuliere": False}, _src(CNIL_REGISTRE, "Données sensibles"))]),
    ("personnes_concernees", "Personnes concernées", "metier",
     "Exemples du modèle de registre de la CNIL. À compléter (étudiants, candidats…) par l'équipe.", [],
     [(l, None, {}, _src(CNIL_REGISTRE, "Catégories de personnes concernées (exemples)"))
      for l in ["Salariés", "Usagers", "Clients", "Prospects", "Bénéficiaires"]]),
    ("bases_legales", "Bases légales", "metier", "Les six bases de licéité de l'article 6.1 du RGPD.",
     [{"cle": "article", "libelle": "Article", "type": "texte"}],
     [(l, None, {"article": a}, _src(RGPD, a)) for l, a in [
         ("Consentement de la personne concernée", "art. 6.1.a"),
         ("Exécution d'un contrat ou de mesures précontractuelles", "art. 6.1.b"),
         ("Respect d'une obligation légale", "art. 6.1.c"),
         ("Sauvegarde des intérêts vitaux", "art. 6.1.d"),
         ("Mission d'intérêt public ou exercice de l'autorité publique", "art. 6.1.e"),
         ("Intérêts légitimes poursuivis par le responsable du traitement ou par un tiers", "art. 6.1.f"),
     ]]),
    ("destinataires", "Destinataires", "metier", "Exemples du modèle de registre de la CNIL.",
     [{"cle": "interne_externe", "libelle": "Interne ou externe", "type": "liste",
       "options": ["interne", "externe", "sous-traitant"]}],
     [(l, None, {"interne_externe": t}, _src(CNIL_REGISTRE, "Destinataires (exemples)")) for l, t in [
         ("Entité ou service", "interne"), ("Catégories de personnes habilitées", "interne"),
         ("Direction informatique", "interne"), ("Filiales", "externe"), ("Partenaires", "externe"),
         ("Hébergeurs", "sous-traitant"), ("Prestataires et maintenance informatiques", "sous-traitant"),
     ]]),
    ("sous_traitants", "Sous-traitants", "metier", "Propre à l'EFREI : vide au départ.",
     [{"cle": "pays", "libelle": "Pays", "type": "texte"}, {"cle": "contact", "libelle": "Contact", "type": "texte"},
      {"cle": "date_fin_contrat", "libelle": "Date de fin de contrat", "type": "date"}], []),
    ("mesures_securite", "Mesures de sécurité", "metier", "Mesures du modèle de registre de la CNIL.",
     [{"cle": "type", "libelle": "Type", "type": "liste", "options": ["technique", "organisationnelle"]}],
     [(l, None, {}, _src(CNIL_REGISTRE, "Mesures de sécurité")) for l in [
         "Contrôle d'accès des utilisateurs", "Mesures de traçabilité",
         "Mesures de protection des logiciels (antivirus, mises à jour et correctifs de sécurité, tests, etc.)",
         "Sauvegarde des données", "Chiffrement des données", "Contrôle des sous-traitants"]]),
    ("durees_conservation", "Durées de conservation", "metier",
     "Vide au départ : chaque durée doit être saisie avec sa source exacte (texte légal ou référentiel CNIL).",
     [{"cle": "point_depart", "libelle": "Point de départ", "type": "texte"},
      {"cle": "texte_source", "libelle": "Texte ou référentiel source", "type": "texte"}], []),
    ("types_droits", "Types de droits", "metier", "Droits des personnes prévus par le RGPD.",
     [{"cle": "article", "libelle": "Article", "type": "texte"}],
     [(l, None, {"article": a}, _src(RGPD, a)) for l, a in [
         ("Droit d'accès", "art. 15"), ("Droit de rectification", "art. 16"),
         ("Droit à l'effacement", "art. 17"), ("Droit à la limitation du traitement", "art. 18"),
         ("Droit à la portabilité", "art. 20"), ("Droit d'opposition", "art. 21"),
         ("Droit de ne pas faire l'objet d'une décision individuelle automatisée", "art. 22"),
         ("Retrait du consentement", "art. 7.3"),
     ]]),
    ("qualifications_parties", "Qualifications des parties", "metier", "Rôles définis par le RGPD.",
     [{"cle": "article", "libelle": "Article", "type": "texte"}],
     [(l, None, {"article": a}, _src(RGPD, a)) for l, a in [
         ("Responsable du traitement", "art. 4.7"), ("Sous-traitant", "art. 4.8"),
         ("Responsables conjoints du traitement", "art. 26"), ("Destinataire", "art. 4.9"), ("Tiers", "art. 4.10"),
     ]]),
    ("thematiques_avis", "Thématiques des avis", "metier", "Vide au départ.", [], []),
    ("publics_sensibilisation", "Publics de sensibilisation", "metier", "Publics cités par l'équipe RGPD.", [],
     [(l, None, {}, DEMANDE_EQUIPE) for l in ["Étudiants", "Enseignants", "Personnel administratif", "Direction"]]),
    ("formats_sensibilisation", "Formats de contenu", "metier", "Formats cités par l'équipe RGPD.", [],
     [(l, None, {}, DEMANDE_EQUIPE) for l in ["Mail", "Affiche", "Newsletter", "Quiz", "Scénario de vidéo",
                                              "Présentation", "Fiche pratique"]]),
    ("thematiques_sensibilisation", "Thématiques de sensibilisation", "metier", "Vide au départ.", [], []),
    ("categories_ged", "Catégories de documents", "metier", "Catégories demandées par l'équipe RGPD.", [],
     [(l, None, {}, DEMANDE_EQUIPE) for l in [
         "Fiches et registre des traitements", "AIPD", "Politiques de confidentialité", "Mentions d'information",
         "Demandes d'exercice de droits", "Audits et rapports", "Contrats et documentation des sous-traitants",
         "Procédures internes", "Éléments justificatifs et preuves de conformité", "Sources réglementaires",
         "Violations de données", "Avis", "Sensibilisation"]]),
    ("natures_document", "Natures de source", "metier", "Nature des documents sources destinés aux futurs agents.", [],
     [(l, None, {}, PROPOSITION) for l in ["Texte réglementaire", "Documentation interne",
                                           "Mail de réponse à une demande", "Réponse à un questionnaire", "Autre"]]),
    # --- Paramétrage --------------------------------------------------------
    ("statuts_tache", "Statuts des tâches", "parametrage",
     "Chaque statut est rattaché à une nature fixe (à faire, en cours, terminé) utilisée par les indicateurs.",
     [{"cle": "nature", "libelle": "Nature", "type": "liste", "options": ["a_faire", "en_cours", "termine"]}],
     [(l, None, {"nature": n}, PROPOSITION) for l, n in [
         ("À faire", "a_faire"), ("En cours", "en_cours"), ("En attente", "en_cours"), ("Terminé", "termine")]]),
    ("priorites_tache", "Priorités", "parametrage", "", [],
     [(l, None, {}, PROPOSITION) for l in ["Basse", "Normale", "Haute", "Urgente"]]),
    ("categories_tache", "Catégories de tâches", "parametrage", "Vide au départ.", [], []),
    ("statuts_projet", "Statuts des projets", "parametrage", "",
     [{"cle": "nature", "libelle": "Nature", "type": "liste", "options": ["a_faire", "en_cours", "termine"]}],
     [(l, None, {"nature": n}, PROPOSITION) for l, n in [
         ("En préparation", "a_faire"), ("Actif", "en_cours"), ("Terminé", "termine")]]),
    ("statuts_validation", "Statuts de validation des documents", "parametrage", "", [],
     [(l, None, {}, PROPOSITION) for l in ["Brouillon", "En relecture", "Validé", "Obsolète"]]),
    ("statuts_documentation", "Statuts des éléments de documentation", "parametrage", "", [],
     [(l, None, {}, PROPOSITION) for l in ["Brouillon", "En relecture", "Validé", "Obsolète"]]),
    ("statuts_demande", "Statuts de suivi des demandes", "parametrage", "", [],
     [(l, None, {}, PROPOSITION) for l in ["Reçue", "En cours de qualification", "Transmise au service",
                                           "Répondue", "Clôturée"]]),
    ("statuts_violation", "Statuts des violations", "parametrage", "", [],
     [(l, None, {}, PROPOSITION) for l in ["Ouverte", "En analyse", "Clôturée"]]),
    ("statuts_avis", "Statuts des avis", "parametrage", "", [],
     [(l, None, {}, PROPOSITION) for l in ["Reçue", "En instruction", "En relecture", "Validée", "Transmise",
                                           "Clôturée"]]),
    ("statuts_contrat", "Statuts des contrats", "parametrage", "", [],
     [(l, None, {}, PROPOSITION) for l in ["En préparation", "En analyse", "En négociation", "Signé", "Expiré"]]),
    ("statuts_campagne", "Statuts des campagnes", "parametrage", "", [],
     [(l, None, {}, PROPOSITION) for l in ["En préparation", "En cours", "Terminée"]]),
]


def C(cle, libelle, type_="texte_long", reference=None, aide=None, referentiel=None, options=None,
      lien_type=None, obligatoire=False):
    d = {"cle": cle, "libelle": libelle, "type": type_, "obligatoire": obligatoire, "aide": aide,
         "reference": reference}
    if referentiel:
        d["referentiel"] = referentiel
    if options:
        d["options"] = options
    if lien_type:
        d["lien_type"] = lien_type
    return d


NOTE_BROUILLON = ("Brouillon tiré du texte du RGPD, à valider par le DPO. Les champs peuvent être ajoutés, "
                  "modifiés ou retirés dans Administration > Modèles de champs.")
NOTE_PROPOSITION = "Proposition de travail à valider et adapter par l'équipe RGPD."

MODELES: list[dict] = [
    {"cible": "fiche_traitement", "intitule": "Fiche de traitement", "note": NOTE_BROUILLON, "champs": [
        C("responsable", "Nom et coordonnées du responsable du traitement", reference="RGPD art. 30.1.a"),
        C("responsable_conjoint", "Responsable conjoint du traitement, le cas échéant", reference="RGPD art. 30.1.a"),
        C("dpo", "Coordonnées du délégué à la protection des données", reference="RGPD art. 30.1.a"),
        C("service", "Service concerné", "referentiel", referentiel="services"),
        C("finalites", "Finalité(s) du traitement", "referentiel_multiple", "RGPD art. 30.1.b", referentiel="finalites"),
        C("finalites_detail", "Description des finalités", reference="RGPD art. 30.1.b"),
        C("base_legale", "Base(s) légale(s)", "referentiel_multiple", "RGPD art. 6.1", referentiel="bases_legales"),
        C("personnes", "Catégories de personnes concernées", "referentiel_multiple", "RGPD art. 30.1.c",
          referentiel="personnes_concernees"),
        C("donnees", "Catégories de données", "referentiel_multiple", "RGPD art. 30.1.c", referentiel="categories_donnees"),
        C("destinataires", "Catégories de destinataires", "referentiel_multiple", "RGPD art. 30.1.d",
          referentiel="destinataires"),
        C("sous_traitants", "Sous-traitants", "referentiel_multiple", "RGPD art. 28 et 30.1.d", referentiel="sous_traitants"),
        C("transferts", "Transferts hors de l'Union européenne et garanties", reference="RGPD art. 30.1.e"),
        C("durees", "Durées de conservation", "referentiel_multiple", "RGPD art. 30.1.f", referentiel="durees_conservation"),
        C("durees_detail", "Précisions sur les délais d'effacement", reference="RGPD art. 30.1.f"),
        C("mesures", "Mesures de sécurité", "referentiel_multiple", "RGPD art. 30.1.g", referentiel="mesures_securite"),
        C("mesures_detail", "Description des mesures techniques et organisationnelles", reference="RGPD art. 30.1.g"),
    ]},
    {"cible": "aipd", "intitule": "Analyse d'impact (AIPD)", "note": NOTE_BROUILLON, "champs": [
        C("traitement", "Fiche de traitement concernée", "lien", lien_type="fiche_traitement"),
        C("description", "Description systématique des opérations et des finalités", reference="RGPD art. 35.7.a"),
        C("necessite", "Évaluation de la nécessité et de la proportionnalité", reference="RGPD art. 35.7.b"),
        C("risques", "Évaluation des risques pour les droits et libertés", reference="RGPD art. 35.7.c"),
        C("mesures", "Mesures envisagées pour faire face aux risques", reference="RGPD art. 35.7.d"),
        C("conseil_dpo", "Conseil du délégué à la protection des données", reference="RGPD art. 35.2"),
        C("avis_personnes", "Avis des personnes concernées ou de leurs représentants", reference="RGPD art. 35.9"),
    ]},
    {"cible": "politique", "intitule": "Politique de confidentialité", "note": NOTE_PROPOSITION, "champs": [
        C("perimetre", "Périmètre (sites, services, publics)"),
        C("traitements", "Fiches de traitement couvertes", "lien", lien_type="fiche_traitement"),
        C("texte", "Texte de la politique", reference="RGPD art. 12 à 14"),
        C("date_effet", "Date d'entrée en vigueur", "date"),
    ]},
    {"cible": "mention", "intitule": "Mention d'information", "note": NOTE_PROPOSITION, "champs": [
        C("support", "Site ou support concerné", "texte_court"),
        C("traitements", "Fiches de traitement liées", "lien", lien_type="fiche_traitement"),
        C("texte", "Texte de la mention", reference="RGPD art. 13 et 14"),
    ]},
    {"cible": "demande", "intitule": "Demande d'exercice de droits", "note": NOTE_BROUILLON, "champs": [
        C("date_reception", "Date de réception", "date"),
        C("canal", "Canal de réception", "liste", options=["Courriel", "Courrier", "Formulaire", "Sur place", "Autre"],
          aide="Liste proposée, modifiable dans le modèle."),
        C("types_droits", "Droit(s) invoqué(s)", "referentiel_multiple", "RGPD art. 15 à 22", referentiel="types_droits"),
        C("reference_demandeur", "Référence du demandeur", "texte_court",
          aide="Minimisation : préférez une référence interne à l'identité complète."),
        C("verification_identite", "Vérification de l'identité, si nécessaire", reference="RGPD art. 12.6"),
        C("objet", "Objet de la demande"),
        C("services", "Service(s) concerné(s)", "referentiel_multiple", referentiel="services"),
        C("traitements", "Traitement(s) concerné(s)", "lien", lien_type="fiche_traitement"),
        C("date_accuse_reception", "Date d'accusé de réception (envoyé hors de l'outil)", "date"),
        C("echeance", "Échéance de réponse", "date", "RGPD art. 12.3",
          aide="Saisie manuelle : l'outil ne calcule pas le délai."),
        C("date_reponse", "Date de réponse", "date"),
        C("reponse", "Résumé de la réponse apportée"),
    ]},
    {"cible": "violation", "intitule": "Violation de données", "note": NOTE_BROUILLON, "champs": [
        C("date_survenue", "Date de survenue (si connue)", "date"),
        C("date_connaissance", "Date de prise de connaissance", "date", "RGPD art. 33.1"),
        C("heure_connaissance", "Heure de prise de connaissance", "texte_court", "RGPD art. 33.1"),
        C("faits", "Description des faits", reference="RGPD art. 33.5"),
        C("nature", "Nature de la violation", reference="RGPD art. 33.3.a"),
        C("personnes", "Catégories de personnes concernées", "referentiel_multiple", "RGPD art. 33.3.a",
          referentiel="personnes_concernees"),
        C("nombre_personnes", "Nombre approximatif de personnes concernées", "texte_court", "RGPD art. 33.3.a"),
        C("donnees", "Catégories de données concernées", "referentiel_multiple", "RGPD art. 33.3.a",
          referentiel="categories_donnees"),
        C("nombre_enregistrements", "Nombre approximatif d'enregistrements concernés", "texte_court", "RGPD art. 33.3.a"),
        C("consequences", "Conséquences probables", reference="RGPD art. 33.3.c"),
        C("mesures", "Mesures prises ou envisagées", reference="RGPD art. 33.3.d"),
        C("traitements", "Traitement(s) concerné(s)", "lien", lien_type="fiche_traitement"),
        C("sous_traitants", "Sous-traitant(s) impliqué(s)", "referentiel_multiple", referentiel="sous_traitants"),
        C("decision_notification", "Décision de notification à la CNIL", "liste", "RGPD art. 33",
          options=["À décider", "Notifiée", "Non notifiée"]),
        C("date_notification", "Date de notification", "date", "RGPD art. 33"),
        C("justification_notification", "Justification de la décision", reference="RGPD art. 33.5"),
        C("decision_information", "Information des personnes concernées", "liste", "RGPD art. 34",
          options=["À décider", "Informées", "Non informées"]),
        C("justification_information", "Justification", reference="RGPD art. 34"),
    ]},
    {"cible": "avis", "intitule": "Avis RGPD", "note": NOTE_PROPOSITION, "champs": [
        C("service_demandeur", "Service demandeur", "referentiel", referentiel="services"),
        C("demandeur", "Personne à l'origine de la sollicitation", "texte_court"),
        C("date_reception", "Date de réception", "date"),
        C("echeance", "Échéance souhaitée", "date"),
        C("thematiques", "Thématiques", "referentiel_multiple", referentiel="thematiques_avis"),
        C("question", "Question posée"),
        C("contexte", "Contexte"),
        C("traitements", "Traitement(s) concerné(s)", "lien", lien_type="fiche_traitement"),
        C("synthese", "Avis – synthèse"),
        C("analyse", "Avis – analyse"),
        C("recommandations", "Avis – recommandations opérationnelles"),
        C("informations_manquantes", "Informations complémentaires nécessaires"),
    ]},
    {"cible": "contrat", "intitule": "Contrat", "note": NOTE_PROPOSITION, "champs": [
        C("objet", "Objet du contrat"),
        C("parties", "Parties au contrat"),
        C("qualification", "Qualification des parties", "referentiel_multiple", "RGPD art. 4 et 26",
          referentiel="qualifications_parties"),
        C("sous_traitants", "Sous-traitant(s)", "referentiel_multiple", referentiel="sous_traitants"),
        C("traitements", "Traitement(s) concerné(s)", "lien", lien_type="fiche_traitement"),
        C("donnees", "Catégories de données", "referentiel_multiple", referentiel="categories_donnees"),
        C("transferts", "Transferts hors de l'Union européenne"),
        C("date_debut", "Date de début", "date"),
        C("date_fin", "Date de fin", "date"),
    ]},
    {"cible": "analyse_contrat", "intitule": "Analyse contractuelle", "note": NOTE_PROPOSITION, "champs": [
        C("version_analysee", "Version du contrat analysée", "texte_court"),
        C("synthese", "Synthèse de l'analyse (rédigée par l'analyste)"),
    ]},
    {"cible": "redaction_contrat", "intitule": "Rédaction de clauses", "note": NOTE_PROPOSITION, "champs": [
        C("contexte", "Contexte contractuel"),
    ]},
    {"cible": "clause", "intitule": "Clause type", "note": NOTE_PROPOSITION, "champs": [
        C("theme", "Thème", "texte_court"),
        C("texte", "Texte de la clause"),
        C("contexte_usage", "Contexte d'usage"),
        C("references", "Références juridiques"),
    ]},
    {"cible": "campagne_sensibilisation", "intitule": "Campagne de sensibilisation", "note": NOTE_PROPOSITION, "champs": [
        C("objectifs", "Objectifs pédagogiques"),
        C("publics", "Publics cibles", "referentiel_multiple", referentiel="publics_sensibilisation"),
        C("thematiques", "Thématiques", "referentiel_multiple", referentiel="thematiques_sensibilisation"),
        C("messages", "Messages essentiels à transmettre"),
        C("date_debut", "Début", "date"),
        C("date_fin", "Fin", "date"),
    ]},
    {"cible": "contenu_sensibilisation", "intitule": "Contenu de sensibilisation", "note": NOTE_PROPOSITION, "champs": [
        C("format", "Format", "referentiel", referentiel="formats_sensibilisation"),
        C("public", "Public cible", "referentiel", referentiel="publics_sensibilisation"),
        C("canal", "Canal de diffusion", "texte_court"),
        C("ton", "Ton", "texte_court"),
        C("niveau", "Niveau de technicité", "liste", options=["Grand public", "Intermédiaire", "Expert"]),
        C("texte", "Contenu rédigé"),
        C("date_diffusion", "Diffusion prévue le", "date"),
    ]},
    {"cible": "questionnaire", "intitule": "Questionnaire", "note": NOTE_PROPOSITION, "champs": [
        C("objet", "Objet du questionnaire"),
    ]},
    {"cible": "campagne_audit", "intitule": "Campagne d'audit", "note": NOTE_PROPOSITION, "champs": [
        C("questionnaire", "Questionnaire utilisé", "lien", lien_type="questionnaire"),
        C("services", "Services interrogés", "referentiel_multiple", referentiel="services"),
        C("date_ouverture", "Date d'ouverture", "date"),
        C("date_cloture", "Date de clôture", "date"),
    ]},
]
