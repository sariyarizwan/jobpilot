"""Resume tailoring engine — adapts a master resume for a specific job."""
from __future__ import annotations

import copy
import difflib
from typing import Optional

from jinja2 import Environment, FileSystemLoader, Template

from app.core.config import settings
from app.core.logging import get_logger
from app.schemas.resume import StructuredResume

logger = get_logger(__name__)

TONE_DESCS = {
    "conservative": "concise and factual, minimal reordering, close to original wording",
    "balanced": "clearly aligned with job requirements, reorders emphasis without distortion",
    "aggressive": "maximally keyword-aligned, front-loads most relevant experience, still 100% truthful",
}


class TailoringEngine:
    """
    Tailors a StructuredResume to a specific job parsing result.
    NEVER fabricates experience, skills, employers, or certifications.
    Gaps are surfaced as 'missing / not evidenced' rather than invented.
    """

    def tailor(
        self,
        resume: StructuredResume,
        job_parsed: dict,
        tone: str = "balanced",
    ) -> dict:
        """
        Returns a tailored resume dict with:
        - tailored_json: the updated structured resume
        - changelog: list of {field, original, updated, reason}
        - diff_json: side-by-side diff per section
        - summary_text: new summary text
        - missing_skills: skills in JD not evidenced in resume
        """
        tone = tone if tone in TONE_DESCS else "balanced"
        tailored = copy.deepcopy(resume.model_dump())
        changelog: list[dict] = []

        # 1. Identify JD skill requirements
        required = set(job_parsed.get("required_skills", []) + job_parsed.get("hard_skills", []))
        preferred = set(job_parsed.get("preferred_skills", []))
        all_resume_skills = {s.lower() for s in resume.skills}
        all_resume_text = resume.raw_text.lower()

        # 2. Re-rank skills — push JD-matching skills to top
        original_skills = list(resume.skills)
        jd_matching = [s for s in resume.skills if s.lower() in required or s.lower() in preferred]
        other_skills = [s for s in resume.skills if s not in jd_matching]
        tailored["skills"] = jd_matching + other_skills

        if jd_matching != original_skills[: len(jd_matching)]:
            changelog.append({
                "field": "skills",
                "original": original_skills,
                "updated": tailored["skills"],
                "reason": f"Re-ranked to surface JD-aligned skills first: {jd_matching[:5]}",
            })

        # 3. Re-order experience bullets — push relevant bullets up
        for i, exp in enumerate(tailored["experience"]):
            original_bullets = list(exp["bullets"])
            scored = self._score_bullets(exp["bullets"], required)
            reordered = [b for _, b in sorted(scored, reverse=True)]
            tailored["experience"][i]["bullets"] = reordered
            if reordered != original_bullets:
                changelog.append({
                    "field": f"experience[{i}].bullets",
                    "original": original_bullets,
                    "updated": reordered,
                    "reason": "Reordered to front-load most JD-relevant bullets",
                })

        # 4. Rewrite summary using Jinja2 template
        new_summary = self._rewrite_summary(resume, job_parsed, tone)
        if new_summary != resume.summary:
            changelog.append({
                "field": "summary",
                "original": resume.summary,
                "updated": new_summary,
                "reason": f"Summary adapted to target role: {job_parsed.get('role_family', 'unknown')}, tone={tone}",
            })
        tailored["summary"] = new_summary

        # 5. Identify gaps — never invent, just surface
        missing_required = [
            s for s in sorted(required)
            if s not in all_resume_skills and s not in all_resume_text
        ]
        missing_preferred = [
            s for s in sorted(preferred)
            if s not in all_resume_skills and s not in all_resume_text
        ]

        # 6. Build diffs
        diff_json = self._build_diff(resume, tailored)

        return {
            "tailored_json": tailored,
            "changelog_json": changelog,
            "diff_json": diff_json,
            "summary_text": new_summary,
            "missing_required": missing_required,
            "missing_preferred": missing_preferred,
        }

    def _score_bullets(self, bullets: list[str], keywords: set[str]) -> list[tuple[int, str]]:
        scored = []
        for bullet in bullets:
            lower = bullet.lower()
            score = sum(1 for kw in keywords if kw in lower)
            scored.append((score, bullet))
        return scored

    def _rewrite_summary(
        self, resume: StructuredResume, job_parsed: dict, tone: str
    ) -> str:
        """Use Jinja2 to produce a job-aligned summary from existing profile data."""
        try:
            env = Environment(
                loader=FileSystemLoader(str(settings.resume_upload_dir.parent / "app" / "templates"))
            )
            template = env.get_template("resume_summary.j2")
            return template.render(
                original_summary=resume.summary,
                role_family=job_parsed.get("role_family", "data"),
                required_skills=job_parsed.get("required_skills", [])[:8],
                tools=job_parsed.get("tools", [])[:5],
                tone=tone,
                tone_desc=TONE_DESCS[tone],
            )
        except Exception as e:
            logger.warning("Template rendering failed, using original summary", error=str(e))
            return resume.summary

    def _build_diff(self, original: StructuredResume, tailored: dict) -> dict:
        """Build side-by-side diff for summary and skills."""
        orig_summary_lines = original.summary.splitlines()
        new_summary_lines = tailored.get("summary", "").splitlines()
        summary_diff = list(
            difflib.unified_diff(orig_summary_lines, new_summary_lines, lineterm="")
        )

        orig_skills_lines = original.skills
        new_skills_lines = tailored.get("skills", [])
        skills_diff = list(
            difflib.unified_diff(orig_skills_lines, new_skills_lines, lineterm="")
        )

        return {
            "summary": summary_diff,
            "skills": skills_diff,
        }


tailoring_engine = TailoringEngine()
