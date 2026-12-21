"""Authentification locale, rôles, jeton anti-CSRF et règles de visibilité.

Rôles (proposition à valider) :
- admin        : tout, y compris paramétrage, comptes, référentiels et modèles ;
- membre       : équipe RGPD, lecture et écriture sur tout le métier ;
- contributeur : lecture des éléments non confidentiels, écriture sur ses tâches ;
- lecteur      : lecture seule des éléments non confidentiels.

Un élément « confidentiel » n'est visible que des administrateurs, de son
créateur, de son responsable et des personnes listées dans ``acces_ids``.
"""
from __future__ import annotations

import secrets
from datetime import datetime, timedelta

from argon2 import PasswordHasher
from argon2.exceptions import VerificationError
from fastapi import Depends, HTTPException, Request
from sqlalchemy import String, cast, or_
from sqlalchemy.orm import Session

from app.config import parametres
from app.db import get_db
from app.models import Utilisateur

ROLES = {"admin": "Administrateur", "membre": "Membre de l'équipe RGPD",
         "contributeur": "Contributeur", "lecteur": "Lecteur"}
NIVEAUX_CONFIDENTIALITE = {"interne": "Interne", "confidentiel": "Confidentiel"}

_hasher = PasswordHasher()


class NonConnecte(Exception):
    pass


def hacher(mot_de_passe: str) -> str:
    return _hasher.hash(mot_de_passe)


def verifier(hash_: str, mot_de_passe: str) -> bool:
    try:
        return _hasher.verify(hash_, mot_de_passe)
    except VerificationError:
        return False
    except Exception:
        return False


def utilisateur_courant(request: Request, db: Session = Depends(get_db)) -> Utilisateur:
    uid = request.session.get("uid")
    vu = request.session.get("vu")
    if not uid:
        raise NonConnecte()
    if vu and datetime.fromisoformat(vu) < datetime.now() - timedelta(minutes=parametres.session_minutes):
        request.session.clear()
        raise NonConnecte()
    u = db.get(Utilisateur, uid)
    if not u or not u.actif:
        request.session.clear()
        raise NonConnecte()
    request.session["vu"] = datetime.now().isoformat(timespec="seconds")
    request.state.utilisateur = u
    return u


def peut_ecrire_metier(u: Utilisateur) -> bool:
    return u.role in ("admin", "membre")


def exiger_ecriture(u: Utilisateur) -> None:
    if not peut_ecrire_metier(u):
        raise HTTPException(403, "Votre rôle ne permet pas de modifier cet élément.")


def exiger_admin(u: Utilisateur) -> None:
    if u.role != "admin":
        raise HTTPException(403, "Réservé aux administrateurs.")


def peut_voir(u: Utilisateur, obj) -> bool:
    if getattr(obj, "confidentialite", "interne") != "confidentiel":
        return True
    if u.role == "admin":
        return True
    autorises = {getattr(obj, "cree_par", None), getattr(obj, "responsable_id", None)}
    autorises |= set(getattr(obj, "acces_ids", None) or [])
    autorises |= set(getattr(obj, "participant_ids", None) or [])
    return u.id in autorises


def filtre_visibilite(query, modele, u: Utilisateur):
    """Applique la règle de confidentialité directement dans la requête SQL."""
    if u.role == "admin":
        return query
    conditions = [modele.confidentialite != "confidentiel"]
    if hasattr(modele, "cree_par"):
        conditions.append(modele.cree_par == u.id)
    if hasattr(modele, "responsable_id"):
        conditions.append(modele.responsable_id == u.id)
    if hasattr(modele, "acces_ids"):
        conditions.append(cast(modele.acces_ids, String).like(f'%"{u.id}"%'))
    if hasattr(modele, "participant_ids"):
        conditions.append(cast(modele.participant_ids, String).like(f'%"{u.id}"%'))
    return query.filter(or_(*conditions))


def exiger_visible(u: Utilisateur, obj) -> None:
    if obj is None or not peut_voir(u, obj):
        raise HTTPException(404, "Élément introuvable ou non autorisé.")


# --- Jeton anti-CSRF -------------------------------------------------------

def jeton_csrf(request: Request) -> str:
    jeton = request.session.get("csrf")
    if not jeton:
        jeton = secrets.token_urlsafe(32)
        request.session["csrf"] = jeton
    return jeton


async def verifier_csrf(request: Request) -> None:
    if request.method in ("GET", "HEAD", "OPTIONS"):
        return
    attendu = request.session.get("csrf")
    recu = request.headers.get("x-csrf-token")
    if not recu:
        ctype = request.headers.get("content-type", "")
        if "form" in ctype:
            form = await request.form()
            recu = form.get("csrf")
    if not attendu or not recu or not secrets.compare_digest(str(attendu), str(recu)):
        raise HTTPException(403, "Jeton de sécurité invalide. Rechargez la page.")
