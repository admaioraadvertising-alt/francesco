from __future__ import annotations

import io

import pytest

from app.core.exceptions import FileValidationError
from app.services.file_processing import extract_text, validate_upload


def test_validate_upload_rejects_unsupported_extension():
    with pytest.raises(FileValidationError):
        validate_upload(filename="notes.exe", size_bytes=100)


def test_validate_upload_rejects_oversized_file():
    from app.config import get_settings

    settings = get_settings()
    too_big = settings.max_upload_mb * 1024 * 1024 + 1
    with pytest.raises(FileValidationError):
        validate_upload(filename="notes.txt", size_bytes=too_big)


def test_validate_upload_rejects_empty_file():
    with pytest.raises(FileValidationError):
        validate_upload(filename="notes.txt", size_bytes=0)


def test_validate_upload_accepts_supported_types():
    for name in ("brief.pdf", "brief.docx", "brief.txt", "brief.md"):
        validate_upload(filename=name, size_bytes=1024)  # should not raise


def test_extract_text_from_txt():
    content = "Company overview: we help families find great in-home care.".encode()
    text = extract_text(filename="notes.txt", content=content)
    assert "in-home care" in text


def test_extract_text_from_markdown():
    content = b"# Overview\n\nWe are a **home care** provider."
    text = extract_text(filename="notes.md", content=content)
    assert "home care" in text


def test_extract_text_from_docx():
    from docx import Document

    buffer = io.BytesIO()
    doc = Document()
    doc.add_paragraph("Harbour Help provides respite and in-home aged care.")
    doc.save(buffer)

    text = extract_text(filename="brief.docx", content=buffer.getvalue())
    assert "Harbour Help" in text


def test_extract_text_from_pdf():
    from pypdf import PdfWriter

    writer = PdfWriter()
    writer.add_blank_page(width=200, height=200)
    buffer = io.BytesIO()
    writer.write(buffer)

    # A blank PDF page has no extractable text — this should raise, not
    # silently return an empty string (the brief requires the researcher to
    # be able to say "insufficient evidence" rather than fabricate context).
    with pytest.raises(FileValidationError):
        extract_text(filename="scanned.pdf", content=buffer.getvalue())


def test_extract_text_unsupported_extension_raises():
    with pytest.raises(FileValidationError):
        extract_text(filename="archive.zip", content=b"PK\x03\x04")
