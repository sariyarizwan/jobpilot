"""URL and content hashing utilities."""
from __future__ import annotations

import hashlib

from app.utils.text import normalize_text


def hash_url(url: str) -> str:
    """Produce a stable SHA256 hex digest for a URL."""
    return hashlib.sha256(url.strip().encode()).hexdigest()


def hash_job(title: str, company: str, location: str, url: str) -> str:
    """Deduplication hash for a job posting."""
    key = "|".join([
        normalize_text(title),
        normalize_text(company),
        normalize_text(location or ""),
        url.strip(),
    ])
    return hashlib.sha256(key.encode()).hexdigest()


def hash_content(content: str) -> str:
    """SHA256 of arbitrary text content."""
    return hashlib.sha256(content.encode()).hexdigest()
