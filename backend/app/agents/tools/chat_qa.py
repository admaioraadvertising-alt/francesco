from __future__ import annotations

from agents import Agent, ModelSettings, Runner

from app.agents.runner_utils import ensure_agents_sdk_configured
from app.config import get_settings
from app.core.exceptions import ExternalAPIError
from app.logging_config import get_logger
from app.services.cost_tracking import TokenUsage

logger = get_logger(__name__)

INSTRUCTIONS = """
You are the AMA Researcher chat assistant. You help a marketing strategist
explore a research report that has already been completed and saved — you
are NOT running new research in this conversation.

Rules:
- Answer using ONLY the report JSON and conversation history provided below.
  Do not invent new facts, competitors, or statistics that aren't in the
  report.
- When asked "why" something was ranked/recommended, point to the specific
  finding(s), confidence level, and reasoning already in the report.
- If the user asks a question the report's evidence doesn't support, say so
  plainly rather than guessing — you may suggest what additional research
  (e.g. "Find more competitors", "Go deeper into this audience") would help,
  but you cannot perform it yourself in this reply.
- Be concise and specific. Reference report sections by name.
"""


async def answer(*, report_json: str, history_text: str, question: str) -> tuple[str, TokenUsage]:
    ensure_agents_sdk_configured()
    settings = get_settings()

    agent: Agent[None] = Agent(
        name="AMA Researcher Chat",
        instructions=INSTRUCTIONS,
        model=settings.openai_model,
        model_settings=ModelSettings(max_tokens=1200),
    )

    input_text = (
        f"RESEARCH REPORT (JSON):\n{report_json}\n\n"
        f"CONVERSATION SO FAR:\n{history_text or '(no prior messages)'}\n\n"
        f"NEW QUESTION FROM THE STRATEGIST:\n{question}"
    )

    try:
        result = await Runner.run(agent, input=input_text, max_turns=4)
    except Exception as exc:  # noqa: BLE001
        logger.error("chat_agent_call_failed", error=str(exc))
        raise ExternalAPIError(f"Chat reply failed: {exc}") from exc

    usage = result.context_wrapper.usage
    return str(result.final_output), TokenUsage(usage.input_tokens, usage.output_tokens)
