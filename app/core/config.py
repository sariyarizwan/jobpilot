"""Core configuration management using pydantic-settings."""
from __future__ import annotations

import json
from pathlib import Path
from typing import Optional

from pydantic import field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=False,
        extra="ignore",
    )

    # Application
    app_name: str = "JobPilot"
    app_env: str = "development"
    secret_key: str = "change-me"
    debug: bool = True

    # Database
    database_url: str = "sqlite+aiosqlite:///./jobpilot.db"

    # File storage
    resume_upload_dir: Path = Path("./uploads")
    export_dir: Path = Path("./exports")
    log_dir: Path = Path("./logs")

    # NLP / Scoring
    spacy_model: str = "en_core_web_sm"
    enable_semantic_similarity: bool = False
    sentence_transformers_model: str = "all-MiniLM-L6-v2"

    # Scoring weights (must sum to 1.0)
    weight_keyword: float = 0.30
    weight_semantic: float = 0.20
    weight_skills: float = 0.15
    weight_bullets: float = 0.15
    weight_title: float = 0.10
    weight_education: float = 0.05
    weight_preferred: float = 0.05

    # Scheduler
    scheduler_enabled: bool = True
    scheduler_interval_hours: int = 6
    scheduler_weekdays_only: bool = False
    max_fetch_retries: int = 4

    # Rate limiting
    default_rate_limit_delay_seconds: float = 3.0
    domain_rate_limits: list[dict] = []

    # Compliance
    check_robots_txt: bool = True
    auto_send_outreach: bool = False  # Hard-coded safety; must stay False by default
    max_outreach_per_run: int = 0     # 0 = disabled

    # Optional LLM
    openai_api_key: Optional[str] = None
    llm_provider: Optional[str] = None
    llm_model: str = "gpt-4o-mini"

    # Job search defaults
    default_keywords: list[str] = [
        "data engineer",
        "business intelligence engineer",
        "analytics engineer",
        "machine learning engineer",
        "AI engineer",
        "data scientist",
    ]

    @field_validator("resume_upload_dir", "export_dir", "log_dir", mode="before")
    @classmethod
    def create_dirs(cls, v: str) -> Path:
        p = Path(v)
        p.mkdir(parents=True, exist_ok=True)
        return p

    @field_validator("domain_rate_limits", mode="before")
    @classmethod
    def parse_domain_rate_limits(cls, v: str | list) -> list:
        if isinstance(v, str):
            return json.loads(v)
        return v


settings = Settings()
