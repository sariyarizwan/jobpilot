"""ORM models for job sources and postings."""
from __future__ import annotations

import uuid
from datetime import datetime
from typing import Optional

from sqlalchemy import Boolean, DateTime, Float, ForeignKey, JSON, String, Text, func
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base


class JobSource(Base):
    __tablename__ = "job_sources"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    name: Mapped[str] = mapped_column(String(255), nullable=False)
    source_type: Mapped[str] = mapped_column(String(50), nullable=False)  # rss | html | api
    url: Mapped[str] = mapped_column(String(1000), nullable=False)
    enabled: Mapped[bool] = mapped_column(Boolean, default=True)
    rate_limit_seconds: Mapped[float] = mapped_column(Float, default=3.0)
    last_fetched_at: Mapped[Optional[datetime]] = mapped_column(DateTime, nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime, server_default=func.now())

    postings: Mapped[list["JobPosting"]] = relationship(
        back_populates="source", cascade="all, delete-orphan"
    )
    fetch_logs: Mapped[list["FetchLog"]] = relationship(
        back_populates="source", cascade="all, delete-orphan"
    )


class JobPosting(Base):
    __tablename__ = "job_postings"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    source_id: Mapped[Optional[str]] = mapped_column(
        String(36), ForeignKey("job_sources.id"), nullable=True
    )

    # Deduplication
    url_hash: Mapped[str] = mapped_column(String(64), unique=True, nullable=False, index=True)
    url: Mapped[str] = mapped_column(String(1000), nullable=False)

    # Canonical fields
    title: Mapped[str] = mapped_column(String(500), nullable=False)
    company: Mapped[str] = mapped_column(String(500), nullable=False)
    location: Mapped[str | None] = mapped_column(String(500), nullable=True)
    employment_type: Mapped[str | None] = mapped_column(String(100), nullable=True)
    department: Mapped[str | None] = mapped_column(String(255), nullable=True)
    salary_range: Mapped[str | None] = mapped_column(String(255), nullable=True)
    remote_type: Mapped[str | None] = mapped_column(String(50), nullable=True)  # remote|hybrid|onsite
    seniority: Mapped[str | None] = mapped_column(String(100), nullable=True)
    visa_sponsorship_note: Mapped[str | None] = mapped_column(Text, nullable=True)

    # Content
    description_raw: Mapped[str | None] = mapped_column(Text, nullable=True)
    description_parsed: Mapped[str | None] = mapped_column(Text, nullable=True)

    # Dates
    posted_at: Mapped[Optional[datetime]] = mapped_column(DateTime, nullable=True)
    fetched_at: Mapped[datetime] = mapped_column(DateTime, server_default=func.now())

    # Workflow state
    workflow_state: Mapped[str] = mapped_column(
        String(50), default="discovered"
    )  # discovered|shortlisted|tailored|reviewed|approved|exported|outreach_drafted|archived

    is_relevant: Mapped[bool] = mapped_column(Boolean, default=True)

    source: Mapped[Optional["JobSource"]] = relationship(back_populates="postings")
    parsing_result: Mapped[Optional["JobParsingResult"]] = relationship(
        back_populates="job", uselist=False, cascade="all, delete-orphan"
    )
    match_scores: Mapped[list["MatchScore"]] = relationship(
        back_populates="job", cascade="all, delete-orphan"
    )
    contact_leads: Mapped[list["ContactLead"]] = relationship(
        back_populates="job", cascade="all, delete-orphan"
    )
    outreach_drafts: Mapped[list["OutreachDraft"]] = relationship(
        back_populates="job", cascade="all, delete-orphan"
    )


class JobParsingResult(Base):
    __tablename__ = "job_parsing_results"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    job_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("job_postings.id"), nullable=False, unique=True
    )

    hard_skills: Mapped[list] = mapped_column(JSON, default=list)
    soft_skills: Mapped[list] = mapped_column(JSON, default=list)
    tools: Mapped[list] = mapped_column(JSON, default=list)
    cloud_platforms: Mapped[list] = mapped_column(JSON, default=list)
    databases: Mapped[list] = mapped_column(JSON, default=list)
    bi_tools: Mapped[list] = mapped_column(JSON, default=list)
    programming_languages: Mapped[list] = mapped_column(JSON, default=list)
    ml_terms: Mapped[list] = mapped_column(JSON, default=list)

    required_skills: Mapped[list] = mapped_column(JSON, default=list)
    preferred_skills: Mapped[list] = mapped_column(JSON, default=list)
    required_years: Mapped[Optional[int]] = mapped_column(nullable=True)

    seniority: Mapped[str | None] = mapped_column(String(100), nullable=True)
    role_family: Mapped[str | None] = mapped_column(
        String(100), nullable=True
    )  # platform|bi|ml|ds|mixed

    education_requirements: Mapped[list] = mapped_column(JSON, default=list)
    certification_requirements: Mapped[list] = mapped_column(JSON, default=list)

    parsed_at: Mapped[datetime] = mapped_column(DateTime, server_default=func.now())

    job: Mapped["JobPosting"] = relationship(back_populates="parsing_result")


class FetchLog(Base):
    __tablename__ = "fetch_logs"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    source_id: Mapped[str] = mapped_column(String(36), ForeignKey("job_sources.id"), nullable=False)
    fetched_at: Mapped[datetime] = mapped_column(DateTime, server_default=func.now())
    jobs_found: Mapped[int] = mapped_column(default=0)
    jobs_new: Mapped[int] = mapped_column(default=0)
    status: Mapped[str] = mapped_column(String(50), default="success")  # success|error|skipped
    error_message: Mapped[str | None] = mapped_column(Text, nullable=True)
    duration_seconds: Mapped[Optional[float]] = mapped_column(nullable=True)

    source: Mapped["JobSource"] = relationship(back_populates="fetch_logs")
