"""Gestion de projet : tâches, projets, vues, Kanban, Gantt, droits du contributeur."""
import re

from tests.conftest import Client, id_redirection


def test_projet_et_taches(membre):
    pid = id_redirection(membre.post("/projets/nouveau", {"intitule": "Projet fictif", "date_debut": "2026-01-01", "date_fin": "2026-12-31",
                                                         "jalon_date": "2026-06-01", "jalon_libelle": "Mi-parcours"}), "prj")
    t1 = id_redirection(membre.post("/taches/nouvelle", {"intitule": "Tâche A", "description": "", "projet_id": pid, "date_debut": "2026-02-01",
                                                         "echeance": "2026-02-10", "temps_estime_h": "4", "check_libelle": ["Étape 1", "Étape 2"], "check_fait": ["0"]}), "tch")
    t2 = id_redirection(membre.post("/taches/nouvelle", {"intitule": "Tâche B", "description": "", "projet_id": pid, "date_debut": "2026-02-11",
                                                         "echeance": "2026-02-20", "dependances": [t1]}), "tch")
    for vue in ("tableau", "kanban", "calendrier", "gantt", "charge"):
        r = membre.get(f"/taches?vue={vue}&projet={pid}")
        assert r.status_code == 200, vue
    assert t2 in membre.get(f"/taches?vue=gantt&projet={pid}").text
    assert "Tâche A" in membre.get(f"/projets/{pid}").text
    # Kanban : changement de statut
    from app.db import SessionLocal
    from app.core.services import entrees
    with SessionLocal() as db:
        termine = [e.id for e in entrees(db, "statuts_tache") if e.attributs.get("nature") == "termine"][0]
    r = membre.tc.post(f"/taches/{t1}/statut", data={"statut_id": termine}, headers={"X-CSRF-Token": membre.csrf})
    assert r.status_code == 200 and r.json()["ok"]
    r = membre.tc.post(f"/taches/{t1}/dates", data={"debut": "2026-02-02", "fin": "2026-02-01"}, headers={"X-CSRF-Token": membre.csrf})
    assert r.status_code == 400


def test_dates_incoherentes_refusees(membre):
    r = membre.post("/taches/nouvelle", {"intitule": "Incohérente", "description": "", "date_debut": "2026-03-10", "echeance": "2026-03-01"})
    assert r.status_code == 400


def test_tache_liee_depuis_un_element(membre):
    aid = id_redirection(membre.post("/elements/avis/nouveau", {"intitule": "Avis avec tâche"}), "avis")
    r = membre.post("/taches/nouvelle", {"intitule": "Rédiger l'avis", "lier_type": "avis", "lier_id": aid, "retour": f"/elements/avis/{aid}"})
    assert r.status_code == 303
    assert "Rédiger l" in membre.get(f"/elements/avis/{aid}").text


def test_contributeur_modifie_seulement_ses_taches(membre, application):
    from fastapi.testclient import TestClient
    from app.main import app
    contrib = Client(TestClient(app)).connecter("contrib")
    from app.db import SessionLocal
    from app.models import Utilisateur
    with SessionLocal() as db:
        cid = db.query(Utilisateur).filter_by(identifiant="contrib").one().id
    a_lui = id_redirection(membre.post("/taches/nouvelle", {"intitule": "Pour contrib", "description": "", "responsable_id": cid}), "tch")
    autre = id_redirection(membre.post("/taches/nouvelle", {"intitule": "Pas pour contrib"}), "tch")
    assert contrib.post(f"/taches/{a_lui}/modifier", {"intitule": "Modifiée par contrib", "description": "", "responsable_id": cid}).status_code == 303
    assert contrib.post(f"/taches/{autre}/modifier", {"intitule": "Non"}).status_code == 403
    assert contrib.post("/taches/nouvelle", {"intitule": "Création"}).status_code == 403


def test_indicateurs_tableau_de_bord(membre):
    page = membre.get("/").text
    assert "Mode de calcul" in page
    assert re.search(r"Tâches en retard", page)
