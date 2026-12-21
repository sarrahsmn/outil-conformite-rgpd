"""Règles de qualité des données : absence, non applicable, provenance."""
from app.core import champs as ch
from tests.conftest import id_redirection


def test_champ_vide_est_manquant():
    assert ch.normaliser(None)["statut"] == "manquant"
    assert ch.normaliser({"valeur": "  "})["statut"] == "manquant"
    assert ch.normaliser({"valeur": []})["statut"] == "manquant"


def test_renseigne_exige_une_valeur():
    assert ch.normaliser({"valeur": "x", "statut": "manquant"})["statut"] == "renseigne"
    assert ch.normaliser({"valeur": None, "statut": "renseigne"})["statut"] == "manquant"


def test_non_applicable_exige_justification():
    assert ch.normaliser({"statut": "non_applicable"})["statut"] == "manquant"
    c = ch.normaliser({"statut": "non_applicable", "justification": "Pas de transfert", "valeur": "ignoré"})
    assert c["statut"] == "non_applicable" and c["valeur"] is None


def test_affichage_non_renseigne():
    assert ch.valeur_affichee(None, {"type": "texte_long"}) == "Non renseigné"


def test_creation_ne_remplit_aucun_champ(membre):
    fid = id_redirection(membre.post("/elements/fiche_traitement/nouveau", {"intitule": "Fiche vide"}), "ft")
    from app.db import SessionLocal
    from app.models import Enregistrement
    with SessionLocal() as db:
        o = db.get(Enregistrement, fid)
        assert o.champs and all(c["statut"] == "manquant" and c["valeur"] is None for c in o.champs.values())


def test_saisie_avec_source_et_non_applicable(membre):
    fid = id_redirection(membre.post("/elements/fiche_traitement/nouveau", {"intitule": "Fiche sourcée"}), "ft")
    from app.db import SessionLocal
    from app.core import enregistrements as en
    with SessionLocal() as db:
        defs = en.definitions(db, "fiche_traitement")
    cle1, cle2 = defs[0]["cle"], defs[1]["cle"]
    r = membre.post(f"/elements/fiche_traitement/{fid}/modifier", {
        "intitule": "Fiche sourcée", "revision": "1", f"v__{cle1}": "Valeur fictive",
        f"src_ext__{cle1}": "Entretien fictif", f"src_loc__{cle1}": "p. 2", f"na__{cle2}": "1"})
    assert r.status_code == 400  # non applicable sans justification refusé
    r = membre.post(f"/elements/fiche_traitement/{fid}/modifier", {
        "intitule": "Fiche sourcée", "revision": "1", f"v__{cle1}": "Valeur fictive",
        f"src_ext__{cle1}": "Entretien fictif", f"src_loc__{cle1}": "p. 2", f"na__{cle2}": "1", f"just__{cle2}": "Sans objet (test)"})
    assert r.status_code == 303
    with SessionLocal() as db:
        from app.models import Enregistrement
        o = db.get(Enregistrement, fid)
        assert o.champs[cle1]["statut"] == "renseigne"
        assert o.champs[cle1]["sources"][0]["extrait"] == "Entretien fictif"
        assert o.champs[cle2]["statut"] == "non_applicable"
    page = membre.get(f"/elements/fiche_traitement/{fid}").text
    assert "Entretien fictif" in page and "Non applicable" in page
