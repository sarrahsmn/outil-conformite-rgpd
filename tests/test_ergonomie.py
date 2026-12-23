"""Lot 3 : menu par missions, accueil « À traiter », fiches en sections, saisie sur place, liens, assistants."""
import re
from datetime import date, timedelta

from tests.conftest import id_redirection


def test_menu_par_missions(membre, admin):
    page = membre.get("/").text
    for r in ("À traiter", "Registre et documentation", "Demandes et incidents", "Conseil et contrats",
              "Contrôle et sensibilisation", "Pilotage", "Agents IA", "Ressources", "Paramètres"):
        assert r in page
    fiche = membre.get("/elements/fiche_traitement").text
    assert "Assistant de mentions" in fiche  # sous-menu de la rubrique ouverte
    assert "Comptes, modèles, sauvegarde" not in membre.get("/parametres/etablissement").text
    assert "Comptes, modèles, sauvegarde" in admin.get("/parametres/etablissement").text


def test_accueil_a_traiter_demande_proche(membre):
    r = membre.post("/elements/demande/nouveau", {"intitule": "Demande [FICTIVE] urgente", "assistant": "1",
                                                  "v__echeance": (date.today() + timedelta(days=3)).isoformat()})
    dem = id_redirection(r, "dem")
    assert r.headers["location"] == f"/elements/demande/{dem}"
    page = membre.get("/").text
    assert "Demande [FICTIVE] urgente" in page and "échéance dans 3 jour(s)" in page
    # une demande avec date de réponse ne figure plus dans « À traiter »
    page = membre.get(f"/elements/demande/{dem}").text
    rev = re.search(r'name="revision" value="(\d+)"', page).group(1)
    assert membre.post(f"/elements/demande/{dem}/champ/date_reponse",
                       {"revision": rev, "v__date_reponse": date.today().isoformat()}).status_code == 303
    assert "échéance dans 3 jour(s)" not in membre.get("/").text


def test_fiche_en_sections_et_saisie_sur_place(membre, lecteur):
    ft = id_redirection(membre.post("/elements/fiche_traitement/nouveau", {"intitule": "Fiche [FICTIVE] sections"}), "ft")
    page = membre.get(f"/elements/fiche_traitement/{ft}").text
    for s in ("Responsables", "Finalités et base légale", "Conservation et sécurité", "0 sur 16"):
        assert s in page
    assert "À compléter" in page and ">Manquant<" not in page
    rev = re.search(r'name="revision" value="(\d+)"', page).group(1)
    r = membre.post(f"/elements/fiche_traitement/{ft}/champ/finalites_detail",
                    {"revision": rev, "v__finalites_detail": "Gestion [FICTIVE]", "src_ext__finalites_detail": "Entretien [FICTIF]"})
    assert r.status_code == 303 and r.headers["location"].endswith("#champ-finalites_detail")
    page = membre.get(f"/elements/fiche_traitement/{ft}").text
    assert "Gestion [FICTIVE]" in page and "Entretien [FICTIF]" in page and "1 sur 16" in page
    # révision périmée refusée, champ inconnu refusé, lecteur refusé
    assert membre.post(f"/elements/fiche_traitement/{ft}/champ/finalites_detail", {"revision": rev, "v__finalites_detail": "x"}).status_code == 409
    rev2 = re.search(r'name="revision" value="(\d+)"', page).group(1)
    assert membre.post(f"/elements/fiche_traitement/{ft}/champ/inexistant", {"revision": rev2}).status_code == 404
    assert lecteur.post(f"/elements/fiche_traitement/{ft}/champ/finalites_detail", {"revision": rev2}).status_code == 403


def test_liens_par_recherche(membre):
    ft = id_redirection(membre.post("/elements/fiche_traitement/nouveau", {"intitule": "Fiche Zébulon [FICTIVE]"}), "ft")
    av = id_redirection(membre.post("/elements/avis/nouveau", {"intitule": "Avis [FICTIF] liens"}), "avis")
    sugg = membre.get("/liens/suggestions?q=Zébulon").json()
    assert any(s["valeur"] == f"Fiche Zébulon [FICTIVE] ({ft})" for s in sugg)
    r = membre.post("/liens/ajouter", {"a_type": "avis", "a_id": av, "b": f"Fiche Zébulon [FICTIVE] ({ft})", "retour": f"/elements/avis/{av}"})
    assert r.status_code == 303
    assert "Fiche Zébulon [FICTIVE]" in membre.get(f"/elements/avis/{av}").text


def test_assistant_violation(membre):
    page = membre.get("/elements/violation/nouveau").text
    assert "data-assistant" in page and "Constat" in page and "Décisions" in page
    r = membre.post("/elements/violation/nouveau", {"intitule": "Violation [FICTIVE] assistant", "assistant": "1",
                                                    "v__faits": "Perte [FICTIVE] d'une clé USB"})
    vio = id_redirection(r, "vio")
    page = membre.get(f"/elements/violation/{vio}").text
    assert "Perte [FICTIVE] d&#39;une clé USB" in page or "Perte [FICTIVE] d'une clé USB" in page
    assert "Violation [FICTIVE] assistant" in membre.get("/").text  # violation en cours sur l'accueil
