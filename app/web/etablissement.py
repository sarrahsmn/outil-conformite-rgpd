"""Paramètres de l'établissement : informations communes reprises dans les mentions et la politique."""
from __future__ import annotations

from fastapi import APIRouter, Depends, Request
from fastapi.responses import RedirectResponse
from sqlalchemy.orm import Session

from app.core import etablissement as etab
from app.core import services as sv
from app.core.securite import exiger_ecriture, peut_ecrire_metier, utilisateur_courant
from app.db import get_db
from app.models import Utilisateur
from app.web.commun import rendu

router = APIRouter()


@router.get("/parametres/etablissement")
def page(request: Request, db: Session = Depends(get_db), u: Utilisateur = Depends(utilisateur_courant)):
    return rendu(request, "parametres/etablissement.html", {
        "rubrique": "admin", "definitions": etab.PARAMETRES, "params": etab.lire(db),
        "nom": lambda i: sv.nom_utilisateur(db, i), "peut_ecrire": peut_ecrire_metier(u)})


@router.post("/parametres/etablissement")
async def enregistrer(request: Request, db: Session = Depends(get_db), u: Utilisateur = Depends(utilisateur_courant)):
    exiger_ecriture(u)
    form = await request.form()
    etab.enregistrer(db, u, {k: form.get(k) for k in etab.PARAMETRES})
    db.commit()
    return RedirectResponse("/parametres/etablissement?ok=1", status_code=303)
