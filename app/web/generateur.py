"""Générateur de mentions : questionnaire guidé → trame de mention fondée sur les articles 13 et 14 du RGPD."""
from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException, Request
from fastapi.responses import RedirectResponse
from sqlalchemy.orm import Session

from app.core import enregistrements as en
from app.core import services as sv
from app.core.generateur import generer, regles
from app.core.securite import exiger_ecriture, peut_ecrire_metier, utilisateur_courant
from app.core.types import TYPES
from app.db import get_db
from app.models import Utilisateur, maintenant
from app.web.commun import rendu

router = APIRouter()


@router.get("/generateur")
def page(request: Request, u: Utilisateur = Depends(utilisateur_courant)):
    reponses = {q["cle"]: request.query_params.get(q["cle"], "") for q in regles()["questions"]}
    resultat = generer(reponses) if any(reponses.values()) else None
    return rendu(request, "generateur/page.html", {"rubrique": "generateur", "r": regles(), "reponses": reponses,
                                                   "resultat": resultat, "peut_ecrire": peut_ecrire_metier(u)})


@router.post("/generateur/creer-mention")
async def creer_mention(request: Request, db: Session = Depends(get_db), u: Utilisateur = Depends(utilisateur_courant)):
    exiger_ecriture(u)
    form = await request.form()
    reponses = {q["cle"]: form.get(q["cle"], "") for q in regles()["questions"]}
    res = generer(reponses)
    if not res["complet"]:
        raise HTTPException(400, "Répondez à toutes les questions avant de créer la mention.")
    intitule = (form.get("intitule") or "").strip() or "Mention d'information (trame générée)"
    source = {"type": "saisie_directe", "ref_id": None, "localisation": f"RGPD art. {res['article']}",
              "extrait": f"Trame produite par le générateur de mentions (règles v{res['version_regles']}) à partir des réponses saisies par "
                         f"{u.nom_affiche}. Passages [À compléter] à rédiger.", "ajoute_le": maintenant().isoformat()}
    obj = en.creer(db, TYPES["mention"], intitule, u,
                   champs_initiaux={"texte": {"valeur": res["texte"], "statut": "renseigne", "sources": [source],
                                              "origine": "generateur_regles"}})
    extra = dict(obj.extra or {})
    extra["generateur"] = {"reponses": reponses, "version_regles": res["version_regles"]}
    obj.extra = extra
    sv.journaliser(db, "generation", u.id, "mention", obj.id, detail="Trame créée par le générateur de mentions")
    db.commit()
    return RedirectResponse(f"/elements/mention/{obj.id}", status_code=303)
