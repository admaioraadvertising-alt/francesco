from __future__ import annotations

import pytest

from app.agents.tools import chat_qa
from app.services import research_service


@pytest.fixture
def patched_chat_qa(monkeypatch):
    async def fake_answer(*, report_json, history_text, question):
        from app.services.cost_tracking import TokenUsage

        return f"Answer to: {question}", TokenUsage(5, 5)

    monkeypatch.setattr(chat_qa, "answer", fake_answer)


async def _create_project_with_completed_research(client, headers, session_factory, monkeypatch):
    from app.agents.orchestrator import OrchestratorResult
    from app.schemas.common import Confidence, Finding, FindingKind
    from app.schemas.research import (
        AudienceProfile,
        CompanyAnalysis,
        MarketingOpportunities,
        MarketInsights,
        MessagingAnalysis,
        OfferAssessment,
        OfferOpportunities,
        RankedIdea,
        ResearchReport,
        StrategicRecommendations,
    )
    from app.agents.scoring import calculate_ama_score
    from app.services.cost_tracking import RunCostTracker, TokenUsage
    import asyncio

    monkeypatch.setattr(research_service, "AsyncSessionLocal", session_factory)

    def infer(text):
        return Finding(statement=text, kind=FindingKind.inference, confidence=Confidence.medium, reason="t")

    async def fake_run_research(*, project_id, brief, on_stage_change=None):
        if on_stage_change:
            await on_stage_change("Building Report")
        assessment = OfferAssessment(
            **{n: infer(n) for n in (
                "is_clear", "is_specific", "has_strong_reason_to_act",
                "solves_meaningful_problem", "has_enough_perceived_value", "has_enough_trust",
            )}
        )
        offer = OfferOpportunities(assessment=assessment)
        report = ResearchReport(
            project_id=project_id,
            executive_summary="Summary.",
            company_analysis=CompanyAnalysis(),
            competitors=[],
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
        cost = RunCostTracker()
        cost.add(TokenUsage(10, 5))
        return OrchestratorResult(report=report, cost=cost)

    monkeypatch.setattr(research_service, "run_research", fake_run_research)

    create = await client.post("/api/projects", headers=headers, json={"company_name": "Chat Co"})
    project_id = create.json()["id"]
    await client.post(f"/api/projects/{project_id}/start-research", headers=headers)

    for _ in range(100):
        status = await client.get(f"/api/projects/{project_id}/status", headers=headers)
        if status.json()["status"] in ("completed", "failed"):
            break
        await asyncio.sleep(0.02)

    return project_id


@pytest.mark.asyncio
async def test_chat_requires_existing_report(client, auth_headers):
    create = await client.post("/api/projects", headers=auth_headers, json={"company_name": "No Report Chat Co"})
    project_id = create.json()["id"]
    resp = await client.post(f"/api/projects/{project_id}/chat", headers=auth_headers, json={"message": "Hi"})
    assert resp.status_code == 404


@pytest.mark.asyncio
async def test_chat_roundtrip_and_history(client, auth_headers, session_factory, monkeypatch, patched_chat_qa):
    project_id = await _create_project_with_completed_research(client, auth_headers, session_factory, monkeypatch)

    resp = await client.post(
        f"/api/projects/{project_id}/chat", headers=auth_headers, json={"message": "Why is this the top priority?"}
    )
    assert resp.status_code == 200
    body = resp.json()
    assert body["report_updated"] is False
    assert "Why is this the top priority?" in body["reply"]

    history = await client.get(f"/api/projects/{project_id}/chat", headers=auth_headers)
    assert history.status_code == 200
    roles = [m["role"] for m in history.json()]
    assert roles == ["user", "assistant"]
