"""Pydantic schemas for job resources."""
from __future__ import annotations

from datetime import datetime
from typing import Optional

from pydantic import BaseModel, Field


class JobSourceCreate(BaseModel):
    name: str
    source_type: str  # rss | html | api
    url: str
    enabled: bool = True
    rate_limit_seconds: float = 3.0


class JobSourceRead(BaseModel):
    id: str
    name: str
    source_type: str
    url: str
    enabled: bool
    rate_limit_seconds: float
    last_fetched_at: Optional[datetime] = None
    created_at: datetime

    model_config = {"from_attributes": True}


class JobPostingRead(BaseModel):
    id: str
    url: str
    title: str
    company: str
    location: Optional[str] = None
    employment_type: Optional[str] = None
    salary_range: Optional[str] = None
    remote_type: Optional[str] = None
    seniority: Optional[str] = None
    visa_sponsorship_note: Optional[str] = None
    workflow_state: str
    is_relevant: bool
    posted_at: Optional[datetime] = None
    fetched_at: datetime

    model_config = {"from_attributes": True}


class JobPostingDetail(JobPostingRead):
    description_parsed: Optional[str] = None
    parsing_result: Optional["JobParsingResultRead"] = None


class JobParsingResultRead(BaseModel):
    id: str
    job_id: str
    hard_skills: list[str]
    soft_skills: list[str]
    tools: list[str]
    cloud_platforms: list[str]
    databases: list[str]
    bi_tools: list[str]
    programming_languages: list[str]
    ml_terms: list[str]
    required_skills: list[str]
    preferred_skills: list[str]
    required_years: Optional[int] = None
    seniority: Optional[str] = None
    role_family: Optional[str] = None
    education_requirements: list[str]
    certification_requirements: list[str]
    parsed_at: datetime

    model_config = {"from_attributes": True}


class JobFetchRequest(BaseModel):
    source_ids: Optional[list[str]] = None  # None = all enabled sources
    keywords: Optional[list[str]] = None    # None = use config defaults


class JobFilter(BaseModel):
    workflow_state: Optional[str] = None
    remote_type: Optional[str] = None
    seniority: Optional[str] = None
    company: Optional[str] = None
    keyword: Optional[str] = None
    limit: int = Field(default=50, le=200)
    offset: int = 0
