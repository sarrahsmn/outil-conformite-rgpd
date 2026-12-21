"""Dossiers de contrôle : sélection d'éléments et de documents exportée en une archive ZIP
(sommaire PDF, export PDF de chaque élément, fichiers en vigueur des documents)."""
from __future__ import annotations

import io
import json
import zipfile

from fastapi import APIRouter, Depends, HTTPException, Request
from fastapi.responses import RedirectResponse, Response
from sqlalchemy.orm import Session

from app.config import parametres
from app.core import enregistrements as en
from app.core import fichiers
from app.core import services as sv
from app.core.exports import vers_pdf
from app.core.securite import exiger_ecriture, exiger_visible, filtre_visibilite, peut_ecrire_metier, peut_voir, utilisateur_courant
from app.db import get_db
from app.models import Document, Enregistrement, Utilisateur, maintenant
from app.web.commun import rendu
from app.web.elements import libelle_type, resoudre_saisie

router = APIRouter()


def _dossier(db: Session, u: Utilisateur, id_: str) -> Enregistrement:
    d = db.get(Enregistrement, id_)
    if d is None or d.type != "dossier_controle":
        raise HTTPException(404, "Dossier introuvable")
    exiger_visible(u, d)
    return d


@router.get("/dossiers")
def liste(request: Request, db: Session = Depends(get_db), u: Utilisateur = Depends(utilisateur_courant)):
    dossiers = filtre_visibilite(db.query(Enregistrement).filter_by(type="dossier_controle", archive=False),
                                 Enregistrement, u).order_by(Enregistrement.modifie_le.desc()).all()
    return rendu(request, "dossiers/liste.html", {"rubrique": "documentation", "dossiers": dossiers, "peut_ecrire": peut_ecrire_metier(u)})


@router.post("/dossiers/nouveau")
async def creer(request: Request, db: Session = Depends(get_db), u: Utilisateur = Depends(utilisateur_courant)):
    exiger_ecriture(u)
    form = await request.form()
    intitule = (form.get("intitule") or "").strip()
    if not intitule:
        raise HTTPException(400, "L'intitulé est obligatoire.")
    d = Enregistrement(id=sv.nouvel_id(db, "dos"), type="dossier_controle", intitule=intitule[:300], champs={},
                       extra={"elements": [], "objet": (form.get("objet") or "").strip() or None},
                       confidentialite="confidentiel" if form.get("confidentiel") else "interne",
                       responsable_id=u.id, cree_par=u.id, modifie_par=u.id, donnees_fictives=parametres.donnees_fictives)
    db.add(d)
    sv.journaliser(db, "creation", u.id, "dossier_controle", d.id)
    db.commit()
    return RedirectResponse(f"/dossiers/{d.id}", status_code=303)


def _elements(db: Session, u: Utilisateur, d: Enregistrement) -> list[dict]:
    res = []
    for item in (d.extra or {}).get("elements", []):
        o = sv.charger_objet(db, item["type"], item["id"])
        res.append({**item, "obj": o, "visible": o is not None and peut_voir(u, o), "titre": sv.titre_objet(o),
                    "url": sv.url_objet(item["type"], item["id"], o), "libelle_type": libelle_type(item["type"])})
    return res


@router.get("/dossiers/{id_}")
def fiche(request: Request, id_: str, db: Session = Depends(get_db), u: Utilisateur = Depends(utilisateur_courant)):
    d = _dossier(db, u, id_)
    return rendu(request, "dossiers/fiche.html", {"rubrique": "documentation", "d": d, "elements": _elements(db, u, d),
                                                  "peut_ecrire": peut_ecrire_metier(u), "historique": sv.historique(db, "dossier_controle", id_),
                                                  "nom": lambda i: sv.nom_utilisateur(db, i)})


@router.post("/dossiers/{id_}/elements")
async def ajouter(request: Request, id_: str, db: Session = Depends(get_db), u: Utilisateur = Depends(utilisateur_courant)):
    exiger_ecriture(u)
    d = _dossier(db, u, id_)
    form = await request.form()
    extra = dict(d.extra or {})
    elements = list(extra.get("elements", []))
    if form.get("retirer"):
        elements = [e for e in elements if e["id"] != form.get("retirer")]
    else:
        for saisie in (form.get("ids") or "").replace(",", " ").split():
            t, i = resoudre_saisie(db, saisie)
            if t is None or t in ("tache", "projet", "referentiel", "dossier_controle"):
                raise HTTPException(400, f"« {saisie} » : seuls des éléments métier et des documents peuvent être ajoutés.")
            exiger_visible(u, sv.charger_objet(db, t, i))
            if not any(e["id"] == i for e in elements):
                elements.append({"type": t, "id": i})
    extra["elements"] = elements
    d.extra = extra
    d.revision += 1
    d.modifie_le, d.modifie_par = maintenant(), u.id
    sv.journaliser(db, "modification", u.id, "dossier_controle", d.id, detail=f"{len(elements)} élément(s)")
    db.commit()
    return RedirectResponse(f"/dossiers/{id_}", status_code=303)


@router.get("/dossiers/{id_}/zip")
def exporter_zip(id_: str, db: Session = Depends(get_db), u: Utilisateur = Depends(utilisateur_courant)):
    d = _dossier(db, u, id_)
    elements = [e for e in _elements(db, u, d) if e["visible"]]
    tampon = io.BytesIO()
    lignes_sommaire = []
    manifeste = {"dossier": d.id, "intitule": d.intitule, "genere_le": maintenant().isoformat(), "genere_par": u.id,
                 "donnees_fictives": d.donnees_fictives, "contenu": []}
    with zipfile.ZipFile(tampon, "w", zipfile.ZIP_DEFLATED) as z:
        for n, e in enumerate(elements, 1):
            o = e["obj"]
            if isinstance(o, Document):
                v = next((x for x in o.versions if x.numero == o.version_en_vigueur), None)
                if v is None:
                    lignes_sommaire.append([n, e["libelle_type"], o.id, o.titre, "Aucun fichier déposé"])
                    continue
                nom = f"{n:02d}_{o.id}_{fichiers.nom_telechargement(v.nom_original)}"
                z.write(fichiers.chemin_stocke(v.nom_stocke), nom)
                lignes_sommaire.append([n, e["libelle_type"], o.id, o.titre, nom])
                manifeste["contenu"].append({"fichier": nom, "document": o.id, "version": v.numero, "sha256": v.sha256})
            else:
                nom = f"{n:02d}_{o.id}.pdf"
                z.writestr(nom, vers_pdf(en.representation(db, o)))
                z.writestr(f"{n:02d}_{o.id}.json", json.dumps(en.export_json(db, o), ensure_ascii=False, indent=2, default=str))
                lignes_sommaire.append([n, e["libelle_type"], o.id, o.intitule, nom])
                manifeste["contenu"].append({"fichier": nom, "element": o.id, "version": o.version, "etat": o.etat_validation})
        sommaire = {"titre": f"Dossier de contrôle – {d.intitule}",
                    "meta": [("Identifiant", d.id), ("Objet", (d.extra or {}).get("objet") or "Non renseigné"),
                             ("Éléments", str(len(elements)))],
                    "sections": [{"titre": "Sommaire", "tableau": {"entetes": ["N°", "Type", "Identifiant", "Intitulé", "Fichier"],
                                                                     "lignes": lignes_sommaire}}],
                    "version": None, "donnees_fictives": d.donnees_fictives}
        z.writestr("00_sommaire.pdf", vers_pdf(sommaire))
        z.writestr("manifeste.json", json.dumps(manifeste, ensure_ascii=False, indent=2))
    sv.journaliser(db, "export", u.id, "dossier_controle", d.id, detail=f"zip ({len(elements)} éléments)")
    db.commit()
    return Response(tampon.getvalue(), media_type="application/zip",
                    headers={"Content-Disposition": f'attachment; filename="{d.id}.zip"'})
