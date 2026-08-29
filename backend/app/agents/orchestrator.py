"""Research workflow orchestrator — see docs/AGENT_WORKFLOW.md.

Implements the brief's STEP 1-8 as plain, testable Python control flow.
The LLM does the research *within* each step; sequencing, evidence
cross-checking, and score calculation are deterministic so progress stages
are always accurate and the AMA Research Score is never "just an LLM guess".
"""
from __future__ import annotations

from collections.abc import Awaitable, Callable
from dataclasses import dataclass
from typing import Literal
from uuid import UUID

from app.agents.scoring import calculate_ama_score
from app.agents.tools import (
    audience_research,
    company_research,
    competitor_research,
    market_research,
    marketing_research,
    offer_research,
    synthesis,
)
from app.schemas.common import Confidence, FindingKind
from app.schemas.project import PROGRESS_STAGES
from app.schemas.research import ResearchBrief, ResearchReport
from app.services.cost_tracking import RunCostTracker

Stage = Literal[
    "Understanding Business",
    "Researching Company",
    "Finding Competitors",
    "Analysing Audience",
    "Researching Market",
    "Identifying Opportunities",
    "Building Report",
]

StageCallback = Callable[[Stage], Awaitable[None]]


def build_brief(
    *,
    company_name: str,
    website: str | None,
    industry: str | None,
    location: str | None,
    services: str | None,
    target_audience: str | None,
    business_goal: str | None,
    notes: str | None,
    document_texts: list[str] | None = None,
    scope_override: str | None = None,
) -> ResearchBrief:
    """STEP 1/2: normalize the form fields + extracted document text into a
    single ResearchBrief the rest of the pipeline consumes."""
    return ResearchBrief(
        company_name=company_name,
        website=website,
        industry=industry,
        location=location,
        services=services,
        target_audience=target_audience,
        business_goal=business_goal,
        notes=notes,
        document_context=document_texts or [],
        scope_override=scope_override,
    )


def _cross_check_findings(report_sections: list) -> None:
    """STEP 6: findings backed by >=2 sources gain confidence; this mutates
    Finding.confidence in place for kind='fact' findings only (inference
    and recommendation findings already carry an agent-assigned
    confidence, which cross-checking does not override)."""
    from app.schemas.common import Finding

    def visit(obj) -> None:
        if isinstance(obj, Finding):
            if obj.kind == FindingKind.fact:
                obj.confidence = Confidence.high if len(obj.sources) >= 2 else Confidence.medium
            return
        if isinstance(obj, list):
            for item in obj:
                visit(item)
            return
        if hasattr(obj, "model_fields"):
            for field_name in obj.model_fields:
                visit(getattr(obj, field_name))

    for section in report_sections:
        visit(section)


@dataclass
class OrchestratorResult:
    report: ResearchReport
    cost: RunCostTracker


async def run_research(
    *,
    project_id: UUID,
    brief: ResearchBrief,
    on_stage_change: StageCallback | None = None,
) -> OrchestratorResult:
    cost = RunCostTracker()

    async def stage(name: Stage) -> None:
        if on_stage_change:
            await on_stage_change(name)

    # STEP 1-3: understand + plan (deterministic; all sections run by
    # default, narrowed only by brief.scope_override which each tool's
    # prompt already receives).
    await stage("Understanding Business")

    # STEP 4/5: gather evidence.
    await stage("Researching Company")
    company_result = await company_research.run(brief)
    cost.add(company_result.usage)
    company = company_result.output

    await stage("Finding Competitors")
    competitor_result = await competitor_research.run(brief)
    cost.add(competitor_result.usage)
    competitors = competitor_result.output.competitors

    await stage("Analysing Audience")
    audience_result = await audience_research.run(brief)
    cost.add(audience_result.usage)
    audience = audience_result.output

    await stage("Researching Market")
    market_result = await market_research.run(brief)
    cost.add(market_result.usage)
    market = market_result.output

    await stage("Identifying Opportunities")
    offer_result = await offer_research.run(brief, company, competitors, audience)
    cost.add(offer_result.usage)
    offer = offer_result.output

    marketing_result = await marketing_research.run(brief, company, audience)
    cost.add(marketing_result.usage)
    marketing = marketing_result.output

    # STEP 6: cross-check claims where possible.
    _cross_check_findings([company, *competitors, audience, market])

    # AMA Research Score — deterministic, computed in code (see scoring.py).
    ama_score = calculate_ama_score(company, competitors, audience, market, offer, marketing)

    # STEP 7/8: classify + compose the final report.
    await stage("Building Report")
    synthesis_result = await synthesis.run(
        brief, company, competitors, audience, market, offer, marketing, ama_score
    )
    cost.add(synthesis_result.usage)
    final = synthesis_result.output

    sources = _collect_sources([company, *competitors, audience, market, offer, marketing])

    report = ResearchReport(
        project_id=project_id,
        executive_summary=final.executive_summary,
        company_analysis=company,
        competitors=competitors,
        audience=audience,
        market=market,
        messaging=final.messaging,
        offer=offer,
        marketing=marketing,
        recommendations=final.recommendations,
        ama_score=ama_score,
        sources=sources,
        status="pending_review",
    )
    return OrchestratorResult(report=report, cost=cost)


def _collect_sources(report_sections: list) -> list:
    from app.schemas.common import Finding, SourceRef

    seen: dict[str, SourceRef] = {}

    def visit(obj) -> None:
        if isinstance(obj, Finding):
            for src in obj.sources:
                seen[src.url] = src
            return
        if isinstance(obj, list):
            for item in obj:
                visit(item)
            return
        if hasattr(obj, "model_fields"):
            for field_name in obj.model_fields:
                visit(getattr(obj, field_name))

    for section in report_sections:
        visit(section)
    return list(seen.values())


__all__ = ["build_brief", "run_research", "OrchestratorResult", "PROGRESS_STAGES"]
