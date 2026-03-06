"""Unit tests for URL and job deduplication hashing."""
from __future__ import annotations

from app.utils.hashing import hash_job, hash_url


def test_same_job_same_hash():
    h1 = hash_job("Senior Data Engineer", "Acme Corp", "San Francisco, CA", "https://example.com/job/1")
    h2 = hash_job("Senior Data Engineer", "Acme Corp", "San Francisco, CA", "https://example.com/job/1")
    assert h1 == h2


def test_case_normalization():
    h1 = hash_job("SENIOR DATA ENGINEER", "ACME CORP", "SAN FRANCISCO, CA", "https://example.com/job/1")
    h2 = hash_job("senior data engineer", "acme corp", "san francisco, ca", "https://example.com/job/1")
    assert h1 == h2


def test_different_company_different_hash():
    h1 = hash_job("Data Engineer", "Acme", "Remote", "https://a.com/1")
    h2 = hash_job("Data Engineer", "Beta Corp", "Remote", "https://b.com/1")
    assert h1 != h2


def test_url_hash_is_stable():
    url = "https://remoteok.com/jobs/12345"
    assert hash_url(url) == hash_url(url)


def test_url_hash_strips_whitespace():
    assert hash_url("  https://example.com/job  ") == hash_url("https://example.com/job")
