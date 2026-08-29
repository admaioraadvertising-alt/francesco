"""Covers the 'API failure' and 'agent response validation' test cases:
a raw OpenAI/Agents SDK exception must never leak past the tool boundary —
it's always translated into our own ExternalAPIError so the API layer can
return a clean error instead of a 500 stack trace."""
from __future__ import annotations

import pytest

from app.core.exceptions import ExternalAPIError
from pydantic import BaseModel


class _DummyOutput(BaseModel):
    value: str


@pytest.mark.asyncio
async def test_run_structured_agent_wraps_sdk_failures(monkeypatch):
    from app.agents import runner_utils

    monkeypatch.setenv("OPENAI_API_KEY", "sk-test-not-real")
    from app.config import get_settings

    get_settings.cache_clear()
    monkeypatch.setattr(runner_utils, "_configured", False)

    async def boom(*args, **kwargs):
        raise RuntimeError("simulated OpenAI API outage")

    monkeypatch.setattr(runner_utils.Runner, "run", boom)

    with pytest.raises(ExternalAPIError):
        await runner_utils.run_structured_agent(
            name="Test Agent",
            instructions="test",
            input_text="test",
            output_type=_DummyOutput,
            use_web_search=False,
        )

    get_settings.cache_clear()
