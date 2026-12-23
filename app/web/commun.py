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

# Liste à plat des modules (codes de rubrique) : sert au mode revue pour rattacher une observation.
NAVIGATION = [
    ("tableau", "À traiter (accueil)", "/", "◧"),
    ("projet", "Projets et tâches", "/taches", "☰"),
    ("droits", "Exercice des droits", "/elements/demande", "✉"),
    ("violations", "Violations de données", "/elements/violation", "⚠"),
    ("avis", "Avis RGPD", "/elements/avis", "✎"),
    ("contrats", "Contrats", "/contrats", "§"),
    ("sensibilisation", "Sensibilisation", "/elements/campagne_sensibilisation", "✦"),
    ("audits", "Audits de conformité", "/audits", "✓"),
    ("documentation", "Registre et documentation", "/documentation", "▤"),
    ("politique", "Politique de confidentialité", "/elements/politique", "⚖"),
    ("generateur", "Assistant de mentions", "/generateur", "❖"),
    ("rapport", "Rapport d'activité du DPO", "/rapports", "▦"),
    ("documents", "Documents (GED)", "/documents", "🗀"),
    ("agents", "Agents IA", "/agents", "✧"),
    ("referentiels", "Listes de valeurs", "/referentiels", "≡"),
    ("admin", "Paramètres", "/parametres/etablissement", "⚙"),
]

# Menu affiché : 9 rubriques organisées par mission du DPO. « rubriques » = codes de rubrique des pages
# rattachées ; « liens » = sous-entrées affichées quand la rubrique est ouverte (admin = réservé à l'administrateur).
MENU = [
    {"code": "a_traiter", "libelle": "À traiter", "icone": "◧", "url": "/", "rubriques": ["tableau"], "liens": []},
    {"code": "registre", "libelle": "Registre et documentation", "icone": "▤", "url": "/documentation",
     "rubriques": ["documentation", "politique", "generateur"],
     "liens": [("Fiches de traitement", "/elements/fiche_traitement"), ("Analyses d'impact (AIPD)", "/elements/aipd"),
               ("Politiques de confidentialité", "/elements/politique"), ("Mentions d'information", "/elements/mention"),
               ("Assistant de mentions", "/generateur"), ("Dossiers de contrôle", "/dossiers")]},
    {"code": "demandes", "libelle": "Demandes et incidents", "icone": "✉", "url": "/elements/demande",
     "rubriques": ["droits", "violations"],
     "liens": [("Exercice des droits", "/elements/demande"), ("Violations de données", "/elements/violation")]},
    {"code": "conseil", "libelle": "Conseil et contrats", "icone": "§", "url": "/elements/avis",
     "rubriques": ["avis", "contrats"],
     "liens": [("Avis RGPD", "/elements/avis"), ("Contrats et clauses", "/contrats")]},
    {"code": "controle", "libelle": "Contrôle et sensibilisation", "icone": "✓", "url": "/audits",
     "rubriques": ["audits", "sensibilisation"],
     "liens": [("Audits de conformité", "/audits"), ("Sensibilisation", "/elements/campagne_sensibilisation")]},
    {"code": "pilotage", "libelle": "Pilotage", "icone": "☰", "url": "/taches", "rubriques": ["projet", "rapport"],
     "liens": [("Projets et tâches", "/taches"), ("Rapport d'activité du DPO", "/rapports")]},
    {"code": "agents", "libelle": "Agents IA", "icone": "✧", "url": "/agents", "rubriques": ["agents"], "liens": []},
    {"code": "ressources", "libelle": "Ressources", "icone": "🗀", "url": "/documents", "rubriques": ["documents", "referentiels"],
     "liens": [("Documents (GED)", "/documents"), ("Listes de valeurs", "/referentiels")]},
    {"code": "parametres", "libelle": "Paramètres", "icone": "⚙", "url": "/parametres/etablissement", "rubriques": ["admin"],
     "liens": [("Établissement", "/parametres/etablissement"), ("Comptes, modèles, sauvegarde", "/admin", "admin"),
               ("Journal", "/admin/journal", "admin")]},
]


def lien_actif(chemin: str, url: str, liens: list) -> bool:
    """Le sous-lien le plus précis qui commence le chemin courant est actif."""
    candidats = [l[1] for l in liens if chemin == l[1] or chemin.startswith(l[1].rstrip("/") + "/")]
    return bool(candidats) and max(candidats, key=len) == url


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
    NAVIGATION=NAVIGATION, MENU=MENU, lien_actif=lien_actif, TYPES=TYPES, RUBRIQUES=RUBRIQUES, ROLES=ROLES,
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
