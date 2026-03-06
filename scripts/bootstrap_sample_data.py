"""Bootstrap sample data for local development."""
from __future__ import annotations

import asyncio
import sys
from pathlib import Path

# Add project root to path
sys.path.insert(0, str(Path(__file__).parent.parent))

from app.db.base import create_all_tables
from app.db.session import AsyncSessionLocal
from app.models.job import JobPosting, JobSource
from app.models.user import UserProfile
from app.utils.hashing import hash_job


SAMPLE_JOBS = [
    {
        "title": "Senior Data Engineer",
        "company": "Stripe",
        "location": "San Francisco, CA / Remote",
        "remote_type": "hybrid",
        "seniority": "senior",
        "url": "https://stripe.com/jobs/123",
        "description_raw": (
            "Stripe is looking for a Senior Data Engineer. "
            "Required: Python, Spark, Airflow, AWS, dbt, SQL, Redshift. "
            "5+ years of experience. BS in Computer Science preferred."
        ),
        "workflow_state": "discovered",
    },
    {
        "title": "Analytics Engineer",
        "company": "Figma",
        "location": "Remote",
        "remote_type": "remote",
        "seniority": "mid",
        "url": "https://figma.com/careers/456",
        "description_raw": (
            "Analytics Engineer at Figma. "
            "Required: dbt, Snowflake, SQL, Python, Looker. "
            "3-5 years experience. Build and maintain data models."
        ),
        "workflow_state": "discovered",
    },
    {
        "title": "Machine Learning Engineer",
        "company": "OpenAI",
        "location": "San Francisco, CA",
        "remote_type": "onsite",
        "seniority": "senior",
        "url": "https://openai.com/jobs/789",
        "description_raw": (
            "ML Engineer at OpenAI. "
            "Required: Python, PyTorch, TensorFlow, MLflow, Kubernetes. "
            "7+ years of machine learning engineering. PhD preferred."
        ),
        "workflow_state": "discovered",
    },
    {
        "title": "BI Engineer",
        "company": "Spotify",
        "location": "New York, NY / Remote",
        "remote_type": "hybrid",
        "seniority": "mid",
        "url": "https://spotify.com/jobs/101",
        "description_raw": (
            "BI Engineer at Spotify. "
            "Required: Looker, SQL, dbt, BigQuery, Python. "
            "Preferred: Tableau, Metabase. 3-5 years experience."
        ),
        "workflow_state": "shortlisted",
    },
    {
        "title": "Data Scientist",
        "company": "Airbnb",
        "location": "San Francisco, CA",
        "remote_type": "hybrid",
        "seniority": "mid",
        "url": "https://airbnb.com/careers/202",
        "description_raw": (
            "Data Scientist (Experimentation). "
            "Required: Python, R, SQL, scikit-learn, A/B testing. "
            "Preferred: PySpark, Databricks. 2-4 years experience."
        ),
        "workflow_state": "discovered",
    },
]


async def main() -> None:
    print("🚀 Bootstrapping JobPilot sample data...")
    await create_all_tables()

    async with AsyncSessionLocal() as session:
        # Create sample user
        user = UserProfile(id="local-user-1", name="Demo User", email="demo@jobpilot.local")
        session.add(user)

        # Create sample source
        source = JobSource(
            name="RemoteOK Data",
            source_type="rss",
            url="https://remoteok.com/remote-data-engineer-jobs.rss",
            enabled=True,
            rate_limit_seconds=3.0,
        )
        session.add(source)
        await session.flush()

        # Create sample jobs
        for job_data in SAMPLE_JOBS:
            url_hash = hash_job(
                job_data["title"],
                job_data["company"],
                job_data.get("location", ""),
                job_data["url"],
            )
            posting = JobPosting(url_hash=url_hash, source_id=source.id, **job_data)
            session.add(posting)

        await session.commit()
        print(f"✅ Created 1 user, 1 source, {len(SAMPLE_JOBS)} sample jobs")
        print("→ Run: uvicorn app.main:app --reload")
        print("→ API docs: http://localhost:8000/docs")


if __name__ == "__main__":
    asyncio.run(main())
