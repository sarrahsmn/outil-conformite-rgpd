"""Sécurité : authentification, CSRF, rôles, confidentialité, en-têtes, fichiers."""
import pytest
from fastapi import HTTPException

from tests.conftest import id_redirection


def test_redirection_si_non_connecte(application):
    from fastapi.testclient import TestClient
    from app.main import app
    c = TestClient(app)
    r = c.get("/", follow_redirects=False)
    assert r.status_code == 303 and r.headers["location"] == "/connexion"
    assert c.get("/api/types").status_code == 401


def test_installation_impossible_apres_premier_compte(admin):
    r = admin.post("/installation", {"identifiant": "pirate", "nom_affiche": "x", "mot_de_passe": "a" * 12, "confirmation": "a" * 12})
    assert r.status_code == 303 and r.headers["location"] == "/connexion"


def test_connexion_refusee_et_journalisee(application, admin):
    from fastapi.testclient import TestClient
    from app.main import app
    from tests.conftest import Client
    c = Client(TestClient(app))
    c.jeton()
    r = c.post("/connexion", {"identifiant": "admin", "mot_de_passe": "mauvais"})
    assert r.status_code == 401
    assert "connexion refusee" in admin.get("/admin/journal?action=connexion_refusee").text


def test_csrf_obligatoire(membre):
    r = membre.post("/elements/avis/nouveau", {"intitule": "Sans jeton"}, csrf=False)
    assert r.status_code == 403
    r = membre.post("/elements/avis/nouveau", {"intitule": "Mauvais jeton", "csrf": "faux"})
    assert r.status_code == 403


def test_entetes_de_securite(membre):
    r = membre.get("/")
    assert "default-src 'self'" in r.headers["content-security-policy"]
    assert r.headers["x-frame-options"] == "DENY"
    assert r.headers["x-content-type-options"] == "nosniff"
    assert "cdn" not in r.text.lower()


def test_lecteur_ne_peut_pas_ecrire(lecteur):
    assert lecteur.post("/elements/avis/nouveau", {"intitule": "Interdit"}).status_code == 403
    assert lecteur.post("/taches/nouvelle", {"intitule": "Interdit"}).status_code == 403
    assert lecteur.get("/admin").status_code == 403


def test_element_confidentiel_invisible(membre, membre2):
    r = membre.post("/elements/demande/nouveau", {"intitule": "Demande secrète zorglub"})
    did = id_redirection(r, "dem")
    assert membre.get(f"/elements/demande/{did}").status_code == 200
    assert membre2.get(f"/elements/demande/{did}").status_code == 404
    assert did not in membre2.get("/elements/demande").text
    assert did not in membre2.get("/recherche?q=zorglub").text
    assert membre2.get(f"/api/elements/demande/{did}").status_code == 404
    assert did in membre.get("/recherche?q=zorglub").text


def test_modification_simultanee_detectee(membre):
    did = id_redirection(membre.post("/elements/avis/nouveau", {"intitule": "Avis concurrent"}), "avis")
    assert membre.post(f"/elements/avis/{did}/modifier", {"intitule": "A", "revision": "1"}).status_code == 303
    r = membre.post(f"/elements/avis/{did}/modifier", {"intitule": "B", "revision": "1"})
    assert r.status_code == 409


def test_chemin_de_fichier_protege():
    from app.core.fichiers import chemin_stocke
    for nom in ("../secret_key", "..%2Fsecret", "/etc/passwd", "abc.pdf"):
        with pytest.raises(HTTPException):
            chemin_stocke(nom)


def test_controle_des_fichiers():
    from app.core.fichiers import controler
    with pytest.raises(HTTPException):
        controler("script.exe", b"MZ...")
    with pytest.raises(HTTPException):
        controler("faux.pdf", b"ceci n'est pas un pdf")
    with pytest.raises(HTTPException):
        controler("vide.txt", b"")
    assert controler("note.txt", "Texte accentué".encode())[0] == ".txt"


def test_mot_de_passe_hache(application):
    from app.db import SessionLocal
    from app.models import Utilisateur
    with SessionLocal() as db:
        u = db.query(Utilisateur).filter_by(identifiant="admin").first()
        assert u.mot_de_passe.startswith("$argon2")


def test_connexion_automatique_reservee_au_mode_demo_local(monkeypatch):
    """APP_CONNEXION_AUTO n'a d'effet qu'en environnement demo, sur 127.0.0.1."""
    from app import config
    for env, hote, attendu in (("demo", "127.0.0.1", True), ("dev", "127.0.0.1", False), ("prod", "127.0.0.1", False),
                               ("test", "127.0.0.1", False), ("demo", "0.0.0.0", False)):
        monkeypatch.setenv("APP_ENV", env)
        monkeypatch.setenv("APP_HOST", hote)
        monkeypatch.setenv("APP_CONNEXION_AUTO", "1")
        assert config.charger_parametres().connexion_auto is attendu, (env, hote)
    monkeypatch.setenv("APP_ENV", "demo")
    monkeypatch.setenv("APP_HOST", "127.0.0.1")
    monkeypatch.delenv("APP_CONNEXION_AUTO")
    assert config.charger_parametres().connexion_auto is False


def test_connexion_automatique_refusee_hors_du_poste_local(application, monkeypatch):
    """Même activée en mode démo, la connexion automatique est refusée à une requête qui ne vient pas de 127.0.0.1."""
    import dataclasses

    from fastapi.testclient import TestClient

    from app.main import app
    from app.web import auth
    monkeypatch.setattr(auth, "parametres", dataclasses.replace(auth.parametres, env="demo", connexion_auto=True))
    r = TestClient(app).get("/connexion", follow_redirects=False)  # client « testclient », pas 127.0.0.1
    assert r.status_code == 200 and "mot_de_passe" in r.text
    r = TestClient(app, client=("127.0.0.1", 50000)).get("/connexion", follow_redirects=False)
    assert r.status_code == 200  # aucun compte « demo » dans la base de test : pas de connexion
