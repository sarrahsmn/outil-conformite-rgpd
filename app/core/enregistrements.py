"""Logique applicative des éléments métier génériques (création, saisie, versions, export JSON)."""
from __future__ import annotations

import copy
from datetime import date

from fastapi import HTTPException
from sqlalchemy.orm import Session

from app.config import parametres
from app.core import politique as pol
from app.core import champs as ch
from app.core import services as sv
from app.core.types import TYPES, TypeEnregistrement
from app.models import (Document, EntreeReferentiel, Enregistrement, ModeleChamps, Utilisateur,
                        VersionEnregistrement, maintenant)

VERSION_SCHEMA = "1.0"


def modele(db: Session, cible: str) -> ModeleChamps | None:
    return db.query(ModeleChamps).filter_by(cible=cible).first()


def definitions(db: Session, cible: str) -> list[dict]:
    m = modele(db, cible)
    return list(m.champs) if m else []


def resolveur(db: Session):
    cache: dict[str, str] = {}

    def resoudre(i):
        if i in cache:
            return cache[i]
        e = db.get(EntreeReferentiel, i) if isinstance(i, str) else None
        if e is not None:
            lib = e.libelle + ("" if e.actif else " (archivé)")
        else:
            r = db.get(Enregistrement, i) if isinstance(i, str) else None
            lib = f"{r.intitule} ({r.id})" if r is not None else str(i)
        cache[i] = lib
        return lib

    return resoudre


def creer(db: Session, t: TypeEnregistrement, intitule: str, u: Utilisateur,
          parent_id: str | None = None, champs_initiaux: dict | None = None) -> Enregistrement:
    m = modele(db, t.code)
    statut = None
    if t.statuts:
        premiers = sv.entrees(db, t.statuts)
        statut = premiers[0].id if premiers else None
    obj = Enregistrement(
        id=sv.nouvel_id(db, t.prefixe), type=t.code, intitule=intitule.strip()[:300] or "Sans titre",
        champs={}, extra={"lignes": []} if t.lignes else {}, modele_version=m.version if m else None,
        statut_id=statut, parent_id=parent_id, responsable_id=u.id,
        confidentialite="confidentiel" if t.confidentiel_par_defaut else "interne",
        donnees_fictives=parametres.donnees_fictives, cree_par=u.id, modifie_par=u.id)
    for d in (m.champs if m else []):
        obj.champs[d["cle"]] = ch.normaliser((champs_initiaux or {}).get(d["cle"]))
    db.add(obj)
    db.flush()
    sv.journaliser(db, "creation", u.id, t.code, obj.id)
    reindexer(db, obj)
    pol.signaler(db, obj, u, creation=True)
    return obj


def lire_valeur(form, d: dict):
    cle = f"v__{d['cle']}"
    t = d.get("type")
    if t in ("referentiel_multiple", "liste_multiple", "lien"):
        return [v for v in form.getlist(cle) if v]
    v = form.get(cle)
    if v is None:
        return None
    v = str(v).strip()
    if t == "booleen":
        return {"oui": True, "non": False}.get(v)
    if t == "nombre":
        try:
            return float(v.replace(",", ".")) if v else None
        except ValueError:
            raise HTTPException(400, f"« {d['libelle']} » doit être un nombre.")
    if t == "date" and v:
        try:
            date.fromisoformat(v)
        except ValueError:
            raise HTTPException(400, f"« {d['libelle']} » doit être une date valide.")
    return v or None


def lire_champs(form, defs: list[dict], actuels: dict) -> dict:
    """Construit les nouveaux Champs depuis un formulaire. Ne complète jamais une valeur absente."""
    nouveaux = {}
    for d in defs:
        cle = d["cle"]
        ancien = ch.normaliser(actuels.get(cle))
        valeur = lire_valeur(form, d)
        statut_demande = form.get(f"na__{cle}")
        justification = (form.get(f"just__{cle}") or "").strip() or None
        sources = []
        for i, s in enumerate(ancien.get("sources") or []):
            if not form.get(f"suppr_src__{cle}__{i}"):
                sources.append(s)
        doc_id = (form.get(f"src_doc__{cle}") or "").strip()
        loc = (form.get(f"src_loc__{cle}") or "").strip() or None
        ext = (form.get(f"src_ext__{cle}") or "").strip()
        if doc_id:
            sources.append({"type": "document", "ref_id": doc_id, "localisation": loc,
                            "ajoute_le": maintenant().isoformat()})
        elif ext:
            sources.append({"type": "saisie_directe", "ref_id": None, "localisation": loc, "extrait": ext,
                            "ajoute_le": maintenant().isoformat()})
        if statut_demande == "1":
            if not justification:
                raise HTTPException(400, f"« {d['libelle']} » : une justification est exigée pour « non applicable ».")
            c = {"valeur": None, "statut": "non_applicable", "justification": justification, "sources": sources}
        else:
            c = {"valeur": valeur, "statut": "renseigne", "justification": None, "sources": sources}
        nouveaux[cle] = ch.normaliser(c)
    return nouveaux


def verifier_revision(obj, revision_recue) -> None:
    try:
        rev = int(revision_recue)
    except (TypeError, ValueError):
        return
    if rev != obj.revision:
        raise HTTPException(409, "Cet élément a été modifié par quelqu'un d'autre depuis votre ouverture. "
                                 "Rechargez la page pour voir la version actuelle avant de modifier.")


def mettre_a_jour(db: Session, obj: Enregistrement, u: Utilisateur, *, champs: dict | None = None,
                  meta: dict | None = None, extra: dict | None = None) -> list[dict]:
    avant = {"intitule": obj.intitule, "statut_id": obj.statut_id, "responsable_id": obj.responsable_id,
             "confidentialite": obj.confidentialite, "acces_ids": obj.acces_ids, **{f"champ:{k}": v for k, v in obj.champs.items()},
             "extra": obj.extra}
    if champs is not None:
        nouveau = dict(obj.champs)
        nouveau.update(champs)
        obj.champs = nouveau
    if extra is not None:
        e = dict(obj.extra or {})
        e.update(extra)
        obj.extra = e
    for k, v in (meta or {}).items():
        setattr(obj, k, v)
    apres = {"intitule": obj.intitule, "statut_id": obj.statut_id, "responsable_id": obj.responsable_id,
             "confidentialite": obj.confidentialite, "acces_ids": obj.acces_ids, **{f"champ:{k}": v for k, v in obj.champs.items()},
             "extra": obj.extra}
    diff = sv.differences(avant, apres)
    if diff:
        if obj.etat_validation == "valide":
            obj.etat_validation = "brouillon"
            obj.version += 1
        obj.revision += 1
        obj.modifie_le = maintenant()
        obj.modifie_par = u.id
        sv.journaliser(db, "modification", u.id, obj.type, obj.id, changements=diff)
        reindexer(db, obj)
        pol.signaler(db, obj, u)
    return diff


def figer_version(db: Session, obj: Enregistrement, u: Utilisateur, commentaire: str | None) -> VersionEnregistrement:
    existe = db.query(VersionEnregistrement).filter_by(enregistrement_id=obj.id, numero=obj.version).first()
    obj.etat_validation = "valide"
    obj.valide_par = u.id
    obj.valide_le = maintenant()
    obj.revision += 1
    snap = export_json(db, obj)
    if existe:
        existe.instantane, existe.commentaire, existe.cree_par = snap, commentaire, u.id
        v = existe
    else:
        v = VersionEnregistrement(enregistrement_id=obj.id, numero=obj.version, instantane=snap,
                                  commentaire=commentaire, cree_par=u.id)
        db.add(v)
    sv.journaliser(db, "validation", u.id, obj.type, obj.id, detail=f"Version {obj.version} validée")
    if obj.type == "politique":
        pol.marquer_revue(db, obj, u, f"revue : version {obj.version} validée")
    return v


def reindexer(db: Session, obj: Enregistrement) -> None:
    r = resolveur(db)
    morceaux = []
    for c in (obj.champs or {}).values():
        v = (c or {}).get("valeur")
        if v is None:
            continue
        for x in (v if isinstance(v, list) else [v]):
            morceaux.append(r(x) if isinstance(x, str) and "-" in x and len(x) < 31 else str(x))
    for ligne in (obj.extra or {}).get("lignes", []):
        morceaux.extend(str(v) for v in ligne.values() if v)
    if obj.archive:
        sv.desindexer(db, obj.type, obj.id)
    else:
        sv.indexer(db, obj.type, obj.id, f"{obj.intitule} {obj.id}", "\n".join(morceaux))


def export_json(db: Session, obj: Enregistrement) -> dict:
    """Forme d'échange documentée (docs/structures-json.md)."""
    m = modele(db, obj.type)
    return {
        "meta": {"schema": obj.type, "version_schema": VERSION_SCHEMA, "id": obj.id,
                 "cree_le": obj.cree_le.isoformat() if obj.cree_le else None, "cree_par": obj.cree_par,
                 "modifie_le": obj.modifie_le.isoformat() if obj.modifie_le else None, "modifie_par": obj.modifie_par,
                 "donnees_fictives": obj.donnees_fictives},
        "modele": {"id": m.id if m else None, "version": obj.modele_version},
        "intitule": obj.intitule,
        "statut_id": obj.statut_id,
        "version": obj.version,
        "etat_validation": obj.etat_validation,
        "validation": {"par": obj.valide_par, "le": obj.valide_le.isoformat() if obj.valide_le else None},
        "parent_id": obj.parent_id,
        "responsable_id": obj.responsable_id,
        "confidentialite": obj.confidentialite,
        "archive": obj.archive,
        "champs": copy.deepcopy(obj.champs),
        "extra": copy.deepcopy(obj.extra),
        "liens": [{"type": t, "id": i} for t, i in sv.liens_de(db, obj.type, obj.id)],
    }


def representation(db: Session, obj: Enregistrement, version_snap: dict | None = None) -> dict:
    """Représentation intermédiaire commune aux exports PDF, Word et Excel."""
    t: TypeEnregistrement = TYPES.get(obj.type) or TypeEnregistrement(obj.type, "", obj.type, obj.type, "")
    data = version_snap or export_json(db, obj)
    r = resolveur(db)
    defs = definitions(db, obj.type)
    lignes_champs = []
    for d in defs:
        c = data["champs"].get(d["cle"])
        val = ch.valeur_affichee(c, d, r)
        srcs = []
        for s in (ch.normaliser(c).get("sources") or []):
            if s.get("type") == "document":
                doc = db.get(Document, s.get("ref_id"))
                srcs.append(f"{doc.titre if doc else s.get('ref_id')}{' – ' + s['localisation'] if s.get('localisation') else ''}")
            elif s.get("type") == "element":
                srcs.append(f"{r(s.get('ref_id'))}{' : ' + s['extrait'] if s.get('extrait') else ''}")
            else:
                srcs.append(f"{s.get('extrait') or ''}{' – ' + s['localisation'] if s.get('localisation') else ''}")
        lignes_champs.append([d["libelle"], val, "; ".join(srcs)])
    sections = [{"titre": "Informations", "tableau": {"entetes": ["Champ", "Valeur", "Sources"], "lignes": lignes_champs}}]
    if t.lignes:
        entetes = [c.libelle for c in t.lignes]
        lignes = []
        for l in data.get("extra", {}).get("lignes", []):
            row = []
            for c in t.lignes:
                v = l.get(c.cle)
                if c.type == "liste":
                    v = dict(c.options).get(v, v)
                elif c.type == "booleen":
                    v = "Oui" if v else "Non"
                elif c.type == "lien_clause" and v:
                    v = r(v)
                row.append(v if v not in (None, "") else "Non renseigné")
            lignes.append(row)
        sections.append({"titre": t.lignes_titre or "Tableau", "tableau": {"entetes": entetes, "lignes": lignes}})
    statut = sv.libelle_entree(db, data.get("statut_id"))
    return {
        "titre": f"{t.libelle} – {data['intitule']}",
        "meta": [("Identifiant", obj.id), ("Version", f"{data.get('version')} ({'validée' if data.get('etat_validation') == 'valide' else 'brouillon'})"),
                 ("Statut", statut or "Non renseigné"), ("Responsable", sv.nom_utilisateur(db, data.get("responsable_id")) or "Non renseigné"),
                 ("Dernière modification", (data["meta"].get("modifie_le") or "")[:16].replace("T", " "))],
        "sections": sections,
        "version": data.get("version"),
        "donnees_fictives": obj.donnees_fictives,
    }


def representation_registre(db: Session, t: TypeEnregistrement, objets: list[Enregistrement]) -> dict:
    r = resolveur(db)
    defs = definitions(db, t.code)
    entetes = ["Identifiant", "Intitulé", "Statut"] + [d["libelle"] for d in defs]
    lignes = []
    for o in objets:
        lignes.append([o.id, o.intitule, sv.libelle_entree(db, o.statut_id) or "Non renseigné"]
                      + [ch.valeur_affichee(o.champs.get(d["cle"]), d, r) for d in defs])
    return {"titre": t.registre_titre or t.libelle_pluriel,
            "meta": [("Nombre d'éléments", str(len(objets)))],
            "sections": [{"titre": t.registre_titre or t.libelle_pluriel,
                          "tableau": {"entetes": entetes, "lignes": lignes}}],
            "paysage": True, "version": None, "donnees_fictives": parametres.donnees_fictives}
