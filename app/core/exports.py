"""Générateurs d'export à partir d'une représentation intermédiaire unique.

Représentation : {titre, meta: [(libellé, valeur)], sections: [{titre, paragraphes?, tableau?:
{entetes, lignes}}], paysage?, version, donnees_fictives}.

Le contenu est identique d'un format à l'autre ; un champ manquant est imprimé
« Non renseigné », jamais complété.
"""
from __future__ import annotations

import io
import json
import re
from datetime import datetime

from fastapi import HTTPException
from fastapi.responses import Response

from app.config import RACINE

MIMES = {
    "pdf": "application/pdf",
    "docx": "application/vnd.openxmlformats-officedocument.wordprocessingml.document",
    "xlsx": "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
    "json": "application/json",
    "zip": "application/zip",
}
LIBELLES = {"pdf": "PDF", "docx": "Word", "xlsx": "Excel", "json": "JSON"}


def _pied(rep: dict) -> str:
    morceaux = [f"Exporté le {datetime.now().strftime('%d/%m/%Y %H:%M')}"]
    if rep.get("version"):
        morceaux.append(f"version {rep['version']}")
    if rep.get("donnees_fictives"):
        morceaux.append("PROTOTYPE – DONNÉES FICTIVES")
    return " · ".join(morceaux)


# --- PDF (ReportLab) ---------------------------------------------------------

def vers_pdf(rep: dict) -> bytes:
    from reportlab.lib import colors
    from reportlab.lib.enums import TA_LEFT
    from reportlab.lib.pagesizes import A4, landscape
    from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
    from reportlab.lib.units import mm
    from reportlab.platypus import (LongTable, PageBreak, Paragraph, SimpleDocTemplate, Spacer,
                                    TableStyle)
    from xml.sax.saxutils import escape

    taille = landscape(A4) if rep.get("paysage") else A4
    tampon = io.BytesIO()
    doc = SimpleDocTemplate(tampon, pagesize=taille, leftMargin=16 * mm, rightMargin=16 * mm,
                            topMargin=18 * mm, bottomMargin=18 * mm, title=rep["titre"])
    styles = getSampleStyleSheet()
    s_titre = ParagraphStyle("t", parent=styles["Title"], fontSize=16, leading=20, alignment=TA_LEFT,
                             textColor=colors.HexColor("#1f3a5f"))
    s_h2 = ParagraphStyle("h2", parent=styles["Heading2"], fontSize=12, textColor=colors.HexColor("#1f3a5f"))
    s_txt = ParagraphStyle("p", parent=styles["BodyText"], fontSize=9, leading=12)
    s_cell = ParagraphStyle("c", parent=styles["BodyText"], fontSize=8, leading=10)
    s_head = ParagraphStyle("h", parent=s_cell, textColor=colors.white, fontName="Helvetica-Bold")

    def P(texte, style=s_cell):
        return Paragraph(escape(str(texte if texte is not None else "")).replace("\n", "<br/>"), style)

    elements = [Paragraph(escape(rep["titre"]), s_titre), Spacer(1, 4)]
    if rep.get("meta"):
        t = LongTable([[P(k, s_cell), P(v, s_cell)] for k, v in rep["meta"]], colWidths=[45 * mm, None])
        t.setStyle(TableStyle([("GRID", (0, 0), (-1, -1), 0.3, colors.HexColor("#c8d0da")),
                               ("BACKGROUND", (0, 0), (0, -1), colors.HexColor("#eef2f7")),
                               ("VALIGN", (0, 0), (-1, -1), "TOP")]))
        elements += [t, Spacer(1, 8)]
    largeur = taille[0] - 32 * mm
    for i, sec in enumerate(rep.get("sections", [])):
        if i > 0 and sec.get("saut_de_page"):
            elements.append(PageBreak())
        elements.append(Paragraph(escape(sec.get("titre", "")), s_h2))
        for para in sec.get("paragraphes", []):
            elements.append(P(para, s_txt))
            elements.append(Spacer(1, 4))
        tab = sec.get("tableau")
        if tab:
            n = max(1, len(tab["entetes"]))
            donnees = [[P(h, s_head) for h in tab["entetes"]]] + [[P(c) for c in l] for l in tab["lignes"]]
            if len(donnees) == 1:
                donnees.append([P("Aucun élément")] + [P("")] * (n - 1))
            t = LongTable(donnees, colWidths=[largeur / n] * n, repeatRows=1, splitByRow=1)
            t.setStyle(TableStyle([
                ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#1f3a5f")),
                ("GRID", (0, 0), (-1, -1), 0.3, colors.HexColor("#c8d0da")),
                ("VALIGN", (0, 0), (-1, -1), "TOP"),
                ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, colors.HexColor("#f6f8fb")]),
            ]))
            elements.append(t)
        elements.append(Spacer(1, 8))

    pied = _pied(rep)

    def _deco(canvas, docu):
        canvas.saveState()
        canvas.setFont("Helvetica", 7)
        canvas.setFillColor(colors.HexColor("#5b6b7f"))
        canvas.drawString(16 * mm, 10 * mm, pied)
        canvas.drawRightString(taille[0] - 16 * mm, 10 * mm, f"Page {docu.page}")
        canvas.restoreState()

    doc.build(elements, onFirstPage=_deco, onLaterPages=_deco)
    return tampon.getvalue()


# --- Word (python-docx) --------------------------------------------------------

def vers_docx(rep: dict) -> bytes:
    import docx
    from docx.enum.section import WD_ORIENT
    from docx.shared import Pt

    gabarit = RACINE / "gabarits" / "modele.docx"
    d = docx.Document(str(gabarit)) if gabarit.exists() else docx.Document()
    if rep.get("paysage"):
        s = d.sections[0]
        s.orientation = WD_ORIENT.LANDSCAPE
        s.page_width, s.page_height = s.page_height, s.page_width
    d.core_properties.title = rep["titre"]
    d.add_heading(rep["titre"], level=1)
    if rep.get("meta"):
        t = d.add_table(rows=0, cols=2)
        t.style = "Table Grid"
        for k, v in rep["meta"]:
            cells = t.add_row().cells
            cells[0].text, cells[1].text = str(k), str(v)
    for sec in rep.get("sections", []):
        d.add_heading(sec.get("titre", ""), level=2)
        for para in sec.get("paragraphes", []):
            d.add_paragraph(str(para))
        tab = sec.get("tableau")
        if tab:
            t = d.add_table(rows=1, cols=len(tab["entetes"]))
            t.style = "Table Grid"
            for i, h in enumerate(tab["entetes"]):
                t.rows[0].cells[i].text = str(h)
                for r in t.rows[0].cells[i].paragraphs[0].runs:
                    r.bold = True
            for l in tab["lignes"]:
                cells = t.add_row().cells
                for i, v in enumerate(l):
                    cells[i].text = "" if v is None else str(v)
            if not tab["lignes"]:
                t.add_row().cells[0].text = "Aucun élément"
    pied = d.sections[0].footer.paragraphs[0]
    pied.text = _pied(rep)
    for r in pied.runs:
        r.font.size = Pt(8)
    out = io.BytesIO()
    d.save(out)
    return out.getvalue()


# --- Excel (openpyxl) ----------------------------------------------------------

def vers_xlsx(rep: dict) -> bytes:
    from openpyxl import Workbook
    from openpyxl.styles import Alignment, Font, PatternFill
    from openpyxl.utils import get_column_letter

    wb = Workbook()
    wb.remove(wb.active)
    tableaux = [s for s in rep.get("sections", []) if s.get("tableau")]
    if not tableaux:
        raise HTTPException(400, "Export Excel non pris en charge pour cet élément (aucun tableau).")
    noms = set()
    for sec in tableaux:
        nom = re.sub(r"[\[\]:*?/\\]", "-", (sec.get("titre") or "Feuille").strip())[:28] or "Feuille"
        base, n = nom, 2
        while nom in noms:
            nom, n = f"{base[:25]}_{n}", n + 1
        noms.add(nom)
        ws = wb.create_sheet(nom)
        ws.append([rep["titre"]])
        ws["A1"].font = Font(bold=True, size=13)
        ws.append([_pied(rep)])
        ws.append([])
        tab = sec["tableau"]
        ws.append(tab["entetes"])
        for c in ws[4]:
            c.font = Font(bold=True, color="FFFFFF")
            c.fill = PatternFill("solid", fgColor="1F3A5F")
            c.alignment = Alignment(wrap_text=True, vertical="top")
        for l in tab["lignes"]:
            ws.append(["" if v is None else v for v in l])
        for row in ws.iter_rows(min_row=5):
            for c in row:
                c.alignment = Alignment(wrap_text=True, vertical="top")
        for i, _ in enumerate(tab["entetes"], 1):
            ws.column_dimensions[get_column_letter(i)].width = 28
        ws.freeze_panes = "A5"
        if tab["lignes"]:
            ws.auto_filter.ref = f"A4:{get_column_letter(len(tab['entetes']))}{4 + len(tab['lignes'])}"
    out = io.BytesIO()
    wb.save(out)
    return out.getvalue()


def reponse_fichier(contenu: bytes, fmt: str, nom: str) -> Response:
    from app.core.fichiers import nom_telechargement

    nom_sur = nom_telechargement(nom)
    return Response(contenu, media_type=MIMES[fmt],
                    headers={"Content-Disposition": f'attachment; filename="{nom_sur}.{fmt}"'})


def exporter(rep: dict, fmt: str, nom: str, donnees_json: dict | list | None = None,
             autorises: tuple[str, ...] = ("pdf", "docx", "xlsx", "json")) -> Response:
    if fmt not in autorises:
        raise HTTPException(400, f"Export {LIBELLES.get(fmt, fmt)} non pris en charge pour cet élément.")
    if fmt == "pdf":
        return reponse_fichier(vers_pdf(rep), "pdf", nom)
    if fmt == "docx":
        return reponse_fichier(vers_docx(rep), "docx", nom)
    if fmt == "xlsx":
        return reponse_fichier(vers_xlsx(rep), "xlsx", nom)
    if fmt == "json":
        contenu = json.dumps(donnees_json if donnees_json is not None else rep, ensure_ascii=False, indent=2,
                             default=str).encode("utf-8")
        return reponse_fichier(contenu, "json", nom)
    raise HTTPException(400, "Format inconnu")
