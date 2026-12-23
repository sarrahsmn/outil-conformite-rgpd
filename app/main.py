"""Point d'entrée de l'application : python -m app (voir README)."""
from __future__ import annotations

from contextlib import asynccontextmanager

from fastapi import Depends, FastAPI, Request
from fastapi.exceptions import HTTPException as FastAPIHTTPException
from fastapi.responses import HTMLResponse, JSONResponse, RedirectResponse, Response
from fastapi.staticfiles import StaticFiles
from starlette.exceptions import HTTPException as StarletteHTTPException
from starlette.middleware.sessions import SessionMiddleware

from app.config import RACINE, parametres
# La documentation interactive (Swagger) est désactivée car elle chargerait des ressources externes.
# La description OpenAPI reste disponible en JSON sur /api/openapi.json.
from app.core.securite import NonConnecte, verifier_csrf
from app.db import SessionLocal, creer_tables
from app.seed import charger_donnees_initiales
from app.web.commun import revue_active, rendu


@asynccontextmanager
async def cycle_de_vie(_app: FastAPI):
    creer_tables()
    with SessionLocal() as db:
        charger_donnees_initiales(db)
    yield


app = FastAPI(title="Outil de conformité RGPD – prototype", lifespan=cycle_de_vie,
              docs_url=None, redoc_url=None, openapi_url="/api/openapi.json",
              dependencies=[Depends(verifier_csrf)])


@app.middleware("http")
async def entetes_securite(request: Request, call_next):
    reponse = await call_next(request)
    # Aucune ressource externe : tout est servi par l'application elle-même.
    csp = "default-src 'self'; img-src 'self' data:; font-src 'self' data:; style-src 'self' 'unsafe-inline'; script-src 'self' 'unsafe-inline'; connect-src 'self'; frame-ancestors 'none'"
    reponse.headers.setdefault("Content-Security-Policy", csp)
    reponse.headers.setdefault("X-Content-Type-Options", "nosniff")
    reponse.headers.setdefault("X-Frame-Options", "DENY")
    reponse.headers.setdefault("Referrer-Policy", "no-referrer")
    reponse.headers.setdefault("Cache-Control", "no-store")
    return reponse


app.add_middleware(SessionMiddleware, secret_key=parametres.cle_secrete(), session_cookie="outil_rgpd",
                   same_site="strict", https_only=False, max_age=12 * 3600)
app.mount("/static", StaticFiles(directory=str(RACINE / "app" / "static")), name="static")


@app.get("/favicon.ico", include_in_schema=False)
def favicon():
    return Response(status_code=204)


@app.exception_handler(NonConnecte)
async def _non_connecte(request: Request, _exc: NonConnecte):
    if request.url.path.startswith("/api/"):
        return JSONResponse({"detail": "Authentification requise"}, status_code=401)
    if request.headers.get("hx-request"):
        return HTMLResponse("", headers={"HX-Redirect": "/connexion"})
    return RedirectResponse("/connexion", status_code=303)


@app.exception_handler(StarletteHTTPException)
async def _erreur_http(request: Request, exc: StarletteHTTPException):
    if request.url.path.startswith("/api/") or request.headers.get("hx-request"):
        return JSONResponse({"detail": exc.detail}, status_code=exc.status_code)
    return rendu(request, "erreur.html", {"code": exc.status_code, "message": exc.detail}, statut=exc.status_code)


from app.web import (admin, agents, api, audits, auth, documents, dossiers, elements, etablissement,  # noqa: E402
                     generateur, politique, projets, rapports, referentiels, tableau)

for module in (auth, tableau, elements, documents, dossiers, referentiels, projets, audits, generateur,
               rapports, etablissement, politique, agents, admin, api):
    app.include_router(module.router)

if revue_active():
    # Mode temporaire de revue du prototype : module indépendant, retirable sans effet sur le reste.
    from app.revue import routes as revue_routes

    app.include_router(revue_routes.router)
