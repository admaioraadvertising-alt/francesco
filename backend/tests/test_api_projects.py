from __future__ import annotations

import asyncio
from datetime import datetime, timezone

import pytest

from app.agents.orchestrator import OrchestratorResult
from app.agents.scoring import calculate_ama_score
from app.schemas.common import Confidence, FindingKind, Finding, SourceRef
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
from app.services import research_service
from app.services.cost_tracking import RunCostTracker, TokenUsage


def _fake_report(project_id) -> ResearchReport:
    def infer(text: str) -> Finding:
        return Finding(statement=text, kind=FindingKind.inference, confidence=Confidence.medium, reason="test")

    def fact(text: str) -> Finding:
        return Finding(
            statement=text,
            kind=FindingKind.fact,
            sources=[SourceRef(title="Src", url="https://example.com", date_accessed=datetime.now(timezone.utc), finding=text)],
        )

    assessment = OfferAssessment(
        is_clear=infer("clear"),
        is_specific=infer("specific"),
        has_strong_reason_to_act=infer("reason"),
        solves_meaningful_problem=infer("problem"),
        has_enough_perceived_value=infer("value"),
        has_enough_trust=infer("trust"),
    )
    offer = OfferOpportunities(assessment=assessment)
    ama_score = calculate_ama_score(
        CompanyAnalysis(), [], AudienceProfile(), MarketInsights(), offer, MarketingOpportunities()
    )
    return ResearchReport(
        project_id=project_id,
        executive_summary="Great potential here.",
        company_analysis=CompanyAnalysis(positioning=[fact("Positioned as premium.")]),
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
        ama_score=ama_score,
        sources=[SourceRef(title="Src", url="https://example.com", date_accessed=datetime.now(timezone.utc), finding="x")],
        status="pending_review",
    )


@pytest.fixture(autouse=True)
def patch_research_backend(monkeypatch, session_factory):
    monkeypatch.setattr(research_service, "AsyncSessionLocal", session_factory)

    async def fake_run_research(*, project_id, brief, on_stage_change=None):
        if on_stage_change:
            for stage in [
                "Understanding Business",
                "Researching Company",
                "Finding Competitors",
                "Analysing Audience",
                "Researching Market",
                "Identifying Opportunities",
                "Building Report",
            ]:
                await on_stage_change(stage)
        cost = RunCostTracker()
        cost.add(TokenUsage(100, 50))
        return OrchestratorResult(report=_fake_report(project_id), cost=cost)

    monkeypatch.setattr(research_service, "run_research", fake_run_research)


async def _wait_for_status(client, headers, project_id, terminal_statuses, timeout=5.0):
    elapsed = 0.0
    while elapsed < timeout:
        resp = await client.get(f"/api/projects/{project_id}/status", headers=headers)
        if resp.json()["status"] in terminal_statuses:
            return resp
        await asyncio.sleep(0.02)
        elapsed += 0.02
    raise AssertionError(f"Timed out waiting for status in {terminal_statuses}")


@pytest.mark.asyncio
async def test_project_lifecycle_create_research_report_approve(client, auth_headers):
    create = await client.post(
        "/api/projects",
        headers=auth_headers,
        json={
            "company_name": "Harbour Help",
            "website": "https://harbourhelp.example",
            "industry": "Home Care",
            "location": "Sydney",
            "services": "In-home aged care",
            "target_audience": "Adult children of elderly parents",
            "business_goal": "Generate more qualified leads",
            "notes": "Recently launched a new respite care service.",
        },
    )
    assert create.status_code == 201
    project = create.json()
    assert project["status"] == "draft"
    project_id = project["id"]

    listing = await client.get("/api/projects", headers=auth_headers)
    assert any(p["id"] == project_id for p in listing.json())

    start = await client.post(f"/api/projects/{project_id}/start-research", headers=auth_headers)
    assert start.status_code == 200
    assert start.json()["status"] == "running"

    status_resp = await _wait_for_status(client, auth_headers, project_id, {"completed", "failed"})
    assert status_resp.json()["status"] == "completed"

    report_resp = await client.get(f"/api/projects/{project_id}/report", headers=auth_headers)
    assert report_resp.status_code == 200
    body = report_resp.json()
    assert body["report"]["executive_summary"] == "Great potential here."
    assert "ama_score" in body

    approve = await client.post(
        f"/api/projects/{project_id}/approval", headers=auth_headers, json={"action": "approve"}
    )
    assert approve.status_code == 200
    assert approve.json()["status"] == "approved"


@pytest.mark.asyncio
async def test_cannot_access_another_users_project(client, auth_headers):
    create = await client.post(
        "/api/projects", headers=auth_headers, json={"company_name": "Private Co"}
    )
    project_id = create.json()["id"]

    other_register = await client.post(
        "/api/auth/register", json={"email": "other@example.com", "password": "supersecret123"}
    )
    other_headers = {"Authorization": f"Bearer {other_register.json()['access_token']}"}

    resp = await client.get(f"/api/projects/{project_id}", headers=other_headers)
    assert resp.status_code == 403


@pytest.mark.asyncio
async def test_report_not_found_before_research_runs(client, auth_headers):
    create = await client.post("/api/projects", headers=auth_headers, json={"company_name": "No Report Yet"})
    project_id = create.json()["id"]
    resp = await client.get(f"/api/projects/{project_id}/report", headers=auth_headers)
    assert resp.status_code == 404


@pytest.mark.asyncio
async def test_request_more_research_action(client, auth_headers):
    create = await client.post("/api/projects", headers=auth_headers, json={"company_name": "Needs More"})
    project_id = create.json()["id"]
    await client.post(f"/api/projects/{project_id}/start-research", headers=auth_headers)
    await _wait_for_status(client, auth_headers, project_id, {"completed", "failed"})

    resp = await client.post(
        f"/api/projects/{project_id}/approval", headers=auth_headers, json={"action": "request_more_research"}
    )
    assert resp.status_code == 200
    assert resp.json()["status"] == "more_research_requested"
