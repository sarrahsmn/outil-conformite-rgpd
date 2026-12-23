"""GED : dépôt de documents, métadonnées, versions, téléchargement contrôlé, structure des textes."""
from __future__ import annotations

from datetime import date

from fastapi import APIRouter, Depends, HTTPException, Request, UploadFile
from fastapi.responses import FileResponse, RedirectResponse
from sqlalchemy import String, cast
from sqlalchemy.orm import Session

from app.config import parametres
from app.core import fichiers
from app.core import services as sv
from app.core.ged import ajouter_version, indexer_document
from app.core.securite import (exiger_ecriture, exiger_visible, filtre_visibilite, peut_ecrire_metier, peut_voir,
                               utilisateur_courant)
from app.db import get_db
from app.models import Document, Utilisateur, VersionDocument, maintenant
from app.web.commun import lire_date, rendu
from app.web.elements import libelle_type

router = APIRouter()


def charger(db: Session, u: Utilisateur, id_: str) -> Document:
    d = db.get(Document, id_)
    exiger_visible(u, d)
    return d


@router.get("/documents")
def liste(request: Request, q: str = "", categorie: str = "", nature: str = "", service: str = "", annee: str = "",
          origine: str = "", agents: str = "", archives: int = 0, a_reviser: int = 0,
          db: Session = Depends(get_db), u: Utilisateur = Depends(utilisateur_courant)):
    req = filtre_visibilite(db.query(Document).filter_by(archive=bool(archives)), Document, u)
    if categorie:
        req = req.filter(Document.categorie_id == categorie)
    if nature:
        req = req.filter(Document.nature_id == nature)
    if service:
        req = req.filter(cast(Document.service_ids, String).like(f'%"{service}"%'))
    if annee.isdigit():
        req = req.filter(Document.annee == int(annee))
    if origine:
        req = req.filter(Document.origine == origine)
    if agents == "1":
        req = req.filter(Document.source_pour_agents.is_(True))
    if a_reviser:
        req = req.filter(Document.prochaine_revision <= date.today())
    if q:
        ids = [r["objet_id"] for r in sv.rechercher(db, q) if r["objet_type"] == "document"]
        req = req.filter(Document.id.in_(ids or ["-"]))
    docs = req.order_by(Document.modifie_le.desc()).all()
    nb_a_reviser = filtre_visibilite(db.query(Document).filter_by(archive=False), Document, u).filter(
        Document.prochaine_revision <= date.today()).count()
    return rendu(request, "ged/liste.html", {"nb_a_reviser": nb_a_reviser,
        "rubrique": "documents", "docs": docs, "f": request.query_params, "peut_ecrire": peut_ecrire_metier(u),
        "categories": sv.entrees(db, "categories_ged"), "natures": sv.entrees(db, "natures_document"),
        "services": sv.entrees(db, "services"), "lib": lambda i: sv.libelle_entree(db, i)})


def _contexte_formulaire(db: Session) -> dict:
    return {"categories": sv.entrees(db, "categories_ged"), "natures": sv.entrees(db, "natures_document"),
            "services": sv.entrees(db, "services"), "statuts": sv.entrees(db, "statuts_validation"),
            "utilisateurs": db.query(Utilisateur).filter_by(actif=True).order_by(Utilisateur.nom_affiche).all(),
            "formats": ", ".join(sorted(fichiers.TYPES_AUTORISES)), "max_mo": parametres.max_upload_octets // 1048576}


@router.get("/documents/nouveau")
def formulaire(request: Request, db: Session = Depends(get_db), u: Utilisateur = Depends(utilisateur_courant)):
    exiger_ecriture(u)
    return rendu(request, "ged/formulaire.html", {"rubrique": "documents", "doc": None, **_contexte_formulaire(db)})


def _lire_meta(form, doc: Document) -> None:
    doc.titre = (form.get("titre") or doc.titre or "").strip()[:300]
    if not doc.titre:
        raise HTTPException(400, "Le titre est obligatoire.")
    doc.categorie_id = form.get("categorie_id") or None
    doc.nature_id = form.get("nature_id") or None
    doc.service_ids = [s for s in form.getlist("service_ids") if s]
    a = (form.get("annee") or "").strip()
    doc.annee = int(a) if a.isdigit() else None
    doc.auteur = (form.get("auteur") or "").strip() or None
    doc.responsable_id = form.get("responsable_id") or None
    doc.source = (form.get("source") or "").strip() or None
    url = (form.get("source_url") or "").strip()
    if url and not url.startswith(("https://", "http://")):
        raise HTTPException(400, "L'URL source doit commencer par https:// ou http://.")
    doc.source_url = url or None
    doc.mots_cles = [m.strip() for m in (form.get("mots_cles") or "").split(",") if m.strip()]
    doc.statut_validation_id = form.get("statut_validation_id") or None
    doc.prochaine_revision = lire_date(form.get("prochaine_revision"))
    doc.confidentialite = "confidentiel" if form.get("confidentialite") == "confidentiel" else "interne"
    doc.acces_ids = [i for i in form.getlist("acces_ids") if i]
    doc.contient_donnees_personnelles = bool(form.get("contient_donnees_personnelles"))
    doc.source_pour_agents = bool(form.get("source_pour_agents"))


@router.post("/documents/nouveau")
async def creer(request: Request, db: Session = Depends(get_db), u: Utilisateur = Depends(utilisateur_courant)):
    exiger_ecriture(u)
    form = await request.form()
    fichier = form.get("fichier")
    doc = Document(id=sv.nouvel_id(db, "doc"), titre="", origine="importe", cree_par=u.id, modifie_par=u.id,
                   donnees_fictives=parametres.donnees_fictives)
    _lire_meta(form, doc)
    if doc.contient_donnees_personnelles and parametres.donnees_fictives:
        raise HTTPException(400, "Prototype : n'importez aucun document contenant des données personnelles réelles.")
    db.add(doc)
    db.flush()
    sv.journaliser(db, "creation", u.id, "document", doc.id)
    if isinstance(fichier, UploadFile) or hasattr(fichier, "read"):
        contenu = await fichier.read()
        if contenu:
            ajouter_version(db, doc, u, fichier.filename or "fichier", contenu, (form.get("commentaire") or "").strip() or None)
    indexer_document(db, doc)
    db.commit()
    return RedirectResponse(f"/documents/{doc.id}", status_code=303)


@router.get("/documents/{id_}")
def fiche(request: Request, id_: str, db: Session = Depends(get_db), u: Utilisateur = Depends(utilisateur_courant)):
    doc = charger(db, u, id_)
    liens = []
    for lt, lid in sv.liens_de(db, "document", id_):
        o = sv.charger_objet(db, lt, lid)
        if o is None or peut_voir(u, o):
            liens.append({"type": lt, "id": lid, "titre": sv.titre_objet(o), "url": sv.url_objet(lt, lid, o),
                          "libelle_type": libelle_type(lt)})
    return rendu(request, "ged/fiche.html", {
        "rubrique": "documents", "doc": doc, "liens": liens, "peut_ecrire": peut_ecrire_metier(u),
        "lib": lambda i: sv.libelle_entree(db, i), "nom": lambda i: sv.nom_utilisateur(db, i),
        "historique": sv.historique(db, "document", id_), "commentaires": sv.commentaires(db, "document", id_),
        "formats": ", ".join(sorted(fichiers.TYPES_AUTORISES))})


@router.get("/documents/{id_}/modifier")
def formulaire_modif(request: Request, id_: str, db: Session = Depends(get_db), u: Utilisateur = Depends(utilisateur_courant)):
    exiger_ecriture(u)
    doc = charger(db, u, id_)
    return rendu(request, "ged/formulaire.html", {"rubrique": "documents", "doc": doc, **_contexte_formulaire(db)})


@router.post("/documents/{id_}/modifier")
async def modifier(request: Request, id_: str, db: Session = Depends(get_db), u: Utilisateur = Depends(utilisateur_courant)):
    exiger_ecriture(u)
    doc = charger(db, u, id_)
    form = await request.form()
    if str(doc.revision) != (form.get("revision") or str(doc.revision)):
        raise HTTPException(409, "Ce document a été modifié par quelqu'un d'autre. Rechargez la page.")
    avant = {c: getattr(doc, c) for c in ("titre", "categorie_id", "nature_id", "service_ids", "annee", "auteur", "responsable_id",
                                          "source", "source_url", "mots_cles", "statut_validation_id", "confidentialite",
                                          "acces_ids", "contient_donnees_personnelles", "source_pour_agents")}
    avant["prochaine_revision"] = str(doc.prochaine_revision)
    _lire_meta(form, doc)
    apres = {c: getattr(doc, c) for c in avant if c != "prochaine_revision"}
    apres["prochaine_revision"] = str(doc.prochaine_revision)
    diff = sv.differences(avant, apres)
    if diff:
        doc.revision += 1
        doc.modifie_le, doc.modifie_par = maintenant(), u.id
        sv.journaliser(db, "modification", u.id, "document", doc.id, changements=diff)
        indexer_document(db, doc)
    db.commit()
    return RedirectResponse(f"/documents/{id_}", status_code=303)


@router.post("/documents/{id_}/versions")
async def nouvelle_version(request: Request, id_: str, db: Session = Depends(get_db), u: Utilisateur = Depends(utilisateur_courant)):
    exiger_ecriture(u)
    doc = charger(db, u, id_)
    if doc.archive:
        raise HTTPException(409, "Document archivé : restaurez-le avant d'ajouter une version.")
    form = await request.form()
    fichier = form.get("fichier")
    if fichier is None or not hasattr(fichier, "read"):
        raise HTTPException(400, "Aucun fichier reçu.")
    contenu = await fichier.read()
    ajouter_version(db, doc, u, fichier.filename or "fichier", contenu, (form.get("commentaire") or "").strip() or None)
    doc.modifie_le, doc.modifie_par = maintenant(), u.id
    db.commit()
    return RedirectResponse(f"/documents/{id_}", status_code=303)


@router.post("/documents/{id_}/vigueur/{numero}")
def definir_vigueur(id_: str, numero: int, db: Session = Depends(get_db), u: Utilisateur = Depends(utilisateur_courant)):
    exiger_ecriture(u)
    doc = charger(db, u, id_)
    if not any(v.numero == numero for v in doc.versions):
        raise HTTPException(404, "Version introuvable")
    doc.version_en_vigueur = numero
    doc.revision += 1
    sv.journaliser(db, "modification", u.id, "document", id_, detail=f"Version en vigueur : {numero}")
    indexer_document(db, doc)
    db.commit()
    return RedirectResponse(f"/documents/{id_}", status_code=303)


@router.get("/documents/{id_}/telecharger/{numero}")
def telecharger(id_: str, numero: int, db: Session = Depends(get_db), u: Utilisateur = Depends(utilisateur_courant)):
    doc = charger(db, u, id_)  # contrôle des droits avant tout accès au fichier
    v = db.query(VersionDocument).filter_by(document_id=id_, numero=numero).first()
    if v is None:
        raise HTTPException(404, "Version introuvable")
    chemin = fichiers.chemin_stocke(v.nom_stocke)
    sv.journaliser(db, "telechargement", u.id, "document", doc.id, detail=f"Version {numero}")
    db.commit()
    return FileResponse(chemin, media_type=v.type_mime, filename=fichiers.nom_telechargement(v.nom_original),
                        headers={"X-Content-Type-Options": "nosniff"})


@router.get("/documents/{id_}/texte/{numero}")
def texte_extrait(request: Request, id_: str, numero: int, db: Session = Depends(get_db), u: Utilisateur = Depends(utilisateur_courant)):
    doc = charger(db, u, id_)
    v = db.query(VersionDocument).filter_by(document_id=id_, numero=numero).first()
    if v is None:
        raise HTTPException(404, "Version introuvable")
    return rendu(request, "ged/texte.html", {"rubrique": "documents", "doc": doc, "v": v})


@router.get("/documents/{id_}/structure")
def structure(request: Request, id_: str, db: Session = Depends(get_db), u: Utilisateur = Depends(utilisateur_courant)):
    doc = charger(db, u, id_)
    return rendu(request, "ged/structure.html", {"rubrique": "documents", "doc": doc, "peut_ecrire": peut_ecrire_metier(u)})


@router.post("/documents/{id_}/structure")
async def enregistrer_structure(request: Request, id_: str, db: Session = Depends(get_db), u: Utilisateur = Depends(utilisateur_courant)):
    """Subdivisions d'un texte (titre, chapitre, article…) saisies à la main : aucun découpage automatique."""
    exiger_ecriture(u)
    doc = charger(db, u, id_)
    form = await request.form()
    lignes = []
    for i in range(int(form.get("nb_lignes") or 0)):
        if form.get(f"l{i}__supprimer"):
            continue
        l = {k: (form.get(f"l{i}__{k}") or "").strip() or None for k in ("niveau", "numero", "titre", "texte", "localisation")}
        if any(l.values()):
            lignes.append(l)
    avant = doc.structure
    doc.structure = lignes
    doc.revision += 1
    sv.journaliser(db, "modification", u.id, "document", id_, changements=sv.differences({"structure": avant}, {"structure": lignes}))
    indexer_document(db, doc)
    db.commit()
    return RedirectResponse(f"/documents/{id_}/structure", status_code=303)


@router.post("/documents/{id_}/archiver")
def archiver(id_: str, db: Session = Depends(get_db), u: Utilisateur = Depends(utilisateur_courant)):
    exiger_ecriture(u)
    doc = charger(db, u, id_)
    doc.archive = True
    doc.revision += 1
    sv.journaliser(db, "archivage", u.id, "document", id_)
    indexer_document(db, doc)
    db.commit()
    return RedirectResponse(f"/documents/{id_}", status_code=303)


@router.post("/documents/{id_}/restaurer")
def restaurer(id_: str, db: Session = Depends(get_db), u: Utilisateur = Depends(utilisateur_courant)):
    from app.core.securite import exiger_admin
    exiger_admin(u)
    doc = charger(db, u, id_)
    doc.archive = False
    doc.revision += 1
    sv.journaliser(db, "restauration", u.id, "document", id_)
    indexer_document(db, doc)
    db.commit()
    return RedirectResponse(f"/documents/{id_}", status_code=303)


@router.post("/documents/{id_}/commentaires")
async def commenter(request: Request, id_: str, db: Session = Depends(get_db), u: Utilisateur = Depends(utilisateur_courant)):
    from app.models import Commentaire
    charger(db, u, id_)
    if u.role == "lecteur":
        raise HTTPException(403, "Votre rôle ne permet pas de commenter.")
    form = await request.form()
    texte = (form.get("texte") or "").strip()
    if texte:
        db.add(Commentaire(objet_type="document", objet_id=id_, auteur_id=u.id, texte=texte[:5000]))
        db.commit()
    return RedirectResponse(f"/documents/{id_}#commentaires", status_code=303)
