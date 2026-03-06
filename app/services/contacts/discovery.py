"""Public contact discovery service — only public pages, no gated access."""
from __future__ import annotations

import re
from typing import Optional

import requests
from bs4 import BeautifulSoup

from app.core.logging import get_logger
from app.services.compliance.guard import (
    compliance_logger,
    is_source_allowed,
    rate_limiter,
)

logger = get_logger(__name__)

HEADERS = {
    "User-Agent": "JobPilot/1.0 (local job assistant; public info only)",
}

# Patterns for finding public professional email on company's own pages
PUBLIC_EMAIL_PATTERN = re.compile(
    r"[a-zA-Z0-9_.+-]+@[a-zA-Z0-9-]+\.[a-zA-Z0-9-.]+"
)


class ContactDiscoveryService:
    """
    Searches only publicly accessible pages for contact information.
    NEVER accesses gated/login-required pages.
    NEVER harvests private email addresses.
    Labels all contact data with confidence and source attribution.
    """

    def discover(
        self,
        company: str,
        role: Optional[str] = None,
        team: Optional[str] = None,
        job_url: Optional[str] = None,
    ) -> list[dict]:
        leads: list[dict] = []

        # Strategy 1: Check the job posting page itself for team/recruiter mentions
        if job_url:
            leads.extend(self._scan_job_page(job_url, company))

        # Strategy 2: Check company LinkedIn public page (search result page only)
        # NOTE: We do NOT log into LinkedIn or scrape behind auth.
        # Only using public Google search if available.

        # Strategy 3: Check company's public About/Team page
        about_url = self._guess_about_url(company)
        if about_url:
            leads.extend(self._scan_about_page(about_url, company, role))

        # Deduplicate by linkedin_url or name
        seen = set()
        unique_leads = []
        for lead in leads:
            key = lead.get("linkedin_url") or lead.get("name", "")
            if key and key not in seen:
                seen.add(key)
                unique_leads.append(lead)

        compliance_logger.log_sync(
            "contact_discovery",
            f"Discovered {len(unique_leads)} public contacts for {company}",
            severity="info",
        )
        return unique_leads

    def _scan_job_page(self, url: str, company: str) -> list[dict]:
        allowed, reason = is_source_allowed(url)
        if not allowed:
            compliance_logger.log_sync(
                "source_blocked",
                f"Contact discovery blocked for {url}: {reason}",
                severity="warning",
                source_url=url,
            )
            return []

        rate_limiter.wait(url)
        try:
            resp = requests.get(url, headers=HEADERS, timeout=10)
            resp.raise_for_status()
        except Exception as e:
            logger.warning("Job page fetch failed", url=url, error=str(e))
            return []

        soup = BeautifulSoup(resp.text, "lxml")
        text = soup.get_text(" ", strip=True)

        leads = []

        # Look for recruiter/hiring-manager mentions
        recruiter_matches = re.finditer(
            r"(recruiter|talent\s+acquisition|hiring\s+manager|team\s+lead)[^\n.]{0,100}",
            text,
            re.IGNORECASE,
        )
        for match in recruiter_matches:
            snippet = match.group(0)
            leads.append({
                "name": None,
                "role": match.group(1).strip(),
                "company": company,
                "linkedin_url": None,
                "email": "not publicly found",
                "source_url": url,
                "source_type": "job_posting",
                "confidence": "low",
                "is_verified": False,
                "data_quality_notes": f"Inferred from job page text: '{snippet[:80]}'",
                "notes": snippet[:120],
            })

        return leads[:3]  # cap to avoid noise

    def _scan_about_page(self, url: str, company: str, role: Optional[str]) -> list[dict]:
        allowed, reason = is_source_allowed(url)
        if not allowed:
            return []

        rate_limiter.wait(url)
        try:
            resp = requests.get(url, headers=HEADERS, timeout=10)
            resp.raise_for_status()
        except Exception as e:
            logger.warning("About page fetch failed", url=url, error=str(e))
            return []

        soup = BeautifulSoup(resp.text, "lxml")
        leads = []

        # Look for team member cards on public about pages
        for card in soup.find_all(["div", "article", "li"], class_=re.compile(r"team|member|person", re.I)):
            name_el = card.find(["h2", "h3", "h4", "strong"])
            role_el = card.find(["p", "span"], class_=re.compile(r"title|role|position", re.I))
            if not name_el:
                continue

            name = name_el.get_text(strip=True)
            person_role = role_el.get_text(strip=True) if role_el else ""

            # Check for public LinkedIn link
            linkedin_url = None
            for a in card.find_all("a", href=True):
                if "linkedin.com" in a["href"] and "/in/" in a["href"]:
                    linkedin_url = a["href"]
                    break

            # Public email on official page
            email_match = PUBLIC_EMAIL_PATTERN.search(card.get_text())
            email = email_match.group(0) if email_match else "not publicly found"

            confidence = "high" if linkedin_url else "medium"

            leads.append({
                "name": name,
                "role": person_role,
                "company": company,
                "linkedin_url": linkedin_url,
                "email": email,
                "source_url": url,
                "source_type": "company_about_page",
                "confidence": confidence,
                "is_verified": bool(linkedin_url),
                "data_quality_notes": "Found on public company about/team page",
                "notes": None,
            })

        return leads[:5]

    def _guess_about_url(self, company: str) -> Optional[str]:
        """
        Attempt to construct a guessable public about/team URL.
        This is never guaranteed and may 404.
        """
        slug = company.lower().strip().replace(" ", "")
        candidates = [
            f"https://www.{slug}.com/about",
            f"https://www.{slug}.com/team",
            f"https://www.{slug}.com/company",
        ]
        # We return the first; it will be validated in _scan_about_page
        return candidates[0]


contact_discovery_service = ContactDiscoveryService()
