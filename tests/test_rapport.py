"""Rapport d'activité du DPO : consolidation sans double comptage, confidentialité, figeage, exports."""
import json
from datetime import date

from tests.conftest import id_redirection

AUJ = date.today().isoformat()
DEBUT = f"{date.today().year}-01-01"


def _rapport(client, intitule="Rapport test"):
    return id_redirection(client.post("/rapports/nouveau", {"intitule": intitule, "debut": DEBUT, "fin": AUJ}), "rap")


def _contenu(client, rid):
    return json.loads(client.get(f"/rapports/{rid}/export/json").content)


def test_consolidation_sans_double_comptage(membre):
    aid = id_redirection(membre.post("/elements/avis/nouveau", {"intitule": "Avis consolidé"}), "avis")
    for i in range(3):
        membre.post(f"/elements/avis/{aid}/modifier", {"intitule": f"Avis consolidé {i}", "revision": str(i + 1)})
    # activité manuelle rattachée à l'avis : complète l'activité, n'est pas recomptée
    membre.post("/rapports/activites", {"date": AUJ, "libelle": "Réunion sur l'avis", "categorie": "avis", "objet": aid})
    membre.post("/rapports/activites", {"date": AUJ, "libelle": "Intervention fictive", "categorie": "sensibilisation"})
    rid = _rapport(membre)
    membre.post(f"/rapports/{rid}/modifier", {"intitule": "Rapport test", "debut": DEBUT, "fin": AUJ, "niveau": "detaille", "revision": "1",
                                              "nb_lignes": "2", "l0__titre": "Avis", "l0__bloc": "activites", "l0__categorie": "avis",
                                              "l1__titre": "Manuelles", "l1__bloc": "manuelles"})
    c = _contenu(membre, rid)
    avis = [a for s in c["sections"] if s["bloc"] == "activites" for a in s["activites"] if a["id"] == aid]
    assert len(avis) == 1
    assert avis[0]["complements"][0]["libelle"] == "Réunion sur l'avis"
    manuelles = [a for s in c["sections"] if s["bloc"] == "manuelles" for a in s["activites"]]
    assert [a["titre"] for a in manuelles] == ["Intervention fictive"]


def test_confidentiel_masque_et_vue_agregee(membre):
    membre.post("/elements/demande/nouveau", {"intitule": "Demande de M. Fictif"})
    rid = _rapport(membre, "Rapport confidentialité")
    membre.post(f"/rapports/{rid}/modifier", {"intitule": "Rapport confidentialité", "debut": DEBUT, "fin": AUJ, "niveau": "detaille",
                                              "revision": "1", "nb_lignes": "1", "l0__titre": "Droits", "l0__bloc": "activites", "l0__categorie": "demandes"})
    texte = membre.get(f"/rapports/{rid}/export/json").text
    assert "M. Fictif" not in texte and "(confidentiel)" in texte
    membre.post(f"/rapports/{rid}/modifier", {"intitule": "Rapport confidentialité", "debut": DEBUT, "fin": AUJ, "niveau": "agrege",
                                              "revision": "2", "nb_lignes": "1", "l0__titre": "Droits", "l0__bloc": "activites", "l0__categorie": "demandes"})
    c = _contenu(membre, rid)
    sec = c["sections"][0]
    assert sec["activites"] == [] and sec["agregat"]


def test_exclusion_d_une_activite(membre):
    aid = id_redirection(membre.post("/elements/avis/nouveau", {"intitule": "Avis à exclure"}), "avis")
    rid = _rapport(membre, "Rapport exclusion")
    membre.post(f"/rapports/{rid}/modifier", {"intitule": "Rapport exclusion", "debut": DEBUT, "fin": AUJ, "niveau": "detaille", "revision": "1",
                                              "nb_lignes": "1", "l0__titre": "Avis", "l0__bloc": "activites", "l0__categorie": "avis",
                                              "activites_affichees": [f"avis:{aid}"], "activites_incluses": []})
    assert aid not in membre.get(f"/rapports/{rid}/export/json").text


def test_validation_fige_le_rapport(membre):
    rid = _rapport(membre, "Rapport figé")
    avant = _contenu(membre, rid)
    assert membre.post(f"/rapports/{rid}/valider", {"archiver_ged": "1"}).status_code == 303
    fige = _contenu(membre, rid)
    id_redirection(membre.post("/elements/avis/nouveau", {"intitule": "Avis postérieur"}), "avis")
    assert _contenu(membre, rid) == fige
    assert fige["nb_activites"] == avant["nb_activites"] and fige["etat"] == "valide"
    assert membre.get(f"/rapports/{rid}/modifier").status_code == 409
    from app.db import SessionLocal
    from app.models import RapportActivite
    with SessionLocal() as db:
        doc = db.get(RapportActivite, rid).document_id
    assert doc and membre.get(f"/documents/{doc}").status_code == 200


def test_exports_et_indicateurs(membre):
    rid = _rapport(membre, "Rapport exports")
    for fmt, debut in (("pdf", b"%PDF"), ("docx", b"PK"), ("xlsx", b"PK"), ("json", b"{")):
        r = membre.get(f"/rapports/{rid}/export/{fmt}")
        assert r.status_code == 200 and r.content.startswith(debut), fmt
    c = _contenu(membre, rid)
    for i in c["indicateurs"]:
        assert i["formule"]
        assert i["calculable"] == (i["valeur"] is not None)
    assert membre.get(f"/rapports/{rid}").status_code == 200
    assert membre.get(f"/rapports/{rid}/modifier").status_code == 200


def test_reprise_du_plan(membre):
    rid = _rapport(membre, "Rapport modèle")
    membre.post(f"/rapports/{rid}/modifier", {"intitule": "Rapport modèle", "debut": DEBUT, "fin": AUJ, "revision": "1", "nb_lignes": "1",
                                              "l0__titre": "Section personnalisée", "l0__texte": "Texte à ne pas reprendre", "l0__bloc": "aucun"})
    r2 = id_redirection(membre.post("/rapports/nouveau", {"intitule": "Suivant", "debut": DEBUT, "fin": AUJ, "reprendre_plan": rid}), "rap")
    c = _contenu(membre, r2)
    assert c["sections"][0]["titre"] == "Section personnalisée" and c["sections"][0]["texte"] == ""
