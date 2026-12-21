"""Référentiels centralisés : consultation, ajout, modification, validation et archivage des entrées."""
from __future__ import annotations

import json

from fastapi import APIRouter, Depends, HTTPException, Request
from fastapi.responses import RedirectResponse, Response
from sqlalchemy.orm import Session

from app.core import services as sv
from app.core.securite import exiger_admin, exiger_ecriture, peut_ecrire_metier, utilisateur_courant
from app.db import get_db
from app.models import EntreeReferentiel, Referentiel, Utilisateur, maintenant
from app.seed import slug
from app.web.commun import rendu

router = APIRouter()


@router.get("/referentiels")
def liste(request: Request, db: Session = Depends(get_db), u: Utilisateur = Depends(utilisateur_courant)):
    refs = db.query(Referentiel).order_by(Referentiel.groupe, Referentiel.libelle).all()
    lignes = []
    for r in refs:
        es = db.query(EntreeReferentiel).filter_by(referentiel=r.code).all()
        lignes.append({"r": r, "nb": sum(1 for e in es if e.actif), "a_valider": sum(1 for e in es if e.etat != "valide" and e.actif)})
    return rendu(request, "referentiels/liste.html", {"rubrique": "referentiels", "lignes": lignes, "admin": u.role == "admin"})


@router.get("/referentiels/export.json")
def exporter(db: Session = Depends(get_db), u: Utilisateur = Depends(utilisateur_courant)):
    donnees = []
    for r in db.query(Referentiel).order_by(Referentiel.code).all():
        donnees.append({"code": r.code, "libelle": r.libelle, "groupe": r.groupe, "description": r.description,
                        "attributs": r.attributs, "entrees": [
                            {"id": e.id, "libelle": e.libelle, "description": e.description, "attributs": e.attributs,
                             "source": e.source, "etat": e.etat, "actif": e.actif, "ordre": e.ordre}
                            for e in db.query(EntreeReferentiel).filter_by(referentiel=r.code).order_by(EntreeReferentiel.ordre)]})
    sv.journaliser(db, "export", u.id, detail="référentiels JSON")
    db.commit()
    return Response(json.dumps({"schema": "referentiels", "version_schema": "1.0", "referentiels": donnees}, ensure_ascii=False, indent=2),
                    media_type="application/json", headers={"Content-Disposition": 'attachment; filename="referentiels.json"'})


@router.post("/referentiels/nouveau")
async def creer_referentiel(request: Request, db: Session = Depends(get_db), u: Utilisateur = Depends(utilisateur_courant)):
    exiger_admin(u)
    form = await request.form()
    libelle = (form.get("libelle") or "").strip()
    code = slug(form.get("code") or libelle, 40).replace("-", "_")
    if not libelle or db.get(Referentiel, code):
        raise HTTPException(400, "Libellé obligatoire et code unique.")
    db.add(Referentiel(code=code, libelle=libelle[:160], groupe="metier", description=(form.get("description") or "").strip() or None,
                       attributs=[], systeme=False))
    sv.journaliser(db, "creation", u.id, "referentiel_def", code)
    db.commit()
    return RedirectResponse(f"/referentiels/{code}", status_code=303)


@router.get("/referentiels/{code}")
def detail(request: Request, code: str, inactives: int = 0, db: Session = Depends(get_db), u: Utilisateur = Depends(utilisateur_courant)):
    r = db.get(Referentiel, code)
    if r is None:
        raise HTTPException(404, "Référentiel introuvable")
    return rendu(request, "referentiels/detail.html", {
        "rubrique": "referentiels", "r": r, "entrees": sv.entrees(db, code, inclure_inactives=bool(inactives)),
        "inactives": inactives, "peut_ecrire": peut_ecrire_metier(u), "admin": u.role == "admin"})


def _lire_entree(form, r: Referentiel, e: EntreeReferentiel) -> None:
    e.libelle = (form.get("libelle") or "").strip()[:300]
    if not e.libelle:
        raise HTTPException(400, "Le libellé est obligatoire.")
    e.description = (form.get("description") or "").strip() or None
    attrs = {}
    for a in r.attributs or []:
        v = form.get(f"attr__{a['cle']}")
        if a.get("type") == "booleen":
            attrs[a["cle"]] = bool(v)
        elif a.get("type") == "liste" and v and v not in (a.get("options") or []):
            raise HTTPException(400, f"Valeur invalide pour « {a['libelle']} ».")
        else:
            attrs[a["cle"]] = (v or "").strip() or None
    e.attributs = attrs
    titre, url, ref = (form.get(k, "").strip() for k in ("source_titre", "source_url", "source_reference"))
    if url and not url.startswith(("https://", "http://")):
        raise HTTPException(400, "L'URL de la source doit commencer par https:// ou http://.")
    e.source = {"titre": titre, "url": url or None, "reference": ref or None,
                "consulte_le": maintenant().date().isoformat()} if (titre or url or ref) else None
    try:
        e.ordre = int(form.get("ordre") or e.ordre or 0)
    except ValueError:
        pass


@router.post("/referentiels/{code}/entrees")
async def ajouter(request: Request, code: str, db: Session = Depends(get_db), u: Utilisateur = Depends(utilisateur_courant)):
    exiger_ecriture(u)
    r = db.get(Referentiel, code)
    if r is None:
        raise HTTPException(404, "Référentiel introuvable")
    form = await request.form()
    from app.seed import _prefixe
    e = EntreeReferentiel(id="", referentiel=code, libelle="", etat="brouillon_a_valider",
                          ordre=db.query(EntreeReferentiel).filter_by(referentiel=code).count())
    _lire_entree(form, r, e)
    base = f"{_prefixe(code)}-{slug(e.libelle)}"
    eid, n = base, 2
    while db.get(EntreeReferentiel, eid) is not None:
        eid, n = f"{base}-{n}", n + 1
    e.id = eid
    db.add(e)
    sv.journaliser(db, "creation", u.id, "referentiel", e.id, detail=code)
    db.commit()
    return RedirectResponse(f"/referentiels/{code}#{e.id}", status_code=303)


@router.post("/referentiels/entrees/{id_}")
async def modifier(request: Request, id_: str, db: Session = Depends(get_db), u: Utilisateur = Depends(utilisateur_courant)):
    exiger_ecriture(u)
    e = db.get(EntreeReferentiel, id_)
    if e is None:
        raise HTTPException(404, "Entrée introuvable")
    r = db.get(Referentiel, e.referentiel)
    form = await request.form()
    avant = {"libelle": e.libelle, "description": e.description, "attributs": e.attributs, "source": e.source, "ordre": e.ordre}
    _lire_entree(form, r, e)
    diff = sv.differences(avant, {"libelle": e.libelle, "description": e.description, "attributs": e.attributs, "source": e.source, "ordre": e.ordre})
    if diff:
        if e.etat == "valide" and any(d["champ"] != "ordre" for d in diff):
            e.etat = "brouillon_a_valider"  # une entrée modifiée doit être revalidée
        sv.journaliser(db, "modification", u.id, "referentiel", e.id, changements=diff)
    db.commit()
    return RedirectResponse(f"/referentiels/{e.referentiel}#{e.id}", status_code=303)


@router.post("/referentiels/entrees/{id_}/valider")
def valider(id_: str, db: Session = Depends(get_db), u: Utilisateur = Depends(utilisateur_courant)):
    exiger_admin(u)
    e = db.get(EntreeReferentiel, id_)
    if e is None:
        raise HTTPException(404, "Entrée introuvable")
    e.etat = "valide"
    sv.journaliser(db, "validation", u.id, "referentiel", e.id)
    db.commit()
    return RedirectResponse(f"/referentiels/{e.referentiel}#{e.id}", status_code=303)


@router.post("/referentiels/entrees/{id_}/archiver")
def archiver(id_: str, db: Session = Depends(get_db), u: Utilisateur = Depends(utilisateur_courant)):
    """Une entrée n'est jamais supprimée : archivée, elle reste lisible dans les éléments qui l'utilisent."""
    exiger_admin(u)
    e = db.get(EntreeReferentiel, id_)
    if e is None:
        raise HTTPException(404, "Entrée introuvable")
    e.actif = not e.actif
    sv.journaliser(db, "archivage" if not e.actif else "restauration", u.id, "referentiel", e.id)
    db.commit()
    return RedirectResponse(f"/referentiels/{e.referentiel}?inactives=1#{e.id}", status_code=303)
