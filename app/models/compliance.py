"""ORM models for compliance and audit logging."""
from __future__ import annotations

import uuid
from datetime import datetime

from sqlalchemy import DateTime, String, Text, func
from sqlalchemy.orm import Mapped, mapped_column

from app.db.base import Base


class ComplianceEvent(Base):
    __tablename__ = "compliance_events"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    event_type: Mapped[str] = mapped_column(
        String(100), nullable=False
    )  # source_blocked|rate_limited|robots_block|mass_send_blocked|data_inferred|data_verified
    description: Mapped[str] = mapped_column(Text, nullable=False)
    severity: Mapped[str] = mapped_column(String(20), default="info")  # info|warning|error
    source_url: Mapped[str | None] = mapped_column(String(1000), nullable=True)
    job_id: Mapped[str | None] = mapped_column(String(36), nullable=True)
    timestamp: Mapped[datetime] = mapped_column(DateTime, server_default=func.now())
