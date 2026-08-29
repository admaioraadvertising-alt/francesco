from __future__ import annotations

from app.agents.runner_utils import StructuredAgentResult, run_structured_agent
from app.agents.tools._shared import GLOBAL_RESEARCH_RULES, brief_context_block
from app.schemas.research import AudienceProfile, ResearchBrief

INSTRUCTIONS = f"""{GLOBAL_RESEARCH_RULES}

Your specific task: build a detailed customer profile for this business's
target audience, grounded in what you can actually find (the company's own
site, testimonials, competitor messaging, relevant forums/reviews,
industry research). Cover: primary_audience, secondary_audience,
pain_points, desired_outcomes, fears, frustrations, objections,
buying_triggers, common_questions, decision_factors,
emotional_motivations, language_used (actual words/phrases the audience
uses), trust_requirements.

Clearly separate OBSERVED EVIDENCE (kind="fact", cite the source — e.g. a
testimonial, review, or forum post you found) from INFERRED INSIGHTS
(kind="inference", with confidence + reason for why you believe it, e.g.
"repeated across competitor messaging and testimonials, but limited
quantitative evidence").
"""


async def run(brief: ResearchBrief) -> StructuredAgentResult[AudienceProfile]:
    return await run_structured_agent(
        name="AMA Audience Researcher",
        instructions=INSTRUCTIONS,
        input_text=brief_context_block(brief),
        output_type=AudienceProfile,
    )
