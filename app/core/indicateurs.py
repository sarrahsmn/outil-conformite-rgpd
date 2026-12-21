"""Indicateurs du tableau de bord.

Chaque indicateur porte sa formule de calcul (``calcul``) affichée à l'écran.
Règles : aucun indicateur ne mesure la qualité du travail, un niveau de conformité
ou la performance individuelle ; sans donnée, l'indicateur est « non calculable »
plutôt que 0.
"""
from __future__ import annotations

from collections import Counter
from datetime import date

from sqlalchemy.orm import Session

from app.core import champs as ch
from app.core import enregistrements as en
from app.core import services as sv
from app.core.securite import filtre_visibilite
from app.models import Document, Enregistrement, Tache, Utilisateur


def indicateur(id_, libelle, valeur, calcul, detail=None, lien=None):
    return {"id": id_, "libelle": libelle, "valeur": valeur, "calcul": calcul, "detail": detail, "lien": lien,
            "calculable": valeur is not None}


def taches_visibles(db: Session, u: Utilisateur):
    return filtre_visibilite(db.query(Tache).filter_by(archive=False), Tache, u).all()


def repartition_taches(db: Session, taches) -> dict:
    natures = Counter()
    sans_statut = 0
    for t in taches:
        n = sv.nature_statut(db, t.statut_id)
        if n is None:
            sans_statut += 1
        else:
            natures[n] += 1
    return {"a_faire": natures["a_faire"], "en_cours": natures["en_cours"], "termine": natures["termine"],
            "sans_statut": sans_statut}


def tableau_de_bord(db: Session, u: Utilisateur) -> dict:
    aujourd_hui = date.today()
    taches = taches_visibles(db, u)
    rep = repartition_taches(db, taches)
    avec_statut = rep["a_faire"] + rep["en_cours"] + rep["termine"]
    retard = [t for t in taches if t.echeance and t.echeance < aujourd_hui and sv.nature_statut(db, t.statut_id) != "termine"]
    sans_echeance = sum(1 for t in taches if not t.echeance)
    inds = [
        indicateur("taches_ouvertes", "Tâches non terminées", rep["a_faire"] + rep["en_cours"] if avec_statut else None,
                   "Nombre de tâches actives dont le statut a la nature « à faire » ou « en cours ».",
                   f"{rep['sans_statut']} tâche(s) sans statut non comptée(s)" if rep["sans_statut"] else None, "/taches"),
        indicateur("taches_retard", "Tâches en retard", len(retard) if taches else None,
                   "Tâches non terminées dont l'échéance est antérieure à aujourd'hui.",
                   f"{sans_echeance} tâche(s) sans échéance : non prises en compte" if sans_echeance else None,
                   "/taches?retard=1"),
        indicateur("avancement", "Avancement global des tâches",
                   f"{round(100 * rep['termine'] / avec_statut)} %" if avec_statut else None,
                   "Tâches de nature « terminé » ÷ tâches ayant un statut (hors archives).",
                   f"{rep['termine']} / {avec_statut}" if avec_statut else "Aucune tâche avec statut : non calculable"),
    ]
    # Documentation : complétude de saisie (information présente ou non, jamais un niveau de conformité)
    for code, lien in (("fiche_traitement", "/elements/fiche_traitement"), ("aipd", "/elements/aipd")):
        objs = filtre_visibilite(db.query(Enregistrement).filter_by(type=code, archive=False), Enregistrement, u).all()
        defs = en.definitions(db, code)
        manquants = sum(ch.compter(o.champs, defs)["manquant"] for o in objs)
        from app.core.types import TYPES
        inds.append(indicateur(f"{code}_manquants", f"Champs non renseignés – {TYPES[code].libelle_pluriel}",
                               manquants if objs else None,
                               "Somme des champs au statut « Manquant » sur les éléments actifs. Mesure la saisie, pas la conformité.",
                               f"{len(objs)} élément(s)" if objs else "Aucun élément : non calculable", lien))
    docs = filtre_visibilite(db.query(Document).filter_by(archive=False), Document, u).all()
    a_reviser = [d for d in docs if d.prochaine_revision and d.prochaine_revision <= aujourd_hui]
    inds.append(indicateur("docs_revision", "Documents à réviser", len(a_reviser) if docs else None,
                           "Documents actifs dont la date de prochaine révision est atteinte.",
                           f"{sum(1 for d in docs if not d.prochaine_revision)} document(s) sans date de révision" if docs else "Aucun document",
                           "/documents?a_reviser=1"))
    graphiques = {
        "taches": {"libelles": ["À faire", "En cours", "Terminé", "Sans statut"],
                   "valeurs": [rep["a_faire"], rep["en_cours"], rep["termine"], rep["sans_statut"]]},
    }
    for code in ("demande", "violation", "avis"):
        objs = filtre_visibilite(db.query(Enregistrement).filter_by(type=code, archive=False), Enregistrement, u).all()
        c = Counter(sv.libelle_entree(db, o.statut_id) or "Sans statut" for o in objs)
        graphiques[code] = {"libelles": list(c.keys()), "valeurs": list(c.values())}
    return {"indicateurs": inds, "graphiques": graphiques, "retard": sorted(retard, key=lambda t: t.echeance)[:10]}
