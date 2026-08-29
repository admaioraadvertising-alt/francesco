"""The research report data model — see docs/DATA_MODELS.md.

This is the contract: `ResearchReport.model_dump_json()` is exactly what a
future AMA Growth Strategist agent would consume. It does not import
FastAPI, SQLAlchemy, or anything agent-framework-specific.
"""
from __future__ import annotations

from datetime import datetime, timezone
from typing import Literal
from uuid import UUID

from pydantic import BaseModel, Field

from app.schemas.common import Confidence, Finding, RankedIdea, SourceRef


class ResearchBrief(BaseModel):
    """STEP 1/2 output: the normalized research request."""

    company_name: str
    website: str | None = None
    industry: str | None = None
    location: str | None = None
    services: str | None = None
    target_audience: str | None = None
    business_goal: str | None = None
    notes: str | None = None
    document_context: list[str] = Field(default_factory=list)
    scope_override: str | None = Field(
        default=None,
        description="Narrows a run, e.g. 'Research only Sydney' from a chat command.",
    )


# --- Company ---


class CompanyAnalysis(BaseModel):
    what_they_do: list[Finding] = Field(default_factory=list)
    services: list[Finding] = Field(default_factory=list)
    locations: list[Finding] = Field(default_factory=list)
    positioning: list[Finding] = Field(default_factory=list)
    value_proposition: list[Finding] = Field(default_factory=list)
    pricing: list[Finding] = Field(default_factory=list)
    target_audience: list[Finding] = Field(default_factory=list)
    trust_signals: list[Finding] = Field(default_factory=list)
    testimonials: list[Finding] = Field(default_factory=list)
    website_strengths: list[Finding] = Field(default_factory=list)
    website_weaknesses: list[Finding] = Field(default_factory=list)
    calls_to_action: list[Finding] = Field(default_factory=list)
    brand_messaging: list[Finding] = Field(default_factory=list)


# --- Competitors ---


class Competitor(BaseModel):
    name: str
    website: str | None = None
    location: str | None = None
    services: list[Finding] = Field(default_factory=list)
    positioning: list[Finding] = Field(default_factory=list)
    main_offer: list[Finding] = Field(default_factory=list)
    messaging: list[Finding] = Field(default_factory=list)
    cta: list[Finding] = Field(default_factory=list)
    content_strategy: list[Finding] = Field(default_factory=list)
    advertising_angles: list[Finding] = Field(default_factory=list)
    strengths: list[Finding] = Field(default_factory=list)
    weaknesses: list[Finding] = Field(default_factory=list)
    differentiation_opportunities: list[Finding] = Field(default_factory=list)


class CompetitorList(BaseModel):
    """Container so a single LLM structured-output call can return many competitors."""

    competitors: list[Competitor] = Field(default_factory=list)


# --- Audience ---


class AudienceProfile(BaseModel):
    primary_audience: list[Finding] = Field(default_factory=list)
    secondary_audience: list[Finding] = Field(default_factory=list)
    pain_points: list[Finding] = Field(default_factory=list)
    desired_outcomes: list[Finding] = Field(default_factory=list)
    fears: list[Finding] = Field(default_factory=list)
    frustrations: list[Finding] = Field(default_factory=list)
    objections: list[Finding] = Field(default_factory=list)
    buying_triggers: list[Finding] = Field(default_factory=list)
    common_questions: list[Finding] = Field(default_factory=list)
    decision_factors: list[Finding] = Field(default_factory=list)
    emotional_motivations: list[Finding] = Field(default_factory=list)
    language_used: list[Finding] = Field(default_factory=list)
    trust_requirements: list[Finding] = Field(default_factory=list)


# --- Market ---


class MarketInsights(BaseModel):
    current_market: list[Finding] = Field(default_factory=list)
    major_trends: list[Finding] = Field(default_factory=list)
    customer_expectations: list[Finding] = Field(default_factory=list)
    opportunities: list[Finding] = Field(default_factory=list)
    threats: list[Finding] = Field(default_factory=list)
    competitive_intensity: list[Finding] = Field(default_factory=list)
    market_gaps: list[Finding] = Field(default_factory=list)
    emerging_changes: list[Finding] = Field(default_factory=list)
    relevant_regulation: list[Finding] = Field(default_factory=list)


# --- Offer ---


class OfferAssessment(BaseModel):
    is_clear: Finding
    is_specific: Finding
    has_strong_reason_to_act: Finding
    solves_meaningful_problem: Finding
    has_enough_perceived_value: Finding
    has_enough_trust: Finding


class OfferOpportunities(BaseModel):
    assessment: OfferAssessment
    offer_angles: list[RankedIdea] = Field(default_factory=list, max_length=5)
    lead_magnet_ideas: list[RankedIdea] = Field(default_factory=list, max_length=5)
    campaign_ideas: list[RankedIdea] = Field(default_factory=list, max_length=5)


# --- Marketing ---


class ChannelOpportunity(BaseModel):
    channel: str
    relevance: Confidence
    rationale: str
    recommended_actions: list[str] = Field(default_factory=list)


class MarketingOpportunities(BaseModel):
    channels: list[ChannelOpportunity] = Field(default_factory=list)


# --- Messaging ---


class MessagingAnalysis(BaseModel):
    current_messaging_summary: list[Finding] = Field(default_factory=list)
    gaps_identified: list[Finding] = Field(default_factory=list)


# --- Strategic recommendations ---


class StrategicRecommendations(BaseModel):
    priority_1: RankedIdea
    priority_2: RankedIdea
    priority_3: RankedIdea
    risks_requiring_human_review: list[str] = Field(default_factory=list)


class FinalSynthesis(BaseModel):
    """The last LLM call's output: reasoning over already-gathered findings,
    no new web search needed."""

    executive_summary: str
    messaging: MessagingAnalysis
    recommendations: StrategicRecommendations


# --- AMA Research Score ---


class ScoreCategory(BaseModel):
    name: str
    score: int = Field(ge=0, le=100)
    criteria_met: list[str] = Field(default_factory=list)
    criteria_missed: list[str] = Field(default_factory=list)
    explanation: str


class AMAResearchScore(BaseModel):
    overall: int = Field(ge=0, le=100)
    categories: list[ScoreCategory] = Field(default_factory=list)


# --- Final report ---

ReportStatus = Literal["pending_review", "approved", "needs_more_research"]


class ResearchReport(BaseModel):
    project_id: UUID
    generated_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
    executive_summary: str
    company_analysis: CompanyAnalysis
    competitors: list[Competitor] = Field(default_factory=list)
    audience: AudienceProfile
    market: MarketInsights
    messaging: MessagingAnalysis
    offer: OfferOpportunities
    marketing: MarketingOpportunities
    recommendations: StrategicRecommendations
    ama_score: AMAResearchScore
    sources: list[SourceRef] = Field(default_factory=list)
    status: ReportStatus = "pending_review"
