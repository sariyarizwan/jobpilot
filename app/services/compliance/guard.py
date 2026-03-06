"""Compliance and safety guardrails service."""
from __future__ import annotations

import time
from collections import defaultdict
from typing import Optional
from urllib.parse import urlparse
from urllib.robotparser import RobotFileParser

import requests

from app.core.config import settings
from app.core.logging import get_logger

logger = get_logger(__name__)

# ── Blocked source patterns ────────────────────────────────────────────────────

BLOCKED_DOMAINS = frozenset([
    # Login-gated or known to disallow scraping
    "linkedin.com/jobs",  # only public profile reading, not job API scraping
    "glassdoor.com",
    "indeed.com",  # indeed feeds ok, direct scraping blocked by ToS
    "ziprecruiter.com",
])

# ── Rate Limiter ──────────────────────────────────────────────────────────────

class RateLimiter:
    """Per-domain token bucket rate limiter."""

    def __init__(self) -> None:
        self._last_request: dict[str, float] = defaultdict(float)
        self._delays: dict[str, float] = {}
        # Load domain-specific overrides
        for entry in settings.domain_rate_limits:
            domain = entry.get("domain", "")
            delay = entry.get("delay", settings.default_rate_limit_delay_seconds)
            self._delays[domain] = float(delay)

    def get_delay(self, domain: str) -> float:
        return self._delays.get(domain, settings.default_rate_limit_delay_seconds)

    def wait(self, url: str) -> None:
        domain = urlparse(url).netloc
        delay = self.get_delay(domain)
        elapsed = time.monotonic() - self._last_request[domain]
        if elapsed < delay:
            sleep_time = delay - elapsed
            logger.debug("Rate limiting", domain=domain, sleep=round(sleep_time, 2))
            time.sleep(sleep_time)
        self._last_request[domain] = time.monotonic()


rate_limiter = RateLimiter()

# ── Robots.txt checker ────────────────────────────────────────────────────────

_robots_cache: dict[str, RobotFileParser] = {}


def can_fetch(url: str, user_agent: str = "*") -> bool:
    """Return True if robots.txt allows fetching the given URL."""
    if not settings.check_robots_txt:
        return True

    parsed = urlparse(url)
    root = f"{parsed.scheme}://{parsed.netloc}"
    robots_url = f"{root}/robots.txt"

    if root not in _robots_cache:
        rp = RobotFileParser()
        rp.set_url(robots_url)
        try:
            rp.read()
            _robots_cache[root] = rp
        except Exception as e:
            logger.warning("Could not fetch robots.txt", url=robots_url, error=str(e))
            return True  # give benefit of the doubt

    return _robots_cache[root].can_fetch(user_agent, url)


# ── Source blocklist ──────────────────────────────────────────────────────────

def is_source_allowed(url: str) -> tuple[bool, str]:
    """Check if a source URL is allowed.
    Returns (allowed: bool, reason: str).
    """
    for blocked in BLOCKED_DOMAINS:
        if blocked in url:
            return False, f"Domain blocked: {blocked}"

    if not can_fetch(url):
        return False, "Blocked by robots.txt"

    return True, "ok"


# ── Mass-send guard ───────────────────────────────────────────────────────────

class MassMessageGuard:
    """Hard block against automatic mass outreach sending."""

    @staticmethod
    def check() -> None:
        """Raises if auto-send would be triggered."""
        if settings.auto_send_outreach:
            raise PermissionError(
                "AUTO_SEND_OUTREACH is enabled — this is not allowed. "
                "All outreach must be sent manually after user review."
            )
        if settings.max_outreach_per_run > 0:
            raise PermissionError(
                "MAX_OUTREACH_PER_RUN > 0 — mass outreach is not permitted. "
                "Drafts must be reviewed and sent individually."
            )


mass_guard = MassMessageGuard()


# ── Compliance logger (writes to DB) ─────────────────────────────────────────

class ComplianceLogger:
    """Sync compliance event writer; use async variant in endpoints."""

    def log_sync(
        self,
        event_type: str,
        description: str,
        severity: str = "info",
        source_url: Optional[str] = None,
        job_id: Optional[str] = None,
    ) -> None:
        logger.info(
            "compliance_event",
            event_type=event_type,
            description=description,
            severity=severity,
            source_url=source_url,
            job_id=job_id,
        )


compliance_logger = ComplianceLogger()
