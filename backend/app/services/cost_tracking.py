"""Token usage -> USD cost estimate, and a small accumulator agent calls feed into."""
from __future__ import annotations

from dataclasses import dataclass, field

from app.config import get_settings


@dataclass
class TokenUsage:
    input_tokens: int = 0
    output_tokens: int = 0

    def __add__(self, other: "TokenUsage") -> "TokenUsage":
        return TokenUsage(self.input_tokens + other.input_tokens, self.output_tokens + other.output_tokens)


@dataclass
class RunCostTracker:
    """Accumulates token usage across every agent call in a research run,
    for the research_runs.total_*_tokens / estimated_cost_usd columns."""

    usage: TokenUsage = field(default_factory=TokenUsage)

    def add(self, usage: TokenUsage) -> None:
        self.usage = self.usage + usage

    def estimated_cost_usd(self) -> float:
        settings = get_settings()
        cost = (self.usage.input_tokens / 1000) * settings.cost_input_per_1k
        cost += (self.usage.output_tokens / 1000) * settings.cost_output_per_1k
        return round(cost, 4)
