"""Pydantic schemas for scoring, contacts, and outreach."""
from __future__ import annotations

from datetime import datetime
from typing import Optional

from pydantic import BaseModel, Field


# ── Scoring ──────────────────────────────────────────────────────────────────

class ScoreWeights(BaseModel):
    keyword: float = 0.30
    semantic: float = 0.20
    skills: float = 0.15
    bullets: float = 0.15
    title: float = 0.10
    education: float = 0.05
    preferred: float = 0.05


class MatchScoreRead(BaseModel):
    id: str
    job_id: str
    resume_id: str
    total_score: float
    component_scores: dict
    weights_used: dict
    explanation: Optional[str] = None
    missing_required: list[str]
    missing_preferred: list[str]
    weak_spots: list[str]
    suggestions: list[str]
    matched_keywords: list[str]
    matched_bullets: list[str]
    scored_at: datetime

    model_config = {"from_attributes": True}


class ScoreRequest(BaseModel):
    resume_id: str
    weights: Optional[ScoreWeights] = None


# ── Contacts ─────────────────────────────────────────────────────────────────

class ContactDiscoverRequest(BaseModel):
    company: str
    role: Optional[str] = None
    team: Optional[str] = None


class ContactLeadRead(BaseModel):
    id: str
    job_id: str
    name: Optional[str] = None
    role: Optional[str] = None
    company: Optional[str] = None
    linkedin_url: Optional[str] = None
    email: str
    source_url: Optional[str] = None
    confidence: str
    is_verified: bool
    data_quality_notes: Optional[str] = None
    discovered_at: datetime

    model_config = {"from_attributes": True}


# ── Outreach ─────────────────────────────────────────────────────────────────

class OutreachGenerateRequest(BaseModel):
    resume_id: str
    contact_id: Optional[str] = None
    draft_types: list[str] = Field(
        default=["linkedin_connection", "recruiter_followup"],
        description="linkedin_connection|referral_ask|recruiter_followup|hiring_manager_intro"
    )
    tone: str = "warm"  # concise|warm|technical|professional


class OutreachDraftRead(BaseModel):
    id: str
    job_id: str
    contact_id: Optional[str] = None
    draft_type: str
    tone: str
    subject: Optional[str] = None
    content: str
    placeholders: list[str]
    status: str
    approved_at: Optional[datetime] = None
    created_at: datetime
    updated_at: datetime

    model_config = {"from_attributes": True}


class OutreachApproveRequest(BaseModel):
    draft_id: str


class WorkflowStateUpdate(BaseModel):
    state: str  # discovered|shortlisted|tailored|reviewed|approved|exported|outreach_drafted|archived
