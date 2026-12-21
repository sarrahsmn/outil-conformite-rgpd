"""Gestion de projet : projets, tâches et vues tableau, Kanban, calendrier, Gantt et charge."""
from __future__ import annotations

import json
from collections import defaultdict
from datetime import date, timedelta

from fastapi import APIRouter, Depends, HTTPException, Request
from fastapi.responses import JSONResponse, RedirectResponse
from sqlalchemy.orm import Session

from app.config import parametres
from app.core import services as sv
from app.core.securite import (exiger_ecriture, exiger_visible, filtre_visibilite, peut_ecrire_metier, peut_voir,
                               utilisateur_courant)
from app.db import get_db
from app.models import Commentaire, Projet, Tache, Utilisateur, maintenant
from app.web.commun import lire_date, lire_float, rendu
from app.web.elements import libelle_type

router = APIRouter()
VUES = {"tableau": "Tableau", "kanban": "Kanban", "calendrier": "Calendrier", "gantt": "Gantt", "charge": "Charge"}
CHAMPS_TACHE = ("intitule", "description", "projet_id", "responsable_id", "participant_ids", "categorie_id", "etiquettes",
                "statut_id", "priorite_id", "date_debut", "echeance", "date_realisation", "temps_estime_h", "temps_passe_h",
                "checklist", "dependances", "jalon", "confidentialite")


def json_page(donnees) -> str:
    """JSON inséré dans la page : « </ » neutralisé pour qu'aucun intitulé ne puisse fermer la balise script."""
    return json.dumps(donnees, ensure_ascii=False).replace("</", "<\\/")


def peut_modifier_tache(u: Utilisateur, t: Tache) -> bool:
    if peut_ecrire_metier(u):
        return True
    return u.role == "contributeur" and u.id in ({t.responsable_id} | set(t.participant_ids or []))


def charger_tache(db: Session, u: Utilisateur, id_: str) -> Tache:
    t = db.get(Tache, id_)
    exiger_visible(u, t)
    return t


def _etat(t: Tache) -> dict:
    d = {c: getattr(t, c) for c in CHAMPS_TACHE}
    for c in ("date_debut", "echeance", "date_realisation"):
        d[c] = str(d[c]) if d[c] else None
    return d


def _referentiels(db: Session) -> dict:
    return {"statuts": sv.entrees(db, "statuts_tache"), "priorites": sv.entrees(db, "priorites_tache"),
            "categories": sv.entrees(db, "categories_tache"),
            "utilisateurs": db.query(Utilisateur).filter_by(actif=True).order_by(Utilisateur.nom_affiche).all()}


def _filtrer(db: Session, u: Utilisateur, p) -> list[Tache]:
    req = filtre_visibilite(db.query(Tache).filter_by(archive=bool(p.get("archives"))), Tache, u)
    if p.get("projet"):
        req = req.filter(Tache.projet_id == p["projet"])
    if p.get("responsable"):
        req = req.filter(Tache.responsable_id == p["responsable"])
    if p.get("statut"):
        req = req.filter(Tache.statut_id == p["statut"])
    if p.get("categorie"):
        req = req.filter(Tache.categorie_id == p["categorie"])
    if p.get("priorite"):
        req = req.filter(Tache.priorite_id == p["priorite"])
    if p.get("q"):
        ids = [r["objet_id"] for r in sv.rechercher(db, p["q"]) if r["objet_type"] == "tache"]
        req = req.filter(Tache.id.in_(ids or ["-"]))
    taches = req.order_by(Tache.ordre, Tache.echeance.is_(None), Tache.echeance, Tache.id).all()
    if p.get("retard"):
        auj = date.today()
        taches = [t for t in taches if t.echeance and t.echeance < auj and sv.nature_statut(db, t.statut_id) != "termine"]
    return taches


@router.get("/taches")
def vue_taches(request: Request, vue: str = "tableau", db: Session = Depends(get_db), u: Utilisateur = Depends(utilisateur_courant)):
    vue = vue if vue in VUES else "tableau"
    p = dict(request.query_params)
    taches = _filtrer(db, u, p)
    refs = _referentiels(db)
    auj = date.today()
    lignes = []
    for t in taches:
        nature = sv.nature_statut(db, t.statut_id)
        lignes.append({"t": t, "statut": sv.libelle_entree(db, t.statut_id), "nature": nature,
                       "priorite": sv.libelle_entree(db, t.priorite_id), "categorie": sv.libelle_entree(db, t.categorie_id),
                       "responsable": sv.nom_utilisateur(db, t.responsable_id),
                       "projet": db.get(Projet, t.projet_id) if t.projet_id else None,
                       "retard": bool(t.echeance and t.echeance < auj and nature != "termine"),
                       "checklist": (sum(1 for c in t.checklist or [] if c.get("fait")), len(t.checklist or [])),
                       "modifiable": peut_modifier_tache(u, t)})
    ctx = {"rubrique": "projet", "vue": vue, "VUES": VUES, "lignes": lignes, "p": p, **refs,
           "projets": filtre_visibilite(db.query(Projet).filter_by(archive=False), Projet, u).order_by(Projet.intitule).all(),
           "peut_ecrire": peut_ecrire_metier(u)}
    if vue == "calendrier":
        evts = []
        for l in lignes:
            t = l["t"]
            if not (t.echeance or t.date_debut):
                continue
            debut = t.date_debut or t.echeance
            fin = (t.echeance or t.date_debut) + timedelta(days=1)
            evts.append({"id": t.id, "title": t.intitule, "start": str(debut), "end": str(fin), "allDay": True,
                         "url": f"/taches/{t.id}",
                         "classNames": ["evt-retard"] if l["retard"] else (["evt-termine"] if l["nature"] == "termine" else [])})
        for pr in ctx["projets"]:
            for j in pr.jalons or []:
                if j.get("date"):
                    evts.append({"title": f"◆ {pr.intitule} : {j.get('libelle') or 'Jalon'}", "start": j["date"], "allDay": True,
                                 "url": f"/projets/{pr.id}"})
        ctx["donnees"] = json_page(evts)
        ctx["sans_date"] = sum(1 for l in lignes if not (l["t"].echeance or l["t"].date_debut))
    elif vue == "gantt":
        barres = []
        ids = {l["t"].id for l in lignes}
        for l in lignes:
            t = l["t"]
            if not t.date_debut or not t.echeance:
                continue
            barres.append({"id": t.id, "name": t.intitule, "start": str(t.date_debut), "end": str(t.echeance),
                           "progress": 100 if l["nature"] == "termine" else (round(100 * l["checklist"][0] / l["checklist"][1]) if l["checklist"][1] else 0),
                           "dependencies": ",".join(d for d in t.dependances or [] if d in ids),
                           "custom_class": "retard" if l["retard"] else ""})
        ctx["donnees"] = json_page(barres)
        ctx["sans_dates"] = len(lignes) - len(barres)
    elif vue == "charge":
        ctx.update(_charge(db, lignes, refs["utilisateurs"]))
    elif vue == "kanban":
        colonnes = [{"statut": s, "lignes": [l for l in lignes if l["t"].statut_id == s.id]} for s in refs["statuts"]]
        sans = [l for l in lignes if not l["t"].statut_id or l["t"].statut_id not in {s.id for s in refs["statuts"]}]
        ctx["colonnes"] = colonnes
        ctx["sans_statut"] = sans
    return rendu(request, "taches/vues.html", ctx)


def _charge(db: Session, lignes: list[dict], utilisateurs) -> dict:
    """Charge planifiée par personne et par semaine : somme du temps estimé des tâches non terminées,
    affectée à la semaine de l'échéance. Outil de répartition, pas d'évaluation individuelle."""
    lundi = date.today() - timedelta(days=date.today().weekday())
    semaines = [lundi + timedelta(weeks=i) for i in range(8)]
    grille = defaultdict(lambda: defaultdict(float))
    sans_estimation = defaultdict(int)
    hors_periode = defaultdict(float)
    for l in lignes:
        t = l["t"]
        if l["nature"] == "termine" or not t.responsable_id:
            continue
        if t.temps_estime_h is None:
            sans_estimation[t.responsable_id] += 1
            continue
        if not t.echeance:
            hors_periode[t.responsable_id] += t.temps_estime_h
            continue
        sem = t.echeance - timedelta(days=t.echeance.weekday())
        if sem < lundi:
            grille[t.responsable_id][lundi] += t.temps_estime_h  # en retard : reportée sur la semaine courante
        elif sem in semaines:
            grille[t.responsable_id][sem] += t.temps_estime_h
        else:
            hors_periode[t.responsable_id] += t.temps_estime_h
    personnes = [p for p in utilisateurs if p.id in grille or p.id in sans_estimation or p.id in hors_periode]
    return {"semaines": semaines, "grille": grille, "personnes": personnes, "sans_estimation": sans_estimation,
            "hors_periode": hors_periode}


@router.get("/taches/nouvelle")
def formulaire_tache(request: Request, projet: str = "", db: Session = Depends(get_db), u: Utilisateur = Depends(utilisateur_courant)):
    exiger_ecriture(u)
    return rendu(request, "taches/formulaire.html", {"rubrique": "projet", "t": None, "projet_defaut": projet, **_referentiels(db),
                                                     "projets": filtre_visibilite(db.query(Projet).filter_by(archive=False), Projet, u).all(),
                                                     "toutes": filtre_visibilite(db.query(Tache).filter_by(archive=False), Tache, u).all()})


@router.post("/taches/nouvelle")
async def creer_tache(request: Request, db: Session = Depends(get_db), u: Utilisateur = Depends(utilisateur_courant)):
    exiger_ecriture(u)
    form = await request.form()
    intitule = (form.get("intitule") or "").strip()
    if not intitule:
        raise HTTPException(400, "L'intitulé est obligatoire.")
    statuts = sv.entrees(db, "statuts_tache")
    t = Tache(id=sv.nouvel_id(db, "tch"), intitule=intitule[:300], responsable_id=u.id, cree_par=u.id,
              statut_id=statuts[0].id if statuts else None, donnees_fictives=parametres.donnees_fictives)
    if "description" in form:
        _lire_tache(db, form, t)
    db.add(t)
    db.flush()
    sv.journaliser(db, "creation", u.id, "tache", t.id)
    lt, li = form.get("lier_type"), form.get("lier_id")
    if lt and li:
        cible = sv.charger_objet(db, lt, li)
        exiger_visible(u, cible)
        sv.lier(db, "tache", t.id, lt, li, u.id)
    _indexer(db, t)
    db.commit()
    retour = form.get("retour") or f"/taches/{t.id}"
    return RedirectResponse(retour if retour.startswith("/") else "/", status_code=303)


def _lire_tache(db: Session, form, t: Tache) -> None:
    t.intitule = (form.get("intitule") or t.intitule).strip()[:300]
    t.description = (form.get("description") or "").strip() or None
    pid = form.get("projet_id") or None
    if pid and db.get(Projet, pid) is None:
        raise HTTPException(400, "Projet inconnu.")
    t.projet_id = pid
    t.responsable_id = form.get("responsable_id") or None
    t.participant_ids = [i for i in form.getlist("participant_ids") if i]
    t.categorie_id = form.get("categorie_id") or None
    t.etiquettes = [e.strip() for e in (form.get("etiquettes") or "").split(",") if e.strip()]
    t.statut_id = form.get("statut_id") or t.statut_id
    t.priorite_id = form.get("priorite_id") or None
    t.date_debut, t.echeance = lire_date(form.get("date_debut")), lire_date(form.get("echeance"))
    if t.date_debut and t.echeance and t.date_debut > t.echeance:
        raise HTTPException(400, "La date de début doit précéder l'échéance.")
    t.date_realisation = lire_date(form.get("date_realisation"))
    t.temps_estime_h, t.temps_passe_h = lire_float(form.get("temps_estime_h")), lire_float(form.get("temps_passe_h"))
    for v in (t.temps_estime_h, t.temps_passe_h):
        if v is not None and v < 0:
            raise HTTPException(400, "Les durées doivent être positives.")
    faits = set(form.getlist("check_fait"))
    t.checklist = [{"libelle": l.strip()[:300], "fait": str(i) in faits}
                   for i, l in enumerate(form.getlist("check_libelle")) if l.strip()]
    deps = [d.strip() for d in form.getlist("dependances") if d.strip() and d.strip() != t.id]
    t.dependances = deps
    t.jalon = bool(form.get("jalon"))
    t.confidentialite = "confidentiel" if form.get("confidentialite") == "confidentiel" else "interne"


def _indexer(db: Session, t: Tache) -> None:
    if t.archive:
        sv.desindexer(db, "tache", t.id)
    else:
        sv.indexer(db, "tache", t.id, f"{t.intitule} {t.id}",
                   "\n".join([t.description or "", " ".join(t.etiquettes or []), " ".join(c["libelle"] for c in t.checklist or [])]))


@router.get("/taches/{id_}")
def fiche_tache(request: Request, id_: str, db: Session = Depends(get_db), u: Utilisateur = Depends(utilisateur_courant)):
    t = charger_tache(db, u, id_)
    liens = []
    for lt, lid in sv.liens_de(db, "tache", id_):
        o = sv.charger_objet(db, lt, lid)
        if o is None or peut_voir(u, o):
            liens.append({"type": lt, "id": lid, "titre": sv.titre_objet(o), "url": sv.url_objet(lt, lid, o), "libelle_type": libelle_type(lt)})
    deps = [db.get(Tache, d) for d in t.dependances or []]
    return rendu(request, "taches/fiche.html", {
        "rubrique": "projet", "t": t, "liens": liens, "deps": [d for d in deps if d is not None and peut_voir(u, d)],
        "projet": db.get(Projet, t.projet_id) if t.projet_id else None, "lib": lambda i: sv.libelle_entree(db, i),
        "nom": lambda i: sv.nom_utilisateur(db, i), "historique": sv.historique(db, "tache", id_),
        "commentaires": sv.commentaires(db, "tache", id_), "modifiable": peut_modifier_tache(u, t),
        "peut_ecrire": peut_ecrire_metier(u), "nature": sv.nature_statut(db, t.statut_id)})


@router.get("/taches/{id_}/modifier")
def formulaire_modif_tache(request: Request, id_: str, db: Session = Depends(get_db), u: Utilisateur = Depends(utilisateur_courant)):
    t = charger_tache(db, u, id_)
    if not peut_modifier_tache(u, t):
        raise HTTPException(403, "Vous ne pouvez pas modifier cette tâche.")
    return rendu(request, "taches/formulaire.html", {"rubrique": "projet", "t": t, **_referentiels(db), "projet_defaut": "",
                                                     "projets": filtre_visibilite(db.query(Projet).filter_by(archive=False), Projet, u).all(),
                                                     "toutes": filtre_visibilite(db.query(Tache).filter_by(archive=False), Tache, u).all()})


@router.post("/taches/{id_}/modifier")
async def modifier_tache(request: Request, id_: str, db: Session = Depends(get_db), u: Utilisateur = Depends(utilisateur_courant)):
    t = charger_tache(db, u, id_)
    if not peut_modifier_tache(u, t):
        raise HTTPException(403, "Vous ne pouvez pas modifier cette tâche.")
    form = await request.form()
    if form.get("revision") and int(form.get("revision")) != t.revision:
        raise HTTPException(409, "Cette tâche a été modifiée par quelqu'un d'autre depuis votre ouverture. Rechargez la page.")
    avant = _etat(t)
    _lire_tache(db, form, t)
    _enregistrer_modif(db, u, t, avant)
    db.commit()
    return RedirectResponse(f"/taches/{id_}", status_code=303)


def _enregistrer_modif(db, u, t, avant):
    diff = sv.differences(avant, _etat(t))
    if diff:
        t.revision += 1
        t.modifie_le = maintenant()
        sv.journaliser(db, "modification", u.id, "tache", t.id, changements=diff)
        _indexer(db, t)
    return diff


@router.post("/taches/{id_}/statut")
async def changer_statut(request: Request, id_: str, db: Session = Depends(get_db), u: Utilisateur = Depends(utilisateur_courant)):
    """Déplacement dans le Kanban."""
    t = charger_tache(db, u, id_)
    if not peut_modifier_tache(u, t):
        raise HTTPException(403, "Vous ne pouvez pas modifier cette tâche.")
    form = await request.form()
    statut = form.get("statut_id")
    if statut not in {s.id for s in sv.entrees(db, "statuts_tache")}:
        raise HTTPException(400, "Statut inconnu.")
    if form.get("revision") and int(form.get("revision")) != t.revision:
        raise HTTPException(409, "Tâche modifiée entre-temps : rechargez la page.")
    avant = _etat(t)
    t.statut_id = statut
    try:
        t.ordre = int(form.get("ordre") or t.ordre)
    except ValueError:
        pass
    _enregistrer_modif(db, u, t, avant)
    db.commit()
    return JSONResponse({"ok": True, "revision": t.revision})


@router.post("/taches/{id_}/dates")
async def changer_dates(request: Request, id_: str, db: Session = Depends(get_db), u: Utilisateur = Depends(utilisateur_courant)):
    """Déplacement d'une barre dans le Gantt."""
    t = charger_tache(db, u, id_)
    if not peut_modifier_tache(u, t):
        raise HTTPException(403, "Vous ne pouvez pas modifier cette tâche.")
    form = await request.form()
    debut, fin = lire_date(form.get("debut")), lire_date(form.get("fin"))
    if not debut or not fin or debut > fin:
        raise HTTPException(400, "Dates invalides.")
    avant = _etat(t)
    t.date_debut, t.echeance = debut, fin
    _enregistrer_modif(db, u, t, avant)
    db.commit()
    return JSONResponse({"ok": True, "revision": t.revision})


@router.post("/taches/{id_}/archiver")
def archiver_tache(id_: str, db: Session = Depends(get_db), u: Utilisateur = Depends(utilisateur_courant)):
    exiger_ecriture(u)
    t = charger_tache(db, u, id_)
    t.archive = not t.archive
    t.revision += 1
    sv.journaliser(db, "archivage" if t.archive else "restauration", u.id, "tache", id_)
    _indexer(db, t)
    db.commit()
    return RedirectResponse(f"/taches/{id_}", status_code=303)


@router.post("/taches/{id_}/commentaires")
async def commenter_tache(request: Request, id_: str, db: Session = Depends(get_db), u: Utilisateur = Depends(utilisateur_courant)):
    charger_tache(db, u, id_)
    if u.role == "lecteur":
        raise HTTPException(403, "Votre rôle ne permet pas de commenter.")
    form = await request.form()
    texte = (form.get("texte") or "").strip()
    if texte:
        db.add(Commentaire(objet_type="tache", objet_id=id_, auteur_id=u.id, texte=texte[:5000]))
        sv.journaliser(db, "commentaire", u.id, "tache", id_)
        db.commit()
    return RedirectResponse(f"/taches/{id_}#commentaires", status_code=303)


# --- Projets ----------------------------------------------------------------------

@router.get("/projets")
def liste_projets(request: Request, archives: int = 0, db: Session = Depends(get_db), u: Utilisateur = Depends(utilisateur_courant)):
    projets = filtre_visibilite(db.query(Projet).filter_by(archive=bool(archives)), Projet, u).order_by(Projet.intitule).all()
    lignes = []
    for p in projets:
        taches = [t for t in db.query(Tache).filter_by(projet_id=p.id, archive=False).all() if peut_voir(u, t)]
        natures = [sv.nature_statut(db, t.statut_id) for t in taches]
        avec = [n for n in natures if n]
        lignes.append({"p": p, "nb": len(taches), "termine": sum(1 for n in avec if n == "termine"), "avec": len(avec),
                       "statut": sv.libelle_entree(db, p.statut_id), "responsable": sv.nom_utilisateur(db, p.responsable_id)})
    return rendu(request, "taches/projets.html", {"rubrique": "projet", "lignes": lignes, "archives": archives,
                                                  "peut_ecrire": peut_ecrire_metier(u)})


@router.get("/projets/nouveau")
def formulaire_projet(request: Request, db: Session = Depends(get_db), u: Utilisateur = Depends(utilisateur_courant)):
    exiger_ecriture(u)
    return rendu(request, "taches/projet_form.html", {"rubrique": "projet", "p": None, "statuts": sv.entrees(db, "statuts_projet"),
                                                      "utilisateurs": _referentiels(db)["utilisateurs"]})


def _lire_projet(form, p: Projet) -> None:
    p.intitule = (form.get("intitule") or "").strip()[:300]
    if not p.intitule:
        raise HTTPException(400, "L'intitulé est obligatoire.")
    p.description = (form.get("description") or "").strip() or None
    p.objectifs = (form.get("objectifs") or "").strip() or None
    p.responsable_id = form.get("responsable_id") or None
    p.participant_ids = [i for i in form.getlist("participant_ids") if i]
    p.date_debut, p.date_fin = lire_date(form.get("date_debut")), lire_date(form.get("date_fin"))
    if p.date_debut and p.date_fin and p.date_debut > p.date_fin:
        raise HTTPException(400, "La date de début doit précéder la date de fin.")
    p.statut_id = form.get("statut_id") or None
    jalons = []
    for d, l in zip(form.getlist("jalon_date"), form.getlist("jalon_libelle")):
        if d or l.strip():
            jalons.append({"date": str(lire_date(d)) if lire_date(d) else None, "libelle": l.strip()[:200]})
    p.jalons = jalons
    p.confidentialite = "confidentiel" if form.get("confidentialite") == "confidentiel" else "interne"


@router.post("/projets/nouveau")
async def creer_projet(request: Request, db: Session = Depends(get_db), u: Utilisateur = Depends(utilisateur_courant)):
    exiger_ecriture(u)
    form = await request.form()
    p = Projet(id=sv.nouvel_id(db, "prj"), intitule="", cree_par=u.id, donnees_fictives=parametres.donnees_fictives)
    _lire_projet(form, p)
    db.add(p)
    db.flush()
    sv.journaliser(db, "creation", u.id, "projet", p.id)
    sv.indexer(db, "projet", p.id, f"{p.intitule} {p.id}", f"{p.description or ''}\n{p.objectifs or ''}")
    db.commit()
    return RedirectResponse(f"/projets/{p.id}", status_code=303)


@router.get("/projets/{id_}")
def fiche_projet(request: Request, id_: str, db: Session = Depends(get_db), u: Utilisateur = Depends(utilisateur_courant)):
    p = db.get(Projet, id_)
    exiger_visible(u, p)
    taches = [t for t in db.query(Tache).filter_by(projet_id=id_, archive=False).order_by(Tache.echeance).all() if peut_voir(u, t)]
    natures = {t.id: sv.nature_statut(db, t.statut_id) for t in taches}
    liens = []
    for lt, lid in sv.liens_de(db, "projet", id_):
        o = sv.charger_objet(db, lt, lid)
        if o is None or peut_voir(u, o):
            liens.append({"type": lt, "id": lid, "titre": sv.titre_objet(o), "url": sv.url_objet(lt, lid, o), "libelle_type": libelle_type(lt)})
    avec = [n for n in natures.values() if n]
    return rendu(request, "taches/projet.html", {
        "rubrique": "projet", "p": p, "taches": taches, "natures": natures, "liens": liens,
        "avancement": (sum(1 for n in avec if n == "termine"), len(avec)), "lib": lambda i: sv.libelle_entree(db, i),
        "nom": lambda i: sv.nom_utilisateur(db, i), "historique": sv.historique(db, "projet", id_),
        "peut_ecrire": peut_ecrire_metier(u), "auj": date.today()})


@router.get("/projets/{id_}/modifier")
def formulaire_modif_projet(request: Request, id_: str, db: Session = Depends(get_db), u: Utilisateur = Depends(utilisateur_courant)):
    exiger_ecriture(u)
    p = db.get(Projet, id_)
    exiger_visible(u, p)
    return rendu(request, "taches/projet_form.html", {"rubrique": "projet", "p": p, "statuts": sv.entrees(db, "statuts_projet"),
                                                      "utilisateurs": _referentiels(db)["utilisateurs"]})


@router.post("/projets/{id_}/modifier")
async def modifier_projet(request: Request, id_: str, db: Session = Depends(get_db), u: Utilisateur = Depends(utilisateur_courant)):
    exiger_ecriture(u)
    p = db.get(Projet, id_)
    exiger_visible(u, p)
    form = await request.form()
    if form.get("revision") and int(form.get("revision")) != p.revision:
        raise HTTPException(409, "Ce projet a été modifié par quelqu'un d'autre. Rechargez la page.")
    champs = ("intitule", "description", "objectifs", "responsable_id", "participant_ids", "statut_id", "jalons", "confidentialite")
    avant = {c: getattr(p, c) for c in champs} | {"dates": f"{p.date_debut}–{p.date_fin}"}
    _lire_projet(form, p)
    diff = sv.differences(avant, {c: getattr(p, c) for c in champs} | {"dates": f"{p.date_debut}–{p.date_fin}"})
    if diff:
        p.revision += 1
        p.modifie_le = maintenant()
        sv.journaliser(db, "modification", u.id, "projet", p.id, changements=diff)
        sv.indexer(db, "projet", p.id, f"{p.intitule} {p.id}", f"{p.description or ''}\n{p.objectifs or ''}")
    db.commit()
    return RedirectResponse(f"/projets/{id_}", status_code=303)


@router.post("/projets/{id_}/archiver")
def archiver_projet(id_: str, db: Session = Depends(get_db), u: Utilisateur = Depends(utilisateur_courant)):
    exiger_ecriture(u)
    p = db.get(Projet, id_)
    exiger_visible(u, p)
    p.archive = not p.archive
    p.revision += 1
    sv.journaliser(db, "archivage" if p.archive else "restauration", u.id, "projet", id_)
    db.commit()
    return RedirectResponse(f"/projets/{id_}", status_code=303)
