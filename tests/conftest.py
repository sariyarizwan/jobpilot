"""Pytest configuration and async test setup."""
import pytest
from app.core.config import settings

# Override settings for tests
settings.database_url = "sqlite+aiosqlite:///./test_jobpilot.db"
settings.check_robots_txt = False
settings.scheduler_enabled = False
