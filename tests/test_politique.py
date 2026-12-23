"""Politique de confidentialité : signalement « à revoir », tâche de mise à jour, construction depuis le registre."""
import re

from tests.conftest import id_redirection

BANNIERE = "<strong>Politique à revoir</strong>"


def _creer(c, type_, intitule):
    prefixes = {"fiche_traitement": "ft", "politique": "pol", "contrat": "ctr"}
    return id_redirection(c.post(f"/elements/{type_}/nouveau", {"intitule": intitule}), prefixes[type_])


def _modifier(c, type_, id_, champs):
    page = c.get(f"/elements/{type_}/{id_}/modifier").text
    rev = re.search(r'name="revision" value="(\d+)"', page).group(1)
    intitule = re.search(r'name="intitule"[^>]*value="([^"]*)"', page).group(1)
    r = c.post(f"/elements/{type_}/{id_}/modifier", {"intitule": intitule, "revision": rev, **champs})
    assert r.status_code == 303, r.text


def test_signalement_tache_et_revue(membre):
    pol = _creer(membre, "politique", "Politique [FICTIVE] site web")
    ft = _creer(membre, "fiche_traitement", "Fiche [FICTIVE] newsletter")
    page = membre.get(f"/elements/politique/{pol}").text
    assert BANNIERE in page and "Fiche de traitement créée" in page
    assert "Mettre à jour la politique de confidentialité" in page
    # une deuxième modification ne crée pas une deuxième tâche
    _modifier(membre, "politique", pol, {"v__traitements": ft})
    _modifier(membre, "fiche_traitement", ft, {"v__finalites_detail": "Envoi [FICTIF] d'actualités"})
    page = membre.get(f"/elements/politique/{pol}").text
    assert "Fiche de traitement modifiée" in page
    assert page.count("Mettre à jour la politique de confidentialité") == 1
    assert membre.post(f"/politiques/{pol}/revue", {}).status_code == 303
    assert BANNIERE not in membre.get(f"/elements/politique/{pol}").text


def test_contrat_lie_signale_et_validation_efface(membre):
    pol = _creer(membre, "politique", "Politique [FICTIVE] RH")
    ft = _creer(membre, "fiche_traitement", "Fiche [FICTIVE] paie")
    _modifier(membre, "politique", pol, {"v__traitements": ft})
    membre.post(f"/politiques/{pol}/revue", {})
    ct = _creer(membre, "contrat", "Contrat [FICTIF] prestataire paie")
    assert BANNIERE not in membre.get(f"/elements/politique/{pol}").text  # contrat vide : aucun lien
    _modifier(membre, "contrat", ct, {"v__traitements": ft})
    assert "Contrat modifié" in membre.get(f"/elements/politique/{pol}").text
    membre.post(f"/elements/politique/{pol}/valider", {"commentaire": "relu"})
    assert BANNIERE not in membre.get(f"/elements/politique/{pol}").text


def test_construire_depuis_le_registre(membre, lecteur):
    membre.post("/parametres/etablissement", {"responsable": "Établissement [FICTIF]", "dpo": "dpo@exemple.invalid",
                                              "modalites_droits": "", "autorite": ""})
    pol = _creer(membre, "politique", "Politique [FICTIVE] candidats")
    ft = _creer(membre, "fiche_traitement", "Fiche [FICTIVE] candidatures")
    _modifier(membre, "fiche_traitement", ft, {"v__finalites_detail": "Étude [FICTIVE] des candidatures"})
    _modifier(membre, "politique", pol, {"v__traitements": ft})
    apercu = membre.get(f"/politiques/{pol}/construire").text
    assert "Étude [FICTIVE] des candidatures" in apercu and "Établissement [FICTIF]" in apercu
    assert "[À compléter : modalités d&#39;exercice des droits]" in apercu or "[À compléter : modalités d'exercice des droits]" in apercu
    assert lecteur.get(f"/politiques/{pol}/construire").status_code == 403
    rev = re.search(r'name="revision" value="(\d+)"', apercu).group(1)
    assert membre.post(f"/politiques/{pol}/construire", {"revision": rev}).status_code == 303
    js = membre.get(f"/elements/politique/{pol}/export/json").json()
    texte = js["champs"]["texte"]
    assert "Étude [FICTIVE] des candidatures" in texte["valeur"] and texte["origine"] == "generateur_regles"
    assert any(s["type"] == "element" and s["ref_id"] == ft for s in texte["sources"])
