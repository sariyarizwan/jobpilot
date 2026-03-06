"""Text utility functions for normalization and cleaning."""
from __future__ import annotations

import re
import unicodedata


def normalize_text(text: str) -> str:
    """Lowercase, strip whitespace, normalize unicode."""
    text = unicodedata.normalize("NFKD", text)
    text = text.lower().strip()
    text = re.sub(r"\s+", " ", text)
    return text


def clean_html(html: str) -> str:
    """Strip HTML tags, keeping only text."""
    text = re.sub(r"<[^>]+>", " ", html)
    text = re.sub(r"&nbsp;", " ", text)
    text = re.sub(r"&amp;", "&", text)
    text = re.sub(r"&lt;", "<", text)
    text = re.sub(r"&gt;", ">", text)
    text = re.sub(r"\s+", " ", text)
    return text.strip()


def extract_years_of_experience(text: str) -> int | None:
    """Extract the minimum years of experience mentioned in text."""
    patterns = [
        r"(\d+)\+?\s*years?\s+of\s+experience",
        r"(\d+)\+?\s*years?\s+experience",
        r"minimum\s+(\d+)\s+years?",
        r"at\s+least\s+(\d+)\s+years?",
        r"(\d+)-\d+\s+years?\s+of\s+experience",
    ]
    for pattern in patterns:
        match = re.search(pattern, text.lower())
        if match:
            return int(match.group(1))
    return None


def chunk_bullets(text: str) -> list[str]:
    """Split text into bullet-like sentences."""
    lines = text.split("\n")
    bullets = []
    for line in lines:
        line = line.strip().lstrip("•-*·▪▸►→➤").strip()
        if len(line) > 10:
            bullets.append(line)
    return bullets


def truncate(text: str, max_chars: int = 200) -> str:
    if len(text) <= max_chars:
        return text
    return text[:max_chars].rstrip() + "…"


SENIORITY_PATTERNS: dict[str, list[str]] = {
    "intern": ["intern", "internship", "co-op", "coop"],
    "entry": ["junior", "entry level", "entry-level", "associate", "new grad", "0-2 years", "0-1"],
    "mid": ["mid level", "mid-level", "intermediate", "2-5 years", "3-5 years", "2-4 years", "1-3 years", "3-4 years"],
    "senior": ["senior", "sr.", "5+ years", "5-8 years", "lead"],
    "staff": ["staff", "principal", "7+ years", "8+ years"],
    "manager": ["manager", "director", "head of", "vp", "vice president"],
}


def infer_seniority(text: str) -> str | None:
    text_lower = text.lower()
    for level, keywords in SENIORITY_PATTERNS.items():
        if any(kw in text_lower for kw in keywords):
            return level
    return None
