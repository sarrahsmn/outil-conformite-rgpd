"""Tableau de bord et recherche globale."""
from __future__ import annotations

from fastapi import APIRouter, Depends, Request
from sqlalchemy.orm import Session

from app.core import services as sv
from app.core.a_traiter import a_traiter
from app.core.indicateurs import tableau_de_bord
from app.core.securite import peut_voir, utilisateur_courant
from app.core.types import TYPES
from app.db import get_db
from app.models import Evenement, Utilisateur
from app.web.commun import rendu
from app.web.elements import libelle_type

router = APIRouter()


@router.get("/")
def accueil(request: Request, db: Session = Depends(get_db), u: Utilisateur = Depends(utilisateur_courant)):
    donnees = tableau_de_bord(db, u)
    recents = []
    for e in db.query(Evenement).filter(Evenement.objet_id.isnot(None)).order_by(Evenement.le.desc()).limit(80):
        o = sv.charger_objet(db, e.objet_type, e.objet_id)
        if o is None or not peut_voir(u, o):
            continue
        recents.append({"e": e, "titre": sv.titre_objet(o), "url": sv.url_objet(e.objet_type, e.objet_id, o),
                        "type": libelle_type(e.objet_type)})
        if len(recents) >= 12:
            break
    return rendu(request, "tableau.html", {"rubrique": "tableau", **donnees, "recents": recents, "a_traiter": a_traiter(db, u),
                                           "nom": lambda i: sv.nom_utilisateur(db, i), "TYPES": TYPES})


@router.get("/recherche")
def recherche(request: Request, q: str = "", type: str = "", db: Session = Depends(get_db),
              u: Utilisateur = Depends(utilisateur_courant)):
    resultats = []
    for r in sv.rechercher(db, q):
        if type and r["objet_type"] != type:
            continue
        o = sv.charger_objet(db, r["objet_type"], r["objet_id"])
        if o is None or not peut_voir(u, o):
            continue  # filtrage des droits avant affichage : rien de confidentiel ne fuit par la recherche
        resultats.append({**r, "url": sv.url_objet(r["objet_type"], r["objet_id"], o),
                          "libelle_type": libelle_type(r["objet_type"]), "titre": sv.titre_objet(o)})
    types = sorted({(r["objet_type"], r["libelle_type"]) for r in resultats}, key=lambda x: x[1])
    return rendu(request, "recherche.html", {"q": q, "resultats": resultats, "type": type, "types": types})
