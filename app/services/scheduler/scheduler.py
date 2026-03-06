"""APScheduler-based background job fetch scheduler."""
from __future__ import annotations

import time
from datetime import datetime

from apscheduler.schedulers.background import BackgroundScheduler
from apscheduler.triggers.cron import CronTrigger
from apscheduler.triggers.interval import IntervalTrigger

from app.core.config import settings
from app.core.logging import get_logger

logger = get_logger(__name__)

_scheduler: BackgroundScheduler | None = None


def _run_discovery() -> None:
    """Synchronous job run inside APScheduler worker."""
    import asyncio
    from app.db.session import AsyncSessionLocal
    from app.services.jobs.discovery import FeedDiscovery, DEFAULT_RSS_SOURCES
    from app.services.jobs.dedup import dedup_service
    from app.models.job import JobPosting, FetchLog
    from app.utils.hashing import hash_job

    logger.info("Scheduled job discovery starting")
    discovery = FeedDiscovery()

    async def _async_run() -> None:
        async with AsyncSessionLocal() as session:
            for source in DEFAULT_RSS_SOURCES:
                if source["type"] != "rss":
                    continue

                start = time.monotonic()
                try:
                    found = discovery.fetch(source["url"], source_name=source["name"])
                    new_jobs = await dedup_service.filter_new(
                        session,
                        [
                            {
                                "url_hash": j.url_hash,
                                "url": j.url,
                                "title": j.title,
                                "company": j.company,
                                "location": j.location or "",
                                "description_raw": j.description_raw,
                                "posted_at": j.posted_at,
                                "workflow_state": "discovered",
                            }
                            for j in found
                        ],
                    )

                    for job_data in new_jobs:
                        posting = JobPosting(**job_data)
                        session.add(posting)

                    await session.commit()

                    duration = time.monotonic() - start
                    log = FetchLog(
                        source_id=None,  # no DB source record for defaults
                        jobs_found=len(found),
                        jobs_new=len(new_jobs),
                        status="success",
                        duration_seconds=duration,
                    )
                    session.add(log)
                    await session.commit()
                    logger.info(
                        "Source fetch complete",
                        source=source["name"],
                        found=len(found),
                        new=len(new_jobs),
                    )

                except Exception as e:
                    logger.error("Source fetch failed", source=source["name"], error=str(e))

    asyncio.run(_async_run())


def start_scheduler() -> None:
    global _scheduler

    _scheduler = BackgroundScheduler()

    if settings.scheduler_weekdays_only:
        trigger = CronTrigger(day_of_week="mon-fri", hour=f"*/{settings.scheduler_interval_hours}")
    else:
        trigger = IntervalTrigger(hours=settings.scheduler_interval_hours)

    _scheduler.add_job(
        _run_discovery,
        trigger=trigger,
        id="job_discovery",
        max_instances=1,
        misfire_grace_time=300,
    )
    _scheduler.start()
    logger.info("Scheduler started", trigger=str(trigger))


def stop_scheduler() -> None:
    if _scheduler:
        _scheduler.shutdown(wait=False)
        logger.info("Scheduler stopped")
