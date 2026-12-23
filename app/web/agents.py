"""Espace « Agents IA » : préparation des futurs agents, sans aucun agent ni API d'IA."""
from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException, Request
from fastapi.responses import JSONResponse, RedirectResponse
from sqlalchemy.orm import Session

from app.core import agents as ag
from app.core import services as sv
from app.core.securite import exiger_ecriture, peut_ecrire_metier, utilisateur_courant
from app.core.types import TYPES
from app.db import get_db
from app.models import Proposition, QuestionAgent, Utilisateur
from app.web.commun import rendu

router = APIRouter()


@router.get("/agents")
def page(request: Request, db: Session = Depends(get_db), u: Utilisateur = Depends(utilisateur_courant)):
    statut_q = request.query_params.get("statut")
    q = db.query(QuestionAgent)
    if statut_q in ag.STATUTS_QUESTION:
        q = q.filter_by(statut=statut_q)
    props = ag.propositions_visibles(db, u)
    return rendu(request, "agents/page.html", {
        "rubrique": "agents", "catalogue": ag.catalogue(), "props": props,
        "en_attente": [p for p in props if p["p"].statut == "en_attente_validation"],
        "traitees": [p for p in props if p["p"].statut != "en_attente_validation"],
        "journal": ag.journal(db), "questions": q.order_by(QuestionAgent.cree_le.desc()).all(),
        "statut_q": statut_q, "STATUTS_QUESTION": ag.STATUTS_QUESTION, "peut_ecrire": peut_ecrire_metier(u),
        "modules": sorted({t.libelle_pluriel for t in TYPES.values()}),
        "agents_prevus": sorted({c["fonction"] for c in ag.catalogue()}),
        "nom": lambda i: sv.nom_utilisateur(db, i)})


@router.post("/agents/propositions/{id_}/decider")
async def decider(request: Request, id_: str, db: Session = Depends(get_db), u: Utilisateur = Depends(utilisateur_courant)):
    exiger_ecriture(u)
    p = db.get(Proposition, id_)
    if p is None:
        raise HTTPException(404, "Proposition introuvable.")
    form = await request.form()
    ag.decider(db, p, u, form.get("decision") or "", form.get("motif"), form.get("valeur"))
    db.commit()
    return RedirectResponse("/agents#propositions", status_code=303)


@router.post("/agents/questions")
async def ajouter_question(request: Request, db: Session = Depends(get_db), u: Utilisateur = Depends(utilisateur_courant)):
    exiger_ecriture(u)
    ag.enregistrer_question(db, u, await request.form())
    db.commit()
    return RedirectResponse("/agents#carnet", status_code=303)


@router.post("/agents/questions/{id_}")
async def modifier_question(request: Request, id_: str, db: Session = Depends(get_db), u: Utilisateur = Depends(utilisateur_courant)):
    exiger_ecriture(u)
    q = db.get(QuestionAgent, id_)
    if q is None:
        raise HTTPException(404, "Question introuvable.")
    ag.enregistrer_question(db, u, await request.form(), q)
    db.commit()
    return RedirectResponse("/agents#carnet", status_code=303)


@router.get("/agents/questions.json")
def export_questions(db: Session = Depends(get_db), u: Utilisateur = Depends(utilisateur_courant)):
    sv.journaliser(db, "export", u.id, "question_agent", None, detail="Export du carnet de questions (JSON)")
    db.commit()
    data = [{"id": q.id, "question": q.texte, "agent_vise": q.agent, "module": q.module, "documents": q.documents,
             "statut": ag.STATUTS_QUESTION.get(q.statut, q.statut), "note": q.note, "auteur": sv.nom_utilisateur(db, q.auteur),
             "cree_le": q.cree_le.isoformat()} for q in db.query(QuestionAgent).order_by(QuestionAgent.id).all()]
    return JSONResponse({"carnet_questions_agents": data},
                        headers={"Content-Disposition": 'attachment; filename="carnet-questions-agents.json"'})
