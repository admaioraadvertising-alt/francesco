from __future__ import annotations

from datetime import datetime
from uuid import UUID

from pydantic import BaseModel


class UploadedFileSummary(BaseModel):
    id: UUID
    filename: str
    content_type: str
    size_bytes: int
    source_provider: str
    created_at: datetime
    text_preview: str | None = None

    model_config = {"from_attributes": True}
