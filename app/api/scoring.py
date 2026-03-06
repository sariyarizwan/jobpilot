"""FastAPI routers for scoring, contacts, outreach, and export."""
from __future__ import annotations

from datetime import datetime
from pathlib import Path
from typing import Optional

from fastapi import APIRouter, Depends, HTTPException
from fastapi.responses import FileResponse
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select

from app.core.logging import get_logger
from app.db.session import get_session
from app.models.contacts import ContactLead, OutreachDraft
from app.models.job import JobPosting, JobParsingResult
from app.models.resume import ResumeMaster, ResumeTailored
from app.models.scoring import MatchScore
from app.schemas.scoring import (
    ContactDiscoverRequest,
    ContactLeadRead,
    MatchScoreRead,
    OutreachDraftRead,
    OutreachGenerateRequest,
    ScoreRequest,
)
from app.services.contacts.discovery import contact_discovery_service
from app.services.messaging.outreach import outreach_service
from app.services.scoring.engine import scoring_engine
from app.schemas.resume import StructuredResume
from app.utils.export import build_export_path, build_job_summary_md, write_json, write_text, COMPLIANCE_NOTICE

logger = get_logger(__name__)

# ── Scoring ────────────────────────────────────────────────────────────────────

scoring_router = APIRouter(prefix="/jobs", tags=["Scoring"])


@scoring_router.post("/{job_id}/score", response_model=MatchScoreRead, status_code=201)
async def score_job(
    job_id: str,
    body: ScoreRequest,
    session: AsyncSession = Depends(get_session),
) -> MatchScoreRead:
    """Compute estimated match score for a job × resume pair."""
    job_result = await session.execute(select(JobPosting).where(JobPosting.id == job_id))
    job = job_result.scalar_one_or_none()
    if not job:
        raise HTTPException(status_code=404, detail="Job not found")

    resume_result = await session.execute(select(ResumeMaster).where(ResumeMaster.id == body.resume_id))
    resume = resume_result.scalar_one_or_none()
    if not resume:
        raise HTTPException(status_code=404, detail="Resume not found")

    pr_result = await session.execute(
        select(JobParsingResult).where(JobParsingResult.job_id == job_id)
    )
    pr = pr_result.scalar_one_or_none()
    job_parsed = {}
    if pr:
        job_parsed = {c.key: getattr(pr, c.key) for c in pr.__table__.columns}

    weights = body.weights.model_dump() if body.weights else None
    result = scoring_engine.score(
        resume=resume.parsed_json,
        job_parsed=job_parsed,
        job_title=job.title,
        weights=weights,
    )

    score_record = MatchScore(
        job_id=job_id,
        resume_id=body.resume_id,
        total_score=result["total_score"],
        component_scores=result["component_scores"],
        weights_used=result["weights_used"],
        explanation=result["explanation"],
        missing_required=result["missing_required"],
        missing_preferred=result["missing_preferred"],
        weak_spots=result["weak_spots"],
        suggestions=result["suggestions"],
        matched_keywords=result["matched_keywords"],
        matched_bullets=result["matched_bullets"],
    )
    session.add(score_record)
    return MatchScoreRead.model_validate(score_record)


@scoring_router.get("/{job_id}/score", response_model=list[MatchScoreRead])
async def get_scores(
    job_id: str,
    session: AsyncSession = Depends(get_session),
) -> list[MatchScoreRead]:
    result = await session.execute(select(MatchScore).where(MatchScore.job_id == job_id))
    return [MatchScoreRead.model_validate(s) for s in result.scalars().all()]


# ── Contacts ───────────────────────────────────────────────────────────────────

contacts_router = APIRouter(prefix="/jobs", tags=["Contacts"])


@contacts_router.post("/{job_id}/contacts/discover", response_model=list[ContactLeadRead], status_code=201)
async def discover_contacts(
    job_id: str,
    body: ContactDiscoverRequest,
    session: AsyncSession = Depends(get_session),
) -> list[ContactLeadRead]:
    """Search publicly accessible pages for contact leads."""
    job_result = await session.execute(select(JobPosting).where(JobPosting.id == job_id))
    job = job_result.scalar_one_or_none()
    if not job:
        raise HTTPException(status_code=404, detail="Job not found")

    leads = contact_discovery_service.discover(
        company=body.company or job.company,
        role=body.role,
        team=body.team,
        job_url=job.url,
    )

    records = []
    for lead in leads:
        record = ContactLead(job_id=job_id, **lead)
        session.add(record)
        records.append(record)

    return [ContactLeadRead.model_validate(r) for r in records]


@contacts_router.get("/{job_id}/contacts", response_model=list[ContactLeadRead])
async def list_contacts(
    job_id: str,
    session: AsyncSession = Depends(get_session),
) -> list[ContactLeadRead]:
    result = await session.execute(select(ContactLead).where(ContactLead.job_id == job_id))
    return [ContactLeadRead.model_validate(c) for c in result.scalars().all()]


# ── Outreach ───────────────────────────────────────────────────────────────────

outreach_router = APIRouter(prefix="/jobs", tags=["Outreach"])


@outreach_router.post("/{job_id}/outreach/generate", response_model=list[OutreachDraftRead], status_code=201)
async def generate_outreach(
    job_id: str,
    body: OutreachGenerateRequest,
    session: AsyncSession = Depends(get_session),
) -> list[OutreachDraftRead]:
    """Generate outreach draft messages — never auto-sent."""
    job_result = await session.execute(select(JobPosting).where(JobPosting.id == job_id))
    job = job_result.scalar_one_or_none()
    if not job:
        raise HTTPException(status_code=404, detail="Job not found")

    resume_result = await session.execute(select(ResumeMaster).where(ResumeMaster.id == body.resume_id))
    resume = resume_result.scalar_one_or_none()
    if not resume:
        raise HTTPException(status_code=404, detail="Resume not found")

    contact_data = None
    if body.contact_id:
        cr = await session.execute(select(ContactLead).where(ContactLead.id == body.contact_id))
        contact = cr.scalar_one_or_none()
        if contact:
            contact_data = {
                "name": contact.name,
                "role": contact.role,
                "linkedin_url": contact.linkedin_url,
            }

    drafts = outreach_service.generate_drafts(
        job={"id": job_id, "title": job.title, "company": job.company, "url": job.url},
        resume=resume.parsed_json,
        contact=contact_data,
        draft_types=body.draft_types,
        tone=body.tone,
    )

    records = []
    for draft in drafts:
        record = OutreachDraft(
            job_id=job_id,
            contact_id=body.contact_id,
            **draft,
        )
        session.add(record)
        records.append(record)

    job.workflow_state = "outreach_drafted"
    return [OutreachDraftRead.model_validate(r) for r in records]


@outreach_router.get("/{job_id}/outreach", response_model=list[OutreachDraftRead])
async def list_outreach(
    job_id: str,
    session: AsyncSession = Depends(get_session),
) -> list[OutreachDraftRead]:
    result = await session.execute(select(OutreachDraft).where(OutreachDraft.job_id == job_id))
    return [OutreachDraftRead.model_validate(d) for d in result.scalars().all()]


@outreach_router.post("/{job_id}/outreach/{draft_id}/approve")
async def approve_draft(
    job_id: str,
    draft_id: str,
    session: AsyncSession = Depends(get_session),
) -> dict:
    result = await session.execute(select(OutreachDraft).where(OutreachDraft.id == draft_id))
    draft = result.scalar_one_or_none()
    if not draft:
        raise HTTPException(status_code=404, detail="Draft not found")
    draft.status = "approved"
    draft.approved_at = datetime.utcnow()
    return {"draft_id": draft_id, "status": "approved", "message": "Approved for manual sending only."}


# ── Export ─────────────────────────────────────────────────────────────────────

export_router = APIRouter(prefix="/jobs", tags=["Export"])


@export_router.post("/{job_id}/export")
async def export_job_packet(
    job_id: str,
    resume_id: str,
    session: AsyncSession = Depends(get_session),
) -> dict:
    """Build complete export packet for a job."""
    job_result = await session.execute(select(JobPosting).where(JobPosting.id == job_id))
    job = job_result.scalar_one_or_none()
    if not job:
        raise HTTPException(status_code=404, detail="Job not found")

    if job.workflow_state not in ("approved", "tailored"):
        raise HTTPException(
            status_code=422,
            detail="Job must be approved or tailored before export."
        )

    export_dir = build_export_path(job_id, job.company)

    # Job summary
    score_result = await session.execute(
        select(MatchScore).where(MatchScore.job_id == job_id).order_by(MatchScore.scored_at.desc())
    )
    score = score_result.scalars().first()
    score_dict = None
    if score:
        score_dict = {
            "total_score": score.total_score,
            "explanation": score.explanation,
            "missing_required": score.missing_required,
        }

    job_dict = {
        "id": job.id,
        "title": job.title,
        "company": job.company,
        "location": job.location,
        "remote_type": job.remote_type,
        "seniority": job.seniority,
        "posted_at": str(job.posted_at),
        "url": job.url,
        "workflow_state": job.workflow_state,
    }

    write_text(export_dir / "job_summary.md", build_job_summary_md(job_dict, score_dict) + COMPLIANCE_NOTICE)

    if score:
        write_json(export_dir / "scoring_report.json", {
            "total_score": score.total_score,
            "component_scores": score.component_scores,
            "weights_used": score.weights_used,
            "missing_required": score.missing_required,
            "missing_preferred": score.missing_preferred,
            "weak_spots": score.weak_spots,
            "suggestions": score.suggestions,
            "matched_keywords": score.matched_keywords,
        })

    # Outreach drafts
    drafts_result = await session.execute(select(OutreachDraft).where(OutreachDraft.job_id == job_id))
    drafts = drafts_result.scalars().all()
    if drafts:
        outreach_md = "\n\n---\n\n".join(
            f"## {d.draft_type}\n\n**Status:** {d.status}\n\n{d.content}" for d in drafts
        )
        outreach_md += COMPLIANCE_NOTICE
        write_text(export_dir / "outreach_drafts.md", outreach_md)

    # Source links
    write_json(export_dir / "source_links.json", {"job_url": job.url, "job_id": job.id})

    # Copy tailored resume if exists
    tailored_result = await session.execute(
        select(ResumeTailored).where(
            ResumeTailored.job_id == job_id, ResumeTailored.resume_id == resume_id
        )
    )
    tailored = tailored_result.scalars().first()
    if tailored:
        if tailored.docx_path and Path(tailored.docx_path).exists():
            import shutil
            shutil.copy(tailored.docx_path, export_dir / "tailored_resume.docx")
        if tailored.txt_path and Path(tailored.txt_path).exists():
            import shutil
            shutil.copy(tailored.txt_path, export_dir / "tailored_resume.txt")

    job.workflow_state = "exported"

    return {
        "status": "exported",
        "export_dir": str(export_dir),
        "files": [str(f.name) for f in export_dir.iterdir()],
    }
