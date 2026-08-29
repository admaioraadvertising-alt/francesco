from __future__ import annotations

from app.agents.runner_utils import StructuredAgentResult, run_structured_agent
from app.agents.tools._shared import GLOBAL_RESEARCH_RULES, brief_context_block
from app.schemas.research import CompetitorList, ResearchBrief

INSTRUCTIONS = f"""{GLOBAL_RESEARCH_RULES}

Your specific task: identify 3-6 real, currently operating competitors to
the client company (same industry/location/services where possible). For
EACH competitor you identify, research and populate:
- name, website, location
- services, positioning, main_offer, messaging, cta
- content_strategy: how they seem to approach content (blog, social, video…)
- advertising_angles: only if publicly identifiable (e.g. from their own ad
  library pages, landing pages, or public case studies) — do not guess
  what ads they might be running
- strengths, weaknesses (as observed from their public presence)
- differentiation_opportunities: where the client could differentiate,
  clearly labeled kind="recommendation" with confidence and reason

Do NOT invent a competitor that doesn't exist. If you cannot find real
competitors with confidence, return fewer (even zero) rather than making
some up — reflect that with a single Finding-free entry is not applicable;
instead simply return an empty competitors list and explain limitations are
expected to show up in the orchestrator's evidence check, not fabricated
here.
"""


async def run(brief: ResearchBrief) -> StructuredAgentResult[CompetitorList]:
    return await run_structured_agent(
        name="AMA Competitor Researcher",
        instructions=INSTRUCTIONS,
        input_text=brief_context_block(brief),
        output_type=CompetitorList,
    )
