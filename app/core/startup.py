"""Application startup and lifespan logic."""
from __future__ import annotations

from contextlib import asynccontextmanager
from typing import AsyncGenerator

from fastapi import FastAPI

from app.core.config import settings
from app.core.logging import configure_logging, get_logger
from app.db.base import create_all_tables

logger = get_logger(__name__)


@asynccontextmanager
async def lifespan(app: FastAPI) -> AsyncGenerator[None, None]:
    """Manage application startup and shutdown."""
    configure_logging()
    logger.info("JobPilot starting", env=settings.app_env)

    # Ensure DB tables exist
    await create_all_tables()
    logger.info("Database ready")

    # Start scheduler if enabled
    if settings.scheduler_enabled:
        from app.services.scheduler.scheduler import start_scheduler
        start_scheduler()
        logger.info("Scheduler started", interval_hours=settings.scheduler_interval_hours)

    yield

    logger.info("JobPilot shutting down")
