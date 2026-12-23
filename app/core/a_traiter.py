"""Accueil « À traiter » : ce qui demande une action, d'après les seules informations saisies.

Chaque liste indique sa règle. Une information absente (par exemple une échéance non saisie) n'est
jamais interprétée : l'élément est compté à part, « sans échéance », sans conclusion.
"""
from __future__ import annotations

from datetime import date, timedelta

from sqlalchemy.orm import Session

from app.core import champs as ch
from app.core import politique as pol
from app.core import services as sv
from app.core.securite import filtre_visibilite
from app.models import EntreeReferentiel, Enregistrement, Proposition, Tache, Utilisateur

HORIZON_JOURS = 7


def _date(obj: Enregistrement, cle: str) -> date | None:
    v = ch.normaliser((obj.champs or {}).get(cle)).get("valeur")
    try:
        return date.fromisoformat(str(v)[:10]) if v else None
    except ValueError:
        return None


def _quand(d: date, aujourd_hui: date) -> tuple[str, str]:
    ecart = (d - aujourd_hui).days
    if ecart < 0:
        return f"échéance dépassée ({d:%d/%m/%Y})", "retard"
    if ecart == 0:
        return "échéance aujourd'hui", "retard"
    return f"échéance dans {ecart} jour(s) ({d:%d/%m/%Y})", "proche"


def _visibles(db: Session, u: Utilisateur, type_: str) -> list[Enregistrement]:
    return filtre_visibilite(db.query(Enregistrement).filter_by(type=type_, archive=False), Enregistrement, u).all()


def a_traiter(db: Session, u: Utilisateur) -> list[dict]:
    auj = date.today()
    limite = auj + timedelta(days=HORIZON_JOURS)
    sections = []

    # 1. Demandes d'exercice de droits
    items, sans = [], 0
    for d in _visibles(db, u, "demande"):
        if _date(d, "date_reponse"):
            continue
        e = _date(d, "echeance")
        if e is None:
            sans += 1
        elif e <= limite:
            texte, niveau = _quand(e, auj)
            items.append({"titre": d.intitule, "url": f"/elements/demande/{d.id}", "detail": texte, "niveau": niveau, "tri": e})
    sections.append({"titre": "Demandes d'exercice de droits", "lien": "/elements/demande", "items": sorted(items, key=lambda x: x["tri"]),
                     "regle": f"Demandes sans date de réponse dont l'échéance saisie est dépassée ou dans les {HORIZON_JOURS} jours.",
                     "note": f"{sans} demande(s) sans échéance saisie, non classée(s)." if sans else None})

    # 2. Violations en cours
    statuts = sv.entrees(db, "statuts_violation")
    dernier = statuts[-1] if statuts else None
    items = []
    for v in _visibles(db, u, "violation"):
        if dernier and v.statut_id == dernier.id:
            continue
        c = _date(v, "date_connaissance")
        items.append({"titre": v.intitule, "url": f"/elements/violation/{v.id}", "niveau": "retard" if c else "",
                      "detail": (sv.libelle_entree(db, v.statut_id) or "sans statut")
                                + (f" · connue le {c:%d/%m/%Y}" if c else " · date de prise de connaissance non saisie")})
    sections.append({"titre": "Violations de données en cours", "lien": "/elements/violation", "items": items,
                     "regle": "Violations non archivées dont le statut n'est pas le dernier de la liste des statuts"
                              + (f" (« {dernier.libelle} »)." if dernier else "."), "note": None})

    # 3. Mes tâches
    items = []
    for t in filtre_visibilite(db.query(Tache).filter_by(archive=False, responsable_id=u.id), Tache, u).all():
        if sv.nature_statut(db, t.statut_id) == "termine" or not t.echeance or t.echeance > limite:
            continue
        texte, niveau = _quand(t.echeance, auj)
        items.append({"titre": t.intitule, "url": f"/taches/{t.id}", "detail": texte, "niveau": niveau, "tri": t.echeance})
    sections.append({"titre": "Mes tâches", "lien": "/taches", "items": sorted(items, key=lambda x: x["tri"]),
                     "regle": f"Tâches dont je suis responsable, non terminées, échéance dépassée ou dans les {HORIZON_JOURS} jours.",
                     "note": None})

    # 4. Politiques à revoir
    items = [{"titre": p.intitule, "url": f"/elements/politique/{p.id}", "niveau": "proche",
              "detail": f"{len(pol.a_revoir(p).get('motifs', []))} changement(s) du registre depuis le {pol.a_revoir(p)['depuis'][:10]}"}
             for p in _visibles(db, u, "politique") if pol.a_revoir(p)]
    sections.append({"titre": "Politiques de confidentialité à revoir", "lien": "/elements/politique", "items": items,
                     "regle": "Politiques dont une fiche de traitement ou un contrat lié a changé depuis la dernière revue.",
                     "note": None})

    # 5. À valider : propositions des agents (vide tant qu'aucun agent n'existe) et entrées de listes
    items = []
    n_prop = db.query(Proposition).filter_by(statut="en_attente_validation").count()
    if n_prop:
        items.append({"titre": f"{n_prop} proposition(s) d'agent", "url": "/agents#propositions", "detail": "à accepter, corriger ou refuser", "niveau": "proche"})
    if u.role == "admin":
        n_ent = db.query(EntreeReferentiel).filter(EntreeReferentiel.etat != "valide", EntreeReferentiel.actif.is_(True)).count()
        if n_ent:
            items.append({"titre": f"{n_ent} entrée(s) de listes de valeurs", "url": "/referentiels", "detail": "à relire et valider", "niveau": ""})
    sections.append({"titre": "À valider", "lien": None, "items": items,
                     "regle": "Propositions des agents IA en attente et, pour l'administrateur, entrées de listes de valeurs à valider.",
                     "note": None})
    return sections
