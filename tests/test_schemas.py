"""Les exports JSON respectent les schémas publiés dans schemas/."""
import json
from datetime import date
from pathlib import Path

from jsonschema import Draft202012Validator
from referencing import Registry, Resource

from tests.conftest import id_redirection

DOSSIER = Path(__file__).resolve().parent.parent / "schemas"
SCHEMAS = {p.name: json.loads(p.read_text(encoding="utf-8")) for p in DOSSIER.glob("*.json")}
REGISTRE = Registry().with_resources([(nom, Resource.from_contents(s)) for nom, s in SCHEMAS.items()])


def valider(nom, donnees):
    Draft202012Validator(SCHEMAS[nom], registry=REGISTRE).validate(donnees)


def test_schemas_valides():
    for s in SCHEMAS.values():
        Draft202012Validator.check_schema(s)


def test_export_element(membre):
    fid = id_redirection(membre.post("/elements/fiche_traitement/nouveau", {"intitule": "Fiche schéma"}), "ft")
    valider("element.schema.json", membre.get(f"/api/elements/fiche_traitement/{fid}").json())
    cid = id_redirection(membre.post("/elements/analyse_contrat/nouveau", {"intitule": "Analyse schéma"}), "anc")
    valider("element.schema.json", json.loads(membre.get(f"/elements/analyse_contrat/{cid}/export/json").content))


def test_export_rapport(membre):
    rid = id_redirection(membre.post("/rapports/nouveau", {"intitule": "Rapport schéma", "debut": f"{date.today().year}-01-01",
                                                           "fin": date.today().isoformat()}), "rap")
    valider("rapport-activite.schema.json", json.loads(membre.get(f"/rapports/{rid}/export/json").content))
