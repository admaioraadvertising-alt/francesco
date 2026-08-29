from __future__ import annotations

from datetime import datetime
from uuid import UUID

from pydantic import AnyUrl, BaseModel, Field, field_validator

from app.schemas.research import AMAResearchScore, ResearchReport

PROGRESS_STAGES: list[str] = [
    "Understanding Business",
    "Researching Company",
    "Finding Competitors",
    "Analysing Audience",
    "Researching Market",
    "Identifying Opportunities",
    "Building Report",
]


class NewProjectRequest(BaseModel):
    company_name: str = Field(min_length=1)
    website: str | None = None
    industry: str | None = None
    location: str | None = None
    services: str | None = None
    target_audience: str | None = None
    business_goal: str | None = None
    notes: str | None = None

    @field_validator("website")
    @classmethod
    def _validate_website(cls, value: str | None) -> str | None:
        if value is None or not value.strip():
            return None
        candidate = value.strip()
        if "://" not in candidate:
            candidate = f"https://{candidate}"
        try:
            parsed = AnyUrl(candidate)
        except Exception as exc:  # noqa: BLE001
            raise ValueError(f"'{value}' is not a valid website URL.") from exc
        if parsed.scheme not in ("http", "https") or not parsed.host or "." not in parsed.host:
            raise ValueError(f"'{value}' is not a valid website URL.")
        return candidate


class ProjectSummary(BaseModel):
    id: UUID
    company_name: str
    industry: str | None
    location: str | None
    status: str
    created_at: datetime
    updated_at: datetime

    model_config = {"from_attributes": True}


class ProjectDetail(ProjectSummary):
    website: str | None
    services: str | None
    target_audience: str | None
    business_goal: str | None
    notes: str | None


class ResearchStatusResponse(BaseModel):
    project_id: UUID
    run_id: UUID | None
    status: str
    current_stage: str | None
    progress_stages: list[str] = PROGRESS_STAGES
    error_message: str | None = None


class ReportResponse(BaseModel):
    report: ResearchReport
    ama_score: AMAResearchScore


class ApprovalRequest(BaseModel):
    action: str = Field(pattern="^(approve|request_more_research)$")
    note: str | None = None
