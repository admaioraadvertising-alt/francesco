"""Shared helper for running one OpenAI Agents SDK call with a structured
(Pydantic) output type, plus the "no search provider configured" guard that
keeps the system from ever fabricating research.
"""
from __future__ import annotations

from dataclasses import dataclass
from typing import Generic, TypeVar

from agents import Agent, ModelSettings, Runner, WebSearchTool

from app.config import get_settings
from app.core.exceptions import ConfigurationError, ExternalAPIError
from app.logging_config import get_logger
from app.services.cost_tracking import TokenUsage

logger = get_logger(__name__)

T = TypeVar("T")

_configured = False


def ensure_agents_sdk_configured() -> None:
    """Raises ConfigurationError instead of silently proceeding — the brief
    requires the researcher to say 'Insufficient evidence available' rather
    than ever inventing results, and that starts with refusing to run
    without real credentials."""
    global _configured
    settings = get_settings()
    if not settings.is_openai_configured:
        raise ConfigurationError(
            "OPENAI_API_KEY is not configured. Set it in backend/.env to run research."
        )
    if not _configured:
        from agents import set_default_openai_key

        set_default_openai_key(settings.openai_api_key)
        _configured = True


@dataclass
class StructuredAgentResult(Generic[T]):
    output: T
    usage: TokenUsage


async def run_structured_agent(
    *,
    name: str,
    instructions: str,
    input_text: str,
    output_type: type[T],
    use_web_search: bool = True,
    max_turns: int = 8,
) -> StructuredAgentResult[T]:
    """Runs a single-purpose Agent with a hosted web-search tool (when
    configured) and a strict Pydantic output_type, so every tool call
    returns validated, schema-conformant data — never free text the caller
    has to hope is well-formed."""
    ensure_agents_sdk_configured()
    settings = get_settings()

    tools = []
    if use_web_search and settings.search_provider == "openai":
        tools.append(WebSearchTool())

    agent: Agent[None] = Agent(
        name=name,
        instructions=instructions,
        tools=tools,
        output_type=output_type,
        model=settings.openai_model,
        model_settings=ModelSettings(max_tokens=settings.openai_max_output_tokens),
    )

    logger.info("agent_call_started", agent=name, model=settings.openai_model, web_search=bool(tools))
    try:
        result = await Runner.run(agent, input=input_text, max_turns=max_turns)
    except Exception as exc:  # noqa: BLE001 — wrap every SDK/network failure uniformly
        logger.error("agent_call_failed", agent=name, error=str(exc))
        raise ExternalAPIError(f"Research step '{name}' failed: {exc}") from exc

    usage = result.context_wrapper.usage
    token_usage = TokenUsage(input_tokens=usage.input_tokens, output_tokens=usage.output_tokens)
    logger.info(
        "agent_call_finished",
        agent=name,
        input_tokens=token_usage.input_tokens,
        output_tokens=token_usage.output_tokens,
    )
    return StructuredAgentResult(output=result.final_output, usage=token_usage)


def build_brief_context(brief_json: str, extra_context: dict[str, str] | None = None) -> str:
    parts = [f"COMPANY BRIEF (JSON):\n{brief_json}"]
    if extra_context:
        for label, payload in extra_context.items():
            parts.append(f"\n{label} (JSON):\n{payload}")
    return "\n".join(parts)
