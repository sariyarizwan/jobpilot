"""Models package — import all models so alembic can discover them."""
from app.models.compliance import ComplianceEvent
from app.models.contacts import ContactLead, OutreachDraft
from app.models.job import FetchLog, JobParsingResult, JobPosting, JobSource
from app.models.resume import ResumeMaster, ResumeTailored
from app.models.scoring import MatchScore
from app.models.user import UserProfile

__all__ = [
    "UserProfile",
    "ResumeMaster",
    "ResumeTailored",
    "JobSource",
    "JobPosting",
    "JobParsingResult",
    "MatchScore",
    "ContactLead",
    "OutreachDraft",
    "FetchLog",
    "ComplianceEvent",
]
