"""AMA Research Score — deterministic, rule-based scoring.

The brief requires: "Do not make the scores arbitrary. Create scoring
criteria in the code. Explain why each score was assigned." So every
category here is a fixed list of checks, each worth a documented number of
points, computed the same way on every run from the report data that's
already been gathered (never a separate "please rate this 0-100" LLM call).
Every check function returns (passed: bool, criterion_label: str) so the
category's `criteria_met` / `criteria_missed` / `explanation` are generated
directly from what actually ran, not written by an LLM after the fact.
"""
from __future__ import annotations

from collections.abc import Callable, Sequence
from dataclasses import dataclass

from app.schemas.common import Confidence, Finding, FindingKind
from app.schemas.research import (
    AMAResearchScore,
    AudienceProfile,
    CompanyAnalysis,
    Competitor,
    MarketingOpportunities,
    MarketInsights,
    OfferOpportunities,
    ScoreCategory,
)


def _has_findings(*groups: Sequence[Finding]) -> bool:
    return any(len(g) > 0 for g in groups)


def _has_fact(*groups: Sequence[Finding]) -> bool:
    return any(f.kind == FindingKind.fact for g in groups for f in g)


def _confidence_weight(confidence: Confidence | None) -> float:
    return {Confidence.high: 1.0, Confidence.medium: 0.6, Confidence.low: 0.2}.get(confidence, 0.0)


def _high_confidence_share(*groups: Sequence[Finding], min_count: int = 1) -> bool:
    findings = [f for g in groups for f in g if f.confidence is not None]
    if len(findings) < min_count:
        return False
    avg = sum(_confidence_weight(f.confidence) for f in findings) / len(findings)
    return avg >= 0.6


@dataclass(frozen=True)
class Criterion:
    label: str
    points: int
    check: Callable[["ScoringInput"], bool]


@dataclass
class ScoringInput:
    company: CompanyAnalysis
    competitors: list[Competitor]
    audience: AudienceProfile
    market: MarketInsights
    offer: OfferOpportunities
    marketing: MarketingOpportunities


def _positioning_criteria() -> list[Criterion]:
    return [
        Criterion("A clear positioning statement was found", 20, lambda s: _has_findings(s.company.positioning)),
        Criterion("A value proposition was found", 20, lambda s: _has_findings(s.company.value_proposition)),
        Criterion(
            "Positioning findings are backed by fact-level evidence",
            20,
            lambda s: _has_fact(s.company.positioning, s.company.value_proposition),
        ),
        Criterion("A market gap the positioning could exploit was identified", 20, lambda s: _has_findings(s.market.market_gaps)),
        Criterion(
            "At least one competitor differentiation opportunity was identified",
            20,
            lambda s: any(_has_findings(c.differentiation_opportunities) for c in s.competitors),
        ),
    ]


def _offer_criteria() -> list[Criterion]:
    def dim_confident(attr: str) -> Callable[["ScoringInput"], bool]:
        return lambda s: _confidence_weight(getattr(s.offer.assessment, attr).confidence) >= 0.6

    return [
        Criterion("Offer is clear (assessed with medium+ confidence)", 17, dim_confident("is_clear")),
        Criterion("Offer is specific (assessed with medium+ confidence)", 17, dim_confident("is_specific")),
        Criterion("There is a strong reason to act", 17, dim_confident("has_strong_reason_to_act")),
        Criterion("The offer solves a meaningful problem", 17, dim_confident("solves_meaningful_problem")),
        Criterion("There is enough perceived value", 16, dim_confident("has_enough_perceived_value")),
        Criterion("There is enough trust to support the offer", 16, dim_confident("has_enough_trust")),
    ]


def _trust_criteria() -> list[Criterion]:
    return [
        Criterion("Trust signals were found on the company's own site", 25, lambda s: _has_findings(s.company.trust_signals)),
        Criterion("Testimonials or reviews were found", 25, lambda s: _has_findings(s.company.testimonials)),
        Criterion("Trust signals are backed by fact-level evidence", 25, lambda s: _has_fact(s.company.trust_signals, s.company.testimonials)),
        Criterion(
            "Offer-level trust assessment is medium/high confidence",
            25,
            lambda s: _confidence_weight(s.offer.assessment.has_enough_trust.confidence) >= 0.6,
        ),
    ]


def _website_criteria() -> list[Criterion]:
    def net_positive(s: ScoringInput) -> bool:
        return len(s.company.website_strengths) >= len(s.company.website_weaknesses) and _has_findings(
            s.company.website_strengths
        )

    return [
        Criterion("Website strengths were identified", 25, lambda s: _has_findings(s.company.website_strengths)),
        Criterion("Website weaknesses were reviewed (not skipped)", 25, lambda s: _has_findings(s.company.website_weaknesses)),
        Criterion("Clear calls to action were found on the website", 25, lambda s: _has_findings(s.company.calls_to_action)),
        Criterion("Strengths outweigh (or match) weaknesses found", 25, net_positive),
    ]


def _acquisition_criteria() -> list[Criterion]:
    def relevant_channels(min_count: int) -> Callable[["ScoringInput"], bool]:
        return lambda s: sum(1 for c in s.marketing.channels if c.relevance in (Confidence.high, Confidence.medium)) >= min_count

    return [
        Criterion("At least one high/medium-relevance acquisition channel identified", 25, relevant_channels(1)),
        Criterion("At least three relevant acquisition channels identified", 25, relevant_channels(3)),
        Criterion("At least one ranked offer angle was produced", 25, lambda s: len(s.offer.offer_angles) > 0),
        Criterion("At least one ranked lead magnet idea was produced", 25, lambda s: len(s.offer.lead_magnet_ideas) > 0),
    ]


def _content_criteria() -> list[Criterion]:
    return [
        Criterion(
            "Competitor content strategy was reviewed for at least one competitor",
            34,
            lambda s: any(_has_findings(c.content_strategy) for c in s.competitors),
        ),
        Criterion("At least one campaign idea was produced", 33, lambda s: len(s.offer.campaign_ideas) > 0),
        Criterion(
            "Campaign ideas include at least one high-confidence idea",
            33,
            lambda s: any(i.confidence == Confidence.high for i in s.offer.campaign_ideas),
        ),
    ]


def _followup_criteria() -> list[Criterion]:
    def has_channel(*names: str) -> Callable[["ScoringInput"], bool]:
        lowered = {n.lower() for n in names}
        return lambda s: any(c.channel.lower() in lowered for c in s.marketing.channels)

    return [
        Criterion("Email follow-up opportunity was assessed", 25, has_channel("email")),
        Criterion("SMS follow-up opportunity was assessed", 25, has_channel("sms")),
        Criterion("Retargeting opportunity was assessed", 25, has_channel("retargeting")),
        Criterion("Lead nurture opportunity was assessed", 25, has_channel("lead nurture", "lead nurturing")),
    ]


def _differentiation_criteria() -> list[Criterion]:
    return [
        Criterion("At least two competitors were analysed", 25, lambda s: len(s.competitors) >= 2),
        Criterion("At least three competitors were analysed", 25, lambda s: len(s.competitors) >= 3),
        Criterion(
            "Differentiation opportunities were found across competitors",
            25,
            lambda s: sum(1 for c in s.competitors if _has_findings(c.differentiation_opportunities)) >= 1,
        ),
        Criterion(
            "Audience decision factors were connected to the competitive landscape",
            25,
            lambda s: _has_findings(s.audience.decision_factors) and len(s.competitors) >= 1,
        ),
    ]


CATEGORY_DEFINITIONS: dict[str, Callable[[], list[Criterion]]] = {
    "Positioning": _positioning_criteria,
    "Offer": _offer_criteria,
    "Trust": _trust_criteria,
    "Website": _website_criteria,
    "Acquisition": _acquisition_criteria,
    "Content": _content_criteria,
    "Follow-up Opportunity": _followup_criteria,
    "Competitive Differentiation": _differentiation_criteria,
}


def _score_category(name: str, criteria: list[Criterion], data: ScoringInput) -> ScoreCategory:
    met: list[str] = []
    missed: list[str] = []
    total = 0
    for criterion in criteria:
        if criterion.check(data):
            met.append(criterion.label)
            total += criterion.points
        else:
            missed.append(criterion.label)

    if met and missed:
        explanation = (
            f"{len(met)}/{len(criteria)} criteria met. Strong on: {met[0].lower()}. "
            f"Missing: {missed[0].lower()}."
        )
    elif met:
        explanation = f"All {len(criteria)} criteria met based on the evidence gathered."
    else:
        explanation = "No criteria were met — insufficient evidence was found for this category."

    return ScoreCategory(
        name=name,
        score=min(100, total),
        criteria_met=met,
        criteria_missed=missed,
        explanation=explanation,
    )


def calculate_ama_score(
    company: CompanyAnalysis,
    competitors: list[Competitor],
    audience: AudienceProfile,
    market: MarketInsights,
    offer: OfferOpportunities,
    marketing: MarketingOpportunities,
) -> AMAResearchScore:
    data = ScoringInput(
        company=company, competitors=competitors, audience=audience, market=market, offer=offer, marketing=marketing
    )
    categories = [
        _score_category(name, builder(), data) for name, builder in CATEGORY_DEFINITIONS.items()
    ]
    overall = round(sum(c.score for c in categories) / len(categories)) if categories else 0
    return AMAResearchScore(overall=overall, categories=categories)
