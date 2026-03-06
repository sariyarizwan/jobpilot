"""Pydantic schemas for resume resources."""
from __future__ import annotations

from datetime import datetime
from typing import Optional

from pydantic import BaseModel, Field


class StructuredExperience(BaseModel):
    company: str
    title: str
    start_date: Optional[str] = None
    end_date: Optional[str] = None
    bullets: list[str] = Field(default_factory=list)


class StructuredResume(BaseModel):
    """Canonical structured representation of a parsed resume."""
    summary: str = ""
    skills: list[str] = Field(default_factory=list)
    experience: list[StructuredExperience] = Field(default_factory=list)
    projects: list[dict] = Field(default_factory=list)
    education: list[dict] = Field(default_factory=list)
    certifications: list[str] = Field(default_factory=list)
    raw_text: str = ""


class ResumeMasterCreate(BaseModel):
    user_id: str
    file_path: str
    file_type: str
    truth_constraints: dict = Field(default_factory=dict)


class ResumeMasterRead(BaseModel):
    id: str
    user_id: str
    file_path: str
    file_type: str
    parsed_json: dict
    truth_constraints: dict
    is_active: bool
    created_at: datetime
    updated_at: datetime

    model_config = {"from_attributes": True}


class ResumeTailoredRead(BaseModel):
    id: str
    job_id: str
    resume_id: str
    docx_path: Optional[str] = None
    txt_path: Optional[str] = None
    tailored_json: dict
    changelog_json: list
    diff_json: dict
    tone: str
    summary_text: Optional[str] = None
    created_at: datetime

    model_config = {"from_attributes": True}


class TailorRequest(BaseModel):
    resume_id: str
    tone: str = "balanced"  # conservative | balanced | aggressive
