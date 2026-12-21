"""Configuration des tests : base et fichiers isolés dans un dossier temporaire (jamais l'instance de dev)."""
import os
import re
import shutil
import tempfile

import pytest

_DOSSIER = tempfile.mkdtemp(prefix="outil_rgpd_tests_")
os.environ["APP_ENV"] = "test"
os.environ["APP_INSTANCE_DIR"] = _DOSSIER
os.environ.setdefault("MODE_REVUE", "1")

from fastapi.testclient import TestClient  # noqa: E402

from app.main import app  # noqa: E402

MDP = "MotDePasseDeTest-2026"


class Client:
    """Client de test qui gère la session et le jeton anti-CSRF."""

    def __init__(self, tc: TestClient):
        self.tc = tc
        self.csrf = None

    def jeton(self):
        r = self.tc.get("/connexion" if self.csrf is None else "/compte")
        m = re.search(r'data-csrf="([^"]+)"', r.text)
        self.csrf = m.group(1) if m else self.csrf
        return self.csrf

    def get(self, url, **kw):
        return self.tc.get(url, **kw)

    def post(self, url, data=None, files=None, csrf=True, **kw):
        data = dict(data or {})
        if csrf:
            data.setdefault("csrf", self.csrf or self.jeton())
        return self.tc.post(url, data=data, files=files, follow_redirects=kw.pop("follow_redirects", False), **kw)

    def connecter(self, identifiant, mdp=MDP):
        self.tc.cookies.clear()
        self.csrf = None
        self.jeton()
        r = self.post("/connexion", {"identifiant": identifiant, "mot_de_passe": mdp})
        assert r.status_code == 303, r.text[:500]
        self.jeton()
        return self


@pytest.fixture(scope="session")
def application():
    with TestClient(app) as tc:
        c = Client(tc)
        c.jeton()
        r = c.post("/installation", {"identifiant": "admin", "nom_affiche": "Admin Test", "mot_de_passe": MDP, "confirmation": MDP})
        assert r.status_code == 303
        from app.db import SessionLocal
        from app.web.auth import creer_utilisateur
        with SessionLocal() as db:
            for ident, role in (("membre1", "membre"), ("membre2", "membre"), ("lecteur", "lecteur"), ("contrib", "contributeur")):
                creer_utilisateur(db, ident, ident.capitalize(), role, MDP)
            db.commit()
        yield tc
    shutil.rmtree(_DOSSIER, ignore_errors=True)


@pytest.fixture
def admin(application):
    return Client(TestClient(app)).connecter("admin")


@pytest.fixture
def membre(application):
    return Client(TestClient(app)).connecter("membre1")


@pytest.fixture
def membre2(application):
    return Client(TestClient(app)).connecter("membre2")


@pytest.fixture
def lecteur(application):
    return Client(TestClient(app)).connecter("lecteur")


def id_redirection(r, prefixe):
    m = re.search(rf"/({prefixe}-\d+)", r.headers["location"])
    assert m, r.headers.get("location")
    return m.group(1)
