"""Verifies the system fails fast and clearly instead of silently faking
research when OPENAI_API_KEY is missing (brief: never fabricate)."""
from __future__ import annotations

import pytest

from app.config import get_settings
from app.core.exceptions import ConfigurationError


@pytest.mark.asyncio
async def test_research_refuses_to_run_without_openai_key(monkeypatch):
    get_settings.cache_clear()
    monkeypatch.setenv("OPENAI_API_KEY", "")
    get_settings.cache_clear()

    from app.agents.runner_utils import ensure_agents_sdk_configured

    with pytest.raises(ConfigurationError):
        ensure_agents_sdk_configured()

    get_settings.cache_clear()
