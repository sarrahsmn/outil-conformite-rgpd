"""Outils communs aux pages : moteur de gabarits, navigation, helpers de formulaire."""
from __future__ import annotations

from datetime import date, datetime
from typing import Any

from fastapi import Request
from fastapi.templating import Jinja2Templates
from markupsafe import Markup, escape

from app.config import RACINE, parametres
from app.core import champs as champs_mod
from app.core.securite import NIVEAUX_CONFIDENTIALITE, ROLES, jeton_csrf
from app.core.types import RUBRIQUES, TYPES

templates = Jinja2Templates(directory=str(RACINE / "app" / "templates"))

NAVIGATION = [
    ("tableau", "Tableau de bord", "/", "◧"),
    ("projet", "Gestion de projet", "/taches", "☰"),
    ("droits", "Exercice des droits", "/elements/demande", "✉"),
    ("violations", "Violations de données", "/elements/violation", "⚠"),
    ("avis", "Avis RGPD", "/elements/avis", "✎"),
    ("contrats", "Contrats", "/contrats", "§"),
    ("sensibilisation", "Sensibilisation", "/elements/campagne_sensibilisation", "✦"),
    ("audits", "Audits de conformité", "/audits", "✓"),
    ("documentation", "Documentation RGPD", "/documentation", "▤"),
    ("politique", "Politique de confidentialité", "/elements/politique", "⚖"),
    ("generateur", "Générateur de mentions", "/generateur", "❖"),
    ("rapport", "Rapport d'activité du DPO", "/rapports", "▦"),
    ("documents", "Documents (GED)", "/documents", "🗀"),
    ("agents", "Agents IA", "/agents", "✧"),
    ("referentiels", "Référentiels", "/referentiels", "≡"),
    ("admin", "Administration", "/admin", "⚙"),
]


def revue_active() -> bool:
    import os

    return os.environ.get("MODE_REVUE", "1") == "1" and parametres.env != "prod"


def fmt_date(v: Any) -> str:
    if v in (None, ""):
        return ""
    if isinstance(v, str):
        try:
            v = date.fromisoformat(v[:10])
        except ValueError:
            return v
    if isinstance(v, datetime):
        return v.strftime("%d/%m/%Y %H:%M")
    if isinstance(v, date):
        return v.strftime("%d/%m/%Y")
    return str(v)


def nl2br(v: Any) -> Markup:
    if v is None:
        return Markup("")
    return Markup("<br>".join(escape(str(v)).split("\n")))


templates.env.filters["date"] = fmt_date
templates.env.filters["nl2br"] = nl2br
templates.env.globals.update(
    NAVIGATION=NAVIGATION, TYPES=TYPES, RUBRIQUES=RUBRIQUES, ROLES=ROLES,
    STATUTS_CHAMP=champs_mod.STATUTS_CHAMP, TYPES_CHAMP=champs_mod.TYPES_CHAMP,
    CONFIDENTIALITE=NIVEAUX_CONFIDENTIALITE, ENV=parametres.env,
    DONNEES_FICTIVES=parametres.donnees_fictives, revue_active=revue_active, today=date.today,
)


def rendu(request: Request, gabarit: str, contexte: dict | None = None, statut: int = 200):
    ctx = dict(contexte or {})
    ctx["request"] = request
    ctx.setdefault("utilisateur", getattr(request.state, "utilisateur", None))
    ctx["csrf"] = jeton_csrf(request)
    ctx.setdefault("rubrique", None)
    return templates.TemplateResponse(request, gabarit, ctx, status_code=statut)


def lire_date(v: str | None) -> date | None:
    if not v:
        return None
    try:
        return date.fromisoformat(v)
    except ValueError:
        return None


def lire_float(v: str | None) -> float | None:
    if v in (None, ""):
        return None
    try:
        return float(str(v).replace(",", "."))
    except ValueError:
        return None
