"""Pages et actions du mode revue."""
from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException, Request
from fastapi.responses import JSONResponse, RedirectResponse
from sqlalchemy.orm import Session

from app.core import services as sv
from app.core.exports import exporter
from app.core.securite import peut_ecrire_metier, utilisateur_courant
from app.db import get_db
from app.models import Utilisateur, maintenant
from app.revue.modele import PRIORITES, STATUTS, TYPES_OBSERVATION, ObservationRevue
from app.web.commun import NAVIGATION, rendu

router = APIRouter()
MODULES = {c: l for c, l, _u, _i in NAVIGATION}


@router.post("/revue/observations")
async def deposer(request: Request, db: Session = Depends(get_db), u: Utilisateur = Depends(utilisateur_courant)):
    form = await request.form()
    texte = (form.get("texte") or "").strip()
    page = (form.get("page") or "").strip()
    if not texte or not page.startswith("/"):
        raise HTTPException(400, "Observation vide ou page invalide.")
    o = ObservationRevue(page=page[:500], titre_page=(form.get("titre_page") or "")[:300] or None,
                         module=(form.get("module") or "")[:60] or None, element=(form.get("element") or "").strip()[:300] or None,
                         type=form.get("type") if form.get("type") in TYPES_OBSERVATION else "autre",
                         priorite=form.get("priorite") if form.get("priorite") in PRIORITES else "normale",
                         texte=texte[:5000], auteur_id=u.id)
    db.add(o)
    db.commit()
    if request.headers.get("x-requested-with") == "fetch":
        return JSONResponse({"ok": True, "id": o.id})
    return RedirectResponse(page, status_code=303)


def _filtrer(db: Session, p) -> list[ObservationRevue]:
    q = db.query(ObservationRevue)
    for champ in ("module", "type", "statut", "priorite"):
        if p.get(champ):
            q = q.filter(getattr(ObservationRevue, champ) == p[champ])
    return q.order_by(ObservationRevue.cree_le.desc()).all()


@router.get("/revue")
def liste(request: Request, db: Session = Depends(get_db), u: Utilisateur = Depends(utilisateur_courant)):
    obs = _filtrer(db, request.query_params)
    return rendu(request, "revue/liste.html", {"rubrique": "revue", "obs": obs, "f": request.query_params, "MODULES": MODULES,
                                               "TYPES": TYPES_OBSERVATION, "PRIORITES": PRIORITES, "STATUTS": STATUTS,
                                               "nom": lambda i: sv.nom_utilisateur(db, i), "peut_traiter": peut_ecrire_metier(u)})


@router.post("/revue/observations/{id_}")
async def traiter(request: Request, id_: int, db: Session = Depends(get_db), u: Utilisateur = Depends(utilisateur_courant)):
    o = db.get(ObservationRevue, id_)
    if o is None:
        raise HTTPException(404, "Observation introuvable")
    if not peut_ecrire_metier(u) and o.auteur_id != u.id:
        raise HTTPException(403, "Vous ne pouvez pas modifier cette observation.")
    form = await request.form()
    if form.get("statut") in STATUTS and peut_ecrire_metier(u):
        o.statut = form.get("statut")
        o.traite_le = maintenant() if o.statut in ("traitee", "rejetee") else None
    if "reponse" in form and peut_ecrire_metier(u):
        o.reponse = (form.get("reponse") or "").strip()[:5000] or None
    db.commit()
    return RedirectResponse(f"/revue#obs-{id_}", status_code=303)


@router.get("/revue/export/{fmt}")
def exporter_observations(request: Request, fmt: str, db: Session = Depends(get_db), u: Utilisateur = Depends(utilisateur_courant)):
    obs = _filtrer(db, request.query_params)
    lignes = [[o.id, o.cree_le.strftime("%d/%m/%Y %H:%M"), sv.nom_utilisateur(db, o.auteur_id), MODULES.get(o.module, o.module or ""),
               o.titre_page or o.page, o.element or "", TYPES_OBSERVATION.get(o.type, o.type), PRIORITES.get(o.priorite, o.priorite),
               o.texte, STATUTS.get(o.statut, o.statut), o.reponse or ""] for o in obs]
    rep = {"titre": "Observations de revue du prototype", "meta": [("Nombre", str(len(obs)))], "paysage": True,
           "sections": [{"titre": "Observations", "tableau": {"entetes": ["N°", "Date", "Auteur", "Module", "Page", "Élément", "Type",
                                                                           "Priorité", "Observation", "Statut", "Réponse"], "lignes": lignes}}],
           "version": None, "donnees_fictives": True}
    donnees = [{"id": o.id, "date": o.cree_le.isoformat(), "auteur": o.auteur_id, "module": o.module, "page": o.page,
                "element": o.element, "type": o.type, "priorite": o.priorite, "texte": o.texte, "statut": o.statut,
                "reponse": o.reponse} for o in obs]
    return exporter(rep, fmt, "observations_revue", donnees)
