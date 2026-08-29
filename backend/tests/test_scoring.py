from __future__ import annotations

from datetime import datetime, timezone

from app.agents.scoring import calculate_ama_score
from app.schemas.common import Confidence, Finding, FindingKind, RankedIdea, SourceRef
from app.schemas.research import (
    AudienceProfile,
    CompanyAnalysis,
    Competitor,
    MarketingOpportunities,
    MarketInsights,
    ChannelOpportunity,
    OfferAssessment,
    OfferOpportunities,
)


def _fact(text: str) -> Finding:
    return Finding(
        statement=text,
        kind=FindingKind.fact,
        sources=[
            SourceRef(
                title="Source",
                url="https://example.com/a",
                date_accessed=datetime.now(timezone.utc),
                finding=text,
            )
        ],
    )


def _inference(text: str, confidence: Confidence = Confidence.high) -> Finding:
    return Finding(statement=text, kind=FindingKind.inference, confidence=confidence, reason="test reason")


def _empty_offer_assessment(confidence: Confidence = Confidence.low) -> OfferAssessment:
    dims = {}
    for name in (
        "is_clear",
        "is_specific",
        "has_strong_reason_to_act",
        "solves_meaningful_problem",
        "has_enough_perceived_value",
        "has_enough_trust",
    ):
        dims[name] = _inference(f"{name} assessment", confidence=confidence)
    return OfferAssessment(**dims)


def test_score_is_zero_for_empty_report():
    company = CompanyAnalysis()
    score = calculate_ama_score(
        company=company,
        competitors=[],
        audience=AudienceProfile(),
        market=MarketInsights(),
        offer=OfferOpportunities(assessment=_empty_offer_assessment()),
        marketing=MarketingOpportunities(),
    )
    assert score.overall == 0
    assert len(score.categories) == 8
    for category in score.categories:
        assert category.score == 0
        assert category.criteria_missed


def test_score_improves_with_more_evidence():
    company = CompanyAnalysis(
        positioning=[_fact("Positioned as the premium option.")],
        value_proposition=[_fact("Promises same-day service.")],
        trust_signals=[_fact("Accredited by industry body.")],
        testimonials=[_fact("5-star reviews on Google.")],
        website_strengths=[_fact("Clear CTAs above the fold.")],
        calls_to_action=[_fact("Book a free consultation.")],
    )
    competitor = Competitor(
        name="Acme Competitor",
        differentiation_opportunities=[
            Finding(
                statement="Client could differentiate on turnaround time.",
                kind=FindingKind.recommendation,
                confidence=Confidence.high,
                reason="Competitor is slower per their own site copy.",
            )
        ],
        content_strategy=[_fact("Publishes weekly blog posts.")],
    )
    market = MarketInsights(market_gaps=[_fact("No competitor offers 24/7 support.")])
    offer = OfferOpportunities(
        assessment=_empty_offer_assessment(confidence=Confidence.high),
        offer_angles=[RankedIdea(rank=1, title="Angle", description="d", rationale="r", confidence=Confidence.high)],
        lead_magnet_ideas=[RankedIdea(rank=1, title="Magnet", description="d", rationale="r", confidence=Confidence.high)],
        campaign_ideas=[RankedIdea(rank=1, title="Campaign", description="d", rationale="r", confidence=Confidence.high)],
    )
    marketing = MarketingOpportunities(
        channels=[
            ChannelOpportunity(channel="Email", relevance=Confidence.high, rationale="r", recommended_actions=["a"]),
            ChannelOpportunity(channel="SMS", relevance=Confidence.medium, rationale="r", recommended_actions=["a"]),
            ChannelOpportunity(channel="Retargeting", relevance=Confidence.high, rationale="r", recommended_actions=["a"]),
        ]
    )
    audience = AudienceProfile(decision_factors=[_fact("Price is the top decision factor.")])

    score = calculate_ama_score(
        company=company,
        competitors=[competitor],
        audience=audience,
        market=market,
        offer=offer,
        marketing=marketing,
    )
    assert score.overall > 0
    by_name = {c.name: c for c in score.categories}
    assert by_name["Trust"].score > 0
    assert by_name["Website"].score > 0
    assert by_name["Offer"].score > 0


def test_scoring_is_deterministic():
    company = CompanyAnalysis(positioning=[_fact("Positioned as the premium option.")])
    kwargs = dict(
        company=company,
        competitors=[],
        audience=AudienceProfile(),
        market=MarketInsights(),
        offer=OfferOpportunities(assessment=_empty_offer_assessment()),
        marketing=MarketingOpportunities(),
    )
    first = calculate_ama_score(**kwargs)
    second = calculate_ama_score(**kwargs)
    assert first.model_dump() == second.model_dump()
