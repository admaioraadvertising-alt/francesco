"""Shared building blocks for the research report — see docs/DATA_MODELS.md.

`Finding` is the atomic unit of the whole report: every claim the agent
makes is one of FACT / INFERENCE / RECOMMENDATION (brief STEP 7), and a
`fact` must carry at least one retained source. This is enforced here, not
just by prompting, so a malformed agent output fails validation instead of
silently shipping an unsourced "fact".
"""
from __future__ import annotations

from datetime import datetime
from enum import Enum

from pydantic import BaseModel, Field, model_validator


class Confidence(str, Enum):
    high = "high"
    medium = "medium"
    low = "low"


class FindingKind(str, Enum):
    fact = "fact"
    inference = "inference"
    recommendation = "recommendation"


class SourceRef(BaseModel):
    title: str
    url: str
    date_accessed: datetime
    finding: str = Field(description="What this source was used to support.")


class Finding(BaseModel):
    statement: str
    kind: FindingKind
    confidence: Confidence | None = None
    reason: str | None = None
    sources: list[SourceRef] = Field(default_factory=list)

    @model_validator(mode="after")
    def _validate_kind_requirements(self) -> "Finding":
        if self.kind == FindingKind.fact and not self.sources:
            raise ValueError(
                "A finding of kind 'fact' must cite at least one source. "
                "Use kind='inference' if this is the agent's interpretation."
            )
        if self.kind in (FindingKind.inference, FindingKind.recommendation):
            if self.confidence is None or not self.reason:
                raise ValueError(
                    f"A finding of kind '{self.kind.value}' requires both "
                    "'confidence' and 'reason'."
                )
        return self

    @staticmethod
    def insufficient_evidence(topic: str) -> "Finding":
        """The brief requires the agent to say this explicitly rather than
        fabricate — never omit silently when a topic was searched but
        nothing reliable was found."""
        return Finding(
            statement=f"Insufficient evidence available for: {topic}.",
            kind=FindingKind.inference,
            confidence=Confidence.low,
            reason="No reliable source was found for this topic during research.",
            sources=[],
        )


class RankedIdea(BaseModel):
    rank: int = Field(ge=1)
    title: str
    description: str
    rationale: str
    confidence: Confidence
