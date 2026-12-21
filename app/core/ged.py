"""Opérations de la GED partagées entre modules (dépôt de fichier, archivage d'un document produit)."""
from __future__ import annotations

from sqlalchemy.orm import Session

from app.config import parametres
from app.core import fichiers
from app.core import services as sv
from app.models import Document, EntreeReferentiel, Utilisateur, VersionDocument


def ajouter_version(db: Session, doc: Document, u: Utilisateur, nom_original: str, contenu: bytes,
                    commentaire: str | None = None) -> VersionDocument:
    ext, mime = fichiers.controler(nom_original, contenu)
    nom_stocke, empreinte = fichiers.stocker(contenu, ext)
    texte = fichiers.extraire_texte(ext, contenu)
    numero = (max((v.numero for v in doc.versions), default=0)) + 1
    v = VersionDocument(document_id=doc.id, numero=numero, nom_original=nom_original[:300], nom_stocke=nom_stocke,
                        type_mime=mime, taille_octets=len(contenu), sha256=empreinte,
                        texte_indexe=texte is not None, texte_extrait=texte, commentaire=commentaire, cree_par=u.id)
    db.add(v)
    doc.version_en_vigueur = numero
    doc.revision += 1
    db.flush()
    db.refresh(doc)
    sv.journaliser(db, "nouvelle_version", u.id, "document", doc.id, detail=f"Version {numero} : {nom_original[:120]}")
    indexer_document(db, doc)
    return v


def indexer_document(db: Session, doc: Document) -> None:
    if doc.archive:
        sv.desindexer(db, "document", doc.id)
        return
    vigueur = next((v for v in doc.versions if v.numero == doc.version_en_vigueur), None)
    morceaux = [doc.source or "", " ".join(doc.mots_cles or []), doc.auteur or ""]
    for s in doc.structure or []:
        morceaux.append(f"{s.get('numero') or ''} {s.get('titre') or ''} {s.get('texte') or ''}")
    if vigueur and vigueur.texte_extrait:
        morceaux.append(vigueur.texte_extrait)
    sv.indexer(db, "document", doc.id, f"{doc.titre} {doc.id}", "\n".join(morceaux))


def categorie_par_libelle(db: Session, libelle: str) -> str | None:
    e = db.query(EntreeReferentiel).filter_by(referentiel="categories_ged", libelle=libelle).first()
    return e.id if e else None


def archiver_produit(db: Session, u: Utilisateur, titre: str, nom_fichier: str, contenu: bytes,
                     enregistrement_id: str, categorie_libelle: str | None = None,
                     confidentialite: str = "interne") -> Document:
    """Range dans la GED un document produit par l'application (rapport validé, dossier…)."""
    doc = Document(id=sv.nouvel_id(db, "doc"), titre=titre[:300], origine="produit_application",
                   categorie_id=categorie_par_libelle(db, categorie_libelle) if categorie_libelle else None,
                   auteur=u.nom_affiche, responsable_id=u.id, enregistrement_id=enregistrement_id,
                   confidentialite=confidentialite, donnees_fictives=parametres.donnees_fictives,
                   cree_par=u.id, modifie_par=u.id)
    db.add(doc)
    db.flush()
    sv.journaliser(db, "creation", u.id, "document", doc.id, detail=f"Produit par l'application depuis {enregistrement_id}")
    ajouter_version(db, doc, u, nom_fichier, contenu, "Généré par l'application")
    sv.lier(db, "document", doc.id, *_type_de(db, enregistrement_id), u.id)
    return doc


def _type_de(db: Session, objet_id: str) -> tuple[str, str]:
    if objet_id.startswith("rap-"):
        return "rapport", objet_id
    from app.models import Enregistrement
    o = db.get(Enregistrement, objet_id)
    return (o.type if o else "inconnu"), objet_id
