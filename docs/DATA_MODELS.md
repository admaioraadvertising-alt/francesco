# Data Models (Pydantic)

These live in `backend/app/schemas/`. This is the "contract" future Growth
OS agents will consume, so field names are deliberately explicit rather than
abbreviated.

```python
class Confidence(str, Enum):
    high = "high"
    medium = "medium"
    low = "low"

class FindingKind(str, Enum):
    fact = "fact"
    inference = "inference"
    recommendation = "recommendation"

class SourceRef(BaseModel):
    title: str
    url: str
    date_accessed: datetime
    finding: str   # what this source supports

class Finding(BaseModel):
    statement: str
    kind: FindingKind
    confidence: Confidence | None = None   # required for inference/recommendation
    reason: str | None = None              # required for inference/recommendation
    sources: list[SourceRef] = []          # required non-empty for kind=fact

    @model_validator(mode="after")
    def _validate(self):
        if self.kind == "fact" and not self.sources:
            raise ValueError("fact findings must cite at least one source")
        if self.kind in ("inference", "recommendation") and (self.confidence is None or self.reason is None):
            raise ValueError("inference/recommendation findings require confidence and reason")
        return self

class ResearchBrief(BaseModel):
    company_name: str
    website: HttpUrl | None
    industry: str | None
    location: str | None
    services: str | None
    target_audience: str | None
    business_goal: str | None
    notes: str | None
    document_context: list[str] = []       # extracted text excerpts
    scope_override: str | None = None      # e.g. "Research only Sydney"

class CompanyAnalysis(BaseModel):
    what_they_do: list[Finding]
    services: list[Finding]
    locations: list[Finding]
    positioning: list[Finding]
    value_proposition: list[Finding]
    pricing: list[Finding]
    target_audience: list[Finding]
    trust_signals: list[Finding]
    testimonials: list[Finding]
    website_strengths: list[Finding]
    website_weaknesses: list[Finding]
    calls_to_action: list[Finding]
    brand_messaging: list[Finding]

class Competitor(BaseModel):
    name: str
    website: str | None
    location: str | None
    services: list[Finding]
    positioning: list[Finding]
    main_offer: list[Finding]
    messaging: list[Finding]
    cta: list[Finding]
    content_strategy: list[Finding]
    advertising_angles: list[Finding]
    strengths: list[Finding]
    weaknesses: list[Finding]
    differentiation_opportunities: list[Finding]

class AudienceProfile(BaseModel):
    primary_audience: list[Finding]
    secondary_audience: list[Finding]
    pain_points: list[Finding]
    desired_outcomes: list[Finding]
    fears: list[Finding]
    frustrations: list[Finding]
    objections: list[Finding]
    buying_triggers: list[Finding]
    common_questions: list[Finding]
    decision_factors: list[Finding]
    emotional_motivations: list[Finding]
    language_used: list[Finding]
    trust_requirements: list[Finding]

class MarketInsights(BaseModel):
    current_market: list[Finding]
    major_trends: list[Finding]
    customer_expectations: list[Finding]
    opportunities: list[Finding]
    threats: list[Finding]
    competitive_intensity: list[Finding]
    market_gaps: list[Finding]
    emerging_changes: list[Finding]
    relevant_regulation: list[Finding]

class OfferAssessment(BaseModel):
    is_clear: Finding
    is_specific: Finding
    has_strong_reason_to_act: Finding
    solves_meaningful_problem: Finding
    has_enough_perceived_value: Finding
    has_enough_trust: Finding

class RankedIdea(BaseModel):
    rank: int
    title: str
    description: str
    rationale: str
    confidence: Confidence

class OfferOpportunities(BaseModel):
    assessment: OfferAssessment
    offer_angles: list[RankedIdea]          # exactly 5, ranked, not auto-selected
    lead_magnet_ideas: list[RankedIdea]     # exactly 5
    campaign_ideas: list[RankedIdea]        # exactly 5

class ChannelOpportunity(BaseModel):
    channel: str     # Meta Ads | Google Ads | Email | SMS | ... 
    relevance: Confidence
    rationale: str
    recommended_actions: list[str]

class MarketingOpportunities(BaseModel):
    channels: list[ChannelOpportunity]   # only the channels that matter, not all of them

class MessagingAnalysis(BaseModel):
    current_messaging_summary: list[Finding]
    gaps_identified: list[Finding]

class StrategicRecommendations(BaseModel):
    priority_1: RankedIdea
    priority_2: RankedIdea
    priority_3: RankedIdea
    risks_requiring_human_review: list[str]

class ScoreCategory(BaseModel):
    name: str            # Positioning | Offer | Trust | Website | Acquisition | Content | Follow-up Opportunity | Competitive Differentiation
    score: int            # 0-100
    criteria_met: list[str]
    criteria_missed: list[str]
    explanation: str

class AMAResearchScore(BaseModel):
    overall: int           # average of categories
    categories: list[ScoreCategory]

class ResearchReport(BaseModel):
    project_id: UUID
    generated_at: datetime
    executive_summary: str
    company_analysis: CompanyAnalysis
    competitors: list[Competitor]
    audience: AudienceProfile
    market: MarketInsights
    messaging: MessagingAnalysis
    offer: OfferOpportunities
    marketing: MarketingOpportunities
    recommendations: StrategicRecommendations
    ama_score: AMAResearchScore
    sources: list[SourceRef]
    status: Literal["pending_review", "approved", "needs_more_research"]
```

Downstream-agent contract: `ResearchReport.model_dump_json()` is the exact
payload `AMA Growth Strategist` would receive. Nothing about it depends on
FastAPI, the DB, or the frontend, so it can be reused unchanged in a future
multi-agent runner (e.g. as one agent's `output_type` feeding the next
agent's input).
