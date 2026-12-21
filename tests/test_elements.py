"""Éléments métier : création, saisie, versions, exports, registres, liens."""
import json

import pytest

from app.core.types import TYPES
from tests.conftest import id_redirection

MIMES = {"pdf": b"%PDF", "docx": b"PK", "xlsx": b"PK", "json": b"{"}


@pytest.mark.parametrize("code", list(TYPES))
def test_cycle_de_vie_par_type(membre, code):
    t = TYPES[code]
    r = membre.post(f"/elements/{code}/nouveau", {"intitule": f"Essai {t.libelle}"})
    assert r.status_code == 303
    oid = id_redirection(r, t.prefixe)
    assert membre.get(f"/elements/{code}/{oid}/modifier").status_code == 200
    data = {"intitule": f"Essai {t.libelle} modifié", "revision": "1"}
    if t.lignes:
        data["nb_lignes"] = "1"
        for c in t.lignes:
            if c.type not in ("lien_clause", "booleen", "liste"):
                data[f"l0__{c.cle}"] = "Ligne fictive"
    assert membre.post(f"/elements/{code}/{oid}/modifier", data).status_code == 303
    page = membre.get(f"/elements/{code}/{oid}")
    assert page.status_code == 200 and "modifié" in page.text
    assert membre.post(f"/elements/{code}/{oid}/valider", {"commentaire": "v1"}).status_code == 303
    for fmt in t.exports:
        r = membre.get(f"/elements/{code}/{oid}/export/{fmt}")
        assert r.status_code == 200, (fmt, r.text[:200])
        assert r.content.startswith(MIMES[fmt])
    if t.lignes:
        from app.db import SessionLocal
        from app.models import Enregistrement
        with SessionLocal() as db:
            assert len(db.get(Enregistrement, oid).extra["lignes"]) == 1
    assert membre.get(f"/elements/{code}").status_code == 200


def test_versions_figees(membre):
    oid = id_redirection(membre.post("/elements/politique/nouveau", {"intitule": "Politique V1"}), "pol")
    membre.post(f"/elements/politique/{oid}/valider", {})
    membre.post(f"/elements/politique/{oid}/modifier", {"intitule": "Politique V2", "revision": "2"})
    from app.db import SessionLocal
    from app.models import Enregistrement, VersionEnregistrement
    with SessionLocal() as db:
        o = db.get(Enregistrement, oid)
        assert o.version == 2 and o.etat_validation == "brouillon"
        v1 = db.query(VersionEnregistrement).filter_by(enregistrement_id=oid, numero=1).one()
        assert v1.instantane["intitule"] == "Politique V1"
    r = membre.get(f"/elements/politique/{oid}/versions/1")
    assert r.status_code == 200 and "diff-change" in r.text
    r = membre.get(f"/elements/politique/{oid}/export/json?version=1")
    assert json.loads(r.content)["intitule"] == "Politique V1"


def test_export_non_pris_en_charge(membre):
    oid = id_redirection(membre.post("/elements/avis/nouveau", {"intitule": "Avis xlsx"}), "avis")
    assert membre.get(f"/elements/avis/{oid}/export/xlsx").status_code == 400


@pytest.mark.parametrize("code", [c for c, t in TYPES.items() if t.registre])
def test_registres(membre, code):
    assert membre.get(f"/elements/{code}/registre").status_code == 200
    for fmt in TYPES[code].registre:
        r = membre.get(f"/elements/{code}/registre/{fmt}")
        assert r.status_code == 200 and r.content.startswith(MIMES[fmt])


def test_liens_bidirectionnels(membre):
    a = id_redirection(membre.post("/elements/fiche_traitement/nouveau", {"intitule": "Traitement lié"}), "ft")
    b = id_redirection(membre.post("/elements/aipd/nouveau", {"intitule": "AIPD liée"}), "aipd")
    r = membre.post("/liens/ajouter", {"a_type": "aipd", "a_id": b, "b": a, "retour": f"/elements/aipd/{b}"})
    assert r.status_code == 303
    assert "Traitement lié" in membre.get(f"/elements/aipd/{b}").text
    assert "AIPD liée" in membre.get(f"/elements/fiche_traitement/{a}").text
    membre.post("/liens/ajouter", {"a_type": "fiche_traitement", "a_id": a, "b": b})
    from app.db import SessionLocal
    from app.models import Lien
    with SessionLocal() as db:
        assert db.query(Lien).filter(((Lien.source_id == a) & (Lien.cible_id == b)) | ((Lien.source_id == b) & (Lien.cible_id == a))).count() == 1


def test_enfant_rattache_au_parent(membre):
    ctr = id_redirection(membre.post("/elements/contrat/nouveau", {"intitule": "Contrat fictif"}), "ctr")
    anc = id_redirection(membre.post("/elements/analyse_contrat/nouveau", {"intitule": "Analyse fictive", "parent_id": ctr}), "anc")
    assert "Analyse fictive" in membre.get(f"/elements/contrat/{ctr}").text
    assert membre.post("/elements/analyse_contrat/nouveau", {"intitule": "x", "parent_id": anc}).status_code == 400


def test_archivage_et_restauration(membre, admin):
    oid = id_redirection(membre.post("/elements/mention/nouveau", {"intitule": "Mention archivée"}), "men")
    membre.post(f"/elements/mention/{oid}/archiver")
    assert oid not in membre.get("/elements/mention").text
    assert oid in membre.get("/elements/mention?archives=1").text
    assert membre.post(f"/elements/mention/{oid}/restaurer").status_code == 403
    assert admin.post(f"/elements/mention/{oid}/restaurer").status_code == 303
