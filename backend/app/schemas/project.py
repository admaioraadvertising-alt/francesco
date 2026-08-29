from __future__ import annotations

from datetime import datetime
from uuid import UUID

from pydantic import BaseModel, Field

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
