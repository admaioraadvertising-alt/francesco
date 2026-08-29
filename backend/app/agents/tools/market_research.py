from __future__ import annotations

from app.agents.runner_utils import StructuredAgentResult, run_structured_agent
from app.agents.tools._shared import GLOBAL_RESEARCH_RULES, brief_context_block
from app.schemas.research import MarketInsights, ResearchBrief

INSTRUCTIONS = f"""{GLOBAL_RESEARCH_RULES}

Your specific task: research the market this business operates in. Cover:
current_market, major_trends, customer_expectations, opportunities,
threats, competitive_intensity, market_gaps, emerging_changes, and
relevant_regulation (only if applicable to this industry/location — e.g.
licensing, compliance, or legislation changes).

ALL time-sensitive claims (trends, regulation, market size/growth) MUST be
kind="fact" with a real, dated source — if you cannot find a dated, recent
source for a time-sensitive claim, do not state it as current; instead
represent it as an inference with a note about the evidence limitation, or
omit it.
"""


async def run(brief: ResearchBrief) -> StructuredAgentResult[MarketInsights]:
    return await run_structured_agent(
        name="AMA Market Researcher",
        instructions=INSTRUCTIONS,
        input_text=brief_context_block(brief),
        output_type=MarketInsights,
    )
