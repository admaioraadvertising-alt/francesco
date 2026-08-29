from __future__ import annotations

from app.agents.runner_utils import StructuredAgentResult, run_structured_agent
from app.agents.tools._shared import GLOBAL_RESEARCH_RULES, brief_context_block
from app.schemas.research import AudienceProfile, CompanyAnalysis, MarketingOpportunities, ResearchBrief

CANDIDATE_CHANNELS = (
    "Meta Ads, Google Ads, Lead Magnets, Landing Pages, Email, SMS, "
    "Social Media, Video, Retargeting, Lead Nurture, Referral Strategies"
)

INSTRUCTIONS = f"""{GLOBAL_RESEARCH_RULES}

Your specific task: from this candidate list of channels — {CANDIDATE_CHANNELS}
— identify ONLY the channels most likely to matter for this specific
business, given its audience, goal, and market (do not recommend all of
them by default). For each channel you include, set relevance
(Confidence), a rationale grounded in the company/audience context
provided, and concrete recommended_actions. Leave out channels that are a
poor fit rather than padding the list.
"""


async def run(
    brief: ResearchBrief,
    company: CompanyAnalysis,
    audience: AudienceProfile,
) -> StructuredAgentResult[MarketingOpportunities]:
    context = brief_context_block(brief)
    context += "\n\nCOMPANY ANALYSIS (JSON):\n" + company.model_dump_json()
    context += "\n\nAUDIENCE PROFILE (JSON):\n" + audience.model_dump_json()
    return await run_structured_agent(
        name="AMA Marketing Researcher",
        instructions=INSTRUCTIONS,
        input_text=context,
        output_type=MarketingOpportunities,
        use_web_search=False,
    )
