"""Toutes les pages principales s'affichent, pour chaque rôle."""
import pytest

from app.core.types import TYPES

PAGES = ["/", "/recherche?q=test", "/documentation", "/contrats", "/audits", "/generateur", "/documents", "/documents/nouveau",
         "/referentiels", "/referentiels/categories_donnees", "/referentiels/services", "/taches", "/projets", "/projets/nouveau",
         "/taches/nouvelle", "/rapports", "/rapports/nouveau", "/rapports/activites", "/dossiers", "/revue", "/compte",
         "/api/types", "/api/referentiels/bases_legales", "/api/modeles/fiche_traitement", "/api/openapi.json"] + \
        [f"/elements/{c}" for c in TYPES] + [f"/elements/{c}/nouveau" for c in TYPES]
PAGES_ADMIN = ["/admin", "/admin/journal", "/admin/modeles/mod-fiche_traitement", "/admin/sauvegarde.json", "/referentiels/export.json"]
LECTURE_INTERDITE = {"/documents/nouveau", "/projets/nouveau", "/taches/nouvelle", "/rapports/nouveau"} | {f"/elements/{c}/nouveau" for c in TYPES}


@pytest.mark.parametrize("url", PAGES + PAGES_ADMIN)
def test_pages_admin(admin, url):
    r = admin.get(url)
    assert r.status_code == 200, (url, r.text[:300])


@pytest.mark.parametrize("url", PAGES)
def test_pages_lecteur(lecteur, url):
    r = lecteur.get(url)
    assert r.status_code == (403 if url in LECTURE_INTERDITE else 200), url


def test_modele_de_champs_modifiable(admin):
    r = admin.post("/admin/modeles/mod-questionnaire", {"nb_lignes": "2", "l0__cle": "objet", "l0__libelle": "Objet du questionnaire",
                                                         "l0__type": "texte_long", "l1__libelle": "Public visé", "l1__type": "liste",
                                                         "l1__options": "Étudiants; Personnel"})
    assert r.status_code == 303
    from app.db import SessionLocal
    from app.models import ModeleChamps
    with SessionLocal() as db:
        m = db.get(ModeleChamps, "mod-questionnaire")
        assert m.version == 2 and m.champs[1]["options"] == ["Étudiants", "Personnel"] and m.etat == "brouillon_a_valider"


def test_referentiel_ajout_et_validation(admin, membre):
    r = membre.post("/referentiels/services/entrees", {"libelle": "Service fictif", "attr__responsable": "Personne fictive"})
    assert r.status_code == 303
    eid = r.headers["location"].split("#")[1]
    assert membre.post(f"/referentiels/entrees/{eid}/valider").status_code == 403
    assert admin.post(f"/referentiels/entrees/{eid}/valider").status_code == 303
    assert admin.post(f"/referentiels/entrees/{eid}/archiver").status_code == 303
    assert "Service fictif" not in membre.get("/referentiels/services").text


def test_gestion_des_comptes(admin):
    r = admin.post("/admin/utilisateurs", {"identifiant": "nouveau", "nom_affiche": "Nouveau", "role": "lecteur"})
    assert r.status_code == 200 and "Mot de passe provisoire" in r.text
    assert "mdp" not in str(admin.tc.cookies)
