from __future__ import annotations

import json

from app.agents.runner_utils import StructuredAgentResult, run_structured_agent
from app.agents.tools._shared import GLOBAL_RESEARCH_RULES, brief_context_block
from app.schemas.research import (
    AudienceProfile,
    CompanyAnalysis,
    Competitor,
    OfferOpportunities,
    ResearchBrief,
)

INSTRUCTIONS = f"""{GLOBAL_RESEARCH_RULES}

Your specific task: assess the client's CURRENT offer using the company,
competitor and audience research already gathered (provided below as
context). Determine, as an `assessment` (each a Finding with
kind="inference", confidence, and reason):
- is_clear, is_specific, has_strong_reason_to_act,
  solves_meaningful_problem, has_enough_perceived_value, has_enough_trust

Then generate exactly 5 offer_angles, exactly 5 lead_magnet_ideas, and
exactly 5 campaign_ideas as RankedIdea objects (rank 1-5, ordered by how
strong you believe each is, each with a rationale and confidence). Do NOT
pick a single "winning" offer for the client — rank them and explain why,
but leave the final choice to the human strategist. You may use web search
to check what similar businesses' offers/lead magnets look like, but you do
not need to re-research the company itself.
"""


def _dump_competitors(competitors: list[Competitor]) -> str:
    return json.dumps([c.model_dump(mode="json") for c in competitors])


async def run(
    brief: ResearchBrief,
    company: CompanyAnalysis,
    competitors: list[Competitor],
    audience: AudienceProfile,
) -> StructuredAgentResult[OfferOpportunities]:
    context = brief_context_block(brief)
    context += "\n\nCOMPANY ANALYSIS (JSON):\n" + company.model_dump_json()
    context += "\n\nCOMPETITORS (JSON):\n" + _dump_competitors(competitors)
    context += "\n\nAUDIENCE PROFILE (JSON):\n" + audience.model_dump_json()
    return await run_structured_agent(
        name="AMA Offer Researcher",
        instructions=INSTRUCTIONS,
        input_text=context,
        output_type=OfferOpportunities,
        use_web_search=True,
    )
