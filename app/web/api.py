"""API JSON en lecture seule (structures documentées dans docs/structures-json.md).

Prévue pour de futures intégrations (dont les agents de phase 2). Mêmes règles d'accès que
l'interface : session authentifiée et filtrage des éléments confidentiels. Aucune écriture.
"""
from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.core import enregistrements as en
from app.core import services as sv
from app.core.securite import exiger_visible, filtre_visibilite, utilisateur_courant
from app.core.types import TYPES
from app.db import get_db
from app.models import Document, Enregistrement, ModeleChamps, Referentiel, Utilisateur

router = APIRouter(prefix="/api")


@router.get("/types")
def types(u: Utilisateur = Depends(utilisateur_courant)):
    return [{"code": t.code, "libelle": t.libelle, "prefixe": t.prefixe, "statuts": t.statuts, "parent": t.parent,
             "lignes": [c.cle for c in t.lignes]} for t in TYPES.values()]


@router.get("/modeles/{cible}")
def modele(cible: str, db: Session = Depends(get_db), u: Utilisateur = Depends(utilisateur_courant)):
    m = db.query(ModeleChamps).filter_by(cible=cible).first()
    if m is None:
        raise HTTPException(404, "Modèle introuvable")
    return {"id": m.id, "cible": m.cible, "version": m.version, "etat": m.etat, "champs": m.champs}


@router.get("/elements/{type_}")
def elements(type_: str, db: Session = Depends(get_db), u: Utilisateur = Depends(utilisateur_courant)):
    if type_ not in TYPES:
        raise HTTPException(404, "Type inconnu")
    objs = filtre_visibilite(db.query(Enregistrement).filter_by(type=type_, archive=False), Enregistrement, u).all()
    return [{"id": o.id, "intitule": o.intitule, "version": o.version, "etat_validation": o.etat_validation,
             "statut": sv.libelle_entree(db, o.statut_id) or None, "modifie_le": o.modifie_le.isoformat()} for o in objs]


@router.get("/elements/{type_}/{id_}")
def element(type_: str, id_: str, db: Session = Depends(get_db), u: Utilisateur = Depends(utilisateur_courant)):
    o = db.get(Enregistrement, id_)
    if o is None or o.type != type_:
        raise HTTPException(404, "Élément introuvable")
    exiger_visible(u, o)
    return en.export_json(db, o)


@router.get("/documents/{id_}")
def document(id_: str, db: Session = Depends(get_db), u: Utilisateur = Depends(utilisateur_courant)):
    d = db.get(Document, id_)
    exiger_visible(u, d)
    return {"id": d.id, "titre": d.titre, "origine": d.origine, "source_pour_agents": d.source_pour_agents,
            "categorie": sv.libelle_entree(db, d.categorie_id) or None, "nature": sv.libelle_entree(db, d.nature_id) or None,
            "annee": d.annee, "source": d.source, "source_url": d.source_url, "mots_cles": d.mots_cles,
            "version_en_vigueur": d.version_en_vigueur, "structure": d.structure,
            "versions": [{"numero": v.numero, "nom_original": v.nom_original, "type_mime": v.type_mime,
                          "taille_octets": v.taille_octets, "sha256": v.sha256, "texte_indexe": v.texte_indexe} for v in d.versions]}


@router.get("/referentiels/{code}")
def referentiel(code: str, db: Session = Depends(get_db), u: Utilisateur = Depends(utilisateur_courant)):
    r = db.get(Referentiel, code)
    if r is None:
        raise HTTPException(404, "Référentiel introuvable")
    return {"code": r.code, "libelle": r.libelle, "entrees": [
        {"id": e.id, "libelle": e.libelle, "attributs": e.attributs, "etat": e.etat, "source": e.source}
        for e in sv.entrees(db, code)]}
