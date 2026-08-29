from __future__ import annotations

from datetime import datetime, timezone

import pytest

from app.agents.runner_utils import StructuredAgentResult
from app.agents.scoring import calculate_ama_score
from app.agents.tools import audience_research, chat_qa, competitor_research, offer_research
from app.core.exceptions import NotFoundError
from app.db.models import ResearchProject, ResearchReportRow, ResearchRun
from app.schemas.common import Confidence, Finding, FindingKind, SourceRef
from app.schemas.research import (
    AudienceProfile,
    CompanyAnalysis,
    Competitor,
    CompetitorList,
    MarketingOpportunities,
    MarketInsights,
    MessagingAnalysis,
    OfferAssessment,
    OfferOpportunities,
    RankedIdea,
    ResearchReport,
    StrategicRecommendations,
)
from app.services import chat_service
from app.services.cost_tracking import TokenUsage


def _fact(text: str) -> Finding:
    return Finding(
        statement=text,
        kind=FindingKind.fact,
        sources=[SourceRef(title="Src", url="https://example.com", date_accessed=datetime.now(timezone.utc), finding=text)],
    )


def _inference(text: str) -> Finding:
    return Finding(statement=text, kind=FindingKind.inference, confidence=Confidence.medium, reason="test")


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


async def _seed_project_with_report(db_session) -> ResearchProject:
    project = ResearchProject(
        owner_id=__import__("uuid").uuid4(),
        company_name="Harbour Help",
        status="pending_review",
    )
    db_session.add(project)
    await db_session.flush()

    run = ResearchRun(project_id=project.id, status="completed")
    db_session.add(run)
    await db_session.flush()

    offer = OfferOpportunities(assessment=_offer_assessment())
    report = ResearchReport(
        project_id=project.id,
        executive_summary="Solid potential.",
        company_analysis=CompanyAnalysis(positioning=[_fact("Positioned as premium.")]),
        competitors=[Competitor(name="Acme Care", services=[_fact("Offers home visits.")])],
        audience=AudienceProfile(),
        market=MarketInsights(),
        messaging=MessagingAnalysis(),
        offer=offer,
        marketing=MarketingOpportunities(),
        recommendations=StrategicRecommendations(
            priority_1=RankedIdea(rank=1, title="P1", description="d", rationale="r", confidence=Confidence.high),
            priority_2=RankedIdea(rank=2, title="P2", description="d", rationale="r", confidence=Confidence.medium),
            priority_3=RankedIdea(rank=3, title="P3", description="d", rationale="r", confidence=Confidence.low),
        ),
        ama_score=calculate_ama_score(CompanyAnalysis(), [], AudienceProfile(), MarketInsights(), offer, MarketingOpportunities()),
    )
    db_session.add(
        ResearchReportRow(
            project_id=project.id,
            run_id=run.id,
            report_json=report.model_dump(mode="json"),
            ama_score_json=report.ama_score.model_dump(mode="json"),
            status="pending_review",
        )
    )
    await db_session.commit()
    return project


@pytest.mark.asyncio
async def test_plain_question_uses_chat_qa_and_does_not_update_report(db_session, monkeypatch):
    project = await _seed_project_with_report(db_session)

    calls = {}

    async def fake_answer(*, report_json, history_text, question):
        calls["question"] = question
        calls["history_text"] = history_text
        return "Because the positioning finding was fact-backed with high confidence.", TokenUsage(10, 5)

    monkeypatch.setattr(chat_qa, "answer", fake_answer)

    result = await chat_service.handle_chat_message(db_session, project, "Why did you rank this opportunity first?")
    assert result.report_updated is False
    assert "fact-backed" in result.reply
    assert calls["question"] == "Why did you rank this opportunity first?"


@pytest.mark.asyncio
async def test_find_more_competitors_merges_new_ones_without_duplicating(db_session, monkeypatch):
    project = await _seed_project_with_report(db_session)

    async def fake_competitor_run(brief):
        return StructuredAgentResult(
            output=CompetitorList(
                competitors=[
                    Competitor(name="Acme Care"),  # duplicate of existing — should be skipped
                    Competitor(name="Bright Home Support", services=[_fact("24/7 support")]),
                ]
            ),
            usage=TokenUsage(50, 25),
        )

    monkeypatch.setattr(competitor_research, "run", fake_competitor_run)

    result = await chat_service.handle_chat_message(db_session, project, "Find more competitors.")
    assert result.report_updated is True
    assert "Bright Home Support" in result.reply
    assert "Acme Care" not in result.reply  # not reported as "new" since it was a duplicate


@pytest.mark.asyncio
async def test_deepen_audience_replaces_audience_section(db_session, monkeypatch):
    project = await _seed_project_with_report(db_session)

    async def fake_audience_run(brief):
        assert brief.scope_override is not None
        return StructuredAgentResult(output=AudienceProfile(pain_points=[_fact("Fear of inconsistent carers.")]), usage=TokenUsage(20, 10))

    monkeypatch.setattr(audience_research, "run", fake_audience_run)

    result = await chat_service.handle_chat_message(db_session, project, "Go deeper into this audience.")
    assert result.report_updated is True

    _, updated_report = await chat_service._load_report(db_session, project.id)
    assert updated_report.audience.pain_points[0].statement == "Fear of inconsistent carers."


@pytest.mark.asyncio
async def test_stronger_offer_ideas_replaces_offer_section(db_session, monkeypatch):
    project = await _seed_project_with_report(db_session)

    async def fake_offer_run(brief, company, competitors, audience):
        return StructuredAgentResult(
            output=OfferOpportunities(
                assessment=_offer_assessment(),
                offer_angles=[RankedIdea(rank=1, title="Bold new angle", description="d", rationale="r", confidence=Confidence.high)],
            ),
            usage=TokenUsage(30, 15),
        )

    monkeypatch.setattr(offer_research, "run", fake_offer_run)

    result = await chat_service.handle_chat_message(db_session, project, "Give me stronger offer ideas.")
    assert result.report_updated is True
    _, updated_report = await chat_service._load_report(db_session, project.id)
    assert updated_report.offer.offer_angles[0].title == "Bold new angle"


@pytest.mark.asyncio
async def test_scope_override_command_narrows_competitor_research(db_session, monkeypatch):
    project = await _seed_project_with_report(db_session)

    captured_scope = {}

    async def fake_competitor_run(brief):
        captured_scope["scope"] = brief.scope_override
        return StructuredAgentResult(output=CompetitorList(competitors=[Competitor(name="Sydney Home Care")]), usage=TokenUsage(10, 5))

    monkeypatch.setattr(competitor_research, "run", fake_competitor_run)

    result = await chat_service.handle_chat_message(db_session, project, "Research only Sydney.")
    assert result.report_updated is True
    assert "Sydney" in captured_scope["scope"]
    _, updated_report = await chat_service._load_report(db_session, project.id)
    assert updated_report.competitors == [Competitor(name="Sydney Home Care")]


@pytest.mark.asyncio
async def test_chat_without_a_report_raises_not_found(db_session):
    project = ResearchProject(owner_id=__import__("uuid").uuid4(), company_name="No Report Co", status="draft")
    db_session.add(project)
    await db_session.commit()

    with pytest.raises(NotFoundError):
        await chat_service.handle_chat_message(db_session, project, "What's the executive summary?")


@pytest.mark.asyncio
async def test_chat_history_is_persisted_across_turns(db_session, monkeypatch):
    project = await _seed_project_with_report(db_session)

    seen_history = []

    async def fake_answer(*, report_json, history_text, question):
        seen_history.append(history_text)
        return f"reply to: {question}", TokenUsage(1, 1)

    monkeypatch.setattr(chat_qa, "answer", fake_answer)

    await chat_service.handle_chat_message(db_session, project, "First question?")
    await chat_service.handle_chat_message(db_session, project, "Second question?")

    # second call's history should include the first turn's user+assistant messages
    assert "First question?" in seen_history[1]
    assert "reply to: First question?" in seen_history[1]
