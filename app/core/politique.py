"""Politique de confidentialité : tenue à jour à partir du registre.

Deux mécanismes, sans aucune rédaction automatique de contenu juridique :

1. Signalement « à revoir » : quand une fiche de traitement est créée ou modifiée, ou qu'un contrat
   portant sur une fiche est modifié, les politiques concernées sont marquées « à revoir », avec le
   motif, et une tâche de mise à jour est créée (une seule tâche ouverte par politique). Le signalement
   disparaît quand une personne marque la politique comme revue ou en valide une version.
2. Construction depuis le registre : assemble un texte à partir des fiches couvertes par la politique
   et des paramètres de l'établissement. Rien n'est inventé : une information absente reste
   « [À compléter : …] ». Le texte n'est enregistré que si une personne le décide.
"""
from __future__ import annotations

from sqlalchemy.orm import Session

from app.config import parametres
from app.core import champs as ch
from app.core import etablissement as etab
from app.core import services as sv
from app.models import Enregistrement, Tache, Utilisateur, maintenant

TYPES_DECLENCHEURS = ("fiche_traitement", "contrat")
PREFIXE_TACHE = "Mettre à jour la politique de confidentialité"
MAX_MOTIFS = 20

# Rubriques reprises de chaque fiche, dans l'ordre d'affichage (clés des champs de la fiche)
RUBRIQUES_FICHE = [
    ("Finalités", ["finalites_detail", "finalites"]),
    ("Base(s) légale(s)", ["base_legale"]),
    ("Personnes concernées", ["personnes"]),
    ("Catégories de données", ["donnees"]),
    ("Destinataires", ["destinataires", "sous_traitants"]),
    ("Transferts hors de l'Union européenne", ["transferts"]),
    ("Durées de conservation", ["durees", "durees_detail"]),
]


def _ids_lien(obj: Enregistrement, cle: str) -> set[str]:
    return set(ch.normaliser((obj.champs or {}).get(cle)).get("valeur") or [])


def fiches_couvertes(db: Session, pol: Enregistrement) -> list[Enregistrement]:
    """Fiches indiquées dans le champ « traitements » de la politique, puis celles liées à la main."""
    ids = list(dict.fromkeys(list(_ids_lien(pol, "traitements"))
                             + [i for t, i in sv.liens_de(db, "politique", pol.id) if t == "fiche_traitement"]))
    fiches = [db.get(Enregistrement, i) for i in ids]
    return [f for f in fiches if f is not None and f.type == "fiche_traitement" and not f.archive]


def _fiches_de(db: Session, obj: Enregistrement) -> set[str]:
    if obj.type == "fiche_traitement":
        return {obj.id}
    return _ids_lien(obj, "traitements") | {i for t, i in sv.liens_de(db, obj.type, obj.id) if t == "fiche_traitement"}


def politiques_concernees(db: Session, obj: Enregistrement, creation: bool) -> list[Enregistrement]:
    actives = db.query(Enregistrement).filter_by(type="politique", archive=False).all()
    if creation and obj.type == "fiche_traitement":
        return actives  # un nouveau traitement peut devoir figurer dans n'importe quelle politique
    fiches = _fiches_de(db, obj)
    if not fiches:
        return []
    return [p for p in actives if fiches & {f.id for f in fiches_couvertes(db, p)}]


def a_revoir(pol: Enregistrement) -> dict | None:
    return (pol.extra or {}).get("a_revoir")


def signaler(db: Session, obj: Enregistrement, u: Utilisateur, creation: bool = False) -> list[str]:
    """Marque les politiques concernées « à revoir ». Renvoie leurs identifiants."""
    if obj.type not in TYPES_DECLENCHEURS:
        return []
    if obj.type == "fiche_traitement":
        motif = "Fiche de traitement créée" if creation else "Fiche de traitement modifiée"
    else:
        motif = "Contrat créé" if creation else "Contrat modifié"
    touchees = []
    for pol in politiques_concernees(db, obj, creation):
        extra = dict(pol.extra or {})
        etat = dict(extra.get("a_revoir") or {"depuis": maintenant().isoformat(), "motifs": []})
        motifs = [m for m in etat.get("motifs", []) if m.get("objet_id") != obj.id]
        motifs.append({"objet_type": obj.type, "objet_id": obj.id, "intitule": obj.intitule, "motif": motif,
                       "le": maintenant().isoformat(), "par": u.id})
        etat["motifs"] = motifs[-MAX_MOTIFS:]
        extra["a_revoir"] = etat
        pol.extra = extra  # signalement : ne change ni la version ni l'état de validation de la politique
        sv.journaliser(db, "signalement", u.id, "politique", pol.id,
                       detail=f"Politique à revoir : {motif.lower()} « {obj.intitule} » ({obj.id})")
        _tache(db, pol, u)
        touchees.append(pol.id)
    return touchees


def _tache(db: Session, pol: Enregistrement, u: Utilisateur) -> Tache:
    """Une seule tâche de mise à jour ouverte par politique."""
    for t, i in sv.liens_de(db, "politique", pol.id):
        if t != "tache":
            continue
        tache = db.get(Tache, i)
        if tache and not tache.archive and tache.date_realisation is None and tache.intitule.startswith(PREFIXE_TACHE):
            return tache
    statuts = sv.entrees(db, "statuts_tache")
    intitule = f"{PREFIXE_TACHE} « {pol.intitule} »"[:300]
    tache = Tache(id=sv.nouvel_id(db, "tch"), intitule=intitule, responsable_id=pol.responsable_id or u.id, cree_par=u.id,
                  description="Tâche créée par l'outil : une fiche de traitement ou un contrat lié à cette politique "
                              "a changé. Les motifs sont indiqués sur la politique.",
                  statut_id=statuts[0].id if statuts else None, confidentialite=pol.confidentialite,
                  donnees_fictives=parametres.donnees_fictives)
    db.add(tache)
    db.flush()
    sv.journaliser(db, "creation", u.id, "tache", tache.id, detail=f"Créée automatiquement pour la politique {pol.id}")
    sv.lier(db, "tache", tache.id, "politique", pol.id, u.id)
    sv.indexer(db, "tache", tache.id, f"{tache.intitule} {tache.id}", tache.description or "")
    return tache


def marquer_revue(db: Session, pol: Enregistrement, u: Utilisateur, comment: str = "marquée comme revue") -> bool:
    if not a_revoir(pol):
        return False
    extra = dict(pol.extra or {})
    extra.pop("a_revoir", None)
    pol.extra = extra
    sv.journaliser(db, "revue", u.id, "politique", pol.id, detail=f"Politique {comment}")
    return True


def construire(db: Session, pol: Enregistrement) -> dict:
    """Texte assemblé depuis le registre ; renvoie aussi les sources et le nombre de passages à compléter."""
    from app.core import enregistrements as en

    params = etab.valeurs(db)
    defs = {d["cle"]: d for d in en.definitions(db, "fiche_traitement")}
    r = en.resolveur(db)
    fiches = fiches_couvertes(db, pol)

    def manque(quoi: str) -> str:
        return f"[À compléter : {quoi}]"

    lignes = [f"Politique de confidentialité – {pol.intitule}", ""]
    perimetre = ch.normaliser(pol.champs.get("perimetre"))
    if perimetre["statut"] == "renseigne" and perimetre["valeur"]:
        lignes += [f"Périmètre : {perimetre['valeur']}", ""]
    lignes += ["Responsable du traitement", params.get("responsable") or manque("identité et coordonnées du responsable du traitement"), ""]
    lignes += ["Délégué à la protection des données", params.get("dpo") or manque("coordonnées du délégué à la protection des données"), ""]
    if not fiches:
        lignes += ["Traitements concernés", manque("aucune fiche de traitement n'est rattachée à cette politique"), ""]
    for f in fiches:
        lignes += [f"Traitement : {f.intitule}"]
        for titre, cles in RUBRIQUES_FICHE:
            morceaux = []
            for cle in cles:
                c = ch.normaliser(f.champs.get(cle))
                if cle in defs and c["statut"] == "renseigne" and c["valeur"] not in (None, "", []):
                    morceaux.append(ch.valeur_affichee(c, defs[cle], r))
                    if cle == "finalites_detail":
                        break
            lignes.append(f"- {titre} : {' ; '.join(morceaux) if morceaux else manque(titre.lower())}")
        lignes.append("")
    lignes += ["Vos droits", params.get("modalites_droits") or manque("modalités d'exercice des droits"), ""]
    lignes += ["Réclamation", params.get("autorite") or manque("autorité de contrôle et coordonnées"), ""]
    texte = "\n".join(lignes).strip()
    maintenant_iso = maintenant().isoformat()
    sources = [{"type": "element", "ref_id": f.id, "localisation": None, "extrait": "fiche reprise dans la politique",
                "ajoute_le": maintenant_iso} for f in fiches]
    p = etab.lire(db)
    for cle in ("responsable", "dpo", "modalites_droits", "autorite"):
        if cle in p and p[cle].valeur:
            sources.append(etab.source(p[cle], sv.nom_utilisateur(db, p[cle].modifie_par)))
    return {"texte": texte, "sources": sources, "fiches": fiches, "a_completer": texte.count("[À compléter")}
