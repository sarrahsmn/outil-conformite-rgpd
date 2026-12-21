"""GED : import, contrôle, versions, extraction, recherche, téléchargement tracé."""
import io

from tests.conftest import id_redirection


def _importer(client, titre, nom, contenu, **meta):
    return client.post("/documents/nouveau", {"titre": titre, **meta}, files={"fichier": (nom, io.BytesIO(contenu), "application/octet-stream")})


def test_import_extraction_recherche(membre):
    r = _importer(membre, "Procédure fictive", "procedure.txt", "Procédure de traitement des cookies fictifs : zébulon.".encode())
    did = id_redirection(r, "doc")
    page = membre.get(f"/documents/{did}").text
    assert "procedure.txt" in page and "Indexé" in page
    assert did in membre.get("/recherche?q=zebulon").text  # accents ignorés
    assert did in membre.get("/documents?q=zébulon").text


def test_import_docx_xlsx(membre):
    import docx
    from openpyxl import Workbook
    d = docx.Document(); d.add_paragraph("Clause fictive de confidentialité borogove"); b = io.BytesIO(); d.save(b)
    did = id_redirection(_importer(membre, "Contrat docx", "contrat.docx", b.getvalue()), "doc")
    wb = Workbook(); wb.active["A1"] = "Inventaire fictif snark"; b2 = io.BytesIO(); wb.save(b2)
    xid = id_redirection(_importer(membre, "Tableur", "inventaire.xlsx", b2.getvalue()), "doc")
    assert did in membre.get("/recherche?q=borogove").text
    assert xid in membre.get("/recherche?q=snark").text


def test_fichier_refuse(membre):
    assert _importer(membre, "Faux PDF", "faux.pdf", b"pas un pdf").status_code == 400
    assert _importer(membre, "Exécutable", "outil.exe", b"MZ").status_code == 400


def test_donnees_personnelles_refusees_en_prototype(membre):
    r = _importer(membre, "Liste réelle", "liste.txt", b"x", contient_donnees_personnelles="1")
    assert r.status_code == 400


def test_versions_et_telechargement(membre, admin):
    did = id_redirection(_importer(membre, "Doc versionné", "v1.txt", b"version un"), "doc")
    r = membre.post(f"/documents/{did}/versions", {"commentaire": "v2"}, files={"fichier": ("v2.txt", io.BytesIO(b"version deux"), "text/plain")})
    assert r.status_code == 303
    r = membre.get(f"/documents/{did}/telecharger/1")
    assert r.status_code == 200 and r.content == b"version un"
    assert "attachment" in r.headers["content-disposition"]
    assert "telechargement" in admin.get(f"/admin/journal?objet={did}").text
    assert membre.post(f"/documents/{did}/vigueur/1").status_code == 303


def test_document_confidentiel(membre, membre2):
    did = id_redirection(_importer(membre, "Note confidentielle", "note.txt", b"secret fictif", confidentialite="confidentiel"), "doc")
    assert membre2.get(f"/documents/{did}").status_code == 404
    assert membre2.get(f"/documents/{did}/telecharger/1").status_code == 404


def test_structure_du_texte(membre):
    did = id_redirection(_importer(membre, "Texte réglementaire fictif", "texte.md", b"# Article 1"), "doc")
    r = membre.post(f"/documents/{did}/structure", {"nb_lignes": "1", "l0__niveau": "Article", "l0__numero": "1", "l0__titre": "Objet", "l0__texte": "Texte fictif jabberwock"})
    assert r.status_code == 303
    assert did in membre.get("/recherche?q=jabberwock").text
