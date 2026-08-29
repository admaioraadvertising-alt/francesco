from __future__ import annotations

from datetime import datetime, timezone

import pytest
from pydantic import ValidationError

from app.schemas.common import Confidence, Finding, FindingKind, SourceRef


def _source() -> SourceRef:
    return SourceRef(
        title="Example Co homepage",
        url="https://example.com",
        date_accessed=datetime.now(timezone.utc),
        finding="States the company's core service offering.",
    )


def test_fact_finding_requires_a_source():
    with pytest.raises(ValidationError):
        Finding(statement="They offer consulting services.", kind=FindingKind.fact, sources=[])


def test_fact_finding_with_source_is_valid():
    finding = Finding(statement="They offer consulting services.", kind=FindingKind.fact, sources=[_source()])
    assert finding.kind == FindingKind.fact
    assert len(finding.sources) == 1


def test_inference_requires_confidence_and_reason():
    with pytest.raises(ValidationError):
        Finding(statement="Families value consistency.", kind=FindingKind.inference)

    with pytest.raises(ValidationError):
        Finding(statement="Families value consistency.", kind=FindingKind.inference, confidence=Confidence.medium)


def test_inference_with_confidence_and_reason_is_valid():
    finding = Finding(
        statement="Families appear strongly motivated by consistency of support workers.",
        kind=FindingKind.inference,
        confidence=Confidence.medium,
        reason="Repeated across competitor messaging and testimonials, but limited quantitative evidence.",
    )
    assert finding.confidence == Confidence.medium


def test_recommendation_requires_confidence_and_reason():
    with pytest.raises(ValidationError):
        Finding(statement="Launch a lead magnet.", kind=FindingKind.recommendation)


def test_insufficient_evidence_factory_produces_valid_finding():
    finding = Finding.insufficient_evidence("competitor pricing")
    assert "Insufficient evidence available" in finding.statement
    assert finding.kind == FindingKind.inference
    assert finding.confidence == Confidence.low
    # Must itself validate without error (constructed via BaseModel already).
    assert finding.sources == []
