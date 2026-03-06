"""ORM models for resume (master + tailored)."""
from __future__ import annotations

import uuid
from datetime import datetime

from sqlalchemy import DateTime, ForeignKey, JSON, String, Text, func
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base


class ResumeMaster(Base):
    __tablename__ = "resume_masters"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    user_id: Mapped[str] = mapped_column(String(36), ForeignKey("user_profiles.id"), nullable=False)
    file_path: Mapped[str] = mapped_column(String(500), nullable=False)
    file_type: Mapped[str] = mapped_column(String(10), nullable=False)  # docx | pdf

    # Structured parsed content
    parsed_json: Mapped[dict] = mapped_column(JSON, nullable=False, default=dict)
    # User-defined truth constraints (things that must never be fabricated)
    truth_constraints: Mapped[dict] = mapped_column(JSON, nullable=False, default=dict)

    # Raw text cache
    raw_text: Mapped[str | None] = mapped_column(Text, nullable=True)

    is_active: Mapped[bool] = mapped_column(default=True)
    created_at: Mapped[datetime] = mapped_column(DateTime, server_default=func.now())
    updated_at: Mapped[datetime] = mapped_column(
        DateTime, server_default=func.now(), onupdate=func.now()
    )

    tailored_resumes: Mapped[list["ResumeTailored"]] = relationship(
        back_populates="base_resume", cascade="all, delete-orphan"
    )


class ResumeTailored(Base):
    __tablename__ = "resume_tailored"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    job_id: Mapped[str] = mapped_column(String(36), ForeignKey("job_postings.id"), nullable=False)
    resume_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("resume_masters.id"), nullable=False
    )

    docx_path: Mapped[str | None] = mapped_column(String(500), nullable=True)
    txt_path: Mapped[str | None] = mapped_column(String(500), nullable=True)

    tailored_json: Mapped[dict] = mapped_column(JSON, nullable=False, default=dict)
    changelog_json: Mapped[list] = mapped_column(JSON, nullable=False, default=list)
    diff_json: Mapped[dict] = mapped_column(JSON, nullable=False, default=dict)

    tone: Mapped[str] = mapped_column(String(50), default="balanced")  # conservative|balanced|aggressive
    summary_text: Mapped[str | None] = mapped_column(Text, nullable=True)

    created_at: Mapped[datetime] = mapped_column(DateTime, server_default=func.now())

    base_resume: Mapped["ResumeMaster"] = relationship(back_populates="tailored_resumes")
