"""Administration : comptes locaux, modèles de champs, journal, sauvegarde JSON."""
from __future__ import annotations

import json
import secrets

from fastapi import APIRouter, Depends, HTTPException, Request
from fastapi.responses import RedirectResponse, Response
from sqlalchemy.orm import Session

from app.core import services as sv
from app.core.champs import TYPES_CHAMP
from app.core.securite import ROLES, exiger_admin, hacher, utilisateur_courant
from app.db import get_db
from app.models import (Document, EntreeReferentiel, Enregistrement, Evenement, ModeleChamps, Projet, RapportActivite,
                        Referentiel, Tache, Utilisateur, maintenant)
from app.web.auth import creer_utilisateur
from app.web.commun import rendu

router = APIRouter()


def admin(u: Utilisateur = Depends(utilisateur_courant)) -> Utilisateur:
    exiger_admin(u)
    return u


@router.get("/admin")
def accueil(request: Request, db: Session = Depends(get_db), u: Utilisateur = Depends(admin)):
    return _page(request, db)


def _page(request: Request, db: Session, mot_de_passe: str | None = None):
    """Le mot de passe provisoire est affiché une seule fois, dans la réponse : il n'est stocké nulle part en clair."""
    return rendu(request, "admin/accueil.html", {
        "rubrique": "admin", "utilisateurs": db.query(Utilisateur).order_by(Utilisateur.nom_affiche).all(),
        "services": sv.entrees(db, "services"), "lib": lambda i: sv.libelle_entree(db, i),
        "modeles": db.query(ModeleChamps).order_by(ModeleChamps.intitule).all(),
        "mot_de_passe": mot_de_passe})


@router.post("/admin/utilisateurs")
async def creer(request: Request, db: Session = Depends(get_db), u: Utilisateur = Depends(admin)):
    form = await request.form()
    identifiant = (form.get("identifiant") or "").strip()
    role = form.get("role")
    if not identifiant or role not in ROLES:
        raise HTTPException(400, "Identifiant et rôle valides obligatoires.")
    if db.query(Utilisateur).filter_by(identifiant=identifiant).first():
        raise HTTPException(400, "Cet identifiant existe déjà.")
    provisoire = secrets.token_urlsafe(12)
    n = creer_utilisateur(db, identifiant, form.get("nom_affiche") or identifiant, role, provisoire, form.get("service_id") or None)
    sv.journaliser(db, "creation", u.id, "utilisateur", n.id, detail=f"rôle {role}")
    db.commit()
    return _page(request, db, f"{identifiant} : {provisoire}")


@router.post("/admin/utilisateurs/{id_}")
async def modifier(request: Request, id_: str, db: Session = Depends(get_db), u: Utilisateur = Depends(admin)):
    cible = db.get(Utilisateur, id_)
    if cible is None:
        raise HTTPException(404, "Compte introuvable")
    form = await request.form()
    action = form.get("action")
    if action == "reinitialiser":
        provisoire = secrets.token_urlsafe(12)
        cible.mot_de_passe = hacher(provisoire)
        sv.journaliser(db, "reinitialisation_mot_de_passe", u.id, "utilisateur", id_)
        db.commit()
        return _page(request, db, f"{cible.identifiant} : {provisoire}")
    else:
        role = form.get("role")
        if role not in ROLES:
            raise HTTPException(400, "Rôle invalide.")
        actif = bool(form.get("actif"))
        if cible.id == u.id and (role != "admin" or not actif):
            raise HTTPException(400, "Vous ne pouvez pas retirer vos propres droits d'administrateur.")
        avant = {"role": cible.role, "actif": cible.actif, "nom": cible.nom_affiche, "service": cible.service_id}
        cible.role, cible.actif = role, actif
        cible.nom_affiche = (form.get("nom_affiche") or cible.nom_affiche).strip()[:120]
        cible.service_id = form.get("service_id") or None
        sv.journaliser(db, "modification", u.id, "utilisateur", id_,
                       changements=sv.differences(avant, {"role": role, "actif": actif, "nom": cible.nom_affiche, "service": cible.service_id}))
    db.commit()
    return RedirectResponse("/admin", status_code=303)


@router.post("/compte/mot-de-passe")
async def changer_mot_de_passe(request: Request, db: Session = Depends(get_db), u: Utilisateur = Depends(utilisateur_courant)):
    from app.core.securite import verifier
    form = await request.form()
    if not verifier(u.mot_de_passe, form.get("actuel") or ""):
        raise HTTPException(400, "Mot de passe actuel incorrect.")
    nouveau = form.get("nouveau") or ""
    if len(nouveau) < 12 or nouveau != form.get("confirmation"):
        raise HTTPException(400, "Le nouveau mot de passe doit faire au moins 12 caractères et être confirmé.")
    u.mot_de_passe = hacher(nouveau)
    sv.journaliser(db, "changement_mot_de_passe", u.id, "utilisateur", u.id)
    db.commit()
    return RedirectResponse("/compte", status_code=303)


@router.get("/compte")
def compte(request: Request, u: Utilisateur = Depends(utilisateur_courant)):
    return rendu(request, "admin/compte.html", {})


# --- Modèles de champs ----------------------------------------------------------

@router.get("/admin/modeles/{id_}")
def modele(request: Request, id_: str, db: Session = Depends(get_db), u: Utilisateur = Depends(admin)):
    m = db.get(ModeleChamps, id_)
    if m is None:
        raise HTTPException(404, "Modèle introuvable")
    from app.core.types import TYPES
    return rendu(request, "admin/modele.html", {"rubrique": "admin", "m": m, "TYPES_CHAMP": TYPES_CHAMP,
                                                "referentiels": db.query(Referentiel).order_by(Referentiel.libelle).all(),
                                                "types_lien": TYPES,
                                                "utilise": db.query(Enregistrement).filter_by(type=m.cible).count()})


@router.post("/admin/modeles/{id_}")
async def enregistrer_modele(request: Request, id_: str, db: Session = Depends(get_db), u: Utilisateur = Depends(admin)):
    m = db.get(ModeleChamps, id_)
    if m is None:
        raise HTTPException(404, "Modèle introuvable")
    form = await request.form()
    if form.get("action") == "valider":
        m.etat = "valide"
        sv.journaliser(db, "validation", u.id, "modele", m.id, detail=f"version {m.version}")
        db.commit()
        return RedirectResponse(f"/admin/modeles/{id_}", status_code=303)
    champs, cles = [], set()
    for i in range(int(form.get("nb_lignes") or 0)):
        if form.get(f"l{i}__supprimer"):
            continue
        libelle = (form.get(f"l{i}__libelle") or "").strip()
        if not libelle:
            continue
        cle = (form.get(f"l{i}__cle") or "").strip()
        if not cle:
            from app.seed import slug
            cle = slug(libelle, 30).replace("-", "_")
        if cle in cles:
            raise HTTPException(400, f"Clé en double : {cle}")
        cles.add(cle)
        type_ = form.get(f"l{i}__type")
        if type_ not in TYPES_CHAMP:
            raise HTTPException(400, f"Type inconnu pour « {libelle} ».")
        d = {"cle": cle, "libelle": libelle[:200], "type": type_, "obligatoire": bool(form.get(f"l{i}__obligatoire")),
             "aide": (form.get(f"l{i}__aide") or "").strip() or None, "reference": (form.get(f"l{i}__reference") or "").strip() or None}
        if type_ in ("referentiel", "referentiel_multiple"):
            ref = form.get(f"l{i}__referentiel")
            if not ref or db.get(Referentiel, ref) is None:
                raise HTTPException(400, f"Choisissez un référentiel pour « {libelle} ».")
            d["referentiel"] = ref
        if type_ in ("liste", "liste_multiple"):
            d["options"] = [o.strip() for o in (form.get(f"l{i}__options") or "").split(";") if o.strip()]
            if not d["options"]:
                raise HTTPException(400, f"Indiquez les choix de « {libelle} », séparés par des points-virgules.")
        if type_ == "lien":
            d["lien_type"] = form.get(f"l{i}__lien_type") or None
        champs.append(d)
    diff = sv.differences({"champs": m.champs}, {"champs": champs})
    if diff:
        m.champs = champs
        m.version += 1
        m.etat = "brouillon_a_valider"
        m.modifie_le = maintenant()
        sv.journaliser(db, "modification", u.id, "modele", m.id, changements=diff, detail=f"version {m.version}")
    db.commit()
    return RedirectResponse(f"/admin/modeles/{id_}", status_code=303)


# --- Journal et sauvegarde -------------------------------------------------------

@router.get("/admin/journal")
def journal(request: Request, action: str = "", par: str = "", objet: str = "", page: int = 1,
            db: Session = Depends(get_db), u: Utilisateur = Depends(admin)):
    q = db.query(Evenement)
    if action:
        q = q.filter(Evenement.action == action)
    if par:
        q = q.filter(Evenement.par == par)
    if objet:
        q = q.filter(Evenement.objet_id == objet)
    total = q.count()
    evts = q.order_by(Evenement.le.desc(), Evenement.id.desc()).offset((max(page, 1) - 1) * 100).limit(100).all()
    actions = [a[0] for a in db.query(Evenement.action).distinct().order_by(Evenement.action)]
    return rendu(request, "admin/journal.html", {"rubrique": "admin", "evts": evts, "total": total, "page": page,
                                                 "actions": actions, "f": request.query_params,
                                                 "utilisateurs": db.query(Utilisateur).all(), "nom": lambda i: sv.nom_utilisateur(db, i)})


@router.get("/admin/sauvegarde.json")
def sauvegarde(db: Session = Depends(get_db), u: Utilisateur = Depends(admin)):
    """Export JSON complet (sans empreintes de mots de passe ni fichiers binaires)."""
    def lignes(modele, exclure=()):
        return [{c.name: getattr(o, c.name) for c in modele.__table__.columns if c.name not in exclure} for o in db.query(modele)]
    donnees = {"schema": "sauvegarde", "version_schema": "1.0", "genere_le": maintenant().isoformat(),
               "utilisateurs": lignes(Utilisateur, ("mot_de_passe",)), "referentiels": lignes(Referentiel),
               "entrees_referentiel": lignes(EntreeReferentiel), "modeles": lignes(ModeleChamps),
               "enregistrements": lignes(Enregistrement), "documents": lignes(Document), "projets": lignes(Projet),
               "taches": lignes(Tache), "rapports": lignes(RapportActivite)}
    sv.journaliser(db, "export", u.id, detail="sauvegarde JSON complète")
    db.commit()
    return Response(json.dumps(donnees, ensure_ascii=False, indent=1, default=str), media_type="application/json",
                    headers={"Content-Disposition": 'attachment; filename="sauvegarde_outil_rgpd.json"'})
