"""Politique de confidentialité : construction depuis le registre et signalement « à revoir »."""
from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException, Request
from fastapi.responses import RedirectResponse
from sqlalchemy.orm import Session

from app.core import enregistrements as en
from app.core import politique as pol
from app.core.securite import exiger_ecriture, exiger_visible, utilisateur_courant
from app.db import get_db
from app.models import Enregistrement, Utilisateur
from app.web.commun import rendu

router = APIRouter()


def _charger(db: Session, u: Utilisateur, id_: str) -> Enregistrement:
    obj = db.get(Enregistrement, id_)
    if obj is None or obj.type != "politique":
        raise HTTPException(404, "Politique introuvable.")
    exiger_visible(u, obj)
    return obj


@router.get("/politiques/{id_}/construire")
def apercu(request: Request, id_: str, db: Session = Depends(get_db), u: Utilisateur = Depends(utilisateur_courant)):
    exiger_ecriture(u)
    p = _charger(db, u, id_)
    res = pol.construire(db, p)
    actuel = (p.champs.get("texte") or {}).get("valeur") or ""
    return rendu(request, "politique/construire.html", {"rubrique": "politique", "obj": p, "res": res, "actuel": actuel})


@router.post("/politiques/{id_}/construire")
async def appliquer(request: Request, id_: str, db: Session = Depends(get_db), u: Utilisateur = Depends(utilisateur_courant)):
    exiger_ecriture(u)
    p = _charger(db, u, id_)
    form = await request.form()
    en.verifier_revision(p, form.get("revision"))
    res = pol.construire(db, p)
    texte = (form.get("texte") or "").strip() or res["texte"]
    origine = "generateur_regles" if texte == res["texte"] else "saisie_humaine"
    en.mettre_a_jour(db, p, u, champs={"texte": {"valeur": texte, "statut": "renseigne", "sources": res["sources"],
                                                 "origine": origine}})
    pol.marquer_revue(db, p, u, "reconstruite depuis le registre (texte à relire et à valider)")
    db.commit()
    return RedirectResponse(f"/elements/politique/{id_}", status_code=303)


@router.post("/politiques/{id_}/revue")
def revue(id_: str, db: Session = Depends(get_db), u: Utilisateur = Depends(utilisateur_courant)):
    exiger_ecriture(u)
    p = _charger(db, u, id_)
    pol.marquer_revue(db, p, u)
    db.commit()
    return RedirectResponse(f"/elements/politique/{id_}", status_code=303)
