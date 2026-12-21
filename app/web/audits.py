"""Audits de conformité : questionnaires, campagnes, saisie des réponses par service, rapport de campagne.

L'outil n'évalue rien : il recueille les réponses et signale celles qui manquent.
Une question sans réponse est « Non répondu », jamais « non conforme ».
"""
from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException, Request
from fastapi.responses import RedirectResponse
from sqlalchemy.orm import Session

from app.config import parametres
from app.core import champs as ch
from app.core import services as sv
from app.core.exports import exporter
from app.core.securite import exiger_ecriture, exiger_visible, filtre_visibilite, peut_ecrire_metier, utilisateur_courant
from app.db import get_db
from app.models import Enregistrement, Utilisateur, maintenant
from app.web.commun import rendu
from app.web.elements import _hub

router = APIRouter()


@router.get("/audits")
def hub(request: Request, db: Session = Depends(get_db), u: Utilisateur = Depends(utilisateur_courant)):
    return _hub(request, db, u, "audits", ["questionnaire", "campagne_audit"])


def _campagne(db: Session, u: Utilisateur, id_: str) -> Enregistrement:
    c = db.get(Enregistrement, id_)
    if c is None or c.type != "campagne_audit":
        raise HTTPException(404, "Campagne introuvable")
    exiger_visible(u, c)
    return c


def _questionnaire(db: Session, campagne: Enregistrement) -> Enregistrement | None:
    ids = ch.normaliser(campagne.champs.get("questionnaire")).get("valeur") or []
    return db.get(Enregistrement, ids[0]) if ids else None


@router.get("/audits/campagnes/{id_}/reponses/nouvelle")
def formulaire_reponse(request: Request, id_: str, db: Session = Depends(get_db), u: Utilisateur = Depends(utilisateur_courant)):
    exiger_ecriture(u)
    c = _campagne(db, u, id_)
    q = _questionnaire(db, c)
    services_campagne = ch.normaliser(c.champs.get("services")).get("valeur") or []
    return rendu(request, "audits/nouvelle_reponse.html", {
        "rubrique": "audits", "c": c, "q": q, "services": [s for s in sv.entrees(db, "services")
                                                           if not services_campagne or s.id in services_campagne]})


@router.post("/audits/campagnes/{id_}/reponses/nouvelle")
async def creer_reponse(request: Request, id_: str, db: Session = Depends(get_db), u: Utilisateur = Depends(utilisateur_courant)):
    exiger_ecriture(u)
    c = _campagne(db, u, id_)
    q = _questionnaire(db, c)
    if q is None:
        raise HTTPException(400, "Associez d'abord un questionnaire à la campagne (champ « Questionnaire utilisé »).")
    form = await request.form()
    service_id = form.get("service_id") or None
    libelle = sv.libelle_entree(db, service_id) if service_id else (form.get("service_libre") or "").strip()
    if not libelle:
        raise HTTPException(400, "Indiquez le service qui répond.")
    r = Enregistrement(id=sv.nouvel_id(db, "rep"), type="reponse_audit", intitule=f"Réponses – {libelle}"[:300],
                       champs={}, parent_id=c.id, responsable_id=u.id, confidentialite=c.confidentialite,
                       extra={"service_id": service_id, "service_libelle": libelle, "questionnaire_id": q.id,
                              "questionnaire_version": q.version, "reponses": {}},
                       donnees_fictives=parametres.donnees_fictives, cree_par=u.id, modifie_par=u.id)
    db.add(r)
    db.flush()
    sv.journaliser(db, "creation", u.id, "reponse_audit", r.id)
    sv.lier(db, "reponse_audit", r.id, "campagne_audit", c.id, u.id)
    db.commit()
    return RedirectResponse(f"/audits/reponses/{r.id}", status_code=303)


def _reponse(db: Session, u: Utilisateur, id_: str) -> tuple[Enregistrement, Enregistrement, Enregistrement | None]:
    r = db.get(Enregistrement, id_)
    if r is None or r.type != "reponse_audit":
        raise HTTPException(404, "Réponse introuvable")
    exiger_visible(u, r)
    c = db.get(Enregistrement, r.parent_id)
    q = db.get(Enregistrement, (r.extra or {}).get("questionnaire_id"))
    return r, c, q


@router.get("/audits/reponses/{id_}")
def voir_reponse(request: Request, id_: str, db: Session = Depends(get_db), u: Utilisateur = Depends(utilisateur_courant)):
    r, c, q = _reponse(db, u, id_)
    questions = (q.extra or {}).get("lignes", []) if q else []
    reps = (r.extra or {}).get("reponses", {})
    nb_rep = sum(1 for x in questions if ch.normaliser(reps.get(x["id"])).get("statut") != "manquant")
    return rendu(request, "audits/reponse.html", {
        "rubrique": "audits", "r": r, "c": c, "q": q, "questions": questions, "reps": reps, "nb_rep": nb_rep,
        "peut_ecrire": peut_ecrire_metier(u), "normaliser": ch.normaliser, "historique": sv.historique(db, "reponse_audit", id_),
        "nom": lambda i: sv.nom_utilisateur(db, i)})


@router.post("/audits/reponses/{id_}")
async def enregistrer_reponse(request: Request, id_: str, db: Session = Depends(get_db), u: Utilisateur = Depends(utilisateur_courant)):
    exiger_ecriture(u)
    r, c, q = _reponse(db, u, id_)
    form = await request.form()
    if form.get("revision") and int(form.get("revision")) != r.revision:
        raise HTTPException(409, "Ces réponses ont été modifiées par quelqu'un d'autre. Rechargez la page.")
    questions = (q.extra or {}).get("lignes", []) if q else []
    avant = dict((r.extra or {}).get("reponses", {}))
    nouvelles = {}
    for x in questions:
        k = x["id"]
        if x.get("type_reponse") == "liste" and form.getlist(f"r__{k}"):
            valeur = ", ".join(form.getlist(f"r__{k}"))
        else:
            valeur = (form.get(f"r__{k}") or "").strip() or None
        if form.get(f"na__{k}"):
            just = (form.get(f"just__{k}") or "").strip()
            if not just:
                raise HTTPException(400, f"Question « {x.get('libelle', k)[:60]} » : justification exigée pour « non applicable ».")
            champ = {"valeur": None, "statut": "non_applicable", "justification": just}
        else:
            champ = {"valeur": valeur, "statut": "renseigne"}
        src = (form.get(f"src__{k}") or "").strip()
        champ["sources"] = [{"type": "saisie_directe", "extrait": src, "ajoute_le": maintenant().isoformat()}] if src else []
        champ["commentaire"] = (form.get(f"com__{k}") or "").strip() or None
        n = ch.normaliser(champ)
        n["commentaire"] = champ["commentaire"]
        nouvelles[k] = n
    extra = dict(r.extra)
    extra["reponses"] = nouvelles
    r.extra = extra
    diff = sv.differences(avant, nouvelles)
    if diff:
        r.revision += 1
        r.modifie_le, r.modifie_par = maintenant(), u.id
        sv.journaliser(db, "modification", u.id, "reponse_audit", r.id, changements=diff)
        sv.indexer(db, "reponse_audit", r.id, f"{r.intitule} {r.id}",
                   "\n".join(str(v.get("valeur") or "") for v in nouvelles.values()))
    db.commit()
    return RedirectResponse(f"/audits/reponses/{id_}", status_code=303)


def _rapport(db: Session, u: Utilisateur, c: Enregistrement) -> dict:
    q = _questionnaire(db, c)
    questions = (q.extra or {}).get("lignes", []) if q else []
    reponses = filtre_visibilite(db.query(Enregistrement).filter_by(type="reponse_audit", parent_id=c.id), Enregistrement, u).all()
    sections = []
    synthese = []
    for r in reponses:
        reps = (r.extra or {}).get("reponses", {})
        statuts = [ch.normaliser(reps.get(x["id"]))["statut"] for x in questions]
        synthese.append([r.extra.get("service_libelle"), statuts.count("renseigne"), statuts.count("manquant"),
                         statuts.count("non_applicable")])
        if r.extra.get("questionnaire_version") != (q.version if q else None):
            synthese[-1][0] += " (questionnaire modifié depuis la saisie)"
    sections.append({"titre": "Synthèse de saisie par service",
                     "paragraphes": ["Compte des réponses saisies, non saisies et non applicables. Il ne s'agit pas d'une évaluation de conformité."],
                     "tableau": {"entetes": ["Service", "Répondu", "Non répondu", "Non applicable"], "lignes": synthese}})
    for x in questions:
        lignes = []
        for r in reponses:
            v = ch.normaliser((r.extra or {}).get("reponses", {}).get(x["id"]))
            txt = {"manquant": "Non répondu", "non_applicable": f"Non applicable — {v.get('justification')}"}.get(v["statut"], str(v["valeur"]))
            com = ((r.extra or {}).get("reponses", {}).get(x["id"]) or {}).get("commentaire") or ""
            src = "; ".join(s.get("extrait") or "" for s in v.get("sources") or [])
            lignes.append([r.extra.get("service_libelle"), txt, com, src])
        sections.append({"titre": f"{x.get('rubrique') + ' – ' if x.get('rubrique') else ''}{x.get('libelle') or ''}",
                         "tableau": {"entetes": ["Service", "Réponse", "Commentaire", "Source"], "lignes": lignes}})
    return {"titre": f"Rapport de campagne – {c.intitule}",
            "meta": [("Campagne", c.id), ("Questionnaire", f"{q.intitule} ({q.id}, v{q.version})" if q else "Non renseigné"),
                     ("Services ayant répondu", str(len(reponses)))],
            "sections": sections, "version": c.version, "donnees_fictives": c.donnees_fictives,
            "questions": questions, "reponses": reponses}


@router.get("/audits/campagnes/{id_}/rapport")
def rapport(request: Request, id_: str, db: Session = Depends(get_db), u: Utilisateur = Depends(utilisateur_courant)):
    c = _campagne(db, u, id_)
    return rendu(request, "audits/rapport.html", {"rubrique": "audits", "c": c, "rep": _rapport(db, u, c)})


@router.get("/audits/campagnes/{id_}/rapport/{fmt}")
def rapport_export(id_: str, fmt: str, db: Session = Depends(get_db), u: Utilisateur = Depends(utilisateur_courant)):
    c = _campagne(db, u, id_)
    rep = _rapport(db, u, c)
    donnees = {"campagne": c.id, "reponses": [{"id": r.id, "service": r.extra.get("service_libelle"),
                                               "reponses": r.extra.get("reponses")} for r in rep.pop("reponses")]}
    rep.pop("questions")
    sv.journaliser(db, "export", u.id, "campagne_audit", c.id, detail=f"rapport {fmt}")
    db.commit()
    return exporter(rep, fmt, f"rapport_{c.id}", donnees)
