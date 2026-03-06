"""ORM models for match scoring."""
from __future__ import annotations

import uuid
from datetime import datetime
from typing import Optional

from sqlalchemy import DateTime, Float, ForeignKey, JSON, String, Text, func
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base


class MatchScore(Base):
    __tablename__ = "match_scores"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    job_id: Mapped[str] = mapped_column(String(36), ForeignKey("job_postings.id"), nullable=False)
    resume_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("resume_masters.id"), nullable=False
    )

    # Total estimated match score (0–100). NOT an official ATS score.
    total_score: Mapped[float] = mapped_column(Float, nullable=False)

    # Per-component breakdown
    component_scores: Mapped[dict] = mapped_column(JSON, nullable=False, default=dict)

    # Weights used at scoring time (so score is reproducible)
    weights_used: Mapped[dict] = mapped_column(JSON, nullable=False, default=dict)

    # Human-readable explanations
    explanation: Mapped[str | None] = mapped_column(Text, nullable=True)
    missing_required: Mapped[list] = mapped_column(JSON, default=list)
    missing_preferred: Mapped[list] = mapped_column(JSON, default=list)
    weak_spots: Mapped[list] = mapped_column(JSON, default=list)
    suggestions: Mapped[list] = mapped_column(JSON, default=list)

    # Evidence used
    matched_keywords: Mapped[list] = mapped_column(JSON, default=list)
    matched_bullets: Mapped[list] = mapped_column(JSON, default=list)

    scored_at: Mapped[datetime] = mapped_column(DateTime, server_default=func.now())

    job: Mapped["JobPosting"] = relationship(back_populates="match_scores")
