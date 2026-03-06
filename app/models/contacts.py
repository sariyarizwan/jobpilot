"""ORM models for contacts and outreach drafts."""
from __future__ import annotations

import uuid
from datetime import datetime
from typing import Optional

from sqlalchemy import DateTime, ForeignKey, JSON, String, Text, func
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base


class ContactLead(Base):
    __tablename__ = "contact_leads"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    job_id: Mapped[str] = mapped_column(String(36), ForeignKey("job_postings.id"), nullable=False)

    name: Mapped[str | None] = mapped_column(String(255), nullable=True)
    role: Mapped[str | None] = mapped_column(String(255), nullable=True)
    company: Mapped[str | None] = mapped_column(String(255), nullable=True)

    linkedin_url: Mapped[str | None] = mapped_column(String(500), nullable=True)
    # "not publicly found" if not available on official public page
    email: Mapped[str] = mapped_column(String(255), default="not publicly found")

    source_url: Mapped[str | None] = mapped_column(String(1000), nullable=True)
    source_type: Mapped[str | None] = mapped_column(String(100), nullable=True)

    confidence: Mapped[str] = mapped_column(String(20), default="low")  # high|medium|low
    notes: Mapped[str | None] = mapped_column(Text, nullable=True)

    # Data labeling: inferred vs verified
    is_verified: Mapped[bool] = mapped_column(default=False)
    data_quality_notes: Mapped[str | None] = mapped_column(Text, nullable=True)

    discovered_at: Mapped[datetime] = mapped_column(DateTime, server_default=func.now())

    job: Mapped["JobPosting"] = relationship(back_populates="contact_leads")
    outreach_drafts: Mapped[list["OutreachDraft"]] = relationship(
        back_populates="contact", cascade="all, delete-orphan"
    )


class OutreachDraft(Base):
    __tablename__ = "outreach_drafts"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    job_id: Mapped[str] = mapped_column(String(36), ForeignKey("job_postings.id"), nullable=False)
    contact_id: Mapped[Optional[str]] = mapped_column(
        String(36), ForeignKey("contact_leads.id"), nullable=True
    )

    draft_type: Mapped[str] = mapped_column(
        String(50), nullable=False
    )  # linkedin_connection|referral_ask|recruiter_followup|hiring_manager_intro
    tone: Mapped[str] = mapped_column(String(50), default="warm")  # concise|warm|technical|professional
    subject: Mapped[str | None] = mapped_column(String(500), nullable=True)
    content: Mapped[str] = mapped_column(Text, nullable=False)

    # Placeholders remaining for manual fill
    placeholders: Mapped[list] = mapped_column(JSON, default=list)

    # Status: draft → approved (never auto-sent)
    status: Mapped[str] = mapped_column(String(50), default="draft")  # draft|approved|sent_manually
    approved_at: Mapped[Optional[datetime]] = mapped_column(DateTime, nullable=True)

    created_at: Mapped[datetime] = mapped_column(DateTime, server_default=func.now())
    updated_at: Mapped[datetime] = mapped_column(
        DateTime, server_default=func.now(), onupdate=func.now()
    )

    job: Mapped["JobPosting"] = relationship(back_populates="outreach_drafts")
    contact: Mapped[Optional["ContactLead"]] = relationship(back_populates="outreach_drafts")
