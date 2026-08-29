from __future__ import annotations

from app.agents.runner_utils import StructuredAgentResult, run_structured_agent
from app.agents.tools._shared import GLOBAL_RESEARCH_RULES, brief_context_block
from app.schemas.research import CompanyAnalysis, ResearchBrief

INSTRUCTIONS = f"""{GLOBAL_RESEARCH_RULES}

Your specific task: research the client company itself using its website
and any other reliable sources you can find. Cover:
- what_they_do: a plain description of the business
- services: the specific services/products offered
- locations: where they operate/serve
- positioning: how they position themselves vs. alternatives
- value_proposition: the core promise they make to customers
- pricing: publicly available pricing info (empty list + inference/low
  confidence if not public — do not guess numbers)
- target_audience: who the site/messaging seems to be speaking to
- trust_signals: certifications, awards, years in business, press mentions
- testimonials: real customer quotes/reviews you found
- website_strengths: what the website does well (clarity, UX, proof, etc.)
- website_weaknesses: what's missing or weak
- calls_to_action: the actual CTAs used on the site
- brand_messaging: recurring themes/phrases in how they talk about themselves

Populate the CompanyAnalysis object. Every list may be empty if you truly
found nothing reliable — never fabricate to fill a field.
"""


async def run(brief: ResearchBrief) -> StructuredAgentResult[CompanyAnalysis]:
    return await run_structured_agent(
        name="AMA Company Researcher",
        instructions=INSTRUCTIONS,
        input_text=brief_context_block(brief),
        output_type=CompanyAnalysis,
    )
