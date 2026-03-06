"""JobPilot — FastAPI application entry point."""
from __future__ import annotations

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.api.jobs import router as jobs_router, sources_router
from app.api.resume import router as resume_router
from app.api.scoring import (
    contacts_router,
    export_router,
    outreach_router,
    scoring_router,
)
from app.core.config import settings
from app.core.startup import lifespan

COMPLIANCE_NOTICE = (
    "This tool prepares job materials and contact drafts for review. "
    "It does not guarantee ATS outcomes, auto-send outreach by default, "
    "or bypass platform restrictions."
)

app = FastAPI(
    title="JobPilot API",
    description=(
        "Local-first job discovery, resume tailoring, and outreach preparation.\n\n"
        f"⚠️  **Compliance Notice**: {COMPLIANCE_NOTICE}"
    ),
    version="0.1.0",
    lifespan=lifespan,
)

# CORS for frontend dev server
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173", "http://localhost:3000"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Mount all routers
app.include_router(resume_router)
app.include_router(jobs_router)
app.include_router(sources_router)
app.include_router(scoring_router)
app.include_router(contacts_router)
app.include_router(outreach_router)
app.include_router(export_router)


# ── Browser Assist ─────────────────────────────────────────────────────────────

from fastapi import APIRouter
from pydantic import BaseModel

browser_router = APIRouter(prefix="/browser-assist", tags=["Browser Assist"])


class BrowserAnalyzeRequest(BaseModel):
    page_text: str
    page_url: str
    resume_id: str | None = None


@browser_router.post("/analyze")
async def browser_analyze(body: BrowserAnalyzeRequest) -> dict:
    """
    Analyze a public job page sent from the browser extension.
    All logic stays local in the backend.
    """
    from app.services.jobs.parser import job_parser

    parsed = job_parser.parse(body.page_text)

    result: dict = {
        "source_url": body.page_url,
        "parsed_keywords": {
            "required_skills": parsed.get("required_skills", []),
            "hard_skills": parsed.get("hard_skills", [])[:15],
            "tools": parsed.get("tools", []),
            "cloud_platforms": parsed.get("cloud_platforms", []),
            "programming_languages": parsed.get("programming_languages", []),
        },
        "seniority": parsed.get("seniority"),
        "role_family": parsed.get("role_family"),
        "visa_note": parsed.get("visa_note"),
        "estimated_match_score": None,
        "tailored_summary_suggestion": None,
        "outreach_suggestion": None,
        "compliance_notice": COMPLIANCE_NOTICE,
    }

    # If resume_id provided, run quick score
    if body.resume_id:
        from app.db.session import AsyncSessionLocal
        from app.models.resume import ResumeMaster
        from app.services.scoring.engine import scoring_engine
        from sqlalchemy import select

        async with AsyncSessionLocal() as session:
            rr = await session.execute(
                select(ResumeMaster).where(ResumeMaster.id == body.resume_id)
            )
            resume = rr.scalar_one_or_none()
            if resume:
                score_result = scoring_engine.score(
                    resume=resume.parsed_json,
                    job_parsed=parsed,
                    job_title="",
                )
                result["estimated_match_score"] = {
                    "total": score_result["total_score"],
                    "matched_keywords": score_result["matched_keywords"][:8],
                    "missing_required": score_result["missing_required"][:5],
                    "explanation": score_result["explanation"],
                }

    return result


app.include_router(browser_router)


# ── Health check ───────────────────────────────────────────────────────────────

@app.get("/health", tags=["Health"])
async def health() -> dict:
    return {
        "status": "ok",
        "app": settings.app_name,
        "env": settings.app_env,
        "compliance_notice": COMPLIANCE_NOTICE,
    }
