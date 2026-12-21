"""Gestion sécurisée des fichiers : contrôle à l'import, stockage sous nom UUID, extraction de texte.

- liste blanche d'extensions et vérification de la signature réelle du fichier ;
- taille maximale configurable (MAX_UPLOAD_MB) ;
- nom d'origine jamais utilisé comme chemin ; stockage hors des fichiers statiques ;
- empreinte SHA-256 conservée pour vérifier l'intégrité.
"""
from __future__ import annotations

import hashlib
import io
import re
import uuid
import zipfile
from email import policy
from email.parser import BytesParser
from pathlib import Path

from fastapi import HTTPException

from app.config import parametres

TYPES_AUTORISES = {
    ".pdf": "application/pdf",
    ".docx": "application/vnd.openxmlformats-officedocument.wordprocessingml.document",
    ".xlsx": "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
    ".odt": "application/vnd.oasis.opendocument.text",
    ".txt": "text/plain",
    ".md": "text/markdown",
    ".eml": "message/rfc822",
    ".png": "image/png",
    ".jpg": "image/jpeg",
    ".jpeg": "image/jpeg",
}


def _signature_valide(ext: str, contenu: bytes) -> bool:
    if ext == ".pdf":
        return contenu.startswith(b"%PDF")
    if ext in (".docx", ".xlsx", ".odt"):
        return contenu.startswith(b"PK\x03\x04")
    if ext == ".png":
        return contenu.startswith(b"\x89PNG")
    if ext in (".jpg", ".jpeg"):
        return contenu.startswith(b"\xff\xd8")
    if ext in (".txt", ".md", ".eml"):
        try:
            contenu[:4096].decode("utf-8")
            return b"\x00" not in contenu[:4096]
        except UnicodeDecodeError:
            try:
                contenu[:4096].decode("latin-1")
                return b"\x00" not in contenu[:4096]
            except UnicodeDecodeError:
                return False
    return False


def controler(nom_original: str, contenu: bytes) -> tuple[str, str]:
    """Retourne (extension, type MIME) ou lève une erreur explicite."""
    ext = Path(nom_original or "").suffix.lower()
    if ext not in TYPES_AUTORISES:
        raise HTTPException(400, f"Format non accepté ({ext or 'sans extension'}). Formats autorisés : "
                                 + ", ".join(sorted(TYPES_AUTORISES)))
    if len(contenu) == 0:
        raise HTTPException(400, "Le fichier est vide.")
    if len(contenu) > parametres.max_upload_octets:
        raise HTTPException(400, f"Fichier trop volumineux (maximum {parametres.max_upload_octets // 1048576} Mo).")
    if not _signature_valide(ext, contenu):
        raise HTTPException(400, "Le contenu du fichier ne correspond pas à son extension.")
    return ext, TYPES_AUTORISES[ext]


def stocker(contenu: bytes, ext: str) -> tuple[str, str]:
    nom = f"{uuid.uuid4().hex}{ext}"
    chemin = parametres.dossier_fichiers / nom
    chemin.write_bytes(contenu)
    return nom, hashlib.sha256(contenu).hexdigest()


def chemin_stocke(nom_stocke: str) -> Path:
    if not re.fullmatch(r"[0-9a-f]{32}\.[a-z]{2,5}", nom_stocke):
        raise HTTPException(404, "Fichier introuvable")
    chemin = (parametres.dossier_fichiers / nom_stocke).resolve()
    if parametres.dossier_fichiers.resolve() not in chemin.parents or not chemin.exists():
        raise HTTPException(404, "Fichier introuvable")
    return chemin


def nom_telechargement(nom: str) -> str:
    """Nom de fichier sûr pour l'en-tête Content-Disposition."""
    nom = re.sub(r"[^\w.\- ()À-ÿ]", "_", nom or "fichier")
    return nom[:150] or "fichier"


def extraire_texte(ext: str, contenu: bytes) -> str | None:
    """Texte brut pour la recherche. None = contenu non indexable (ex. PDF scanné, image)."""
    try:
        if ext == ".pdf":
            from pypdf import PdfReader

            lecteur = PdfReader(io.BytesIO(contenu))
            texte = "\n".join((p.extract_text() or "") for p in lecteur.pages)
            return texte if texte.strip() else None
        if ext == ".docx":
            import docx

            d = docx.Document(io.BytesIO(contenu))
            morceaux = [p.text for p in d.paragraphs]
            for t in d.tables:
                for r in t.rows:
                    morceaux.append(" | ".join(c.text for c in r.cells))
            texte = "\n".join(morceaux)
            return texte if texte.strip() else None
        if ext == ".xlsx":
            from openpyxl import load_workbook

            wb = load_workbook(io.BytesIO(contenu), read_only=True, data_only=True)
            morceaux = []
            for ws in wb.worksheets:
                for row in ws.iter_rows(values_only=True):
                    morceaux.append(" ".join(str(v) for v in row if v is not None))
            texte = "\n".join(morceaux)
            return texte if texte.strip() else None
        if ext == ".odt":
            with zipfile.ZipFile(io.BytesIO(contenu)) as z:
                xml = z.read("content.xml").decode("utf-8", "ignore")
            texte = re.sub(r"<text:(p|h)[^>]*>", "\n", xml)
            texte = re.sub(r"<[^>]+>", "", texte)
            return texte if texte.strip() else None
        if ext in (".txt", ".md"):
            try:
                return contenu.decode("utf-8")
            except UnicodeDecodeError:
                return contenu.decode("latin-1")
        if ext == ".eml":
            msg = BytesParser(policy=policy.default).parsebytes(contenu)
            corps = msg.get_body(preferencelist=("plain", "html"))
            texte = corps.get_content() if corps else ""
            return f"Objet : {msg.get('subject', '')}\n{texte}"
    except Exception:
        return None
    return None
