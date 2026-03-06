"""Job deduplication service."""
from __future__ import annotations

from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select

from app.models.job import JobPosting
from app.utils.hashing import hash_job


class DeduplicationService:
    """Check whether a job already exists in the database."""

    async def exists(self, session: AsyncSession, url_hash: str) -> bool:
        result = await session.execute(
            select(JobPosting.id).where(JobPosting.url_hash == url_hash).limit(1)
        )
        return result.scalar_one_or_none() is not None

    async def filter_new(
        self, session: AsyncSession, candidates: list[dict]
    ) -> list[dict]:
        """Return only candidates whose url_hash is not already in DB."""
        new_jobs = []
        for job in candidates:
            url_hash = job.get("url_hash") or hash_job(
                job.get("title", ""),
                job.get("company", ""),
                job.get("location", ""),
                job.get("url", ""),
            )
            if not await self.exists(session, url_hash):
                job["url_hash"] = url_hash
                new_jobs.append(job)
        return new_jobs


dedup_service = DeduplicationService()
