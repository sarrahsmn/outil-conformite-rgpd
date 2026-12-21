"""Services transverses : identifiants, historique, liens, index de recherche, référentiels."""
from __future__ import annotations

import json
import re
from typing import Any

from sqlalchemy import text
from sqlalchemy.orm import Session

from app.models import (Commentaire, Document, EntreeReferentiel, Enregistrement, Evenement, Lien,
                        Projet, Referentiel, Sequence, Tache, Utilisateur)


# --- Identifiants -----------------------------------------------------------

def nouvel_id(db: Session, prefixe: str) -> str:
    seq = db.get(Sequence, prefixe)
    if seq is None:
        seq = Sequence(prefixe=prefixe, valeur=0)
        db.add(seq)
    seq.valeur += 1
    db.flush()
    return f"{prefixe}-{seq.valeur:04d}"


# --- Historique -------------------------------------------------------------

def journaliser(db: Session, action: str, par: str | None, objet_type: str | None = None,
                objet_id: str | None = None, changements: list | None = None, detail: str | None = None):
    db.add(Evenement(action=action, par=par, objet_type=objet_type, objet_id=objet_id,
                     changements=changements or [], detail=detail))


def differences(avant: dict, apres: dict) -> list[dict]:
    out = []
    for cle in sorted(set(avant) | set(apres)):
        if avant.get(cle) != apres.get(cle):
            out.append({"champ": cle, "avant": _court(avant.get(cle)), "apres": _court(apres.get(cle))})
    return out


def _court(v: Any) -> Any:
    if isinstance(v, dict) and "valeur" in v:
        v = {"valeur": v.get("valeur"), "statut": v.get("statut")}
    s = json.dumps(v, ensure_ascii=False, default=str)
    return v if len(s) < 300 else s[:297] + "…"


def historique(db: Session, objet_type: str, objet_id: str) -> list[Evenement]:
    return (db.query(Evenement).filter_by(objet_type=objet_type, objet_id=objet_id)
            .order_by(Evenement.le.desc(), Evenement.id.desc()).all())


def commentaires(db: Session, objet_type: str, objet_id: str) -> list[Commentaire]:
    return (db.query(Commentaire).filter_by(objet_type=objet_type, objet_id=objet_id)
            .order_by(Commentaire.cree_le).all())


# --- Liens ------------------------------------------------------------------

def lier(db: Session, a_type: str, a_id: str, b_type: str, b_id: str, par: str | None) -> bool:
    if (a_type, a_id) == (b_type, b_id):
        return False
    existe = db.query(Lien).filter(
        ((Lien.source_type == a_type) & (Lien.source_id == a_id) & (Lien.cible_type == b_type) & (Lien.cible_id == b_id))
        | ((Lien.source_type == b_type) & (Lien.source_id == b_id) & (Lien.cible_type == a_type) & (Lien.cible_id == a_id))
    ).first()
    if existe:
        return False
    db.add(Lien(source_type=a_type, source_id=a_id, cible_type=b_type, cible_id=b_id, cree_par=par))
    journaliser(db, "lien_ajoute", par, a_type, a_id, detail=f"{b_type}:{b_id}")
    return True


def delier(db: Session, a_type: str, a_id: str, b_type: str, b_id: str, par: str | None) -> None:
    db.query(Lien).filter(
        ((Lien.source_type == a_type) & (Lien.source_id == a_id) & (Lien.cible_type == b_type) & (Lien.cible_id == b_id))
        | ((Lien.source_type == b_type) & (Lien.source_id == b_id) & (Lien.cible_type == a_type) & (Lien.cible_id == a_id))
    ).delete(synchronize_session=False)
    journaliser(db, "lien_retire", par, a_type, a_id, detail=f"{b_type}:{b_id}")


def liens_de(db: Session, objet_type: str, objet_id: str) -> list[tuple[str, str]]:
    res = []
    for l in db.query(Lien).filter((Lien.source_type == objet_type) & (Lien.source_id == objet_id)):
        res.append((l.cible_type, l.cible_id))
    for l in db.query(Lien).filter((Lien.cible_type == objet_type) & (Lien.cible_id == objet_id)):
        res.append((l.source_type, l.source_id))
    return res


def charger_objet(db: Session, objet_type: str, objet_id: str):
    if objet_type == "tache":
        return db.get(Tache, objet_id)
    if objet_type == "projet":
        return db.get(Projet, objet_id)
    if objet_type == "document":
        return db.get(Document, objet_id)
    if objet_type == "referentiel":
        return db.get(EntreeReferentiel, objet_id)
    if objet_type == "rapport":
        from app.models import RapportActivite
        return db.get(RapportActivite, objet_id)
    o = db.get(Enregistrement, objet_id)
    if o is not None and o.type != objet_type and objet_type in _TYPES_ENREGISTREMENT():
        return None
    return o


def titre_objet(obj) -> str:
    if obj is None:
        return "(élément introuvable)"
    for attr in ("intitule", "titre", "libelle"):
        if hasattr(obj, attr):
            return getattr(obj, attr)
    return str(obj)


def url_objet(objet_type: str, objet_id: str, obj=None) -> str:
    if objet_type == "tache":
        return f"/taches/{objet_id}"
    if objet_type == "projet":
        return f"/projets/{objet_id}"
    if objet_type == "document":
        return f"/documents/{objet_id}"
    if objet_type == "referentiel":
        ref = getattr(obj, "referentiel", "")
        return f"/referentiels/{ref}"
    if objet_type == "rapport":
        return f"/rapports/{objet_id}"
    if objet_type == "reponse_audit":
        return f"/audits/reponses/{objet_id}"
    if objet_type == "dossier_controle":
        return f"/dossiers/{objet_id}"
    return f"/elements/{objet_type}/{objet_id}"


def _TYPES_ENREGISTREMENT():
    from app.core.types import TYPES
    return set(TYPES) | {"reponse_audit", "dossier_controle"}


# --- Référentiels -----------------------------------------------------------

def entrees(db: Session, code: str, inclure_inactives: bool = False) -> list[EntreeReferentiel]:
    q = db.query(EntreeReferentiel).filter_by(referentiel=code)
    if not inclure_inactives:
        q = q.filter_by(actif=True)
    return q.order_by(EntreeReferentiel.ordre, EntreeReferentiel.libelle).all()


def libelle_entree(db: Session, entree_id: str | None) -> str:
    if not entree_id:
        return ""
    e = db.get(EntreeReferentiel, entree_id)
    if e is None:
        return entree_id
    return e.libelle + ("" if e.actif else " (archivé)")


def nature_statut(db: Session, statut_id: str | None) -> str | None:
    if not statut_id:
        return None
    e = db.get(EntreeReferentiel, statut_id)
    return (e.attributs or {}).get("nature") if e else None


def nom_utilisateur(db: Session, uid: str | None) -> str:
    if not uid:
        return ""
    u = db.get(Utilisateur, uid)
    return u.nom_affiche if u else uid


def referentiel_existe(db: Session, code: str) -> bool:
    return db.get(Referentiel, code) is not None


# --- Recherche plein texte --------------------------------------------------

def indexer(db: Session, objet_type: str, objet_id: str, titre: str, contenu: str) -> None:
    db.execute(text("DELETE FROM recherche WHERE objet_type=:t AND objet_id=:i"), {"t": objet_type, "i": objet_id})
    db.execute(text("INSERT INTO recherche(objet_type, objet_id, titre, contenu) VALUES (:t,:i,:ti,:c)"),
               {"t": objet_type, "i": objet_id, "ti": titre or "", "c": contenu or ""})


def desindexer(db: Session, objet_type: str, objet_id: str) -> None:
    db.execute(text("DELETE FROM recherche WHERE objet_type=:t AND objet_id=:i"), {"t": objet_type, "i": objet_id})


def requete_fts(saisie: str) -> str | None:
    mots = re.findall(r"[\wÀ-ÿ'-]+", saisie or "")
    mots = [m.replace('"', "") for m in mots if len(m) > 1]
    if not mots:
        return None
    return " AND ".join(f'"{m}"*' for m in mots)


def rechercher(db: Session, saisie: str, limite: int = 200) -> list[dict]:
    q = requete_fts(saisie)
    if not q:
        return []
    lignes = db.execute(text(
        "SELECT objet_type, objet_id, titre, snippet(recherche, 3, '[', ']', ' … ', 12) AS extrait, "
        "bm25(recherche) AS score FROM recherche WHERE recherche MATCH :q ORDER BY score LIMIT :l"),
        {"q": q, "l": limite}).mappings().all()
    return [dict(l) for l in lignes]


def texte_champs(champs: dict) -> str:
    morceaux = []
    for c in (champs or {}).values():
        if isinstance(c, dict):
            v = c.get("valeur")
            if isinstance(v, list):
                morceaux.extend(str(x) for x in v)
            elif v is not None:
                morceaux.append(str(v))
    return "\n".join(morceaux)
