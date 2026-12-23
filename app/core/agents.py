"""Espace des futurs agents IA : catalogue, propositions à valider, journal, carnet de questions.

Aucun agent n'est développé et aucune API d'intelligence artificielle n'est appelée. Ce module prépare
seulement le circuit de validation humaine : une proposition (table ``propositions_agents``) ne
modifie un élément que si une personne l'accepte ou la corrige, et chaque décision est journalisée.
"""
from __future__ import annotations

from fastapi import HTTPException
from sqlalchemy.orm import Session

from app.core import champs as ch
from app.core import enregistrements as en
from app.core import services as sv
from app.core.securite import peut_voir
from app.core.types import TYPES
from app.models import Enregistrement, Evenement, Proposition, QuestionAgent, Utilisateur, maintenant

ETAT_AGENT = "Non développé"
STATUTS_PROPOSITION = {"en_attente_validation": "En attente de validation", "acceptee": "Acceptée",
                       "modifiee": "Acceptée après correction", "refusee": "Refusée"}
STATUTS_QUESTION = {"a_etudier": "À étudier", "retenue": "Retenue", "ecartee": "Écartée"}
OBJETS_JOURNAL = ("proposition_agent", "question_agent")


def catalogue() -> list[dict]:
    """Fonctions prévues, déclarées dans les types d'éléments. Toutes à l'état « Non développé »."""
    res = []
    for t in TYPES.values():
        for f in t.fonctions_agent:
            res.append({"fonction": f, "module": t.libelle_pluriel, "url": f"/elements/{t.code}", "etat": ETAT_AGENT})
    res.append({"fonction": "Relire la mention (agent spécialisé RGPD)", "module": "Générateur de mentions",
                "url": "/generateur", "etat": ETAT_AGENT})
    res.append({"fonction": "Proposer la mise à jour de la politique après un changement du registre",
                "module": "Politiques de confidentialité", "url": "/elements/politique", "etat": ETAT_AGENT})
    return res


def propositions_visibles(db: Session, u: Utilisateur, statut: str | None = None) -> list[dict]:
    q = db.query(Proposition)
    if statut:
        q = q.filter_by(statut=statut)
    res = []
    for p in q.order_by(Proposition.cree_le.desc()).all():
        cible = db.get(Enregistrement, p.cible_id) if p.cible_type in TYPES else None
        if cible is not None and not peut_voir(u, cible):
            continue
        res.append({"p": p, "cible": cible, "statut": STATUTS_PROPOSITION.get(p.statut, p.statut)})
    return res


def _valeur(p: Proposition):
    v = p.valeur_proposee
    return v.get("valeur") if isinstance(v, dict) else v


def decider(db: Session, p: Proposition, u: Utilisateur, decision: str, motif: str | None,
            valeur_corrigee: str | None = None) -> None:
    """Acceptation, correction ou refus d'une proposition, par une personne habilitée."""
    if p.statut != "en_attente_validation":
        raise HTTPException(409, "Cette proposition a déjà été traitée.")
    motif = (motif or "").strip() or None
    if decision == "refuser":
        if not motif:
            raise HTTPException(400, "Indiquez le motif du refus.")
        p.statut = "refusee"
    elif decision in ("accepter", "modifier"):
        cible = db.get(Enregistrement, p.cible_id)
        if cible is None or p.cible_type not in TYPES or cible.type != p.cible_type:
            raise HTTPException(404, "Élément visé introuvable.")
        if not peut_voir(u, cible):
            raise HTTPException(403, "Vous n'avez pas accès à l'élément visé.")
        cles = {d["cle"] for d in en.definitions(db, cible.type)}
        if p.cible_champ not in cles:
            raise HTTPException(400, "Le champ visé n'existe pas dans le modèle de l'élément.")
        if decision == "modifier":
            valeur, origine = (valeur_corrigee or "").strip(), "saisie_humaine"
            if not valeur:
                raise HTTPException(400, "Saisissez la valeur corrigée.")
        else:
            valeur, origine = _valeur(p), "agent_ia"
        if ch.est_vide(valeur):
            raise HTTPException(400, "La proposition ne contient pas de valeur.")
        en.mettre_a_jour(db, cible, u, champs={p.cible_champ: {"valeur": valeur, "statut": "renseigne",
                                                              "sources": list(p.sources or []), "origine": origine}})
        p.statut = "acceptee" if decision == "accepter" else "modifiee"
    else:
        raise HTTPException(400, "Décision inconnue.")
    p.decision_par, p.decision_le, p.decision_motif = u.id, maintenant(), motif
    sv.journaliser(db, f"proposition_{p.statut}", u.id, "proposition_agent", p.id,
                   detail=f"{STATUTS_PROPOSITION[p.statut]} : {p.agent or 'agent'} → {p.cible_type} {p.cible_id}, "
                          f"champ « {p.cible_champ} »" + (f". Motif : {motif}" if motif else ""))


def journal(db: Session, limite: int = 200) -> list[Evenement]:
    return (db.query(Evenement).filter(Evenement.objet_type.in_(OBJETS_JOURNAL))
            .order_by(Evenement.id.desc()).limit(limite).all())


def enregistrer_question(db: Session, u: Utilisateur, form, q: QuestionAgent | None = None) -> QuestionAgent:
    texte = (form.get("texte") or "").strip()
    if not texte:
        raise HTTPException(400, "La question est obligatoire.")
    statut = form.get("statut") or "a_etudier"
    if statut not in STATUTS_QUESTION:
        raise HTTPException(400, "Statut inconnu.")
    nouvelle = q is None
    if nouvelle:
        q = QuestionAgent(id=sv.nouvel_id(db, "qa"), auteur=u.id, texte=texte)
        db.add(q)
    avant = {"texte": q.texte, "agent": q.agent, "module": q.module, "documents": q.documents, "statut": q.statut, "note": q.note}
    q.texte = texte[:4000]
    for cle, n in (("agent", 80), ("module", 80), ("documents", 2000), ("note", 4000)):
        setattr(q, cle, ((form.get(cle) or "").strip()[:n]) or None)
    q.statut, q.modifie_le, q.modifie_par = statut, maintenant(), u.id
    db.flush()
    if nouvelle:
        sv.journaliser(db, "creation", u.id, "question_agent", q.id, detail="Question ajoutée au carnet")
    else:
        diff = sv.differences(avant, {"texte": q.texte, "agent": q.agent, "module": q.module, "documents": q.documents,
                                      "statut": q.statut, "note": q.note})
        if diff:
            sv.journaliser(db, "modification", u.id, "question_agent", q.id, changements=diff)
    return q
