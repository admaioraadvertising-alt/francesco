"""File upload routes (kept free of `from __future__ import annotations` —
see the note at the top of routes/projects.py for why that matters once a
slowapi rate limit is added to this router)."""
from uuid import UUID

from fastapi import APIRouter, Depends, UploadFile
from sqlalchemy import select

from app.api.deps import DbSession, get_owned_project
from app.core.exceptions import NotFoundError
from app.db.models import ResearchProject, UploadedFile
from app.schemas.file import UploadedFileSummary
from app.services.file_processing import extract_text, validate_upload
from app.services.storage import get_storage_backend

router = APIRouter(prefix="/projects/{project_id}/files", tags=["files"])


@router.post("", response_model=UploadedFileSummary, status_code=201)
async def upload_file(
    file: UploadFile,
    db: DbSession,
    project: ResearchProject = Depends(get_owned_project),
) -> UploadedFileSummary:
    content = await file.read()
    validate_upload(filename=file.filename or "upload", size_bytes=len(content))
    text = extract_text(filename=file.filename or "upload", content=content)

    storage = get_storage_backend()
    storage_path = await storage.save(project_id=str(project.id), filename=file.filename or "upload", content=content)

    record = UploadedFile(
        project_id=project.id,
        filename=file.filename or "upload",
        content_type=file.content_type or "application/octet-stream",
        size_bytes=len(content),
        storage_path=storage_path,
        extracted_text=text,
        source_provider="local",
    )
    db.add(record)
    await db.commit()
    await db.refresh(record)

    summary = UploadedFileSummary.model_validate(record)
    summary.text_preview = text[:300]
    return summary


@router.get("", response_model=list[UploadedFileSummary])
async def list_files(db: DbSession, project: ResearchProject = Depends(get_owned_project)) -> list[UploadedFileSummary]:
    result = await db.execute(select(UploadedFile).where(UploadedFile.project_id == project.id))
    files = result.scalars().all()
    summaries = []
    for f in files:
        summary = UploadedFileSummary.model_validate(f)
        summary.text_preview = (f.extracted_text or "")[:300]
        summaries.append(summary)
    return summaries


@router.delete("/{file_id}", status_code=204)
async def delete_file(
    file_id: UUID,
    db: DbSession,
    project: ResearchProject = Depends(get_owned_project),
) -> None:
    result = await db.execute(
        select(UploadedFile).where(UploadedFile.id == file_id, UploadedFile.project_id == project.id)
    )
    record = result.scalar_one_or_none()
    if record is None:
        raise NotFoundError("File not found.")
    await db.delete(record)
    await db.commit()
