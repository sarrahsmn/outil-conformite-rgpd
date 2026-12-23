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
    assert "Produite par le générateur de mentions" in page and "À compléter" in page


def test_page(membre):
    assert membre.get("/generateur").status_code == 200
    assert "Mention – article" in membre.get("/generateur?" + "&".join(f"{k}={v}" for k, v in BASE.items())).text


def test_precisions_remplacent_les_passages(membre):
    res = generer(BASE, {"finalites": "Gestion des inscriptions [FICTIF]", "conservation": "3 ans [FICTIF]"})
    assert "Gestion des inscriptions [FICTIF]" in res["texte"] and "3 ans [FICTIF]" in res["texte"]
    assert "[À compléter : finalités du traitement]" not in res["texte"]
    # une précision non applicable (collecte indirecte) n'est jamais utilisée
    res2 = generer(BASE, {"source": "Fichier [FICTIF]"})
    assert "Fichier [FICTIF]" not in res2["texte"]


def test_toutes_precisions_donnent_une_mention_sans_passage_a_completer():
    from app.core.generateur import precisions_applicables
    for rep in (BASE, {**BASE, "collecte": "indirecte", "base_legale": "c", "transfert": "oui", "decision_automatisee": "oui"}):
        precisions = {p["cle"]: f"Réponse [FICTIF] {p['cle']}" for p in precisions_applicables(rep)}
        res = generer(rep, precisions)
        assert res["a_completer"] == 0, res["texte"]


def test_parametres_et_fiche_repris_avec_leur_source(membre):
    from tests.conftest import id_redirection
    r = membre.post("/parametres/etablissement", {"responsable": "Établissement [FICTIF], 1 rue Fictive",
                                                   "dpo": "dpo@exemple.invalid", "modalites_droits": "",
                                                   "autorite": "Autorité [FICTIVE]"})
    assert r.status_code == 303
    r = membre.post("/elements/fiche_traitement/nouveau", {"intitule": "Fiche [FICTIF] pour mention"})
    ft = id_redirection(r, "ft")
    page = membre.get(f"/elements/fiche_traitement/{ft}/modifier").text
    import re
    rev = re.search(r'name="revision" value="(\d+)"', page).group(1)
    membre.post(f"/elements/fiche_traitement/{ft}/modifier", {"intitule": "Fiche [FICTIF] pour mention", "revision": rev,
                                                              "v__finalites_detail": "Suivi [FICTIF] des inscrits"})
    page = membre.get(f"/generateur?fiche={ft}&" + "&".join(f"{k}={v}" for k, v in BASE.items())).text
    assert "Suivi [FICTIF] des inscrits" in page and "dpo@exemple.invalid" in page
    r = membre.post("/generateur/creer-mention", {**BASE, "fiche": ft, "intitule": "Mention [FICTIF] complète",
                                                  "p__finalites": "Suivi [FICTIF] des inscrits",
                                                  "p__responsable": "Établissement [FICTIF], 1 rue Fictive",
                                                  "p__dpo_coordonnees": "dpo@exemple.invalid",
                                                  "p__autorite": "Autorité [FICTIVE]"})
    men = id_redirection(r, "men")
    fiche_mention = membre.get(f"/elements/mention/{men}").text
    assert "Paramètres de l&#39;établissement" in fiche_mention or "Paramètres de l'établissement" in fiche_mention
    assert ft in fiche_mention and "champs repris" in fiche_mention
    js = membre.get(f"/elements/mention/{men}/export/json").json()
    assert js["champs"]["traitements"]["valeur"] == [ft]
    assert {s["type"] for s in js["champs"]["texte"]["sources"]} == {"saisie_directe", "element"}


def test_parametres_lecteur_lecture_seule(lecteur):
    assert lecteur.get("/parametres/etablissement").status_code == 200
    assert lecteur.post("/parametres/etablissement", {"responsable": "x"}).status_code == 403
