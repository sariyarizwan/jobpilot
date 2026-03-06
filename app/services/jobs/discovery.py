"""Job discovery service — RSS feeds and public HTML pages."""
from __future__ import annotations

import time
from datetime import datetime
from typing import Optional

import feedparser
import requests
from bs4 import BeautifulSoup
from tenacity import retry, stop_after_attempt, wait_exponential

from app.core.config import settings
from app.core.logging import get_logger
from app.services.compliance.guard import compliance_logger, is_source_allowed, rate_limiter
from app.utils.hashing import hash_job
from app.utils.text import clean_html, normalize_text

logger = get_logger(__name__)

HEADERS = {
    "User-Agent": "JobPilot/1.0 (local job assistant; contact: user@example.com)",
    "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
}


class DiscoveredJob:
    """Raw job candidate from any source before DB persistence."""

    def __init__(
        self,
        *,
        title: str,
        company: str,
        url: str,
        description_raw: str = "",
        location: str = "",
        posted_at: Optional[datetime] = None,
        source_name: str = "",
    ) -> None:
        self.title = title
        self.company = company
        self.url = url
        self.description_raw = description_raw
        self.location = location
        self.posted_at = posted_at
        self.source_name = source_name
        self.url_hash = hash_job(title, company, location, url)


class FeedDiscovery:
    """Discover jobs from RSS/Atom feeds."""

    @retry(stop=stop_after_attempt(3), wait=wait_exponential(multiplier=1, min=2, max=10))
    def fetch(self, url: str, source_name: str = "") -> list[DiscoveredJob]:
        allowed, reason = is_source_allowed(url)
        if not allowed:
            compliance_logger.log_sync(
                "source_blocked", f"Blocked {url}: {reason}", severity="warning", source_url=url
            )
            logger.warning("Feed blocked", url=url, reason=reason)
            return []

        rate_limiter.wait(url)
        logger.info("Fetching feed", url=url)

        feed = feedparser.parse(url)
        jobs: list[DiscoveredJob] = []

        for entry in feed.entries:
            title = entry.get("title", "")
            link = entry.get("link", "")
            summary = clean_html(entry.get("summary", ""))
            company = entry.get("author", source_name) or source_name

            # Parse published date
            posted_at = None
            if hasattr(entry, "published_parsed") and entry.published_parsed:
                try:
                    posted_at = datetime(*entry.published_parsed[:6])
                except Exception:
                    pass

            if title and link:
                jobs.append(
                    DiscoveredJob(
                        title=title,
                        company=company,
                        url=link,
                        description_raw=summary,
                        posted_at=posted_at,
                        source_name=source_name,
                    )
                )

        logger.info("Feed fetched", url=url, count=len(jobs))
        return jobs


class HTMLDiscovery:
    """Discover jobs from public HTML career pages (BeautifulSoup)."""

    @retry(stop=stop_after_attempt(3), wait=wait_exponential(multiplier=1, min=2, max=10))
    def fetch(
        self,
        url: str,
        company: str,
        title_selector: str = "h2,h3",
        link_selector: str = "a",
        source_name: str = "",
    ) -> list[DiscoveredJob]:
        allowed, reason = is_source_allowed(url)
        if not allowed:
            compliance_logger.log_sync(
                "source_blocked", f"Blocked {url}: {reason}", severity="warning", source_url=url
            )
            return []

        rate_limiter.wait(url)
        logger.info("Fetching HTML careers page", url=url)

        try:
            resp = requests.get(url, headers=HEADERS, timeout=15)
            resp.raise_for_status()
        except requests.RequestException as e:
            logger.error("HTML fetch failed", url=url, error=str(e))
            return []

        soup = BeautifulSoup(resp.text, "lxml")
        jobs: list[DiscoveredJob] = []

        for el in soup.select(title_selector):
            title = el.get_text(strip=True)
            # Try to find nearby link
            link = el.find("a")
            if not link and el.parent:
                link = el.parent.find("a")
            href = ""
            if link and link.get("href"):
                href = link["href"]
                if href.startswith("/"):
                    from urllib.parse import urlparse
                    parsed = urlparse(url)
                    href = f"{parsed.scheme}://{parsed.netloc}{href}"

            if title:
                jobs.append(
                    DiscoveredJob(
                        title=title,
                        company=company,
                        url=href or url,
                        source_name=source_name,
                    )
                )

        logger.info("HTML page scraped", url=url, count=len(jobs))
        return jobs


# ── Default public RSS sources ────────────────────────────────────────────────

DEFAULT_RSS_SOURCES = [
    {
        "name": "RemoteOK Data",
        "url": "https://remoteok.com/remote-data-engineer-jobs.rss",
        "type": "rss",
    },
    {
        "name": "WeWorkRemotely Data/Analytics",
        "url": "https://weworkremotely.com/categories/remote-data-science-jobs.rss",
        "type": "rss",
    },
    {
        "name": "WeWorkRemotely DevOps/Infra",
        "url": "https://weworkremotely.com/categories/remote-devops-sysadmin-jobs.rss",
        "type": "rss",
    },
    {
        "name": "Stack Overflow Jobs (Data)",
        "url": "https://stackoverflow.com/jobs/feed?q=data+engineer&r=true",
        "type": "rss",
    },
    {
        "name": "GitHub Jobs (ML/Data)",
        "url": "https://github.com/about/careers",
        "type": "html",  # example placeholder for the HTML discovery path
    },
]
