"""Project routes.

Deliberately does NOT use `from __future__ import annotations`: slowapi's
`@limiter.limit(...)` decorator wraps the endpoint in a new function object
defined in slowapi's own module, so when FastAPI resolves string
annotations (PEP 563) via `typing.get_type_hints`, it looks them up in that
wrapper's `__globals__` — not this module's — and fails to find names like
`DbSession`, silently downgrading them to plain query parameters. Keeping
real (non-string) annotations here sidesteps that resolution entirely.
"""
from fastapi import APIRouter, Depends, Request
from sqlalchemy import select

from app.api.deps import CurrentUser, DbSession, get_owned_project
from app.config import get_settings
from app.core.exceptions import NotFoundError, ValidationFailedError
from app.core.rate_limit import limiter
from app.db.models import ResearchProject
from app.schemas.project import (
    ApprovalRequest,
    NewProjectRequest,
    ProjectDetail,
    ProjectSummary,
    ReportResponse,
    ResearchStatusResponse,
)
from app.schemas.research import ResearchReport
from app.services.research_service import get_latest_report, get_latest_run, start_research

router = APIRouter(prefix="/projects", tags=["projects"])
settings = get_settings()


@router.post("", response_model=ProjectDetail, status_code=201)
async def create_project(payload: NewProjectRequest, db: DbSession, user: CurrentUser) -> ProjectDetail:
    project = ResearchProject(
        owner_id=user.id,
        company_name=payload.company_name,
        website=payload.website,
        industry=payload.industry,
        location=payload.location,
        services=payload.services,
        target_audience=payload.target_audience,
        business_goal=payload.business_goal,
        notes=payload.notes,
        status="draft",
    )
    db.add(project)
    await db.commit()
    await db.refresh(project)
    return ProjectDetail.model_validate(project)


@router.get("", response_model=list[ProjectSummary])
async def list_projects(db: DbSession, user: CurrentUser) -> list[ProjectSummary]:
    """AMA Researcher project memory: 'Harbour Help', 'Novara Care', ... —
    reopening one loads its previous research via GET /{id}/report."""
    result = await db.execute(
        select(ResearchProject).where(ResearchProject.owner_id == user.id).order_by(ResearchProject.updated_at.desc())
    )
    return [ProjectSummary.model_validate(p) for p in result.scalars().all()]


@router.get("/{project_id}", response_model=ProjectDetail)
async def get_project(project: ResearchProject = Depends(get_owned_project)) -> ProjectDetail:
    return ProjectDetail.model_validate(project)


@router.post("/{project_id}/start-research", response_model=ResearchStatusResponse)
@limiter.limit(f"{settings.rate_limit_research_per_hour}/hour")
async def start_project_research(
    request: Request,
    db: DbSession,
    project: ResearchProject = Depends(get_owned_project),
) -> ResearchStatusResponse:
    run = await start_research(db, project)
    return ResearchStatusResponse(
        project_id=project.id, run_id=run.id, status=run.status, current_stage=run.current_stage
    )


@router.get("/{project_id}/status", response_model=ResearchStatusResponse)
async def get_project_status(
    db: DbSession, project: ResearchProject = Depends(get_owned_project)
) -> ResearchStatusResponse:
    run = await get_latest_run(db, project.id)
    if run is None:
        return ResearchStatusResponse(project_id=project.id, run_id=None, status=project.status, current_stage=None)
    return ResearchStatusResponse(
        project_id=project.id,
        run_id=run.id,
        status=run.status,
        current_stage=run.current_stage,
        error_message=run.error_message,
    )


@router.get("/{project_id}/report", response_model=ReportResponse)
async def get_project_report(
    db: DbSession, project: ResearchProject = Depends(get_owned_project)
) -> ReportResponse:
    report_row = await get_latest_report(db, project.id)
    if report_row is None:
        raise NotFoundError("No research report exists yet for this project.")
    report = ResearchReport.model_validate(report_row.report_json)
    return ReportResponse(report=report, ama_score=report.ama_score)


@router.post("/{project_id}/approval", response_model=ProjectDetail)
async def submit_approval(
    payload: ApprovalRequest,
    db: DbSession,
    project: ResearchProject = Depends(get_owned_project),
) -> ProjectDetail:
    """Human-in-the-loop gate: research is never auto-published. Only this
    explicit action moves a report from pending_review -> approved, or back
    for another pass."""
    report_row = await get_latest_report(db, project.id)
    if report_row is None:
        raise ValidationFailedError("No research report exists yet to approve.")

    if payload.action == "approve":
        project.status = "approved"
        report_row.status = "approved"
    else:
        project.status = "more_research_requested"
        report_row.status = "needs_more_research"

    await db.commit()
    await db.refresh(project)
    return ProjectDetail.model_validate(project)
