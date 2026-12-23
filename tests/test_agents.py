"""Espace Agents IA : catalogue, validation humaine d'une proposition fictive, carnet de questions.

Aucun agent n'existe : la proposition est insérée directement en base, dans ce test uniquement.
"""
import re

from app.db import SessionLocal
from app.models import Enregistrement, Evenement, Proposition
from tests.conftest import id_redirection


def _fiche(c):
    return id_redirection(c.post("/elements/fiche_traitement/nouveau", {"intitule": "Fiche [FICTIVE] agents"}), "ft")


def _proposition(cible, pid, valeur="Finalité [FICTIVE] proposée"):
    with SessionLocal() as db:
        db.add(Proposition(id=pid, agent="Agent [FICTIF] de test", cible_type="fiche_traitement", cible_id=cible,
                           cible_champ="finalites_detail", valeur_proposee={"valeur": valeur},
                           sources=[{"type": "saisie_directe", "ref_id": None, "localisation": "test",
                                     "extrait": "Source [FICTIVE]", "ajoute_le": "2026-01-01T00:00:00"}]))
        db.commit()


def test_page_et_catalogue(membre, lecteur):
    page = membre.get("/agents").text
    assert "Aucun agent n'est développé" in page and "Non développé" in page
    assert "Aucune proposition en attente" in page
    assert lecteur.get("/agents").status_code == 200


def test_accepter_corriger_refuser(membre, lecteur):
    ft = _fiche(membre)
    _proposition(ft, "prop-test-1")
    _proposition(ft, "prop-test-2", "Autre [FICTIVE]")
    _proposition(ft, "prop-test-3", "Encore [FICTIVE]")
    assert "Agent [FICTIF] de test" in membre.get("/agents").text
    assert lecteur.post("/agents/propositions/prop-test-1/decider", {"decision": "accepter"}).status_code == 403
    # refus sans motif impossible
    assert membre.post("/agents/propositions/prop-test-3/decider", {"decision": "refuser"}).status_code == 400
    assert membre.post("/agents/propositions/prop-test-3/decider", {"decision": "refuser", "motif": "hors sujet"}).status_code == 303
    assert membre.post("/agents/propositions/prop-test-1/decider", {"decision": "accepter"}).status_code == 303
    with SessionLocal() as db:
        champ = db.get(Enregistrement, ft).champs["finalites_detail"]
        assert champ["valeur"] == "Finalité [FICTIVE] proposée" and champ["origine"] == "agent_ia"
        assert champ["sources"][0]["extrait"] == "Source [FICTIVE]"
    # déjà traitée
    assert membre.post("/agents/propositions/prop-test-1/decider", {"decision": "accepter"}).status_code == 409
    assert membre.post("/agents/propositions/prop-test-2/decider",
                       {"decision": "modifier", "valeur": "Version corrigée [FICTIVE]"}).status_code == 303
    with SessionLocal() as db:
        champ = db.get(Enregistrement, ft).champs["finalites_detail"]
        assert champ["valeur"] == "Version corrigée [FICTIVE]" and champ["origine"] == "saisie_humaine"
        actions = {e.action for e in db.query(Evenement).filter_by(objet_type="proposition_agent")}
        assert {"proposition_acceptee", "proposition_modifiee", "proposition_refusee"} <= actions
    assert "hors sujet" in membre.get("/agents").text


def test_carnet_de_questions(membre, lecteur):
    assert membre.post("/agents/questions", {"texte": ""}).status_code == 400
    r = membre.post("/agents/questions", {"texte": "Quelles fiches [FICTIVES] n'ont pas de durée ?",
                                          "agent": "Agent registre", "module": "Fiches de traitement"})
    assert r.status_code == 303
    page = membre.get("/agents").text
    assert "Quelles fiches [FICTIVES]" in page
    qid = re.search(r'action="/agents/questions/(qa-\d+)"', page).group(1)
    assert membre.post(f"/agents/questions/{qid}", {"texte": "Quelles fiches [FICTIVES] n'ont pas de durée ?",
                                                   "statut": "retenue"}).status_code == 303
    assert "Quelles fiches" in membre.get("/agents?statut=retenue").text
    assert "Quelles fiches" not in membre.get("/agents?statut=ecartee").text
    js = membre.get("/agents/questions.json").json()["carnet_questions_agents"]
    assert js[0]["statut"] == "Retenue"
    assert lecteur.post("/agents/questions", {"texte": "x"}).status_code == 403
