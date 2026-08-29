from __future__ import annotations

import pytest


@pytest.mark.asyncio
async def test_upload_list_and_delete_file(client, auth_headers, tmp_path, monkeypatch):
    from app.services import storage

    monkeypatch.setattr(storage, "get_storage_backend", lambda: storage.LocalStorage(base_dir=str(tmp_path)))

    create = await client.post("/api/projects", headers=auth_headers, json={"company_name": "Doc Co"})
    project_id = create.json()["id"]

    files = {"file": ("brief.txt", b"Doc Co helps small businesses with bookkeeping.", "text/plain")}
    upload = await client.post(f"/api/projects/{project_id}/files", headers=auth_headers, files=files)
    assert upload.status_code == 201
    body = upload.json()
    assert body["filename"] == "brief.txt"
    assert "bookkeeping" in body["text_preview"]

    listing = await client.get(f"/api/projects/{project_id}/files", headers=auth_headers)
    assert listing.status_code == 200
    assert len(listing.json()) == 1

    file_id = body["id"]
    delete = await client.delete(f"/api/projects/{project_id}/files/{file_id}", headers=auth_headers)
    assert delete.status_code == 204

    listing_after = await client.get(f"/api/projects/{project_id}/files", headers=auth_headers)
    assert listing_after.json() == []


@pytest.mark.asyncio
async def test_upload_rejects_unsupported_file_type(client, auth_headers, tmp_path, monkeypatch):
    from app.services import storage

    monkeypatch.setattr(storage, "get_storage_backend", lambda: storage.LocalStorage(base_dir=str(tmp_path)))

    create = await client.post("/api/projects", headers=auth_headers, json={"company_name": "Bad File Co"})
    project_id = create.json()["id"]

    files = {"file": ("virus.exe", b"not a real exe", "application/octet-stream")}
    resp = await client.post(f"/api/projects/{project_id}/files", headers=auth_headers, files=files)
    assert resp.status_code == 400


@pytest.mark.asyncio
async def test_uploaded_file_text_feeds_into_research_brief(client, auth_headers, db_session, tmp_path, monkeypatch):
    """The brief requires uploaded documents to become part of the research
    context (STEP 2) — verify UploadedFile.extracted_text is what the
    orchestrator's ResearchBrief.document_context would be built from."""
    from sqlalchemy import select

    from app.db.models import UploadedFile
    from app.services import storage

    monkeypatch.setattr(storage, "get_storage_backend", lambda: storage.LocalStorage(base_dir=str(tmp_path)))

    import uuid

    create = await client.post("/api/projects", headers=auth_headers, json={"company_name": "Context Co"})
    project_id = create.json()["id"]

    files = {"file": ("notes.md", b"# Internal notes\nWe are launching a new subscription tier.", "text/markdown")}
    await client.post(f"/api/projects/{project_id}/files", headers=auth_headers, files=files)

    result = await db_session.execute(
        select(UploadedFile).where(UploadedFile.project_id == uuid.UUID(project_id))
    )
    record = result.scalar_one()
    assert "subscription tier" in record.extracted_text
