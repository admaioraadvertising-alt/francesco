"""File validation + text extraction — PDF, DOCX, TXT, Markdown.

This is the layer the brief asks to be built "so Google Drive can be added
without rewriting the entire system": `extract_text` only needs raw bytes
and a filename, so a future Google Drive integration just needs to fetch
bytes from Drive and hand them to the same function — no changes here.
"""
from __future__ import annotations

import io
from pathlib import Path

from app.config import get_settings
from app.core.exceptions import FileValidationError

TEXT_EXTENSIONS = {".txt", ".md"}


def validate_upload(*, filename: str, size_bytes: int) -> None:
    settings = get_settings()
    ext = Path(filename).suffix.lower()
    if ext not in settings.allowed_upload_extensions:
        allowed = ", ".join(settings.allowed_upload_extensions)
        raise FileValidationError(f"Unsupported file type '{ext}'. Allowed types: {allowed}.")

    max_bytes = settings.max_upload_mb * 1024 * 1024
    if size_bytes > max_bytes:
        raise FileValidationError(f"File exceeds the {settings.max_upload_mb}MB upload limit.")

    if size_bytes == 0:
        raise FileValidationError("Uploaded file is empty.")


def extract_text(*, filename: str, content: bytes) -> str:
    ext = Path(filename).suffix.lower()
    try:
        if ext == ".pdf":
            return _extract_pdf(content)
        if ext == ".docx":
            return _extract_docx(content)
        if ext in TEXT_EXTENSIONS:
            return content.decode("utf-8", errors="replace")
    except FileValidationError:
        raise
    except Exception as exc:  # noqa: BLE001
        raise FileValidationError(f"Could not read '{filename}': {exc}") from exc

    raise FileValidationError(f"Unsupported file type '{ext}'.")


def _extract_pdf(content: bytes) -> str:
    from pypdf import PdfReader

    reader = PdfReader(io.BytesIO(content))
    pages = [page.extract_text() or "" for page in reader.pages]
    text = "\n".join(pages).strip()
    if not text:
        raise FileValidationError(
            "No extractable text found in this PDF (it may be a scanned image without OCR)."
        )
    return text


def _extract_docx(content: bytes) -> str:
    from docx import Document

    document = Document(io.BytesIO(content))
    paragraphs = [p.text for p in document.paragraphs if p.text.strip()]
    text = "\n".join(paragraphs).strip()
    if not text:
        raise FileValidationError("No extractable text found in this DOCX file.")
    return text
