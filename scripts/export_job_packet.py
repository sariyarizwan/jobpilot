"""CLI tool to export a single job packet."""
from __future__ import annotations

import asyncio
import sys
from pathlib import Path

import typer

sys.path.insert(0, str(Path(__file__).parent.parent))

app = typer.Typer()


@app.command()
def export(
    job_id: str = typer.Option(..., help="Job ID to export"),
    resume_id: str = typer.Option(..., help="Resume ID to include"),
) -> None:
    """Export all materials for a single job to a folder in ./exports/."""
    asyncio.run(_export(job_id, resume_id))


async def _export(job_id: str, resume_id: str) -> None:
    from app.db.session import AsyncSessionLocal
    from app.models.job import JobPosting
    from app.models.resume import ResumeMaster, ResumeTailored
    from app.models.scoring import MatchScore
    from app.models.contacts import OutreachDraft
    from app.utils.export import build_export_path, build_job_summary_md, write_json, write_text, COMPLIANCE_NOTICE
    from sqlalchemy import select
    import shutil

    typer.echo(f"Exporting job {job_id}…")

    async with AsyncSessionLocal() as session:
        job_result = await session.execute(select(JobPosting).where(JobPosting.id == job_id))
        job = job_result.scalar_one_or_none()
        if not job:
            typer.echo("❌ Job not found", err=True)
            raise typer.Exit(1)

        export_dir = build_export_path(job_id, job.company)

        score_result = await session.execute(
            select(MatchScore).where(MatchScore.job_id == job_id).order_by(MatchScore.scored_at.desc())
        )
        score = score_result.scalars().first()
        score_dict = None
        if score:
            score_dict = {"total_score": score.total_score, "explanation": score.explanation, "missing_required": score.missing_required}

        job_dict = {"id": job.id, "title": job.title, "company": job.company, "location": job.location, "url": job.url}
        write_text(export_dir / "job_summary.md", build_job_summary_md(job_dict, score_dict) + COMPLIANCE_NOTICE)

        if score:
            write_json(export_dir / "scoring_report.json", {
                "total_score": score.total_score,
                "component_scores": score.component_scores,
                "missing_required": score.missing_required,
                "suggestions": score.suggestions,
            })

        drafts_result = await session.execute(select(OutreachDraft).where(OutreachDraft.job_id == job_id))
        drafts = drafts_result.scalars().all()
        if drafts:
            outreach_md = "\n\n---\n\n".join(f"## {d.draft_type}\n\n{d.content}" for d in drafts)
            write_text(export_dir / "outreach_drafts.md", outreach_md + COMPLIANCE_NOTICE)

        write_json(export_dir / "source_links.json", {"job_url": job.url, "job_id": job.id})

        tailored_result = await session.execute(
            select(ResumeTailored).where(ResumeTailored.job_id == job_id, ResumeTailored.resume_id == resume_id)
        )
        tailored = tailored_result.scalars().first()
        if tailored:
            if tailored.docx_path and Path(tailored.docx_path).exists():
                shutil.copy(tailored.docx_path, export_dir / "tailored_resume.docx")
            if tailored.txt_path and Path(tailored.txt_path).exists():
                shutil.copy(tailored.txt_path, export_dir / "tailored_resume.txt")

    typer.echo(f"✅ Exported to: {export_dir}")
    for f in export_dir.iterdir():
        typer.echo(f"   📁 {f.name}")


if __name__ == "__main__":
    app()
