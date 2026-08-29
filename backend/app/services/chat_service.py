"""Chat-with-research: retains project context, never restarts the full
research run. Two paths:

1. Plain Q&A ("Why did you rank this first?", "Compare these two
   competitors") — answered by an LLM call grounded in the saved report +
   recent chat history only (no new tool calls, no new report version).
2. Narrow follow-up commands ("Find more competitors", "Go deeper into
   this audience", "Give me stronger offer ideas", "Research only Sydney")
   — these re-run exactly ONE research tool (never the full 6-tool
   pipeline) with a narrowed brief, merge the result into the existing
   report, and save it as a new report version.
"""
from __future__ import annotations

import re
from dataclasses import dataclass
from uuid import UUID

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.agents.orchestrator import build_brief
from app.agents.scoring import calculate_ama_score
from app.agents.tools import audience_research, chat_qa, competitor_research, offer_research
from app.core.exceptions import NotFoundError
from app.db.models import ChatMessage, ResearchProject, ResearchReportRow, SourceRow
from app.logging_config import get_logger
from app.schemas.research import ResearchReport

logger = get_logger(__name__)

_MORE_COMPETITORS = re.compile(r"\b(more|other|additional)\s+competitors?\b|\bfind\s+competitors?\b", re.I)
_DEEPEN_AUDIENCE = re.compile(r"\b(deeper|deep\s*dive|more detail).*\baudience\b|\baudience\b.*\bdeeper\b", re.I)
_STRONGER_OFFERS = re.compile(r"\bstronger\b.*\boffer", re.I)
_SCOPE_ONLY = re.compile(r"\bresearch only\s+(.+)", re.I)


@dataclass
class ChatTurnResult:
    reply: str
    report_updated: bool


async def _load_report(db: AsyncSession, project_id: UUID) -> tuple[ResearchReportRow, ResearchReport]:
    result = await db.execute(
        select(ResearchReportRow)
        .where(ResearchReportRow.project_id == project_id)
        .order_by(ResearchReportRow.created_at.desc())
    )
    row = result.scalars().first()
    if row is None:
        raise NotFoundError("No research report exists yet for this project — run research first.")
    return row, ResearchReport.model_validate(row.report_json)


async def _history_text(db: AsyncSession, project_id: UUID, limit: int = 10) -> str:
    result = await db.execute(
        select(ChatMessage).where(ChatMessage.project_id == project_id).order_by(ChatMessage.created_at.desc()).limit(limit)
    )
    messages = list(reversed(result.scalars().all()))
    return "\n".join(f"{m.role}: {m.content}" for m in messages)


async def _save_new_report_version(
    db: AsyncSession, project: ResearchProject, run_id: UUID, report: ResearchReport
) -> None:
    row = ResearchReportRow(
        project_id=project.id,
        run_id=run_id,
        report_json=report.model_dump(mode="json"),
        ama_score_json=report.ama_score.model_dump(mode="json"),
        status="pending_review",
    )
    db.add(row)
    await db.flush()
    for src in report.sources:
        db.add(SourceRow(report_id=row.id, title=src.title, url=src.url, date_accessed=src.date_accessed, finding=src.finding))
    project.status = "pending_review"
    await db.commit()


async def handle_chat_message(db: AsyncSession, project: ResearchProject, message: str) -> ChatTurnResult:
    db.add(ChatMessage(project_id=project.id, role="user", content=message))
    await db.commit()

    report_row, report = await _load_report(db, project.id)
    history_text = await _history_text(db, project.id)

    brief = build_brief(
        company_name=project.company_name,
        website=project.website,
        industry=project.industry,
        location=project.location,
        services=project.services,
        target_audience=project.target_audience,
        business_goal=project.business_goal,
        notes=project.notes,
    )

    reply: str
    updated = False

    if _MORE_COMPETITORS.search(message):
        existing_names = {c.name.lower() for c in report.competitors}
        result = await competitor_research.run(brief)
        new_ones = [c for c in result.output.competitors if c.name.lower() not in existing_names]
        report.competitors.extend(new_ones)
        report.ama_score = _rescore(report)
        await _save_new_report_version(db, project, report_row.run_id, report)
        reply = (
            f"Found {len(new_ones)} additional competitor(s): "
            + (", ".join(c.name for c in new_ones) if new_ones else "none beyond what was already identified")
            + ". The report has been updated with a new version."
        )
        updated = True

    elif _DEEPEN_AUDIENCE.search(message):
        scoped_brief = brief.model_copy(update={"scope_override": "Go deeper on the audience profile: add more detail to pain points, objections, buying triggers and language used."})
        result = await audience_research.run(scoped_brief)
        report.audience = result.output
        report.ama_score = _rescore(report)
        await _save_new_report_version(db, project, report_row.run_id, report)
        reply = "Went deeper on the audience profile and updated the report with a refreshed audience section."
        updated = True

    elif _STRONGER_OFFERS.search(message):
        scoped_brief = brief.model_copy(update={"scope_override": "The client wants stronger, more compelling offer angles than before — push for sharper positioning and urgency."})
        result = await offer_research.run(scoped_brief, report.company_analysis, report.competitors, report.audience)
        report.offer = result.output
        report.ama_score = _rescore(report)
        await _save_new_report_version(db, project, report_row.run_id, report)
        reply = "Generated a fresh, stronger set of offer angles, lead magnets and campaign ideas — see the Offers tab."
        updated = True

    elif (scope_match := _SCOPE_ONLY.search(message)) is not None:
        location = scope_match.group(1).strip().rstrip(".")
        scoped_brief = brief.model_copy(update={"scope_override": f"Narrow this research to only: {location}."})
        result = await competitor_research.run(scoped_brief)
        report.competitors = result.output.competitors
        report.ama_score = _rescore(report)
        await _save_new_report_version(db, project, report_row.run_id, report)
        reply = f"Re-ran competitor research scoped to '{location}'. The report has been updated with a new version."
        updated = True

    else:
        report_json = report.model_dump_json()
        text, _usage = await chat_qa.answer(report_json=report_json, history_text=history_text, question=message)
        reply = text

    db.add(ChatMessage(project_id=project.id, role="assistant", content=reply))
    await db.commit()
    return ChatTurnResult(reply=reply, report_updated=updated)


def _rescore(report: ResearchReport):
    return calculate_ama_score(
        report.company_analysis, report.competitors, report.audience, report.market, report.offer, report.marketing
    )
