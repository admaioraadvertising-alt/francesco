from __future__ import annotations

import json

from app.agents.runner_utils import StructuredAgentResult, run_structured_agent
from app.agents.tools._shared import GLOBAL_RESEARCH_RULES, brief_context_block
from app.schemas.research import (
    AMAResearchScore,
    AudienceProfile,
    CompanyAnalysis,
    Competitor,
    FinalSynthesis,
    MarketingOpportunities,
    MarketInsights,
    OfferOpportunities,
    ResearchBrief,
)

INSTRUCTIONS = f"""{GLOBAL_RESEARCH_RULES}

Your specific task: you are given the FULL set of research already
gathered (company, competitors, audience, market, offer, marketing — all
as JSON below) plus the AMA Research Score already computed. Do NOT search
the web or invent anything new. Synthesize:

- executive_summary: a short (150-250 word) overview of the most important
  findings, written for a marketing strategist deciding what to do next.
- messaging: current_messaging_summary (what the client currently says) and
  gaps_identified (where it falls short vs. the audience/competitors) —
  each a Finding grounded in the provided data (kind="inference" is fine
  here since you're synthesizing, not searching; still include confidence
  and reason).
- recommendations: priority_1/2/3 (RankedIdea, rank=1/2/3) — what AMA
  should focus on first/second/third, and risks_requiring_human_review: a
  list of specific things a human strategist must sanity-check before
  acting (e.g. low-confidence findings, thin evidence, assumptions).

Base everything strictly on the provided JSON — do not add new claims.
"""


async def run(
    brief: ResearchBrief,
    company: CompanyAnalysis,
    competitors: list[Competitor],
    audience: AudienceProfile,
    market: MarketInsights,
    offer: OfferOpportunities,
    marketing: MarketingOpportunities,
    ama_score: AMAResearchScore,
) -> StructuredAgentResult[FinalSynthesis]:
    context = brief_context_block(brief)
    context += "\n\nCOMPANY ANALYSIS (JSON):\n" + company.model_dump_json()
    context += "\n\nCOMPETITORS (JSON):\n" + json.dumps([c.model_dump(mode="json") for c in competitors])
    context += "\n\nAUDIENCE PROFILE (JSON):\n" + audience.model_dump_json()
    context += "\n\nMARKET INSIGHTS (JSON):\n" + market.model_dump_json()
    context += "\n\nOFFER OPPORTUNITIES (JSON):\n" + offer.model_dump_json()
    context += "\n\nMARKETING OPPORTUNITIES (JSON):\n" + marketing.model_dump_json()
    context += "\n\nAMA RESEARCH SCORE (JSON):\n" + ama_score.model_dump_json()
    return await run_structured_agent(
        name="AMA Research Synthesizer",
        instructions=INSTRUCTIONS,
        input_text=context,
        output_type=FinalSynthesis,
        use_web_search=False,
    )
