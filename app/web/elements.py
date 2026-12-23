"""Pages génériques des éléments métier : liste, création, fiche, modification, versions, exports."""
from __future__ import annotations

import re

from fastapi import APIRouter, Depends, HTTPException, Request
from fastapi.responses import RedirectResponse
from sqlalchemy.orm import Session

from app.core import champs as ch
from app.core import enregistrements as en
from app.core import services as sv
from app.core.exports import exporter
from app.core.securite import (peut_voir, exiger_ecriture, exiger_visible, filtre_visibilite, peut_ecrire_metier,
                               utilisateur_courant)
from app.core.sections import grouper
from app.core.types import TYPES, type_ou_404
from app.db import get_db
from app.models import (Document, Enregistrement, Tache, Utilisateur, VersionEnregistrement)
from app.web.commun import rendu

router = APIRouter()

# Types créés avec un assistant en étapes (une étape par section de la fiche)
ASSISTANTS = ("demande", "violation")


def charger(db: Session, u: Utilisateur, type_: str, id_: str) -> Enregistrement:
    obj = db.get(Enregistrement, id_)
    if obj is None or obj.type != type_:
        raise HTTPException(404, "Élément introuvable")
    exiger_visible(u, obj)
    return obj


def enfants_types(code: str) -> list:
    return [t for t in TYPES.values() if t.parent == code]


@router.get("/documentation")
def hub_documentation(request: Request, db: Session = Depends(get_db), u: Utilisateur = Depends(utilisateur_courant)):
    return _hub(request, db, u, "documentation", ["fiche_traitement", "aipd", "politique", "mention"])


@router.get("/contrats")
def hub_contrats(request: Request, db: Session = Depends(get_db), u: Utilisateur = Depends(utilisateur_courant)):
    return _hub(request, db, u, "contrats", ["contrat", "analyse_contrat", "redaction_contrat", "clause"])


def _hub(request, db, u, rubrique, codes):
    cartes = []
    for c in codes:
        t = TYPES[c]
        q = filtre_visibilite(db.query(Enregistrement).filter_by(type=c, archive=False), Enregistrement, u)
        objets = q.all()
        defs = en.definitions(db, c)
        manquants = sum(ch.compter(o.champs, defs)["manquant"] for o in objets)
        cartes.append({"type": t, "nombre": len(objets), "manquants": manquants})
    return rendu(request, "records/hub.html", {"rubrique": rubrique, "cartes": cartes})


@router.get("/elements/{type_}")
def liste(request: Request, type_: str, q: str = "", statut: str = "", archives: int = 0, tri: str = "modifie",
          parent: str = "", db: Session = Depends(get_db), u: Utilisateur = Depends(utilisateur_courant)):
    t = type_ou_404(type_)
    requete = db.query(Enregistrement).filter_by(type=type_, archive=bool(archives))
    requete = filtre_visibilite(requete, Enregistrement, u)
    if statut:
        requete = requete.filter(Enregistrement.statut_id == statut)
    if parent:
        requete = requete.filter(Enregistrement.parent_id == parent)
    if q:
        ids = [r["objet_id"] for r in sv.rechercher(db, q) if r["objet_type"] == type_]
        requete = requete.filter(Enregistrement.id.in_(ids or ["-"]))
    ordre = {"modifie": Enregistrement.modifie_le.desc(), "intitule": Enregistrement.intitule,
             "id": Enregistrement.id, "cree": Enregistrement.cree_le.desc()}.get(tri, Enregistrement.modifie_le.desc())
    objets = requete.order_by(ordre).all()
    defs = en.definitions(db, type_)
    lignes = [{"obj": o, "compte": ch.compter(o.champs, defs), "statut": sv.libelle_entree(db, o.statut_id),
               "responsable": sv.nom_utilisateur(db, o.responsable_id),
               "parent": db.get(Enregistrement, o.parent_id) if o.parent_id else None} for o in objets]
    return rendu(request, "records/liste.html", {
        "rubrique": "politique" if t.code == "politique" else t.rubrique, "t": t, "lignes": lignes, "q": q, "statut": statut, "archives": archives,
        "tri": tri, "statuts": sv.entrees(db, t.statuts) if t.statuts else [], "parent": parent,
        "peut_ecrire": peut_ecrire_metier(u), "modele": en.modele(db, type_),
    })


@router.get("/elements/{type_}/nouveau")
def formulaire_creation(request: Request, type_: str, parent: str = "", db: Session = Depends(get_db),
                        u: Utilisateur = Depends(utilisateur_courant)):
    t = type_ou_404(type_)
    exiger_ecriture(u)
    parents = []
    if t.parent:
        parents = filtre_visibilite(db.query(Enregistrement).filter_by(type=t.parent, archive=False),
                                    Enregistrement, u).order_by(Enregistrement.intitule).all()
    contexte = {"rubrique": "politique" if t.code == "politique" else t.rubrique, "t": t, "parents": parents, "parent": parent}
    if t.code in ASSISTANTS:
        from types import SimpleNamespace
        vide = SimpleNamespace(id=None, champs={})
        contexte["sections"] = grouper(type_, preparer_champs(db, u, vide, en.definitions(db, type_)))
        contexte["documents"] = filtre_visibilite(db.query(Document).filter_by(archive=False), Document, u).order_by(Document.titre).all()
        return rendu(request, "records/assistant.html", contexte)
    return rendu(request, "records/nouveau.html", contexte)


@router.post("/elements/{type_}/nouveau")
async def creation(request: Request, type_: str, db: Session = Depends(get_db),
                   u: Utilisateur = Depends(utilisateur_courant)):
    t = type_ou_404(type_)
    exiger_ecriture(u)
    form = await request.form()
    intitule = (form.get("intitule") or "").strip()
    if not intitule:
        raise HTTPException(400, "L'intitulé est obligatoire.")
    parent_id = (form.get("parent_id") or "").strip() or None
    if t.parent and parent_id:
        p = db.get(Enregistrement, parent_id)
        if p is None or p.type != t.parent:
            raise HTTPException(400, "Élément parent invalide.")
    defs = en.definitions(db, type_)
    initiaux = en.lire_champs(form, defs, {}) if form.get("assistant") else None
    obj = en.creer(db, t, intitule, u, parent_id, champs_initiaux=initiaux)
    lien_type, lien_id = form.get("lier_type"), form.get("lier_id")
    if lien_type and lien_id:
        sv.lier(db, obj.type, obj.id, lien_type, lien_id, u.id)
    for d in defs if initiaux else []:
        if d.get("type") == "lien":
            for cible in initiaux[d["cle"]]["valeur"] or []:
                cible_obj = db.get(Enregistrement, cible)
                if cible_obj and peut_voir(u, cible_obj):
                    sv.lier(db, obj.type, obj.id, cible_obj.type, cible_obj.id, u.id)
    db.commit()
    return RedirectResponse(f"/elements/{type_}/{obj.id}", status_code=303)


@router.get("/elements/{type_}/registre/{fmt}")
def export_registre(type_: str, fmt: str, db: Session = Depends(get_db), u: Utilisateur = Depends(utilisateur_courant)):
    t = type_ou_404(type_)
    if not t.registre:
        raise HTTPException(400, "Pas de registre pour ce type d'élément.")
    objets = filtre_visibilite(db.query(Enregistrement).filter_by(type=type_, archive=False),
                               Enregistrement, u).order_by(Enregistrement.id).all()
    rep = en.representation_registre(db, t, objets)
    sv.journaliser(db, "export", u.id, type_, None, detail=f"registre {fmt} ({len(objets)} éléments)")
    db.commit()
    donnees = {"schema": f"registre_{type_}", "version_schema": en.VERSION_SCHEMA,
               "elements": [en.export_json(db, o) for o in objets]}
    return exporter(rep, fmt, f"registre_{type_}", donnees, t.registre)


@router.get("/elements/{type_}/registre")
def page_registre(request: Request, type_: str, db: Session = Depends(get_db), u: Utilisateur = Depends(utilisateur_courant)):
    t = type_ou_404(type_)
    if not t.registre:
        raise HTTPException(404, "Pas de registre pour ce type d'élément.")
    objets = filtre_visibilite(db.query(Enregistrement).filter_by(type=type_, archive=False),
                               Enregistrement, u).order_by(Enregistrement.id).all()
    rep = en.representation_registre(db, t, objets)
    return rendu(request, "records/registre.html", {"rubrique": "politique" if t.code == "politique" else t.rubrique, "t": t, "rep": rep})


@router.get("/elements/{type_}/{id_}")
def fiche(request: Request, type_: str, id_: str, db: Session = Depends(get_db),
          u: Utilisateur = Depends(utilisateur_courant)):
    t = type_ou_404(type_)
    obj = charger(db, u, type_, id_)
    defs = en.definitions(db, type_)
    r = en.resolveur(db)
    champs_aff = preparer_champs(db, u, obj, defs)
    liens = []
    for lt, lid in sv.liens_de(db, type_, id_):
        o = sv.charger_objet(db, lt, lid)
        if o is None or exiger_visible_bool(u, o):
            liens.append({"type": lt, "id": lid, "titre": sv.titre_objet(o), "url": sv.url_objet(lt, lid, o),
                          "libelle_type": libelle_type(lt), "obj": o})
    taches = [l for l in liens if l["type"] == "tache" and l["obj"] is not None]
    autres = [l for l in liens if l["type"] != "tache"]
    enfants = []
    for et in enfants_types(type_):
        objs = filtre_visibilite(db.query(Enregistrement).filter_by(type=et.code, parent_id=id_, archive=False),
                                 Enregistrement, u).all()
        enfants.append({"t": et, "objets": objs})
    versions = db.query(VersionEnregistrement).filter_by(enregistrement_id=id_).order_by(VersionEnregistrement.numero.desc()).all()
    clauses = {c.id: c for c in db.query(Enregistrement).filter_by(type="clause").all()} if t.lignes else {}
    from app.core.services import entrees
    return rendu(request, "records/fiche.html", {
        "rubrique": "politique" if t.code == "politique" else t.rubrique, "t": t, "obj": obj, "champs": champs_aff, "compte": ch.compter(obj.champs, defs),
        "sections": grouper(type_, champs_aff),
        "documents": filtre_visibilite(db.query(Document).filter_by(archive=False), Document, u).order_by(Document.titre).all() if peut_ecrire_metier(u) else [],
        "statut": sv.libelle_entree(db, obj.statut_id), "responsable": sv.nom_utilisateur(db, obj.responsable_id),
        "valide_par": sv.nom_utilisateur(db, obj.valide_par),
        "taches": [dict(l, nature=sv.nature_statut(db, l["obj"].statut_id), statut=sv.libelle_entree(db, l["obj"].statut_id)) for l in taches],
        "liens": autres, "enfants": enfants, "versions": versions,
        "historique": sv.historique(db, type_, id_), "commentaires": sv.commentaires(db, type_, id_),
        "nom": lambda i: sv.nom_utilisateur(db, i), "resoudre": r, "parent": db.get(Enregistrement, obj.parent_id) if obj.parent_id else None,
        "peut_ecrire": peut_ecrire_metier(u), "clauses": clauses,
        "utilisateurs": db.query(Utilisateur).filter_by(actif=True).order_by(Utilisateur.nom_affiche).all(),
        "statuts_tache": entrees(db, "statuts_tache"),
        "modele": en.modele(db, type_),
        "reponses": db.query(Enregistrement).filter_by(type="reponse_audit", parent_id=id_).all() if type_ == "campagne_audit" else [],
        "a_revoir": (obj.extra or {}).get("a_revoir") if type_ == "politique" else None,
    })


def preparer_champs(db: Session, u: Utilisateur, obj: Enregistrement, defs: list[dict]) -> list[dict]:
    """Pour chaque champ : définition, valeur, choix possibles et sources (avec leurs documents ou éléments)."""
    r = en.resolveur(db)
    res = []
    for d in defs:
        c = ch.normaliser(obj.champs.get(d["cle"]))
        options = []
        if d.get("type") in ("referentiel", "referentiel_multiple") and d.get("referentiel"):
            options = [(e.id, e.libelle) for e in sv.entrees(db, d["referentiel"])]
            v = c["valeur"]
            for i in (v if isinstance(v, list) else [v] if v else []):
                if i not in [o[0] for o in options]:
                    options.append((i, sv.libelle_entree(db, i)))
        elif d.get("type") == "lien" and d.get("lien_type"):
            objs = filtre_visibilite(db.query(Enregistrement).filter_by(type=d["lien_type"], archive=False),
                                     Enregistrement, u).order_by(Enregistrement.intitule).all()
            options = [(o.id, o.intitule) for o in objs if o.id != obj.id]
        elif d.get("type") in ("liste", "liste_multiple"):
            options = [(o, o) for o in d.get("options") or []]
        srcs = []
        for s in c.get("sources") or []:
            doc = db.get(Document, s.get("ref_id")) if s.get("type") == "document" else None
            elt = db.get(Enregistrement, s.get("ref_id")) if s.get("type") == "element" and s.get("ref_id") else None
            if elt is not None and not exiger_visible_bool(u, elt):
                elt = None
            srcs.append({"s": s, "doc": doc, "elt": elt})
        res.append({"d": d, "c": c, "options": options, "sources": srcs, "texte": ch.valeur_affichee(c, d, r),
                    "ids": c["valeur"] if d.get("type") == "lien" and isinstance(c["valeur"], list) else []})
    return res


def exiger_visible_bool(u, o) -> bool:
    from app.core.securite import peut_voir
    return peut_voir(u, o)


def libelle_type(code: str) -> str:
    if code in TYPES:
        return TYPES[code].libelle
    return {"tache": "Tâche", "projet": "Projet", "document": "Document", "referentiel": "Entrée de référentiel",
            "reponse_audit": "Réponse d'audit", "dossier_controle": "Dossier de contrôle"}.get(code, code)


@router.get("/elements/{type_}/{id_}/modifier")
def formulaire_modification(request: Request, type_: str, id_: str, db: Session = Depends(get_db),
                            u: Utilisateur = Depends(utilisateur_courant)):
    t = type_ou_404(type_)
    exiger_ecriture(u)
    obj = charger(db, u, type_, id_)
    defs = en.definitions(db, type_)
    champs_form = preparer_champs(db, u, obj, defs)
    documents = filtre_visibilite(db.query(Document).filter_by(archive=False), Document, u).order_by(Document.titre).all()
    clauses = db.query(Enregistrement).filter_by(type="clause", archive=False).order_by(Enregistrement.intitule).all()
    return rendu(request, "records/modifier.html", {
        "rubrique": "politique" if t.code == "politique" else t.rubrique, "t": t, "obj": obj, "champs": champs_form, "documents": documents,
        "statuts": sv.entrees(db, t.statuts) if t.statuts else [], "clauses": clauses, "sections": grouper(type_, champs_form),
        "utilisateurs": db.query(Utilisateur).filter_by(actif=True).order_by(Utilisateur.nom_affiche).all(),
        "modele": en.modele(db, type_),
    })


@router.post("/elements/{type_}/{id_}/champ/{cle}")
async def modifier_un_champ(request: Request, type_: str, id_: str, cle: str, db: Session = Depends(get_db),
                            u: Utilisateur = Depends(utilisateur_courant)):
    """Saisie d'un seul champ depuis la fiche (même règles que le formulaire complet)."""
    type_ou_404(type_)
    exiger_ecriture(u)
    obj = charger(db, u, type_, id_)
    if obj.archive:
        raise HTTPException(400, "Un élément archivé ne se modifie pas.")
    form = await request.form()
    en.verifier_revision(obj, form.get("revision"))
    defs = [d for d in en.definitions(db, type_) if d["cle"] == cle]
    if not defs:
        raise HTTPException(404, "Champ inconnu.")
    nouveaux = en.lire_champs(form, defs, obj.champs)
    en.mettre_a_jour(db, obj, u, champs=nouveaux)
    if defs[0].get("type") == "lien":
        for cible in nouveaux[cle]["valeur"] or []:
            cible_obj = db.get(Enregistrement, cible)
            if cible_obj:
                sv.lier(db, obj.type, obj.id, cible_obj.type, cible_obj.id, u.id)
    db.commit()
    return RedirectResponse(f"/elements/{type_}/{id_}#champ-{cle}", status_code=303)


@router.post("/elements/{type_}/{id_}/modifier")
async def modification(request: Request, type_: str, id_: str, db: Session = Depends(get_db),
                       u: Utilisateur = Depends(utilisateur_courant)):
    t = type_ou_404(type_)
    exiger_ecriture(u)
    obj = charger(db, u, type_, id_)
    form = await request.form()
    en.verifier_revision(obj, form.get("revision"))
    defs = en.definitions(db, type_)
    nouveaux = en.lire_champs(form, defs, obj.champs)
    meta = {"intitule": (form.get("intitule") or obj.intitule).strip()[:300],
            "statut_id": form.get("statut_id") or None,
            "responsable_id": form.get("responsable_id") or None,
            "confidentialite": form.get("confidentialite") if form.get("confidentialite") in ("interne", "confidentiel") else obj.confidentialite,
            "acces_ids": [i for i in form.getlist("acces_ids") if i]}
    extra = None
    if t.lignes:
        extra = {"lignes": lire_lignes(form, t)}
    en.mettre_a_jour(db, obj, u, champs=nouveaux, meta=meta, extra=extra)
    # Liens déclarés par les champs de type « lien » : synchronisés dans la table des liens
    for d in defs:
        if d.get("type") == "lien":
            for cible in nouveaux[d["cle"]]["valeur"] or []:
                cible_obj = db.get(Enregistrement, cible)
                if cible_obj:
                    sv.lier(db, obj.type, obj.id, cible_obj.type, cible_obj.id, u.id)
    db.commit()
    return RedirectResponse(f"/elements/{type_}/{id_}", status_code=303)


def lire_lignes(form, t) -> list[dict]:
    n = int(form.get("nb_lignes") or 0)
    lignes = []
    for i in range(n):
        if form.get(f"l{i}__supprimer"):
            continue
        ligne = {}
        for c in t.lignes:
            v = form.get(f"l{i}__{c.cle}")
            if c.type == "booleen":
                v = bool(v)
            else:
                v = (v or "").strip() or None
            ligne[c.cle] = v
        if any(v for k, v in ligne.items() if not isinstance(v, bool)):
            ligne["id"] = form.get(f"l{i}__id") or f"l{len(lignes) + 1}"
            lignes.append(ligne)
    # identifiants stables et uniques (utilisés par les réponses aux questionnaires)
    vus = set()
    for j, l in enumerate(lignes):
        if l["id"] in vus:
            l["id"] = f"l{j + 1}-{len(vus)}"
        vus.add(l["id"])
    return lignes


@router.post("/elements/{type_}/{id_}/valider")
async def valider(request: Request, type_: str, id_: str, db: Session = Depends(get_db),
                  u: Utilisateur = Depends(utilisateur_courant)):
    exiger_ecriture(u)
    obj = charger(db, u, type_, id_)
    form = await request.form()
    en.figer_version(db, obj, u, (form.get("commentaire") or "").strip() or None)
    db.commit()
    return RedirectResponse(f"/elements/{type_}/{id_}", status_code=303)


@router.post("/elements/{type_}/{id_}/archiver")
def archiver(type_: str, id_: str, db: Session = Depends(get_db), u: Utilisateur = Depends(utilisateur_courant)):
    exiger_ecriture(u)
    obj = charger(db, u, type_, id_)
    obj.archive = True
    obj.revision += 1
    sv.journaliser(db, "archivage", u.id, type_, id_)
    en.reindexer(db, obj)
    db.commit()
    return RedirectResponse(f"/elements/{type_}/{id_}", status_code=303)


@router.post("/elements/{type_}/{id_}/restaurer")
def restaurer(type_: str, id_: str, db: Session = Depends(get_db), u: Utilisateur = Depends(utilisateur_courant)):
    from app.core.securite import exiger_admin
    exiger_admin(u)
    obj = charger(db, u, type_, id_)
    obj.archive = False
    obj.revision += 1
    sv.journaliser(db, "restauration", u.id, type_, id_)
    en.reindexer(db, obj)
    db.commit()
    return RedirectResponse(f"/elements/{type_}/{id_}", status_code=303)


@router.get("/elements/{type_}/{id_}/export/{fmt}")
def export(type_: str, id_: str, fmt: str, version: int | None = None, db: Session = Depends(get_db),
           u: Utilisateur = Depends(utilisateur_courant)):
    t = type_ou_404(type_)
    obj = charger(db, u, type_, id_)
    snap = None
    if version:
        v = db.query(VersionEnregistrement).filter_by(enregistrement_id=id_, numero=version).first()
        if v is None:
            raise HTTPException(404, "Version introuvable")
        snap = v.instantane
    rep = en.representation(db, obj, snap)
    sv.journaliser(db, "export", u.id, type_, id_, detail=f"{fmt} v{(snap or {}).get('version', obj.version)}")
    db.commit()
    return exporter(rep, fmt, f"{obj.id}_v{rep['version']}", snap or en.export_json(db, obj), t.exports)


@router.get("/elements/{type_}/{id_}/versions/{numero}")
def voir_version(request: Request, type_: str, id_: str, numero: int, db: Session = Depends(get_db),
                 u: Utilisateur = Depends(utilisateur_courant)):
    t = type_ou_404(type_)
    obj = charger(db, u, type_, id_)
    v = db.query(VersionEnregistrement).filter_by(enregistrement_id=id_, numero=numero).first()
    if v is None:
        raise HTTPException(404, "Version introuvable")
    defs = en.definitions(db, type_)
    r = en.resolveur(db)
    actuel = en.export_json(db, obj)
    comparaison = [{"libelle": "Intitulé", "version": v.instantane.get("intitule"), "actuel": obj.intitule,
                    "change": v.instantane.get("intitule") != obj.intitule}]
    for d in defs:
        a = ch.valeur_affichee(v.instantane["champs"].get(d["cle"]), d, r)
        b = ch.valeur_affichee(actuel["champs"].get(d["cle"]), d, r)
        comparaison.append({"libelle": d["libelle"], "version": a, "actuel": b, "change": a != b})
    return rendu(request, "records/version.html", {"rubrique": "politique" if t.code == "politique" else t.rubrique, "t": t, "obj": obj, "v": v,
                                                   "comparaison": comparaison, "nom": lambda i: sv.nom_utilisateur(db, i)})


@router.post("/elements/{type_}/{id_}/commentaires")
async def commenter(request: Request, type_: str, id_: str, db: Session = Depends(get_db),
                    u: Utilisateur = Depends(utilisateur_courant)):
    from app.models import Commentaire
    obj = charger(db, u, type_, id_)
    if u.role == "lecteur":
        raise HTTPException(403, "Votre rôle ne permet pas de commenter.")
    form = await request.form()
    texte = (form.get("texte") or "").strip()
    if texte:
        db.add(Commentaire(objet_type=type_, objet_id=obj.id, auteur_id=u.id, texte=texte[:5000]))
        sv.journaliser(db, "commentaire", u.id, type_, id_)
        db.commit()
    return RedirectResponse(f"/elements/{type_}/{id_}#commentaires", status_code=303)


@router.post("/liens/ajouter")
async def ajouter_lien(request: Request, db: Session = Depends(get_db), u: Utilisateur = Depends(utilisateur_courant)):
    form = await request.form()
    a_type, a_id = form.get("a_type"), form.get("a_id")
    saisie = (form.get("b") or "").strip()
    retour = form.get("retour") or "/"
    if u.role == "lecteur":
        raise HTTPException(403, "Votre rôle ne permet pas de modifier les liens.")
    b_type, b_id = resoudre_saisie(db, saisie)
    a = sv.charger_objet(db, a_type, a_id)
    b = sv.charger_objet(db, b_type, b_id) if b_type else None
    if b is None and saisie:
        # Saisie libre : on cherche par le titre ; on ne lie que si un seul élément visible correspond.
        trouves = [x for x in suggestions_liens(db, u, saisie) if (x["type"], x["id"]) != (a_type, a_id)]
        if len(trouves) > 1:
            raise HTTPException(400, "Plusieurs éléments correspondent à « " + saisie[:80] + " » : choisissez dans la liste proposée en tapant.")
        if trouves:
            b_type, b_id = trouves[0]["type"], trouves[0]["id"]
            b = sv.charger_objet(db, b_type, b_id)
    if a is None or b is None:
        raise HTTPException(400, "Élément à lier introuvable. Tapez quelques mots de son titre et choisissez dans la liste.")
    exiger_visible(u, a)
    exiger_visible(u, b)
    sv.lier(db, a_type, a_id, b_type, b_id, u.id)
    db.commit()
    return RedirectResponse(retour if retour.startswith("/") else "/", status_code=303)


def suggestions_liens(db: Session, u: Utilisateur, q: str, limite: int = 12) -> list[dict]:
    res = []
    for r in sv.rechercher(db, q, limite=60):
        if r["objet_type"] == "referentiel":
            continue
        o = sv.charger_objet(db, r["objet_type"], r["objet_id"])
        if o is None or not peut_voir(u, o):
            continue
        titre = sv.titre_objet(o)
        res.append({"type": r["objet_type"], "id": r["objet_id"], "titre": titre,
                    "valeur": f"{titre} ({r['objet_id']})", "libelle_type": libelle_type(r["objet_type"])})
        if len(res) >= limite:
            break
    return res


@router.get("/liens/suggestions")
def liens_suggestions(q: str = "", db: Session = Depends(get_db), u: Utilisateur = Depends(utilisateur_courant)):
    from fastapi.responses import JSONResponse
    return JSONResponse([{"valeur": x["valeur"], "libelle": x["libelle_type"]} for x in suggestions_liens(db, u, q)] if len(q.strip()) >= 2 else [])


@router.post("/liens/supprimer")
async def supprimer_lien(request: Request, db: Session = Depends(get_db), u: Utilisateur = Depends(utilisateur_courant)):
    form = await request.form()
    if u.role == "lecteur":
        raise HTTPException(403, "Votre rôle ne permet pas de modifier les liens.")
    sv.delier(db, form.get("a_type"), form.get("a_id"), form.get("b_type"), form.get("b_id"), u.id)
    db.commit()
    retour = form.get("retour") or "/"
    return RedirectResponse(retour if retour.startswith("/") else "/", status_code=303)


def resoudre_saisie(db: Session, saisie: str) -> tuple[str | None, str | None]:
    """Retrouve le type d'un objet à partir de son identifiant."""
    m = re.search(r"\(([A-Za-z0-9_-]+)\)\s*$", saisie)  # choix dans la liste proposée : « Titre (ft-0001) »
    saisie = m.group(1) if m else saisie.split(" ")[0].strip()
    if saisie.startswith("tch-"):
        return "tache", saisie
    if saisie.startswith("prj-"):
        return "projet", saisie
    if saisie.startswith("doc-"):
        return "document", saisie
    o = db.get(Enregistrement, saisie)
    if o is not None:
        return o.type, o.id
    from app.models import EntreeReferentiel
    e = db.get(EntreeReferentiel, saisie)
    if e is not None:
        return "referentiel", e.id
    return None, None
