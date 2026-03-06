"""FastAPI router for job discovery and management."""
from __future__ import annotations

from typing import Optional

from fastapi import APIRouter, BackgroundTasks, Depends, HTTPException, Query
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, and_
from sqlalchemy.orm import selectinload


from app.core.logging import get_logger
from app.db.session import get_session
from app.models.job import JobPosting, JobSource, JobParsingResult
from app.models.resume import ResumeMaster, ResumeTailored
from app.schemas.job import (
    JobFetchRequest,
    JobFilter,
    JobPostingDetail,
    JobPostingRead,
    JobSourceCreate,
    JobSourceRead,
)
from app.schemas.scoring import WorkflowStateUpdate
from app.schemas.resume import ResumeTailoredRead, TailorRequest
from app.services.jobs.discovery import FeedDiscovery, HTMLDiscovery
from app.services.jobs.dedup import dedup_service
from app.services.jobs.parser import job_parser
from app.services.resume.ingestion import resume_ingestion_service
from app.services.resume.tailoring import tailoring_engine
from app.services.resume.generator import resume_generator
from app.schemas.resume import StructuredResume
from app.core.config import settings
from app.utils.hashing import hash_job

import uuid
from datetime import datetime
from pathlib import Path

router = APIRouter(prefix="/jobs", tags=["Jobs"])
logger = get_logger(__name__)

VALID_WORKFLOW_STATES = {
    "discovered", "shortlisted", "tailored", "reviewed",
    "approved", "exported", "outreach_drafted", "archived",
}


# ── Sources ────────────────────────────────────────────────────────────────────

sources_router = APIRouter(prefix="/sources", tags=["Sources"])


@sources_router.post("", response_model=JobSourceRead, status_code=201)
async def create_source(
    body: JobSourceCreate,
    session: AsyncSession = Depends(get_session),
) -> JobSourceRead:
    source = JobSource(**body.model_dump())
    session.add(source)
    await session.flush()
    return JobSourceRead.model_validate(source)


@sources_router.get("", response_model=list[JobSourceRead])
async def list_sources(
    session: AsyncSession = Depends(get_session),
) -> list[JobSourceRead]:
    result = await session.execute(select(JobSource))
    return [JobSourceRead.model_validate(s) for s in result.scalars().all()]


# ── Job discovery ──────────────────────────────────────────────────────────────

@router.post("/fetch")
async def fetch_jobs(
    body: JobFetchRequest,
    background_tasks: BackgroundTasks,
    session: AsyncSession = Depends(get_session),
) -> dict:
    """Trigger manual job discovery from configured sources."""
    discovery = FeedDiscovery()
    keywords = body.keywords or settings.default_keywords

    # Fetch all enabled sources
    if body.source_ids:
        result = await session.execute(
            select(JobSource).where(
                and_(JobSource.id.in_(body.source_ids), JobSource.enabled == True)
            )
        )
    else:
        result = await session.execute(select(JobSource).where(JobSource.enabled == True))

    sources = result.scalars().all()

    # Also add defaults if no DB sources
    from app.services.jobs.discovery import DEFAULT_RSS_SOURCES
    rss_sources_to_use = [
        {"url": s.url, "name": s.name} for s in sources if s.source_type == "rss"
    ] or [s for s in DEFAULT_RSS_SOURCES if s["type"] == "rss"]

    total_new = 0
    for src in rss_sources_to_use:
        try:
            found = discovery.fetch(src["url"], source_name=src["name"])
            candidates = [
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
            ]
            new_jobs = await dedup_service.filter_new(session, candidates)
            for job_data in new_jobs:
                posting = JobPosting(**job_data)
                session.add(posting)
            total_new += len(new_jobs)
        except Exception as e:
            logger.error("Fetch failed", source=src["name"], error=str(e))

    return {"status": "ok", "new_jobs_discovered": total_new}


# ── Job CRUD ───────────────────────────────────────────────────────────────────

@router.get("", response_model=list[JobPostingRead])
async def list_jobs(
    workflow_state: Optional[str] = Query(None),
    remote_type: Optional[str] = Query(None),
    seniority: Optional[str] = Query(None),
    limit: int = Query(50, le=200),
    offset: int = Query(0),
    session: AsyncSession = Depends(get_session),
) -> list[JobPostingRead]:
    stmt = select(JobPosting)
    if workflow_state:
        stmt = stmt.where(JobPosting.workflow_state == workflow_state)
    if remote_type:
        stmt = stmt.where(JobPosting.remote_type == remote_type)
    if seniority:
        stmt = stmt.where(JobPosting.seniority == seniority)
    stmt = stmt.order_by(JobPosting.fetched_at.desc()).limit(limit).offset(offset)
    result = await session.execute(stmt)
    return [JobPostingRead.model_validate(j) for j in result.scalars().all()]


@router.get("/{job_id}", response_model=JobPostingDetail)
async def get_job(
    job_id: str,
    session: AsyncSession = Depends(get_session),
) -> JobPostingDetail:
    result = await session.execute(
        select(JobPosting).where(JobPosting.id == job_id)
    )
    job = result.scalar_one_or_none()
    if not job:
        raise HTTPException(status_code=404, detail="Job not found")

    # Manually fetch parsing_result to avoid lazy-load in async context
    pr_result = await session.execute(
        select(JobParsingResult).where(JobParsingResult.job_id == job_id)
    )
    pr = pr_result.scalar_one_or_none()

    from app.schemas.job import JobParsingResultRead
    job_dict = {c.key: getattr(job, c.key) for c in job.__table__.columns}
    job_dict["parsing_result"] = JobParsingResultRead.model_validate(pr).model_dump() if pr else None
    return JobPostingDetail.model_validate(job_dict)


@router.post("/{job_id}/parse")
async def parse_job(
    job_id: str,
    session: AsyncSession = Depends(get_session),
) -> dict:
    """Run NLP parsing on the job description."""
    job_result = await session.execute(select(JobPosting).where(JobPosting.id == job_id))
    job = job_result.scalar_one_or_none()
    if not job:
        raise HTTPException(status_code=404, detail="Job not found")

    raw = job.description_raw or ""
    parsed = job_parser.parse(raw)

    # Upsert parsing result
    existing = await session.execute(
        select(JobParsingResult).where(JobParsingResult.job_id == job_id)
    )
    pr = existing.scalar_one_or_none()
    if pr:
        for k, v in parsed.items():
            if hasattr(pr, k):
                setattr(pr, k, v)
    else:
        pr = JobParsingResult(job_id=job_id, **{k: v for k, v in parsed.items() if k != "visa_note"})
        session.add(pr)

    job.visa_sponsorship_note = parsed.get("visa_note")
    job.seniority = parsed.get("seniority")

    return {"status": "parsed", "job_id": job_id, "parsed": parsed}


@router.post("/{job_id}/tailor-resume", response_model=ResumeTailoredRead, status_code=201)
async def tailor_resume(
    job_id: str,
    body: TailorRequest,
    session: AsyncSession = Depends(get_session),
) -> ResumeTailoredRead:
    """Generate a tailored resume for a specific job."""
    job_result = await session.execute(select(JobPosting).where(JobPosting.id == job_id))
    job = job_result.scalar_one_or_none()
    if not job:
        raise HTTPException(status_code=404, detail="Job not found")

    resume_result = await session.execute(
        select(ResumeMaster).where(ResumeMaster.id == body.resume_id)
    )
    base_resume = resume_result.scalar_one_or_none()
    if not base_resume:
        raise HTTPException(status_code=404, detail="Resume not found")

    pr_result = await session.execute(
        select(JobParsingResult).where(JobParsingResult.job_id == job_id)
    )
    pr = pr_result.scalar_one_or_none()
    job_parsed = {}
    if pr:
        job_parsed = {
            "required_skills": pr.required_skills,
            "hard_skills": pr.hard_skills,
            "preferred_skills": pr.preferred_skills,
            "tools": pr.tools,
            "role_family": pr.role_family,
        }

    structured = StructuredResume(**base_resume.parsed_json)
    result = tailoring_engine.tailor(structured, job_parsed, tone=body.tone)

    # Generate files
    tailored_id = str(uuid.uuid4())
    docx_path = settings.export_dir / f"tailored_{tailored_id}.docx"
    txt_path = settings.export_dir / f"tailored_{tailored_id}.txt"

    tailored_resume = StructuredResume(**result["tailored_json"])
    resume_generator.generate_docx(tailored_resume, docx_path)
    resume_generator.generate_plaintext(tailored_resume, txt_path)

    record = ResumeTailored(
        id=tailored_id,
        job_id=job_id,
        resume_id=body.resume_id,
        docx_path=str(docx_path),
        txt_path=str(txt_path),
        tailored_json=result["tailored_json"],
        changelog_json=result["changelog_json"],
        diff_json=result["diff_json"],
        tone=body.tone,
        summary_text=result["summary_text"],
    )
    session.add(record)

    job.workflow_state = "tailored"
    return ResumeTailoredRead.model_validate(record)


@router.get("/{job_id}/resume/diff")
async def get_resume_diff(
    job_id: str,
    session: AsyncSession = Depends(get_session),
) -> dict:
    result = await session.execute(
        select(ResumeTailored).where(ResumeTailored.job_id == job_id)
    )
    tailored = result.scalars().first()
    if not tailored:
        raise HTTPException(status_code=404, detail="No tailored resume found for this job")
    return {"diff": tailored.diff_json, "changelog": tailored.changelog_json}


@router.patch("/{job_id}/workflow")
async def update_workflow(
    job_id: str,
    body: WorkflowStateUpdate,
    session: AsyncSession = Depends(get_session),
) -> dict:
    if body.state not in VALID_WORKFLOW_STATES:
        raise HTTPException(
            status_code=422,
            detail=f"Invalid state. Valid states: {sorted(VALID_WORKFLOW_STATES)}",
        )
    result = await session.execute(select(JobPosting).where(JobPosting.id == job_id))
    job = result.scalar_one_or_none()
    if not job:
        raise HTTPException(status_code=404, detail="Job not found")
    job.workflow_state = body.state
    return {"job_id": job_id, "workflow_state": body.state}


@router.post("/{job_id}/approve")
async def approve_job(
    job_id: str,
    session: AsyncSession = Depends(get_session),
) -> dict:
    result = await session.execute(select(JobPosting).where(JobPosting.id == job_id))
    job = result.scalar_one_or_none()
    if not job:
        raise HTTPException(status_code=404, detail="Job not found")
    job.workflow_state = "approved"
    return {"job_id": job_id, "status": "approved", "message": "Job approved for export."}
