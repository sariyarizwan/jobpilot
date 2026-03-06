"""Outreach draft generator using Jinja2 templates."""
from __future__ import annotations

from pathlib import Path
from typing import Optional

from jinja2 import Environment, FileSystemLoader

from app.core.config import settings
from app.core.logging import get_logger

logger = get_logger(__name__)

TEMPLATE_DIR = Path(__file__).parent.parent.parent / "templates"

DRAFT_TYPES = {
    "linkedin_connection": "outreach_connection.j2",
    "referral_ask": "outreach_referral.j2",
    "recruiter_followup": "outreach_recruiter.j2",
    "hiring_manager_intro": "outreach_hiring_mgr.j2",
}


class OutreachService:
    """
    Generates outreach message drafts only.
    All drafts default to status='draft'.
    Auto-sending is NEVER triggered.
    User must manually review and send.
    """

    def generate_drafts(
        self,
        *,
        job: dict,
        resume: dict,
        contact: Optional[dict] = None,
        draft_types: list[str],
        tone: str = "warm",
    ) -> list[dict]:
        env = Environment(loader=FileSystemLoader(str(TEMPLATE_DIR)))

        results = []
        for draft_type in draft_types:
            template_file = DRAFT_TYPES.get(draft_type)
            if not template_file:
                logger.warning("Unknown draft type", draft_type=draft_type)
                continue

            context = self._build_context(job, resume, contact, tone)

            try:
                template = env.get_template(template_file)
                content = template.render(**context)
            except Exception as e:
                logger.error("Template render failed", template=template_file, error=str(e))
                content = self._fallback_draft(draft_type, context)

            placeholders = self._detect_placeholders(content)

            results.append({
                "draft_type": draft_type,
                "tone": tone,
                "subject": self._make_subject(draft_type, context),
                "content": content,
                "placeholders": placeholders,
                "status": "draft",  # Always draft — never auto-sent
            })

        logger.info(
            "Outreach drafts generated",
            count=len(results),
            job_id=job.get("id"),
            types=draft_types,
        )
        return results

    def _build_context(
        self, job: dict, resume: dict, contact: Optional[dict], tone: str
    ) -> dict:
        top_skills = resume.get("skills", [])[:5]
        # Find most relevant experience
        experience = resume.get("experience", [])
        recent_role = experience[0] if experience else {}

        return {
            "first_name": "[Your First Name]",
            "contact_name": (contact or {}).get("name") or "[Contact Name]",
            "contact_role": (contact or {}).get("role") or "[Contact Role]",
            "job_title": job.get("title", "[Job Title]"),
            "company": job.get("company", "[Company]"),
            "job_url": job.get("url", "[Job URL]"),
            "top_skills": top_skills,
            "recent_title": recent_role.get("title", "[Your Recent Title]"),
            "recent_company": recent_role.get("company", "[Your Recent Company]"),
            "summary_snippet": resume.get("summary", "")[:200],
            "tone": tone,
        }

    def _make_subject(self, draft_type: str, ctx: dict) -> str:
        subjects = {
            "linkedin_connection": f"Connection request — {ctx['job_title']} at {ctx['company']}",
            "referral_ask": f"Exploring opportunities at {ctx['company']}",
            "recruiter_followup": f"Following up on {ctx['job_title']} application",
            "hiring_manager_intro": f"Interest in {ctx['job_title']} role at {ctx['company']}",
        }
        return subjects.get(draft_type, f"Regarding {ctx['job_title']} at {ctx['company']}")

    def _detect_placeholders(self, content: str) -> list[str]:
        import re
        return list(set(re.findall(r"\[([^\]]+)\]", content)))

    def _fallback_draft(self, draft_type: str, ctx: dict) -> str:
        return (
            f"Hi {ctx['contact_name']},\n\n"
            f"I am reaching out regarding the {ctx['job_title']} position at {ctx['company']}. "
            f"I believe my background in {', '.join(ctx['top_skills'][:3])} could be a strong fit.\n\n"
            f"I would love to connect and learn more about this opportunity.\n\n"
            f"Best regards,\n{ctx['first_name']}\n\n"
            f"---\n"
            f"⚠️ DRAFT — Review carefully before sending. Do not auto-send."
        )


outreach_service = OutreachService()
