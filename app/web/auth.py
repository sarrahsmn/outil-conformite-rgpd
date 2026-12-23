"""Connexion, déconnexion et création du premier compte administrateur."""
from __future__ import annotations

from fastapi import APIRouter, Depends, Form, Request
from fastapi.responses import RedirectResponse
from sqlalchemy.orm import Session

from app.config import parametres
from app.core.securite import hacher, verifier
from app.core.services import journaliser, nouvel_id
from app.db import get_db
from app.models import Utilisateur, maintenant
from app.web.commun import rendu

router = APIRouter()


@router.get("/connexion")
def page_connexion(request: Request, db: Session = Depends(get_db)):
    if db.query(Utilisateur).count() == 0:
        return RedirectResponse("/installation", status_code=303)
    if connexion_auto_permise(request):
        demo = db.query(Utilisateur).filter_by(identifiant="demo", actif=True).first()
        if demo is not None:
            csrf = request.session.get("csrf")
            request.session.clear()
            request.session.update({"uid": demo.id, "csrf": csrf})
            demo.derniere_connexion = maintenant()
            journaliser(db, "connexion_auto", demo.id, detail="Connexion automatique (mode démo local)")
            db.commit()
            return RedirectResponse("/", status_code=303)
    return rendu(request, "connexion.html", {"utilisateur": None})


def connexion_auto_permise(request: Request) -> bool:
    """Mode démo local seulement : paramètre activé au lancement ET requête venant du poste lui-même."""
    hote = request.client.host if request.client else ""
    return parametres.connexion_auto and parametres.env == "demo" and hote in ("127.0.0.1", "::1", "localhost")


@router.post("/connexion")
def connexion(request: Request, identifiant: str = Form(...), mot_de_passe: str = Form(...),
              db: Session = Depends(get_db)):
    u = db.query(Utilisateur).filter_by(identifiant=identifiant.strip()).first()
    if not u or not u.actif or not verifier(u.mot_de_passe, mot_de_passe):
        journaliser(db, "connexion_refusee", None, detail=identifiant[:80])
        db.commit()
        return rendu(request, "connexion.html", {"utilisateur": None, "erreur": "Identifiant ou mot de passe incorrect."},
                     statut=401)
    csrf = request.session.get("csrf")
    request.session.clear()
    request.session.update({"uid": u.id, "csrf": csrf})
    u.derniere_connexion = maintenant()
    journaliser(db, "connexion", u.id)
    db.commit()
    return RedirectResponse("/", status_code=303)


@router.post("/deconnexion")
def deconnexion(request: Request):
    request.session.clear()
    return RedirectResponse("/connexion", status_code=303)


@router.get("/installation")
def page_installation(request: Request, db: Session = Depends(get_db)):
    if db.query(Utilisateur).count() > 0:
        return RedirectResponse("/connexion", status_code=303)
    return rendu(request, "installation.html", {"utilisateur": None})


@router.post("/installation")
def installation(request: Request, identifiant: str = Form(...), nom_affiche: str = Form(...),
                 mot_de_passe: str = Form(...), confirmation: str = Form(...), db: Session = Depends(get_db)):
    if db.query(Utilisateur).count() > 0:
        return RedirectResponse("/connexion", status_code=303)
    erreur = None
    if len(mot_de_passe) < 12:
        erreur = "Le mot de passe doit contenir au moins 12 caractères."
    elif mot_de_passe != confirmation:
        erreur = "Les deux mots de passe diffèrent."
    elif not identifiant.strip():
        erreur = "Identifiant requis."
    if erreur:
        return rendu(request, "installation.html", {"utilisateur": None, "erreur": erreur}, statut=400)
    creer_utilisateur(db, identifiant, nom_affiche, "admin", mot_de_passe)
    db.commit()
    return RedirectResponse("/connexion", status_code=303)


def creer_utilisateur(db: Session, identifiant: str, nom: str, role: str, mot_de_passe: str,
                      service_id: str | None = None) -> Utilisateur:
    u = Utilisateur(id=nouvel_id(db, "usr"), identifiant=identifiant.strip(), nom_affiche=nom.strip() or identifiant,
                    role=role, mot_de_passe=hacher(mot_de_passe), service_id=service_id)
    db.add(u)
    db.flush()
    return u
