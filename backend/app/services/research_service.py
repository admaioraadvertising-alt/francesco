"""Runs a research project end-to-end and persists progress/results.

Research runs in the background (asyncio.create_task) so the "Start
Research" HTTP call returns immediately and the frontend polls
GET /projects/{id}/status for the progress stages. Each background run
opens its own DB session — it must outlive the originating request.
"""
from __future__ import annotations

import asyncio
from datetime import datetime, timezone
from uuid import UUID

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.agents.orchestrator import build_brief, run_research
from app.config import get_settings
from app.core.exceptions import ValidationFailedError
from app.db.models import ResearchEvent, ResearchProject, ResearchReportRow, ResearchRun, SourceRow, UploadedFile
from app.db.session import AsyncSessionLocal
from app.logging_config import get_logger
from app.schemas.project import PROGRESS_STAGES

logger = get_logger(__name__)


def _as_utc(dt: datetime) -> datetime:
    """SQLite (used in tests, never in production) drops tzinfo on
    round-trip even for TIMESTAMPTZ-typed columns; Postgres does not. Treat
    a naive datetime read back from the DB as UTC rather than crash."""
    return dt if dt.tzinfo is not None else dt.replace(tzinfo=timezone.utc)


async def start_research(
    db: AsyncSession, project: ResearchProject, scope_override: str | None = None
) -> ResearchRun:
    if project.status == "researching":
        raise ValidationFailedError("Research is already running for this project.")

    run = ResearchRun(
        project_id=project.id,
        status="running",
        current_stage=PROGRESS_STAGES[0],
        started_at=datetime.now(timezone.utc),
    )
    db.add(run)
    project.status = "researching"
    await db.commit()
    await db.refresh(run)

    asyncio.create_task(_execute_run(project.id, run.id, scope_override))
    return run


async def _execute_run(project_id: UUID, run_id: UUID, scope_override: str | None) -> None:
    async with AsyncSessionLocal() as db:
        run = await db.get(ResearchRun, run_id)
        project = await db.get(ResearchProject, project_id)
        if run is None or project is None:
            logger.error("research_run_missing_rows", project_id=str(project_id), run_id=str(run_id))
            return

        try:
            files_result = await db.execute(select(UploadedFile).where(UploadedFile.project_id == project_id))
            document_texts = [f.extracted_text for f in files_result.scalars() if f.extracted_text]

            brief = build_brief(
                company_name=project.company_name,
                website=project.website,
                industry=project.industry,
                location=project.location,
                services=project.services,
                target_audience=project.target_audience,
                business_goal=project.business_goal,
                notes=project.notes,
                document_texts=document_texts,
                scope_override=scope_override,
            )

            async def on_stage_change(stage: str) -> None:
                run.current_stage = stage
                db.add(ResearchEvent(run_id=run.id, event_type="stage_change", payload={"stage": stage}))
                await db.commit()
                logger.info("research_stage_changed", project_id=str(project_id), run_id=str(run_id), stage=stage)

            result = await run_research(project_id=project_id, brief=brief, on_stage_change=on_stage_change)

            settings = get_settings()
            run.status = "completed"
            run.finished_at = datetime.now(timezone.utc)
            run.model_used = settings.openai_model
            run.total_input_tokens = result.cost.usage.input_tokens
            run.total_output_tokens = result.cost.usage.output_tokens
            run.estimated_cost_usd = result.cost.estimated_cost_usd()

            report_row = ResearchReportRow(
                project_id=project_id,
                run_id=run.id,
                report_json=result.report.model_dump(mode="json"),
                ama_score_json=result.report.ama_score.model_dump(mode="json"),
                status="pending_review",
            )
            db.add(report_row)
            await db.flush()
            for src in result.report.sources:
                db.add(
                    SourceRow(
                        report_id=report_row.id,
                        title=src.title,
                        url=src.url,
                        date_accessed=src.date_accessed,
                        finding=src.finding,
                    )
                )

            project.status = "pending_review"
            await db.commit()
            duration = (
                (_as_utc(run.finished_at) - _as_utc(run.started_at)).total_seconds() if run.started_at else None
            )
            logger.info(
                "research_run_completed",
                project_id=str(project_id),
                run_id=str(run_id),
                duration_seconds=duration,
                input_tokens=run.total_input_tokens,
                output_tokens=run.total_output_tokens,
                estimated_cost_usd=float(run.estimated_cost_usd),
                model_used=run.model_used,
            )
        except Exception as exc:  # noqa: BLE001 — must never crash the background task silently
            logger.error("research_run_failed", project_id=str(project_id), run_id=str(run_id), error=str(exc))
            run.status = "failed"
            run.error_message = str(exc)
            run.finished_at = datetime.now(timezone.utc)
            project.status = "failed"
            db.add(ResearchEvent(run_id=run.id, event_type="error", payload={"error": str(exc)}))
            await db.commit()


async def get_latest_run(db: AsyncSession, project_id: UUID) -> ResearchRun | None:
    result = await db.execute(
        select(ResearchRun).where(ResearchRun.project_id == project_id).order_by(ResearchRun.started_at.desc())
    )
    return result.scalars().first()


async def get_latest_report(db: AsyncSession, project_id: UUID) -> ResearchReportRow | None:
    result = await db.execute(
        select(ResearchReportRow)
        .where(ResearchReportRow.project_id == project_id)
        .order_by(ResearchReportRow.created_at.desc())
    )
    return result.scalars().first()
