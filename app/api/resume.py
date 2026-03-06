"""FastAPI router for resume operations."""
from __future__ import annotations

import shutil
import uuid
from pathlib import Path

from fastapi import APIRouter, Depends, File, Form, HTTPException, UploadFile
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select

from app.core.config import settings
from app.core.logging import get_logger
from app.db.session import get_session
from app.models.resume import ResumeMaster
from app.schemas.resume import ResumeMasterRead, StructuredResume
from app.services.resume.ingestion import resume_ingestion_service

router = APIRouter(prefix="/resume", tags=["Resume"])
logger = get_logger(__name__)


@router.post("/upload", response_model=ResumeMasterRead, status_code=201)
async def upload_resume(
    user_id: str = Form(...),
    file: UploadFile = File(...),
    session: AsyncSession = Depends(get_session),
) -> ResumeMasterRead:
    """Upload and parse a master resume (DOCX or PDF)."""
    ext = Path(file.filename or "").suffix.lower()
    if ext not in (".docx", ".pdf"):
        raise HTTPException(status_code=422, detail="Only DOCX and PDF resumes are supported.")

    # Save file
    resume_id = str(uuid.uuid4())
    dest = settings.resume_upload_dir / f"{resume_id}{ext}"
    with open(dest, "wb") as f:
        shutil.copyfileobj(file.file, f)

    # Parse
    try:
        structured: StructuredResume = resume_ingestion_service.ingest(str(dest))
    except Exception as e:
        dest.unlink(missing_ok=True)
        logger.error("Resume ingestion failed", error=str(e))
        raise HTTPException(status_code=422, detail=f"Resume parsing failed: {e}")

    record = ResumeMaster(
        id=resume_id,
        user_id=user_id,
        file_path=str(dest),
        file_type=ext.lstrip("."),
        parsed_json=structured.model_dump(),
        raw_text=structured.raw_text,
        truth_constraints={},
    )
    session.add(record)
    await session.commit()
    await session.refresh(record)
    return ResumeMasterRead.model_validate(record)


@router.get("", response_model=list[ResumeMasterRead])
async def list_resumes(
    user_id: str,
    session: AsyncSession = Depends(get_session),
) -> list[ResumeMasterRead]:
    result = await session.execute(
        select(ResumeMaster).where(ResumeMaster.user_id == user_id, ResumeMaster.is_active == True)
    )
    resumes = result.scalars().all()
    return [ResumeMasterRead.model_validate(r) for r in resumes]


@router.get("/{resume_id}", response_model=ResumeMasterRead)
async def get_resume(
    resume_id: str,
    session: AsyncSession = Depends(get_session),
) -> ResumeMasterRead:
    result = await session.execute(select(ResumeMaster).where(ResumeMaster.id == resume_id))
    resume = result.scalar_one_or_none()
    if not resume:
        raise HTTPException(status_code=404, detail="Resume not found")
    return ResumeMasterRead.model_validate(resume)
