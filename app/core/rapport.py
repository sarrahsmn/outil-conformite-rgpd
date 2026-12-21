"""Rapport d'activité du DPO : consolidation des activités, indicateurs calculables, contenu du rapport.

Principes :
- une activité = un élément distinct (fiche, demande, tâche, document…) ayant au moins un
  événement dans la période, d'après l'historique de l'application ; il n'est compté qu'une fois,
  quel que soit le nombre de modifications ;
- une activité manuelle rattachée à un élément déjà consolidé le complète sans être recomptée ;
- chaque activité et chaque indicateur conservent leur provenance (module, élément, formule) ;
- les éléments confidentiels n'apparaissent jamais par leur intitulé : seulement leur type et
  leur identifiant ; en vue « agrégée », aucun intitulé n'apparaît ;
- un indicateur sans donnée est « non calculable », jamais 0 par défaut ;
- aucun indicateur ne mesure la qualité du travail ni la performance individuelle.
"""
from __future__ import annotations

from collections import Counter, OrderedDict
from datetime import date, datetime, time

from sqlalchemy.orm import Session

from app.core import champs as ch
from app.core import services as sv
from app.core.securite import peut_voir
from app.core.types import TYPES
from app.models import (ActiviteManuelle, Document, Enregistrement, Evenement, Projet, RapportActivite,
                        Tache, Utilisateur, VersionDocument)

CATEGORIES: "OrderedDict[str, tuple[str, list[str]]]" = OrderedDict([
    ("demandes", ("Exercice des droits", ["demande"])),
    ("violations", ("Violations de données", ["violation"])),
    ("audits", ("Audits de conformité", ["campagne_audit", "questionnaire", "reponse_audit"])),
    ("registre", ("Registre des traitements", ["fiche_traitement"])),
    ("aipd", ("Analyses d'impact (AIPD)", ["aipd"])),
    ("avis", ("Avis RGPD", ["avis"])),
    ("contrats", ("Contrats et analyses contractuelles", ["contrat", "analyse_contrat"])),
    ("clauses", ("Clauses", ["clause", "redaction_contrat"])),
    ("sensibilisation", ("Sensibilisation", ["campagne_sensibilisation", "contenu_sensibilisation"])),
    ("politiques", ("Politiques et mentions", ["politique", "mention"])),
    ("projets", ("Projets et tâches", ["projet", "tache"])),
    ("documents", ("Documents (GED)", ["document"])),
    ("autre", ("Autres activités", [])),
])
TYPE_VERS_CATEGORIE = {t: c for c, (_l, types) in CATEGORIES.items() for t in types}
ACTIONS = {"creation": "création", "modification": "modification", "validation": "validation",
           "archivage": "archivage", "restauration": "restauration", "nouvelle_version": "nouvelle version",
           "commentaire": "commentaire", "lien_ajoute": "lien ajouté", "reponse": "réponse saisie"}

BLOCS = {"aucun": "Texte seul", "activites": "Activités d'une catégorie", "indicateurs": "Indicateurs retenus",
         "tendance": "Évolution sur la période", "manuelles": "Activités saisies manuellement"}

PLAN_PAR_DEFAUT = [
    {"niveau": 1, "titre": "Introduction", "bloc": "aucun"},
    {"niveau": 1, "titre": "Synthèse chiffrée", "bloc": "indicateurs"},
    {"niveau": 1, "titre": "Activités de la période", "bloc": "aucun"},
    *[{"niveau": 2, "titre": lib, "bloc": "activites", "categorie": c} for c, (lib, _t) in CATEGORIES.items()],
    {"niveau": 1, "titre": "Réalisations marquantes", "bloc": "aucun"},
    {"niveau": 1, "titre": "Difficultés rencontrées", "bloc": "aucun"},
    {"niveau": 1, "titre": "Actions restantes et perspectives", "bloc": "aucun"},
    {"niveau": 1, "titre": "Évolution sur la période", "bloc": "tendance"},
]


def plan_initial() -> list[dict]:
    plan = []
    for i, s in enumerate(PLAN_PAR_DEFAUT, 1):
        plan.append({"id": f"s{i}", "niveau": s["niveau"], "titre": s["titre"], "texte": "",
                     "bloc": s["bloc"], "categorie": s.get("categorie")})
    return plan


def _bornes(debut: date, fin: date) -> tuple[datetime, datetime]:
    return datetime.combine(debut, time.min), datetime.combine(fin, time.max)


def _dans(d, debut: date, fin: date) -> bool:
    if not d:
        return False
    if isinstance(d, str):
        try:
            d = date.fromisoformat(d[:10])
        except ValueError:
            return False
    if isinstance(d, datetime):
        d = d.date()
    return debut <= d <= fin


def _libelle_type(code: str) -> str:
    if code in TYPES:
        return TYPES[code].libelle
    return {"tache": "Tâche", "projet": "Projet", "document": "Document", "reponse_audit": "Réponse d'audit"}.get(code, code)


def _titre_protege(obj, type_: str, id_: str) -> tuple[str, bool]:
    """Intitulé affichable : jamais celui d'un élément confidentiel."""
    if obj is None:
        return f"{_libelle_type(type_)} {id_} (supprimé)", False
    if getattr(obj, "confidentialite", "interne") == "confidentiel":
        return f"{_libelle_type(type_)} {id_} (confidentiel)", True
    return sv.titre_objet(obj), False


def consolider(db: Session, u: Utilisateur, debut: date, fin: date) -> list[dict]:
    """Activités de la période, dédupliquées par élément, visibles par l'utilisateur."""
    d0, d1 = _bornes(debut, fin)
    evts = (db.query(Evenement).filter(Evenement.le >= d0, Evenement.le <= d1,
                                       Evenement.objet_type.in_(list(TYPE_VERS_CATEGORIE)),
                                       Evenement.objet_id.isnot(None))
            .order_by(Evenement.le).all())
    groupes: "OrderedDict[tuple[str, str], list[Evenement]]" = OrderedDict()
    for e in evts:
        groupes.setdefault((e.objet_type, e.objet_id), []).append(e)
    activites = []
    for (type_, id_), liste in groupes.items():
        obj = sv.charger_objet(db, type_, id_)
        if obj is not None and not peut_voir(u, obj):
            continue
        titre, confidentiel = _titre_protege(obj, type_, id_)
        actions = Counter(e.action for e in liste)
        activites.append({
            "cle": f"{type_}:{id_}", "categorie": TYPE_VERS_CATEGORIE[type_], "type": type_,
            "libelle_type": _libelle_type(type_), "id": id_, "titre": titre, "confidentiel": confidentiel,
            "premiere": liste[0].le.isoformat(), "derniere": liste[-1].le.isoformat(),
            "actions": {ACTIONS.get(a, a.replace("_", " ")): n for a, n in actions.items()},
            "creation_dans_periode": "creation" in actions,
            "statut": sv.libelle_entree(db, getattr(obj, "statut_id", None)) if obj is not None else "",
            "url": sv.url_objet(type_, id_, obj),
            "provenance": f"Historique de l'application : {len(liste)} événement(s) sur {_libelle_type(type_).lower()} {id_}",
            "complements": [], "manuelle": False,
        })
    index = {a["cle"]: a for a in activites}
    manuelles = (db.query(ActiviteManuelle).filter(ActiviteManuelle.date >= debut, ActiviteManuelle.date <= fin)
                 .order_by(ActiviteManuelle.date).all())
    for m in manuelles:
        if m.confidentialite == "confidentiel" and not peut_voir(u, m):
            continue
        cle_objet = f"{m.objet_type}:{m.objet_id}" if m.objet_type and m.objet_id else None
        if cle_objet and cle_objet in index:
            # Complète l'activité existante : pas de double comptage
            index[cle_objet]["complements"].append({"id": m.id, "date": m.date.isoformat(), "libelle": m.libelle})
            continue
        activites.append({
            "cle": f"manuelle:{m.id}", "categorie": m.categorie if m.categorie in CATEGORIES else "autre",
            "type": "activite_manuelle", "libelle_type": "Activité saisie", "id": m.id,
            "titre": f"Activité saisie {m.id} (confidentielle)" if m.confidentialite == "confidentiel" else m.libelle,
            "confidentiel": m.confidentialite == "confidentiel",
            "premiere": m.date.isoformat(), "derniere": m.date.isoformat(), "actions": {"saisie manuelle": 1},
            "creation_dans_periode": True, "statut": "", "url": f"/rapports/activites#{m.id}",
            "provenance": f"Saisie manuelle par {sv.nom_utilisateur(db, m.cree_par)} le {m.cree_le:%d/%m/%Y}",
            "complements": [], "manuelle": True, "duree_h": m.duree_h,
        })
    return activites


# --- Indicateurs ---------------------------------------------------------------

def _ind(id_, libelle, valeur, formule, detail=None, tableau=None):
    return {"id": id_, "libelle": libelle, "valeur": valeur, "formule": formule, "detail": detail,
            "tableau": tableau, "calculable": valeur is not None}


def _objets(db: Session, u: Utilisateur, type_: str):
    return [o for o in db.query(Enregistrement).filter_by(type=type_).all() if peut_voir(u, o)]


def _val(o: Enregistrement, cle: str):
    return ch.normaliser((o.champs or {}).get(cle)).get("valeur")


def _ratio(n: int, d: int):
    return f"{round(100 * n / d)} % ({n}/{d})" if d else None


def calculer_indicateurs(db: Session, u: Utilisateur, debut: date, fin: date, activites: list[dict]) -> list[dict]:
    d0, d1 = _bornes(debut, fin)
    inds = []
    inds.append(_ind("volume_total", "Nombre d'activités consolidées", len(activites) if activites else None,
                     "Éléments distincts ayant au moins un événement dans la période, plus les activités saisies "
                     "non rattachées à un élément. Chaque élément n'est compté qu'une fois.",
                     None if activites else "Aucune activité dans la période : non calculable"))
    par_cat = Counter(a["categorie"] for a in activites)
    inds.append(_ind("volume_categorie", "Répartition des activités par catégorie",
                     sum(par_cat.values()) if activites else None,
                     "Activités consolidées regroupées par catégorie de module.",
                     tableau={"entetes": ["Catégorie", "Activités"],
                              "lignes": [[CATEGORIES[c][0], par_cat[c]] for c in CATEGORIES if par_cat[c]]}))
    # Demandes d'exercice de droits
    dem = _objets(db, u, "demande")
    recues = [o for o in dem if _dans(_val(o, "date_reception"), debut, fin)]
    sans_date = [o for o in dem if not _val(o, "date_reception")]
    repondues = [o for o in dem if _dans(_val(o, "date_reponse"), debut, fin)]
    inds.append(_ind("demandes_recues", "Demandes d'exercice de droits reçues", len(recues) if dem else None,
                     "Demandes dont le champ « Date de réception » est dans la période.",
                     f"{len(sans_date)} demande(s) sans date de réception, non comptée(s)" if sans_date else None))
    inds.append(_ind("demandes_repondues", "Demandes répondues", len(repondues) if dem else None,
                     "Demandes dont le champ « Date de réponse » est dans la période."))
    types_droits = Counter()
    for o in recues:
        for i in _val(o, "types_droits") or []:
            types_droits[sv.libelle_entree(db, i)] += 1
    if types_droits:
        inds.append(_ind("demandes_types", "Demandes reçues par droit invoqué", sum(types_droits.values()),
                         "Pour les demandes reçues dans la période, nombre de mentions de chaque droit (une demande peut en invoquer plusieurs).",
                         tableau={"entetes": ["Droit", "Mentions"], "lignes": [[k, v] for k, v in types_droits.most_common()]}))
    # Violations
    vio = _objets(db, u, "violation")
    vio_p = [o for o in vio if _dans(_val(o, "date_connaissance"), debut, fin)]
    inds.append(_ind("violations", "Violations de données enregistrées", len(vio_p) if vio else None,
                     "Violations dont la « Date de prise de connaissance » est dans la période.",
                     f"{sum(1 for o in vio if not _val(o, 'date_connaissance'))} sans date, non comptée(s)" if vio else None))
    # Audits
    camp = _objets(db, u, "campagne_audit")
    closes = [o for o in camp if _dans(_val(o, "date_cloture"), debut, fin)]
    rep = [o for o in _objets(db, u, "reponse_audit") if d0 <= o.cree_le <= d1]
    inds.append(_ind("audits", "Campagnes d'audit clôturées", len(closes) if camp else None,
                     "Campagnes dont la « Date de clôture » est dans la période.",
                     f"{len(rep)} saisie(s) de réponses de service créée(s) dans la période"))
    # Documents
    nb_docs = db.query(Document).filter(Document.cree_le >= d0, Document.cree_le <= d1).count()
    nb_vers = db.query(VersionDocument).filter(VersionDocument.cree_le >= d0, VersionDocument.cree_le <= d1).count()
    total_docs = db.query(Document).count()
    inds.append(_ind("documents", "Documents ajoutés à la GED", nb_docs if total_docs else None,
                     "Documents créés dans la période (fiches de la GED).",
                     f"{nb_vers} version(s) de fichier déposée(s) dans la période"))
    # Avis, contrats, sensibilisation : créations et validations dans la période (historique)
    for id_, libelle, type_ in (("avis", "Avis RGPD", "avis"), ("analyses", "Analyses contractuelles", "analyse_contrat"),
                                ("contenus", "Contenus de sensibilisation", "contenu_sensibilisation"),
                                ("aipd", "AIPD", "aipd"), ("fiches", "Fiches de traitement", "fiche_traitement")):
        objs = _objets(db, u, type_)
        ids = {o.id for o in objs}
        crees = _compter_evts(db, type_, "creation", d0, d1, ids)
        valides = _compter_evts(db, type_, "validation", d0, d1, ids)
        inds.append(_ind(id_, f"{libelle} : ouverts / validés", f"{crees} / {valides}" if objs else None,
                         f"Nombre de {libelle.lower()} créés dans la période / nombre de validations de version dans la période (historique).",
                         None if objs else "Aucun élément : non calculable"))
    cps = _objets(db, u, "campagne_sensibilisation")
    actives = [o for o in cps if _chevauche(_val(o, "date_debut"), _val(o, "date_fin"), debut, fin)]
    inds.append(_ind("campagnes", "Campagnes de sensibilisation actives", len(actives) if cps else None,
                     "Campagnes dont la période [début ; fin] chevauche la période du rapport (dates renseignées seulement).",
                     f"{sum(1 for o in cps if not _val(o, 'date_debut'))} campagne(s) sans date de début, non comptée(s)" if cps else None))
    # Avancement des projets
    lignes = []
    for p in db.query(Projet).filter_by(archive=False).all():
        if not peut_voir(u, p):
            continue
        taches = [t for t in db.query(Tache).filter_by(projet_id=p.id, archive=False).all() if peut_voir(u, t)]
        natures = [sv.nature_statut(db, t.statut_id) for t in taches]
        avec = [n for n in natures if n]
        titre = p.intitule if p.confidentialite != "confidentiel" else f"Projet {p.id} (confidentiel)"
        lignes.append([titre, len(taches), _ratio(sum(1 for n in avec if n == "termine"), len(avec)) or "Non calculable"])
    inds.append(_ind("projets", "Avancement des projets", len(lignes) if lignes else None,
                     "Pour chaque projet actif : tâches de nature « terminé » ÷ tâches ayant un statut. État à la date du calcul.",
                     tableau={"entetes": ["Projet", "Tâches", "Avancement"], "lignes": lignes}))
    # Recommandations et suivi
    recos = []
    for o in _objets(db, u, "avis"):
        if _val(o, "recommandations"):
            recos.append(("avis", o))
    for o in _objets(db, u, "analyse_contrat"):
        n = sum(1 for l in (o.extra or {}).get("lignes", []) if l.get("recommandation"))
        if n:
            recos.append(("analyse_contrat", o))
    suivies, terminees = 0, 0
    for type_, o in recos:
        taches = [sv.charger_objet(db, lt, lid) for lt, lid in sv.liens_de(db, type_, o.id) if lt == "tache"]
        taches = [t for t in taches if t is not None]
        if taches:
            suivies += 1
            if all(sv.nature_statut(db, t.statut_id) == "termine" for t in taches):
                terminees += 1
    inds.append(_ind("recommandations", "Suivi des recommandations",
                     _ratio(terminees, suivies) if recos else None,
                     "Éléments portant des recommandations (avis avec recommandations renseignées, analyses contractuelles "
                     "avec au moins une recommandation) : part dont toutes les tâches liées sont terminées, parmi ceux qui ont des tâches liées.",
                     f"{len(recos)} élément(s) avec recommandations, {suivies} suivi(s) par au moins une tâche" if recos
                     else "Aucune recommandation enregistrée : non calculable"))
    # Tendance
    mois = Counter(a["premiere"][:7] for a in activites)
    inds.append(_ind("tendance", "Évolution mensuelle des activités", len(mois) if activites else None,
                     "Activités consolidées regroupées par mois de leur premier événement dans la période.",
                     tableau={"entetes": ["Mois", "Activités"], "lignes": [[m, mois[m]] for m in sorted(mois)]}))
    return inds


def _compter_evts(db, type_, action, d0, d1, ids) -> int:
    evts = db.query(Evenement.objet_id).filter(Evenement.objet_type == type_, Evenement.action == action,
                                                Evenement.le >= d0, Evenement.le <= d1).all()
    return len({e[0] for e in evts if e[0] in ids})


def _chevauche(a, b, debut, fin) -> bool:
    try:
        da = date.fromisoformat(a) if a else None
        db_ = date.fromisoformat(b) if b else None
    except ValueError:
        return False
    if da is None:
        return False
    return da <= fin and (db_ is None or db_ >= debut)


# --- Contenu du rapport --------------------------------------------------------

def contenu(db: Session, r: RapportActivite, u: Utilisateur) -> dict:
    """Contenu complet du rapport. Pour un rapport validé, renvoie l'instantané figé."""
    if r.etat == "valide" and r.instantane:
        return r.instantane
    toutes = consolider(db, u, r.periode_debut, r.periode_fin)
    exclues = set(r.activites_exclues or [])
    activites = [a for a in toutes if a["cle"] not in exclues]
    inds = calculer_indicateurs(db, u, r.periode_debut, r.periode_fin, activites)
    retenus = [i for i in inds if not r.indicateurs or i["id"] in r.indicateurs]
    detaille = r.niveau == "detaille"
    sections = []
    for s in r.plan or []:
        sec = {"id": s.get("id"), "niveau": s.get("niveau", 1), "titre": s.get("titre") or "", "texte": s.get("texte") or "",
               "bloc": s.get("bloc") or "aucun", "categorie": s.get("categorie")}
        if sec["bloc"] == "activites":
            acts = [a for a in activites if a["categorie"] == sec["categorie"]]
            sec["activites"] = acts if detaille else []
            sec["agregat"] = _agreger(acts)
        elif sec["bloc"] == "manuelles":
            acts = [a for a in activites if a["manuelle"]]
            sec["activites"] = acts if detaille else []
            sec["agregat"] = _agreger(acts)
        elif sec["bloc"] == "indicateurs":
            sec["indicateurs"] = retenus
        elif sec["bloc"] == "tendance":
            sec["indicateurs"] = [i for i in inds if i["id"] == "tendance"]
        sections.append(sec)
    return {
        "id": r.id, "intitule": r.intitule, "periode_debut": r.periode_debut.isoformat(),
        "periode_fin": r.periode_fin.isoformat(), "niveau": r.niveau, "etat": r.etat,
        "calcule_le": datetime.now().replace(microsecond=0).isoformat(),
        "calcule_pour": u.id,
        "sections": sections, "nb_activites": len(activites), "nb_exclues": len(toutes) - len(activites),
        "indicateurs": retenus, "donnees_fictives": r.donnees_fictives,
        "regles": ["Chaque élément n'est compté qu'une fois, quel que soit le nombre de modifications.",
                   "Les éléments confidentiels ne sont cités que par leur type et leur identifiant.",
                   "Un indicateur sans donnée est indiqué « non calculable ».",
                   "Les indicateurs ne mesurent ni la qualité du travail, ni la conformité, ni la performance individuelle."],
    }


def _agreger(acts: list[dict]) -> list[list]:
    c = Counter(a["libelle_type"] for a in acts)
    crees = Counter(a["libelle_type"] for a in acts if a["creation_dans_periode"])
    return [[k, v, crees[k]] for k, v in c.most_common()]


def representation(c: dict) -> dict:
    """Représentation intermédiaire commune aux exports PDF, Word et Excel."""
    sections = []
    for s in c["sections"]:
        prefixe = "" if s["niveau"] == 1 else "    "
        sec = {"titre": prefixe + s["titre"], "paragraphes": [p for p in (s.get("texte") or "").split("\n\n") if p.strip()]}
        if s["bloc"] in ("activites", "manuelles"):
            if s.get("activites"):
                sec["tableau"] = {"entetes": ["Type", "Identifiant", "Intitulé", "Actions dans la période", "Statut", "Provenance"],
                                  "lignes": [[a["libelle_type"], a["id"], a["titre"],
                                              ", ".join(f"{k} ×{v}" for k, v in a["actions"].items())
                                              + (f" ; compléments : {len(a['complements'])}" if a["complements"] else ""),
                                              a["statut"] or "—", a["provenance"]] for a in s["activites"]]}
            elif s.get("agregat"):
                sec["tableau"] = {"entetes": ["Type d'élément", "Activités", "dont créés dans la période"], "lignes": s["agregat"]}
            else:
                sec["paragraphes"].append("Aucune activité enregistrée dans cette catégorie pour la période.")
        elif s["bloc"] in ("indicateurs", "tendance"):
            lignes = [[i["libelle"], i["valeur"] if i["calculable"] else "Non calculable", i["formule"], i.get("detail") or ""]
                      for i in s.get("indicateurs", [])]
            sec["tableau"] = {"entetes": ["Indicateur", "Valeur", "Mode de calcul", "Précision"], "lignes": lignes}
            sections.append(sec)
            for i in s.get("indicateurs", []):
                if i.get("tableau") and i["tableau"]["lignes"]:
                    sections.append({"titre": prefixe + "    " + i["libelle"], "tableau": i["tableau"]})
            continue
        sections.append(sec)
    sections.append({"titre": "Règles de calcul", "paragraphes": c.get("regles", [])})
    etat = "validé (figé)" if c["etat"] == "valide" else "brouillon (recalculé à chaque consultation)"
    return {
        "titre": c["intitule"],
        "meta": [("Période", f"du {_fr(c['periode_debut'])} au {_fr(c['periode_fin'])}"), ("État", etat),
                 ("Niveau de détail", "détaillé" if c["niveau"] == "detaille" else "agrégé"),
                 ("Activités consolidées", str(c["nb_activites"])), ("Calculé le", c["calcule_le"].replace("T", " ")[:16])],
        "sections": sections, "version": None, "donnees_fictives": c.get("donnees_fictives", True),
    }


def representation_indicateurs(c: dict) -> dict:
    """Export Excel : uniquement les tableaux d'indicateurs."""
    sections = [{"titre": "Indicateurs", "tableau": {"entetes": ["Indicateur", "Valeur", "Mode de calcul", "Précision"],
                 "lignes": [[i["libelle"], i["valeur"] if i["calculable"] else "Non calculable", i["formule"], i.get("detail") or ""]
                            for i in c["indicateurs"]]}}]
    for i in c["indicateurs"]:
        if i.get("tableau") and i["tableau"]["lignes"]:
            sections.append({"titre": i["libelle"][:28], "tableau": i["tableau"]})
    return {"titre": c["intitule"], "meta": [], "sections": sections, "version": None,
            "donnees_fictives": c.get("donnees_fictives", True)}


def _fr(iso: str) -> str:
    try:
        return date.fromisoformat(iso).strftime("%d/%m/%Y")
    except ValueError:
        return iso
