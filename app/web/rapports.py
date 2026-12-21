"""Rapport d'activité du DPO : liste, création, éditeur, validation (figeage), exports, activités manuelles."""
from __future__ import annotations

from datetime import date

from fastapi import APIRouter, Depends, HTTPException, Request
from fastapi.responses import RedirectResponse
from sqlalchemy.orm import Session

from app.config import parametres
from app.core import rapport as rp
from app.core import services as sv
from app.core.exports import exporter, vers_pdf
from app.core.ged import archiver_produit
from app.core.securite import (exiger_ecriture, exiger_visible, filtre_visibilite, peut_ecrire_metier, peut_voir,
                               utilisateur_courant)
from app.db import get_db
from app.models import ActiviteManuelle, RapportActivite, Utilisateur, maintenant
from app.web.commun import lire_date, lire_float, rendu

router = APIRouter()


def charger(db: Session, u: Utilisateur, id_: str) -> RapportActivite:
    r = db.get(RapportActivite, id_)
    exiger_visible(u, r)
    return r


@router.get("/rapports")
def liste(request: Request, db: Session = Depends(get_db), u: Utilisateur = Depends(utilisateur_courant)):
    rapports = filtre_visibilite(db.query(RapportActivite), RapportActivite, u).order_by(RapportActivite.periode_fin.desc()).all()
    return rendu(request, "rapports/liste.html", {"rubrique": "rapport", "rapports": rapports,
                                                  "peut_ecrire": peut_ecrire_metier(u), "nom": lambda i: sv.nom_utilisateur(db, i)})


@router.get("/rapports/nouveau")
def formulaire_nouveau(request: Request, u: Utilisateur = Depends(utilisateur_courant)):
    exiger_ecriture(u)
    aujourd_hui = date.today()
    return rendu(request, "rapports/nouveau.html", {"rubrique": "rapport", "debut": date(aujourd_hui.year, 1, 1),
                                                    "fin": aujourd_hui})


@router.post("/rapports/nouveau")
async def creer(request: Request, db: Session = Depends(get_db), u: Utilisateur = Depends(utilisateur_courant)):
    exiger_ecriture(u)
    form = await request.form()
    debut, fin = lire_date(form.get("debut")), lire_date(form.get("fin"))
    intitule = (form.get("intitule") or "").strip()
    if not intitule or not debut or not fin or debut > fin:
        raise HTTPException(400, "Intitulé et période valide (début ≤ fin) obligatoires.")
    modele = db.get(RapportActivite, form.get("reprendre_plan") or "")
    plan = rp.plan_initial()
    if modele is not None and peut_voir(u, modele):
        plan = [dict(s, texte="") for s in modele.plan]
    r = RapportActivite(id=sv.nouvel_id(db, "rap"), intitule=intitule[:300], periode_debut=debut, periode_fin=fin,
                        niveau="agrege", plan=plan, indicateurs=list(modele.indicateurs) if modele else [],
                        responsable_id=u.id, cree_par=u.id, donnees_fictives=parametres.donnees_fictives)
    db.add(r)
    sv.journaliser(db, "creation", u.id, "rapport", r.id)
    db.commit()
    return RedirectResponse(f"/rapports/{r.id}/modifier", status_code=303)


@router.get("/rapports/activites")
def activites_manuelles(request: Request, db: Session = Depends(get_db), u: Utilisateur = Depends(utilisateur_courant)):
    acts = [a for a in db.query(ActiviteManuelle).order_by(ActiviteManuelle.date.desc()).all() if peut_voir(u, a)]
    return rendu(request, "rapports/activites.html", {"rubrique": "rapport", "activites": acts, "categories": rp.CATEGORIES,
                                                      "peut_ecrire": peut_ecrire_metier(u), "nom": lambda i: sv.nom_utilisateur(db, i)})


@router.post("/rapports/activites")
async def ajouter_activite(request: Request, db: Session = Depends(get_db), u: Utilisateur = Depends(utilisateur_courant)):
    exiger_ecriture(u)
    form = await request.form()
    d = lire_date(form.get("date"))
    libelle = (form.get("libelle") or "").strip()
    categorie = form.get("categorie") or "autre"
    if not d or not libelle or categorie not in rp.CATEGORIES:
        raise HTTPException(400, "Date, libellé et catégorie valides obligatoires.")
    objet = (form.get("objet") or "").strip()
    objet_type = objet_id = None
    if objet:
        from app.web.elements import resoudre_saisie
        objet_type, objet_id = resoudre_saisie(db, objet)
        if objet_type is None:
            raise HTTPException(400, f"Élément « {objet} » introuvable. Laissez le champ vide si l'activité n'a pas d'élément associé.")
        exiger_visible(u, sv.charger_objet(db, objet_type, objet_id))
    a = ActiviteManuelle(id=sv.nouvel_id(db, "act"), date=d, libelle=libelle[:300], categorie=categorie,
                         description=(form.get("description") or "").strip() or None, duree_h=lire_float(form.get("duree_h")),
                         objet_type=objet_type, objet_id=objet_id,
                         confidentialite="confidentiel" if form.get("confidentiel") else "interne", cree_par=u.id)
    db.add(a)
    sv.journaliser(db, "creation", u.id, "activite_manuelle", a.id)
    db.commit()
    return RedirectResponse("/rapports/activites", status_code=303)


@router.post("/rapports/activites/{id_}/supprimer")
def supprimer_activite(id_: str, db: Session = Depends(get_db), u: Utilisateur = Depends(utilisateur_courant)):
    exiger_ecriture(u)
    a = db.get(ActiviteManuelle, id_)
    exiger_visible(u, a)
    db.delete(a)
    sv.journaliser(db, "suppression", u.id, "activite_manuelle", id_)
    db.commit()
    return RedirectResponse("/rapports/activites", status_code=303)


@router.get("/rapports/{id_}")
def voir(request: Request, id_: str, db: Session = Depends(get_db), u: Utilisateur = Depends(utilisateur_courant)):
    r = charger(db, u, id_)
    c = rp.contenu(db, r, u)
    return rendu(request, "rapports/voir.html", {
        "rubrique": "rapport", "r": r, "c": c, "categories": rp.CATEGORIES, "peut_ecrire": peut_ecrire_metier(u),
        "nom": lambda i: sv.nom_utilisateur(db, i), "historique": sv.historique(db, "rapport", id_),
        "autres": filtre_visibilite(db.query(RapportActivite), RapportActivite, u).filter(RapportActivite.id != id_)
        .order_by(RapportActivite.periode_fin.desc()).all()})


@router.get("/rapports/{id_}/modifier")
def editeur(request: Request, id_: str, db: Session = Depends(get_db), u: Utilisateur = Depends(utilisateur_courant)):
    exiger_ecriture(u)
    r = charger(db, u, id_)
    if r.etat == "valide":
        raise HTTPException(409, "Ce rapport est validé et figé : il ne peut plus être modifié. Créez un nouveau rapport en reprenant son plan.")
    activites = rp.consolider(db, u, r.periode_debut, r.periode_fin)
    inds = rp.calculer_indicateurs(db, u, r.periode_debut, r.periode_fin, activites)
    return rendu(request, "rapports/editeur.html", {"rubrique": "rapport", "r": r, "activites": activites, "indicateurs": inds,
                                                    "categories": rp.CATEGORIES, "blocs": rp.BLOCS,
                                                    "utilisateurs": db.query(Utilisateur).filter_by(actif=True).all()})


@router.post("/rapports/{id_}/modifier")
async def enregistrer(request: Request, id_: str, db: Session = Depends(get_db), u: Utilisateur = Depends(utilisateur_courant)):
    exiger_ecriture(u)
    r = charger(db, u, id_)
    if r.etat == "valide":
        raise HTTPException(409, "Ce rapport est validé et figé.")
    form = await request.form()
    try:
        if int(form.get("revision") or 0) != r.revision:
            raise HTTPException(409, "Ce rapport a été modifié par quelqu'un d'autre depuis votre ouverture. Rechargez la page.")
    except ValueError:
        pass
    debut, fin = lire_date(form.get("debut")), lire_date(form.get("fin"))
    if not debut or not fin or debut > fin:
        raise HTTPException(400, "Période invalide.")
    plan = []
    n = int(form.get("nb_lignes") or 0)
    for i in range(n):
        if form.get(f"l{i}__supprimer"):
            continue
        titre = (form.get(f"l{i}__titre") or "").strip()
        texte = (form.get(f"l{i}__texte") or "").strip()
        bloc = form.get(f"l{i}__bloc") or "aucun"
        if not titre and not texte:
            continue
        try:
            ordre = float(form.get(f"l{i}__ordre") or i + 1)
        except ValueError:
            ordre = i + 1
        plan.append({"id": form.get(f"l{i}__id") or f"s{i + 1}-{len(plan)}", "niveau": 2 if form.get(f"l{i}__niveau") == "2" else 1,
                     "titre": titre[:300] or "Sans titre", "texte": texte[:20000],
                     "bloc": bloc if bloc in rp.BLOCS else "aucun",
                     "categorie": form.get(f"l{i}__categorie") if form.get(f"l{i}__categorie") in rp.CATEGORIES else None,
                     "_ordre": ordre})
    plan.sort(key=lambda s: s["_ordre"])
    for s in plan:
        s.pop("_ordre")
    avant = {"intitule": r.intitule, "periode": f"{r.periode_debut}–{r.periode_fin}", "niveau": r.niveau, "plan": r.plan,
             "exclues": r.activites_exclues, "indicateurs": r.indicateurs}
    r.intitule = (form.get("intitule") or r.intitule).strip()[:300]
    r.periode_debut, r.periode_fin = debut, fin
    r.niveau = "detaille" if form.get("niveau") == "detaille" else "agrege"
    r.plan = plan
    affichees = set(form.getlist("activites_affichees"))
    incluses = set(form.getlist("activites_incluses"))
    # On ne conserve que les exclusions d'activités affichées, plus celles d'activités hors écran déjà exclues
    r.activites_exclues = sorted((set(r.activites_exclues or []) - affichees) | (affichees - incluses))
    r.indicateurs = form.getlist("indicateurs")
    r.confidentialite = "confidentiel" if form.get("confidentialite") == "confidentiel" else "interne"
    r.acces_ids = [i for i in form.getlist("acces_ids") if i]
    apres = {"intitule": r.intitule, "periode": f"{r.periode_debut}–{r.periode_fin}", "niveau": r.niveau, "plan": r.plan,
             "exclues": r.activites_exclues, "indicateurs": r.indicateurs}
    diff = sv.differences(avant, apres)
    if diff:
        r.revision += 1
        r.modifie_le = maintenant()
        sv.journaliser(db, "modification", u.id, "rapport", r.id, changements=diff)
    db.commit()
    cible = f"/rapports/{id_}/modifier" if form.get("rester") else f"/rapports/{id_}"
    return RedirectResponse(cible, status_code=303)


@router.post("/rapports/{id_}/valider")
async def valider(request: Request, id_: str, db: Session = Depends(get_db), u: Utilisateur = Depends(utilisateur_courant)):
    exiger_ecriture(u)
    r = charger(db, u, id_)
    if r.etat == "valide":
        raise HTTPException(409, "Ce rapport est déjà validé.")
    form = await request.form()
    c = rp.contenu(db, r, u)
    c["etat"] = "valide"
    c["valide_le"] = maintenant().isoformat()
    c["valide_par"] = u.nom_affiche
    r.instantane = c
    r.etat = "valide"
    r.valide_par, r.valide_le = u.id, maintenant()
    r.revision += 1
    sv.journaliser(db, "validation", u.id, "rapport", r.id, detail="Rapport validé et figé")
    if form.get("archiver_ged"):
        pdf = vers_pdf(rp.representation(c))
        doc = archiver_produit(db, u, f"Rapport d'activité – {r.intitule}", f"{r.id}.pdf", pdf, r.id,
                               None, r.confidentialite)
        r.document_id = doc.id
    db.commit()
    return RedirectResponse(f"/rapports/{id_}", status_code=303)


@router.get("/rapports/{id_}/export/{fmt}")
def exporter_rapport(id_: str, fmt: str, db: Session = Depends(get_db), u: Utilisateur = Depends(utilisateur_courant)):
    r = charger(db, u, id_)
    c = rp.contenu(db, r, u)
    rep = rp.representation_indicateurs(c) if fmt == "xlsx" else rp.representation(c)
    sv.journaliser(db, "export", u.id, "rapport", r.id, detail=fmt)
    db.commit()
    return exporter(rep, fmt, f"{r.id}_{'valide' if r.etat == 'valide' else 'brouillon'}", c)
