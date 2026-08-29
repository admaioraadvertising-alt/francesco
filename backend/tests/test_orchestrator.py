from __future__ import annotations

from datetime import datetime, timezone
from uuid import uuid4

import pytest

from app.agents import orchestrator
from app.agents.runner_utils import StructuredAgentResult
from app.agents.tools import (
    audience_research,
    company_research,
    competitor_research,
    market_research,
    marketing_research,
    offer_research,
    synthesis,
)
from app.schemas.common import Confidence, Finding, FindingKind, RankedIdea, SourceRef
from app.schemas.research import (
    AudienceProfile,
    CompanyAnalysis,
    Competitor,
    CompetitorList,
    FinalSynthesis,
    MarketingOpportunities,
    MarketInsights,
    MessagingAnalysis,
    OfferAssessment,
    OfferOpportunities,
    StrategicRecommendations,
)
from app.services.cost_tracking import TokenUsage


def _fact(text: str) -> Finding:
    return Finding(
        statement=text,
        kind=FindingKind.fact,
        sources=[
            SourceRef(title="Source", url="https://example.com", date_accessed=datetime.now(timezone.utc), finding=text)
        ],
    )


def _inference(text: str) -> Finding:
    return Finding(statement=text, kind=FindingKind.inference, confidence=Confidence.medium, reason="test reason")


def _offer_assessment() -> OfferAssessment:
    fields = {
        name: _inference(name)
        for name in (
            "is_clear",
            "is_specific",
            "has_strong_reason_to_act",
            "solves_meaningful_problem",
            "has_enough_perceived_value",
            "has_enough_trust",
        )
    }
    return OfferAssessment(**fields)


@pytest.fixture(autouse=True)
def mock_agent_tools(monkeypatch):
    async def fake_company_run(brief):
        return StructuredAgentResult(
            output=CompanyAnalysis(positioning=[_fact("Positioned as premium.")]),
            usage=TokenUsage(100, 50),
        )

    async def fake_competitor_run(brief):
        return StructuredAgentResult(
            output=CompetitorList(competitors=[Competitor(name="Acme", services=[_fact("Offers consulting.")])]),
            usage=TokenUsage(120, 60),
        )

    async def fake_audience_run(brief):
        return StructuredAgentResult(output=AudienceProfile(pain_points=[_fact("Time-poor customers.")]), usage=TokenUsage(80, 40))

    async def fake_market_run(brief):
        return StructuredAgentResult(output=MarketInsights(major_trends=[_fact("Shift to online booking.")]), usage=TokenUsage(90, 45))

    async def fake_offer_run(brief, company, competitors, audience):
        return StructuredAgentResult(
            output=OfferOpportunities(
                assessment=_offer_assessment(),
                offer_angles=[RankedIdea(rank=1, title="A", description="d", rationale="r", confidence=Confidence.high)],
                lead_magnet_ideas=[RankedIdea(rank=1, title="B", description="d", rationale="r", confidence=Confidence.high)],
                campaign_ideas=[RankedIdea(rank=1, title="C", description="d", rationale="r", confidence=Confidence.high)],
            ),
            usage=TokenUsage(70, 35),
        )

    async def fake_marketing_run(brief, company, audience):
        return StructuredAgentResult(output=MarketingOpportunities(channels=[]), usage=TokenUsage(60, 30))

    async def fake_synthesis_run(brief, company, competitors, audience, market, offer, marketing, ama_score):
        return StructuredAgentResult(
            output=FinalSynthesis(
                executive_summary="Summary text.",
                messaging=MessagingAnalysis(),
                recommendations=StrategicRecommendations(
                    priority_1=RankedIdea(rank=1, title="P1", description="d", rationale="r", confidence=Confidence.high),
                    priority_2=RankedIdea(rank=2, title="P2", description="d", rationale="r", confidence=Confidence.medium),
                    priority_3=RankedIdea(rank=3, title="P3", description="d", rationale="r", confidence=Confidence.low),
                    risks_requiring_human_review=["Low sample size of testimonials."],
                ),
            ),
            usage=TokenUsage(200, 100),
        )

    monkeypatch.setattr(company_research, "run", fake_company_run)
    monkeypatch.setattr(competitor_research, "run", fake_competitor_run)
    monkeypatch.setattr(audience_research, "run", fake_audience_run)
    monkeypatch.setattr(market_research, "run", fake_market_run)
    monkeypatch.setattr(offer_research, "run", fake_offer_run)
    monkeypatch.setattr(marketing_research, "run", fake_marketing_run)
    monkeypatch.setattr(synthesis, "run", fake_synthesis_run)


@pytest.mark.asyncio
async def test_orchestrator_runs_all_stages_in_order():
    brief = orchestrator.build_brief(
        company_name="Harbour Help",
        website="https://harbourhelp.example",
        industry="Home Care",
        location="Sydney",
        services="In-home support",
        target_audience="Families of elderly parents",
        business_goal="More qualified leads",
        notes=None,
    )

    seen_stages: list[str] = []

    async def on_stage_change(stage: str) -> None:
        seen_stages.append(stage)

    result = await orchestrator.run_research(project_id=uuid4(), brief=brief, on_stage_change=on_stage_change)

    assert seen_stages == [
        "Understanding Business",
        "Researching Company",
        "Finding Competitors",
        "Analysing Audience",
        "Researching Market",
        "Identifying Opportunities",
        "Building Report",
    ]

    report = result.report
    assert report.executive_summary == "Summary text."
    assert report.company_analysis.positioning[0].statement == "Positioned as premium."
    assert len(report.competitors) == 1
    assert report.ama_score.overall >= 0
    assert len(report.sources) >= 1  # cross-checked facts retained as sources

    # cost aggregated across every mocked agent call
    assert result.cost.usage.input_tokens == 100 + 120 + 80 + 90 + 70 + 60 + 200
    assert result.cost.usage.output_tokens == 50 + 60 + 40 + 45 + 35 + 30 + 100


@pytest.mark.asyncio
async def test_cross_check_upgrades_confidence_for_multi_sourced_facts():
    brief = orchestrator.build_brief(
        company_name="Novara Care",
        website=None,
        industry=None,
        location=None,
        services=None,
        target_audience=None,
        business_goal=None,
        notes=None,
    )
    result = await orchestrator.run_research(project_id=uuid4(), brief=brief)
    # single-source fact -> confidence should be set to "medium" by cross-check
    assert result.report.company_analysis.positioning[0].confidence == Confidence.medium
