"""Générateur de mentions : règles des articles 13 et 14, aucune information inventée."""
from app.core.generateur import generer

BASE = {"collecte": "directe", "base_legale": "a", "dpo": "oui", "transfert": "non", "decision_automatisee": "non", "automatise": "oui"}


def ids(res):
    return [b["id"] for b in res["blocs"]]


def test_reponses_incompletes():
    res = generer({"collecte": "directe"})
    assert not res["complet"] and res["manquantes"]


def test_collecte_directe_consentement():
    res = generer(BASE)
    assert res["article"] == "13"
    assert "retrait" in ids(res) and "caractere" in ids(res) and "source" not in ids(res)
    assert "portabilité" in res["texte"] and "vous opposer" not in res["texte"]
    assert "transferts" not in ids(res) and "decision" not in ids(res)
    assert res["a_completer"] > 0


def test_collecte_indirecte_interet_legitime():
    res = generer({**BASE, "collecte": "indirecte", "base_legale": "f", "transfert": "oui", "dpo": "non"})
    assert res["article"] == "14" and res["delai"]
    assert {"source", "categories", "interets_legitimes", "transferts"} <= set(ids(res))
    assert "dpo" not in ids(res) and "retrait" not in ids(res) and "caractere" not in ids(res)
    assert "vous opposer" in res["texte"] and "portabilité" not in res["texte"]
    refs = {b["id"]: b["reference"] for b in res["blocs"]}
    assert refs["source"] == "RGPD art. 14.2.f"


def test_creation_d_une_mention(membre):
    r = membre.post("/generateur/creer-mention", {**BASE, "intitule": "Mention générée"})
    assert r.status_code == 303
    page = membre.get(r.headers["location"]).text
    assert "Trame produite par le générateur" in page and "À compléter" in page


def test_page(membre):
    assert membre.get("/generateur").status_code == 200
    assert "Trame" in membre.get("/generateur?" + "&".join(f"{k}={v}" for k, v in BASE.items())).text
