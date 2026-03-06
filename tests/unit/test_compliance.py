"""Unit tests for compliance guard."""
from __future__ import annotations

import pytest
from app.services.compliance.guard import is_source_allowed, MassMessageGuard


def test_blocked_domain_returns_false():
    allowed, reason = is_source_allowed("https://glassdoor.com/jobs/data-engineer")
    assert not allowed
    assert "blocked" in reason.lower()


def test_allowed_rss_url():
    # A non-blocked URL (mock robots.txt will pass in test env with robots_txt disabled)
    from app.core.config import settings
    original = settings.check_robots_txt
    settings.check_robots_txt = False
    allowed, reason = is_source_allowed("https://remoteok.com/remote-data-jobs.rss")
    settings.check_robots_txt = original
    assert allowed


def test_mass_send_guard_blocks_when_enabled(monkeypatch):
    from app.core.config import settings
    monkeypatch.setattr(settings, "auto_send_outreach", True)
    with pytest.raises(PermissionError, match="AUTO_SEND_OUTREACH"):
        MassMessageGuard.check()


def test_mass_send_guard_passes_by_default():
    """Default settings must never allow auto-send."""
    from app.core.config import settings
    # Default should be False
    assert settings.auto_send_outreach == False
    assert settings.max_outreach_per_run == 0
