"""SQLAlchemy ORM models — mirrors docs/DATABASE_SCHEMA.md."""
from __future__ import annotations

import uuid
from datetime import datetime, timezone
from decimal import Decimal

from sqlalchemy import JSON, DateTime, ForeignKey, Integer, Numeric, String, Text
from sqlalchemy.dialects.postgresql import JSONB, UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship
from sqlalchemy.sql import func

from app.db.base import Base

# JSONB on Postgres, plain JSON on SQLite (used for fast unit tests) —
# see docs/DATABASE_SCHEMA.md.
JSONType = JSONB().with_variant(JSON(), "sqlite")

# TIMESTAMPTZ on Postgres; SQLAlchemy's sqlite dialect also round-trips the
# UTC offset with timezone=True, which matters here because started_at /
# finished_at are compared across two different DB sessions (the request
# that starts a run, and the background task that finishes it).
TZDateTime = DateTime(timezone=True)


def _utcnow() -> datetime:
    return datetime.now(timezone.utc)


def _uuid_pk() -> Mapped[uuid.UUID]:
    return mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)


class User(Base):
    __tablename__ = "users"

    id: Mapped[uuid.UUID] = _uuid_pk()
    email: Mapped[str] = mapped_column(String, unique=True, nullable=False, index=True)
    hashed_password: Mapped[str] = mapped_column(String, nullable=False)
    full_name: Mapped[str | None] = mapped_column(String, nullable=True)
    created_at: Mapped[datetime] = mapped_column(TZDateTime, default=_utcnow, server_default=func.now())

    projects: Mapped[list["ResearchProject"]] = relationship(back_populates="owner")


class ResearchProject(Base):
    __tablename__ = "research_projects"

    id: Mapped[uuid.UUID] = _uuid_pk()
    owner_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("users.id"), nullable=False)
    company_name: Mapped[str] = mapped_column(String, nullable=False)
    website: Mapped[str | None] = mapped_column(String, nullable=True)
    industry: Mapped[str | None] = mapped_column(String, nullable=True)
    location: Mapped[str | None] = mapped_column(String, nullable=True)
    services: Mapped[str | None] = mapped_column(Text, nullable=True)
    target_audience: Mapped[str | None] = mapped_column(Text, nullable=True)
    business_goal: Mapped[str | None] = mapped_column(Text, nullable=True)
    notes: Mapped[str | None] = mapped_column(Text, nullable=True)
    status: Mapped[str] = mapped_column(String, nullable=False, default="draft")
    created_at: Mapped[datetime] = mapped_column(TZDateTime, default=_utcnow, server_default=func.now())
    updated_at: Mapped[datetime] = mapped_column(TZDateTime, default=_utcnow, onupdate=_utcnow, server_default=func.now())

    owner: Mapped["User"] = relationship(back_populates="projects")
    files: Mapped[list["UploadedFile"]] = relationship(back_populates="project", cascade="all, delete-orphan")
    runs: Mapped[list["ResearchRun"]] = relationship(back_populates="project", cascade="all, delete-orphan")
    reports: Mapped[list["ResearchReportRow"]] = relationship(back_populates="project", cascade="all, delete-orphan")
    messages: Mapped[list["ChatMessage"]] = relationship(back_populates="project", cascade="all, delete-orphan")


class UploadedFile(Base):
    __tablename__ = "uploaded_files"

    id: Mapped[uuid.UUID] = _uuid_pk()
    project_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("research_projects.id"), nullable=False)
    filename: Mapped[str] = mapped_column(String, nullable=False)
    content_type: Mapped[str] = mapped_column(String, nullable=False)
    size_bytes: Mapped[int] = mapped_column(Integer, nullable=False)
    storage_path: Mapped[str] = mapped_column(String, nullable=False)
    extracted_text: Mapped[str | None] = mapped_column(Text, nullable=True)
    source_provider: Mapped[str] = mapped_column(String, nullable=False, default="local")
    created_at: Mapped[datetime] = mapped_column(TZDateTime, default=_utcnow, server_default=func.now())

    project: Mapped["ResearchProject"] = relationship(back_populates="files")


class ResearchRun(Base):
    __tablename__ = "research_runs"

    id: Mapped[uuid.UUID] = _uuid_pk()
    project_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("research_projects.id"), nullable=False)
    status: Mapped[str] = mapped_column(String, nullable=False, default="running")
    current_stage: Mapped[str | None] = mapped_column(String, nullable=True)
    started_at: Mapped[datetime | None] = mapped_column(TZDateTime, nullable=True)
    finished_at: Mapped[datetime | None] = mapped_column(TZDateTime, nullable=True)
    model_used: Mapped[str | None] = mapped_column(String, nullable=True)
    total_input_tokens: Mapped[int] = mapped_column(Integer, default=0)
    total_output_tokens: Mapped[int] = mapped_column(Integer, default=0)
    estimated_cost_usd: Mapped[Decimal] = mapped_column(Numeric(10, 4), default=0)
    error_message: Mapped[str | None] = mapped_column(Text, nullable=True)

    project: Mapped["ResearchProject"] = relationship(back_populates="runs")
    events: Mapped[list["ResearchEvent"]] = relationship(back_populates="run", cascade="all, delete-orphan")


class ResearchEvent(Base):
    __tablename__ = "research_events"

    id: Mapped[uuid.UUID] = _uuid_pk()
    run_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("research_runs.id"), nullable=False)
    event_type: Mapped[str] = mapped_column(String, nullable=False)
    tool_name: Mapped[str | None] = mapped_column(String, nullable=True)
    payload: Mapped[dict | None] = mapped_column(JSONType, nullable=True)
    created_at: Mapped[datetime] = mapped_column(TZDateTime, default=_utcnow, server_default=func.now())

    run: Mapped["ResearchRun"] = relationship(back_populates="events")


class ResearchReportRow(Base):
    __tablename__ = "research_reports"

    id: Mapped[uuid.UUID] = _uuid_pk()
    project_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("research_projects.id"), nullable=False)
    run_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("research_runs.id"), nullable=False)
    report_json: Mapped[dict] = mapped_column(JSONType, nullable=False)
    ama_score_json: Mapped[dict | None] = mapped_column(JSONType, nullable=True)
    status: Mapped[str] = mapped_column(String, nullable=False, default="pending_review")
    created_at: Mapped[datetime] = mapped_column(TZDateTime, default=_utcnow, server_default=func.now())

    project: Mapped["ResearchProject"] = relationship(back_populates="reports")
    sources: Mapped[list["SourceRow"]] = relationship(back_populates="report", cascade="all, delete-orphan")


class SourceRow(Base):
    __tablename__ = "sources"

    id: Mapped[uuid.UUID] = _uuid_pk()
    report_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("research_reports.id"), nullable=False)
    title: Mapped[str | None] = mapped_column(String, nullable=True)
    url: Mapped[str | None] = mapped_column(String, nullable=True)
    date_accessed: Mapped[datetime | None] = mapped_column(TZDateTime, nullable=True)
    finding: Mapped[str | None] = mapped_column(Text, nullable=True)

    report: Mapped["ResearchReportRow"] = relationship(back_populates="sources")


class ChatMessage(Base):
    __tablename__ = "chat_messages"

    id: Mapped[uuid.UUID] = _uuid_pk()
    project_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("research_projects.id"), nullable=False)
    role: Mapped[str] = mapped_column(String, nullable=False)
    content: Mapped[str] = mapped_column(Text, nullable=False)
    created_at: Mapped[datetime] = mapped_column(TZDateTime, default=_utcnow, server_default=func.now())

    project: Mapped["ResearchProject"] = relationship(back_populates="messages")
