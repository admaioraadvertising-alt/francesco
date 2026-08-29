"""Rules shared by every research tool's system instructions."""
from __future__ import annotations

from app.schemas.research import ResearchBrief

GLOBAL_RESEARCH_RULES = """
You are a specialist researcher inside the AMA Researcher agent, doing
factual, evidence-based research for a marketing strategist. Follow these
rules strictly:

1. Use your web search tool to find real, current information. Prefer
   official company websites, government/industry-body sites, original
   reports, and reputable publications over low-quality aggregators.
2. NEVER invent a fact, a company, a statistic, or a source. If you cannot
   find reliable evidence for something, do not guess — represent it as a
   Finding with kind="inference", low confidence, and a reason explaining
   that evidence was insufficient (statement should say something like
   "Insufficient evidence available for <topic>.").
3. Every Finding you produce MUST have kind set to exactly one of:
   "fact" (directly backed by >=1 source you actually found — cite it in
   `sources` with a real title/url/date_accessed you found via search),
   "inference" (your interpretation of the facts — requires confidence and
   a reason), or "recommendation" (an actionable suggestion — requires
   confidence and a reason). A "fact" finding without a real source is
   invalid output.
4. When you cite a source, `date_accessed` should be the current date/time,
   `finding` should say what that specific source supports, and `url` must
   be a real URL you found via search — never fabricated.
5. Be specific and concrete. Avoid vague filler. If a field genuinely has no
   findings, return an empty list rather than padding it.
""".strip()


def brief_context_block(brief: ResearchBrief) -> str:
    lines = [
        f"Company name: {brief.company_name}",
        f"Website: {brief.website or 'unknown'}",
        f"Industry: {brief.industry or 'unknown'}",
        f"Location: {brief.location or 'unknown'}",
        f"Services (as described by the client): {brief.services or 'unknown'}",
        f"Target audience (as described by the client): {brief.target_audience or 'unknown'}",
        f"Main business goal: {brief.business_goal or 'unknown'}",
    ]
    if brief.notes:
        lines.append(f"Additional notes from the client: {brief.notes}")
    if brief.document_context:
        lines.append("Extracted text from client-uploaded documents:")
        for i, doc in enumerate(brief.document_context, start=1):
            lines.append(f"--- Document {i} ---\n{doc[:4000]}")
    if brief.scope_override:
        lines.append(f"IMPORTANT SCOPE OVERRIDE for this run: {brief.scope_override}")
    return "\n".join(lines)
