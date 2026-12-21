"""Audits, dossiers de contrôle et mode revue."""
import io
import json
import zipfile

from tests.conftest import id_redirection


def test_campagne_d_audit(membre):
    qid = id_redirection(membre.post("/elements/questionnaire/nouveau", {"intitule": "Questionnaire fictif"}), "qst")
    membre.post(f"/elements/questionnaire/{qid}/modifier", {"intitule": "Questionnaire fictif", "revision": "1", "nb_lignes": "2",
                                                            "l0__rubrique": "Général", "l0__libelle": "Question 1 ?", "l0__type_reponse": "texte_court",
                                                            "l1__libelle": "Question 2 ?", "l1__type_reponse": "booleen"})
    cid = id_redirection(membre.post("/elements/campagne_audit/nouveau", {"intitule": "Campagne fictive"}), "caud")
    assert membre.post(f"/audits/campagnes/{cid}/reponses/nouvelle", {"service_libre": "Service A"}).status_code == 400  # pas de questionnaire
    membre.post(f"/elements/campagne_audit/{cid}/modifier", {"intitule": "Campagne fictive", "revision": "1", "v__questionnaire": qid})
    rid = id_redirection(membre.post(f"/audits/campagnes/{cid}/reponses/nouvelle", {"service_libre": "Service A"}), "rep")
    from app.db import SessionLocal
    from app.models import Enregistrement
    with SessionLocal() as db:
        lignes = db.get(Enregistrement, qid).extra["lignes"]
    q1 = lignes[0]["id"]
    assert membre.post(f"/audits/reponses/{rid}", {f"r__{q1}": "Réponse fictive", f"src__{q1}": "Échange fictif"}).status_code == 303
    page = membre.get(f"/audits/campagnes/{cid}/rapport").text
    assert "Réponse fictive" in page and "Non répondu" in page
    for fmt in ("pdf", "docx", "xlsx", "json"):
        assert membre.get(f"/audits/campagnes/{cid}/rapport/{fmt}").status_code == 200


def test_dossier_de_controle(membre):
    fid = id_redirection(membre.post("/elements/fiche_traitement/nouveau", {"intitule": "Fiche du dossier"}), "ft")
    did = id_redirection(membre.post("/documents/nouveau", {"titre": "Pièce"}, files={"fichier": ("piece.txt", io.BytesIO(b"piece"), "text/plain")}), "doc")
    dos = id_redirection(membre.post("/dossiers/nouveau", {"intitule": "Dossier fictif"}), "dos")
    assert membre.post(f"/dossiers/{dos}/elements", {"ids": f"{fid} {did}"}).status_code == 303
    assert membre.post(f"/dossiers/{dos}/elements", {"ids": "tch-0001"}).status_code == 400
    r = membre.get(f"/dossiers/{dos}/zip")
    z = zipfile.ZipFile(io.BytesIO(r.content))
    noms = z.namelist()
    assert "00_sommaire.pdf" in noms and any(n.endswith(f"{fid}.pdf") for n in noms) and any("piece.txt" in n for n in noms)
    manifeste = json.loads(z.read("manifeste.json"))
    assert len(manifeste["contenu"]) == 2


def test_mode_revue(membre):
    r = membre.tc.post("/revue/observations", data={"csrf": membre.csrf, "page": "/taches?vue=kanban", "module": "projet",
                                                    "element": "Kanban › colonne À faire", "type": "suggestion", "texte": "Observation fictive"},
                       headers={"X-Requested-With": "fetch"})
    assert r.status_code == 200 and r.json()["ok"]
    page = membre.get("/revue?module=projet").text
    assert "Observation fictive" in page and "Kanban" in page
    assert "revue-ouvrir" in membre.get("/").text
    for fmt in ("xlsx", "pdf", "json"):
        assert membre.get(f"/revue/export/{fmt}").status_code == 200
    assert membre.post("/revue/observations", {"page": "https://externe", "texte": "x"}).status_code == 400


def test_mode_revue_desactivable_et_jamais_en_production(monkeypatch):
    import dataclasses
    from app.web import commun
    monkeypatch.setenv("MODE_REVUE", "1")
    assert commun.revue_active() is True
    monkeypatch.setattr(commun, "parametres", dataclasses.replace(commun.parametres, env="prod"))
    assert commun.revue_active() is False
    monkeypatch.undo()
    monkeypatch.setenv("MODE_REVUE", "0")
    assert commun.revue_active() is False
