"""Modèle de données (tables SQLite).

Les informations métier issues des modèles de champs sont stockées en JSON
(colonne ``champs``), chaque champ suivant la structure ``Champ`` documentée dans
docs/structures-json.md : {valeur, statut, justification, sources, origine}.
"""
from __future__ import annotations

from datetime import date, datetime

from sqlalchemy import (JSON, Boolean, Date, DateTime, Float, ForeignKey, Integer,
                        String, Text, UniqueConstraint)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db import Base


def maintenant() -> datetime:
    return datetime.now().replace(microsecond=0)


class Sequence(Base):
    """Compteur par préfixe pour des identifiants lisibles (ft-0001, tch-0042…)."""
    __tablename__ = "sequences"
    prefixe: Mapped[str] = mapped_column(String(20), primary_key=True)
    valeur: Mapped[int] = mapped_column(Integer, default=0)


class Utilisateur(Base):
    __tablename__ = "utilisateurs"
    id: Mapped[str] = mapped_column(String(20), primary_key=True)
    identifiant: Mapped[str] = mapped_column(String(80), unique=True)
    nom_affiche: Mapped[str] = mapped_column(String(120))
    role: Mapped[str] = mapped_column(String(20))  # admin | membre | contributeur | lecteur
    service_id: Mapped[str | None] = mapped_column(String(20), nullable=True)
    mot_de_passe: Mapped[str] = mapped_column(String(255))
    actif: Mapped[bool] = mapped_column(Boolean, default=True)
    cree_le: Mapped[datetime] = mapped_column(DateTime, default=maintenant)
    derniere_connexion: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)


class Referentiel(Base):
    """Définition d'un référentiel (services, finalités, statuts de tâches…)."""
    __tablename__ = "referentiels"
    code: Mapped[str] = mapped_column(String(60), primary_key=True)
    libelle: Mapped[str] = mapped_column(String(160))
    description: Mapped[str | None] = mapped_column(Text, nullable=True)
    groupe: Mapped[str] = mapped_column(String(40), default="metier")  # metier | parametrage
    attributs: Mapped[list] = mapped_column(JSON, default=list)  # [{cle, libelle, type, options}]
    systeme: Mapped[bool] = mapped_column(Boolean, default=False)
    entrees: Mapped[list["EntreeReferentiel"]] = relationship(back_populates="referentiel_obj",
                                                              order_by="EntreeReferentiel.ordre")


class EntreeReferentiel(Base):
    __tablename__ = "entrees_referentiel"
    id: Mapped[str] = mapped_column(String(30), primary_key=True)
    referentiel: Mapped[str] = mapped_column(ForeignKey("referentiels.code"))
    libelle: Mapped[str] = mapped_column(String(300))
    description: Mapped[str | None] = mapped_column(Text, nullable=True)
    attributs: Mapped[dict] = mapped_column(JSON, default=dict)
    source: Mapped[dict | None] = mapped_column(JSON, nullable=True)  # {titre, url, reference, consulte_le}
    etat: Mapped[str] = mapped_column(String(20), default="valide")  # brouillon_a_valider | valide
    actif: Mapped[bool] = mapped_column(Boolean, default=True)
    ordre: Mapped[int] = mapped_column(Integer, default=0)
    referentiel_obj: Mapped[Referentiel] = relationship(back_populates="entrees")


class ModeleChamps(Base):
    """Modèle de formulaire : liste des champs métier d'un type d'élément."""
    __tablename__ = "modeles_champs"
    id: Mapped[str] = mapped_column(String(40), primary_key=True)
    cible: Mapped[str] = mapped_column(String(40), unique=True)
    intitule: Mapped[str] = mapped_column(String(200))
    etat: Mapped[str] = mapped_column(String(30), default="brouillon_a_valider")
    version: Mapped[int] = mapped_column(Integer, default=1)
    champs: Mapped[list] = mapped_column(JSON, default=list)
    note: Mapped[str | None] = mapped_column(Text, nullable=True)
    modifie_le: Mapped[datetime] = mapped_column(DateTime, default=maintenant)


class Enregistrement(Base):
    """Élément métier générique : fiche de traitement, AIPD, demande, avis, contrat…"""
    __tablename__ = "enregistrements"
    id: Mapped[str] = mapped_column(String(30), primary_key=True)
    type: Mapped[str] = mapped_column(String(40), index=True)
    intitule: Mapped[str] = mapped_column(String(300))
    champs: Mapped[dict] = mapped_column(JSON, default=dict)
    extra: Mapped[dict] = mapped_column(JSON, default=dict)  # lignes de tableau, questions, attendus…
    modele_version: Mapped[int | None] = mapped_column(Integer, nullable=True)
    statut_id: Mapped[str | None] = mapped_column(String(30), nullable=True)
    parent_id: Mapped[str | None] = mapped_column(ForeignKey("enregistrements.id"), nullable=True, index=True)
    responsable_id: Mapped[str | None] = mapped_column(String(20), nullable=True)
    confidentialite: Mapped[str] = mapped_column(String(20), default="interne")
    acces_ids: Mapped[list] = mapped_column(JSON, default=list)  # personnes autorisées si confidentiel
    etat_validation: Mapped[str] = mapped_column(String(20), default="brouillon")
    valide_par: Mapped[str | None] = mapped_column(String(20), nullable=True)
    valide_le: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)
    version: Mapped[int] = mapped_column(Integer, default=1)
    revision: Mapped[int] = mapped_column(Integer, default=1)  # contrôle des modifications simultanées
    archive: Mapped[bool] = mapped_column(Boolean, default=False)
    donnees_fictives: Mapped[bool] = mapped_column(Boolean, default=True)
    cree_le: Mapped[datetime] = mapped_column(DateTime, default=maintenant)
    cree_par: Mapped[str | None] = mapped_column(String(20), nullable=True)
    modifie_le: Mapped[datetime] = mapped_column(DateTime, default=maintenant)
    modifie_par: Mapped[str | None] = mapped_column(String(20), nullable=True)


class VersionEnregistrement(Base):
    """Instantané figé d'un élément à un numéro de version (comparaison, export)."""
    __tablename__ = "versions_enregistrement"
    __table_args__ = (UniqueConstraint("enregistrement_id", "numero"),)
    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    enregistrement_id: Mapped[str] = mapped_column(ForeignKey("enregistrements.id"), index=True)
    numero: Mapped[int] = mapped_column(Integer)
    instantane: Mapped[dict] = mapped_column(JSON)
    commentaire: Mapped[str | None] = mapped_column(Text, nullable=True)
    cree_le: Mapped[datetime] = mapped_column(DateTime, default=maintenant)
    cree_par: Mapped[str | None] = mapped_column(String(20), nullable=True)


class Document(Base):
    """Document de la GED (produit dans l'application ou importé)."""
    __tablename__ = "documents"
    id: Mapped[str] = mapped_column(String(30), primary_key=True)
    titre: Mapped[str] = mapped_column(String(300))
    origine: Mapped[str] = mapped_column(String(30), default="importe")  # importe | produit_application
    source_pour_agents: Mapped[bool] = mapped_column(Boolean, default=False)
    categorie_id: Mapped[str | None] = mapped_column(String(30), nullable=True)
    nature_id: Mapped[str | None] = mapped_column(String(30), nullable=True)
    service_ids: Mapped[list] = mapped_column(JSON, default=list)
    annee: Mapped[int | None] = mapped_column(Integer, nullable=True)
    auteur: Mapped[str | None] = mapped_column(String(200), nullable=True)
    responsable_id: Mapped[str | None] = mapped_column(String(20), nullable=True)
    source: Mapped[str | None] = mapped_column(Text, nullable=True)
    source_url: Mapped[str | None] = mapped_column(String(500), nullable=True)
    mots_cles: Mapped[list] = mapped_column(JSON, default=list)
    statut_validation_id: Mapped[str | None] = mapped_column(String(30), nullable=True)
    prochaine_revision: Mapped[date | None] = mapped_column(Date, nullable=True)
    confidentialite: Mapped[str] = mapped_column(String(20), default="interne")
    acces_ids: Mapped[list] = mapped_column(JSON, default=list)
    contient_donnees_personnelles: Mapped[bool] = mapped_column(Boolean, default=False)
    version_en_vigueur: Mapped[int | None] = mapped_column(Integer, nullable=True)
    structure: Mapped[list | None] = mapped_column(JSON, nullable=True)  # subdivisions d'un texte réglementaire
    enregistrement_id: Mapped[str | None] = mapped_column(String(30), nullable=True)  # si produit par l'application
    archive: Mapped[bool] = mapped_column(Boolean, default=False)
    donnees_fictives: Mapped[bool] = mapped_column(Boolean, default=True)
    revision: Mapped[int] = mapped_column(Integer, default=1)
    cree_le: Mapped[datetime] = mapped_column(DateTime, default=maintenant)
    cree_par: Mapped[str | None] = mapped_column(String(20), nullable=True)
    modifie_le: Mapped[datetime] = mapped_column(DateTime, default=maintenant)
    modifie_par: Mapped[str | None] = mapped_column(String(20), nullable=True)
    versions: Mapped[list["VersionDocument"]] = relationship(order_by="VersionDocument.numero",
                                                             back_populates="document")


class VersionDocument(Base):
    __tablename__ = "versions_document"
    __table_args__ = (UniqueConstraint("document_id", "numero"),)
    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    document_id: Mapped[str] = mapped_column(ForeignKey("documents.id"), index=True)
    numero: Mapped[int] = mapped_column(Integer)
    nom_original: Mapped[str] = mapped_column(String(300))
    nom_stocke: Mapped[str] = mapped_column(String(100))
    type_mime: Mapped[str] = mapped_column(String(120))
    taille_octets: Mapped[int] = mapped_column(Integer)
    sha256: Mapped[str] = mapped_column(String(64))
    texte_indexe: Mapped[bool] = mapped_column(Boolean, default=False)
    texte_extrait: Mapped[str | None] = mapped_column(Text, nullable=True)
    commentaire: Mapped[str | None] = mapped_column(Text, nullable=True)
    cree_le: Mapped[datetime] = mapped_column(DateTime, default=maintenant)
    cree_par: Mapped[str | None] = mapped_column(String(20), nullable=True)
    document: Mapped[Document] = relationship(back_populates="versions")


class Projet(Base):
    __tablename__ = "projets"
    id: Mapped[str] = mapped_column(String(20), primary_key=True)
    intitule: Mapped[str] = mapped_column(String(300))
    description: Mapped[str | None] = mapped_column(Text, nullable=True)
    objectifs: Mapped[str | None] = mapped_column(Text, nullable=True)
    responsable_id: Mapped[str | None] = mapped_column(String(20), nullable=True)
    participant_ids: Mapped[list] = mapped_column(JSON, default=list)
    date_debut: Mapped[date | None] = mapped_column(Date, nullable=True)
    date_fin: Mapped[date | None] = mapped_column(Date, nullable=True)
    statut_id: Mapped[str | None] = mapped_column(String(30), nullable=True)
    jalons: Mapped[list] = mapped_column(JSON, default=list)  # [{date, libelle}]
    confidentialite: Mapped[str] = mapped_column(String(20), default="interne")
    archive: Mapped[bool] = mapped_column(Boolean, default=False)
    donnees_fictives: Mapped[bool] = mapped_column(Boolean, default=True)
    revision: Mapped[int] = mapped_column(Integer, default=1)
    cree_le: Mapped[datetime] = mapped_column(DateTime, default=maintenant)
    cree_par: Mapped[str | None] = mapped_column(String(20), nullable=True)
    modifie_le: Mapped[datetime] = mapped_column(DateTime, default=maintenant)


class Tache(Base):
    __tablename__ = "taches"
    id: Mapped[str] = mapped_column(String(20), primary_key=True)
    intitule: Mapped[str] = mapped_column(String(300))
    description: Mapped[str | None] = mapped_column(Text, nullable=True)
    projet_id: Mapped[str | None] = mapped_column(ForeignKey("projets.id"), nullable=True, index=True)
    responsable_id: Mapped[str | None] = mapped_column(String(20), nullable=True)
    participant_ids: Mapped[list] = mapped_column(JSON, default=list)
    categorie_id: Mapped[str | None] = mapped_column(String(30), nullable=True)
    etiquettes: Mapped[list] = mapped_column(JSON, default=list)
    statut_id: Mapped[str | None] = mapped_column(String(30), nullable=True)
    priorite_id: Mapped[str | None] = mapped_column(String(30), nullable=True)
    date_debut: Mapped[date | None] = mapped_column(Date, nullable=True)
    echeance: Mapped[date | None] = mapped_column(Date, nullable=True)
    date_realisation: Mapped[date | None] = mapped_column(Date, nullable=True)
    temps_estime_h: Mapped[float | None] = mapped_column(Float, nullable=True)
    temps_passe_h: Mapped[float | None] = mapped_column(Float, nullable=True)
    checklist: Mapped[list] = mapped_column(JSON, default=list)  # [{libelle, fait}]
    dependances: Mapped[list] = mapped_column(JSON, default=list)  # [id de tâche prérequise]
    jalon: Mapped[bool] = mapped_column(Boolean, default=False)
    ordre: Mapped[int] = mapped_column(Integer, default=0)
    confidentialite: Mapped[str] = mapped_column(String(20), default="interne")
    archive: Mapped[bool] = mapped_column(Boolean, default=False)
    donnees_fictives: Mapped[bool] = mapped_column(Boolean, default=True)
    revision: Mapped[int] = mapped_column(Integer, default=1)
    cree_le: Mapped[datetime] = mapped_column(DateTime, default=maintenant)
    cree_par: Mapped[str | None] = mapped_column(String(20), nullable=True)
    modifie_le: Mapped[datetime] = mapped_column(DateTime, default=maintenant)


class Lien(Base):
    """Lien unique entre deux objets, lu des deux côtés."""
    __tablename__ = "liens"
    __table_args__ = (UniqueConstraint("source_type", "source_id", "cible_type", "cible_id"),)
    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    source_type: Mapped[str] = mapped_column(String(40))
    source_id: Mapped[str] = mapped_column(String(30), index=True)
    cible_type: Mapped[str] = mapped_column(String(40))
    cible_id: Mapped[str] = mapped_column(String(30), index=True)
    cree_le: Mapped[datetime] = mapped_column(DateTime, default=maintenant)
    cree_par: Mapped[str | None] = mapped_column(String(20), nullable=True)


class Commentaire(Base):
    __tablename__ = "commentaires"
    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    objet_type: Mapped[str] = mapped_column(String(40))
    objet_id: Mapped[str] = mapped_column(String(30), index=True)
    auteur_id: Mapped[str | None] = mapped_column(String(20), nullable=True)
    texte: Mapped[str] = mapped_column(Text)
    cree_le: Mapped[datetime] = mapped_column(DateTime, default=maintenant)


class Evenement(Base):
    """Historique : modifications, connexions, exports, téléchargements."""
    __tablename__ = "evenements"
    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    objet_type: Mapped[str | None] = mapped_column(String(40), nullable=True, index=True)
    objet_id: Mapped[str | None] = mapped_column(String(30), nullable=True, index=True)
    action: Mapped[str] = mapped_column(String(40))
    changements: Mapped[list] = mapped_column(JSON, default=list)  # [{champ, avant, apres}]
    detail: Mapped[str | None] = mapped_column(Text, nullable=True)
    par: Mapped[str | None] = mapped_column(String(20), nullable=True)
    le: Mapped[datetime] = mapped_column(DateTime, default=maintenant, index=True)


class Proposition(Base):
    """Réservé aux futurs agents IA : rien n'écrit ici en phase 1."""
    __tablename__ = "propositions_agents"
    id: Mapped[str] = mapped_column(String(20), primary_key=True)
    agent: Mapped[str | None] = mapped_column(String(80), nullable=True)
    cible_type: Mapped[str] = mapped_column(String(40))
    cible_id: Mapped[str] = mapped_column(String(30))
    cible_champ: Mapped[str | None] = mapped_column(String(80), nullable=True)
    valeur_proposee: Mapped[dict | None] = mapped_column(JSON, nullable=True)
    sources: Mapped[list] = mapped_column(JSON, default=list)
    statut: Mapped[str] = mapped_column(String(30), default="en_attente_validation")
    decision_par: Mapped[str | None] = mapped_column(String(20), nullable=True)
    decision_le: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)
    decision_motif: Mapped[str | None] = mapped_column(Text, nullable=True)
    cree_le: Mapped[datetime] = mapped_column(DateTime, default=maintenant)


class QuestionAgent(Base):
    """Carnet de questions et de cas d'usage pour les futurs agents IA : l'outil n'y répond pas."""
    __tablename__ = "questions_agents"
    id: Mapped[str] = mapped_column(String(20), primary_key=True)
    texte: Mapped[str] = mapped_column(Text)
    agent: Mapped[str | None] = mapped_column(String(80), nullable=True)
    module: Mapped[str | None] = mapped_column(String(80), nullable=True)
    documents: Mapped[str | None] = mapped_column(Text, nullable=True)
    statut: Mapped[str] = mapped_column(String(20), default="a_etudier")
    note: Mapped[str | None] = mapped_column(Text, nullable=True)
    auteur: Mapped[str | None] = mapped_column(String(20), nullable=True)
    cree_le: Mapped[datetime] = mapped_column(DateTime, default=maintenant)
    modifie_le: Mapped[datetime] = mapped_column(DateTime, default=maintenant)
    modifie_par: Mapped[str | None] = mapped_column(String(20), nullable=True)


class FiltreEnregistre(Base):
    __tablename__ = "filtres_enregistres"
    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    utilisateur_id: Mapped[str] = mapped_column(String(20))
    page: Mapped[str] = mapped_column(String(80))
    nom: Mapped[str] = mapped_column(String(120))
    requete: Mapped[str] = mapped_column(Text)


class RapportActivite(Base):
    """Rapport d'activité du DPO : brouillon modifiable, puis version validée et figée."""
    __tablename__ = "rapports_activite"
    id: Mapped[str] = mapped_column(String(20), primary_key=True)
    intitule: Mapped[str] = mapped_column(String(300))
    periode_debut: Mapped[date] = mapped_column(Date)
    periode_fin: Mapped[date] = mapped_column(Date)
    niveau: Mapped[str] = mapped_column(String(20), default="agrege")  # agrege | detaille
    plan: Mapped[list] = mapped_column(JSON, default=list)  # [{id, niveau, titre, texte, bloc, categorie}]
    activites_exclues: Mapped[list] = mapped_column(JSON, default=list)  # clés d'activités retirées
    indicateurs: Mapped[list] = mapped_column(JSON, default=list)  # identifiants d'indicateurs retenus
    etat: Mapped[str] = mapped_column(String(20), default="brouillon")  # brouillon | valide
    instantane: Mapped[dict | None] = mapped_column(JSON, nullable=True)  # contenu figé à la validation
    document_id: Mapped[str | None] = mapped_column(String(30), nullable=True)  # archive GED
    valide_par: Mapped[str | None] = mapped_column(String(20), nullable=True)
    valide_le: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)
    confidentialite: Mapped[str] = mapped_column(String(20), default="interne")
    acces_ids: Mapped[list] = mapped_column(JSON, default=list)
    responsable_id: Mapped[str | None] = mapped_column(String(20), nullable=True)
    donnees_fictives: Mapped[bool] = mapped_column(Boolean, default=True)
    revision: Mapped[int] = mapped_column(Integer, default=1)
    cree_le: Mapped[datetime] = mapped_column(DateTime, default=maintenant)
    cree_par: Mapped[str | None] = mapped_column(String(20), nullable=True)
    modifie_le: Mapped[datetime] = mapped_column(DateTime, default=maintenant)


class ActiviteManuelle(Base):
    """Activité saisie à la main (réunion, échange, formation…) qui n'existe dans aucun module."""
    __tablename__ = "activites_manuelles"
    id: Mapped[str] = mapped_column(String(20), primary_key=True)
    date: Mapped[date] = mapped_column(Date)
    libelle: Mapped[str] = mapped_column(String(300))
    categorie: Mapped[str] = mapped_column(String(40))
    description: Mapped[str | None] = mapped_column(Text, nullable=True)
    duree_h: Mapped[float | None] = mapped_column(Float, nullable=True)
    objet_type: Mapped[str | None] = mapped_column(String(40), nullable=True)  # élément déjà suivi, s'il existe
    objet_id: Mapped[str | None] = mapped_column(String(30), nullable=True)
    confidentialite: Mapped[str] = mapped_column(String(20), default="interne")
    cree_le: Mapped[datetime] = mapped_column(DateTime, default=maintenant)
    cree_par: Mapped[str | None] = mapped_column(String(20), nullable=True)


class ParametreEtablissement(Base):
    """Information commune à l'établissement (responsable du traitement, DPO…), saisie dans l'interface."""
    __tablename__ = "parametres_etablissement"
    cle: Mapped[str] = mapped_column(String(40), primary_key=True)
    valeur: Mapped[str | None] = mapped_column(Text, nullable=True)
    modifie_le: Mapped[datetime] = mapped_column(DateTime, default=maintenant)
    modifie_par: Mapped[str | None] = mapped_column(String(20), nullable=True)
