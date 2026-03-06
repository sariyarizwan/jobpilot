"""Resume ingestion service — parses DOCX and PDF into structured profile."""
from __future__ import annotations

import re
from pathlib import Path
from typing import Optional

from app.core.logging import get_logger
from app.schemas.resume import StructuredExperience, StructuredResume
from app.utils.text import chunk_bullets, clean_html, normalize_text

logger = get_logger(__name__)


class ResumeIngestionService:
    """Parse DOCX or PDF resumes into StructuredResume."""

    def ingest(self, file_path: str) -> StructuredResume:
        path = Path(file_path)
        if not path.exists():
            raise FileNotFoundError(f"Resume file not found: {file_path}")

        ext = path.suffix.lower()
        if ext == ".docx":
            raw_text = self._parse_docx(path)
        elif ext == ".pdf":
            raw_text = self._parse_pdf(path)
        else:
            raise ValueError(f"Unsupported resume format: {ext}")

        return self._structure(raw_text)

    def _parse_docx(self, path: Path) -> str:
        from docx import Document

        doc = Document(str(path))
        paragraphs = []
        for para in doc.paragraphs:
            text = para.text.strip()
            if text:
                paragraphs.append(text)
        return "\n".join(paragraphs)

    def _parse_pdf(self, path: Path) -> str:
        from pdfminer.high_level import extract_text

        return extract_text(str(path))

    def _structure(self, raw_text: str) -> StructuredResume:
        """Heuristically split resume text into canonical blocks."""
        sections = self._split_resume_sections(raw_text)

        summary = sections.get("summary", "")
        skills = self._parse_skills(sections.get("skills", ""))
        experience = self._parse_experience(sections.get("experience", ""))
        projects = self._parse_projects(sections.get("projects", ""))
        education = self._parse_education(sections.get("education", ""))
        certs = self._parse_certs(sections.get("certifications", ""))

        return StructuredResume(
            summary=summary,
            skills=skills,
            experience=experience,
            projects=projects,
            education=education,
            certifications=certs,
            raw_text=raw_text,
        )

    # ── Section splitting ─────────────────────────────────────────────────────

    SECTION_HEADERS: list[tuple[str, list[str]]] = [
        ("summary", ["summary", "objective", "profile", "about me"]),
        ("skills", ["skills", "technical skills", "core competencies", "technologies"]),
        ("experience", ["experience", "work experience", "employment", "professional experience"]),
        ("projects", ["projects", "personal projects", "side projects"]),
        ("education", ["education", "academic background"]),
        ("certifications", ["certifications", "certificates", "licenses"]),
    ]

    def _split_resume_sections(self, text: str) -> dict[str, str]:
        lines = text.split("\n")
        sections: dict[str, list[str]] = {"_header": []}
        current = "_header"

        for line in lines:
            lower = line.strip().lower()
            matched = False
            for section_name, keywords in self.SECTION_HEADERS:
                if any(lower == kw or lower.startswith(kw + ":") for kw in keywords):
                    current = section_name
                    sections.setdefault(current, [])
                    matched = True
                    break
            if not matched:
                sections.setdefault(current, []).append(line)

        return {k: "\n".join(v).strip() for k, v in sections.items()}

    # ── Block parsers ─────────────────────────────────────────────────────────

    def _parse_skills(self, text: str) -> list[str]:
        skills = []
        for line in text.split("\n"):
            # skills lines often separated by comma, pipe, or newline
            for part in re.split(r"[,|•·▪]", line):
                skill = part.strip().lstrip("-").strip()
                if 2 < len(skill) < 60:
                    skills.append(skill)
        return [s for s in skills if s]

    def _parse_experience(self, text: str) -> list[StructuredExperience]:
        # Simple heuristic: detect "Company | Title | Date" patterns
        experiences = []
        blocks = re.split(r"\n(?=[A-Z][^\n]{5,80}\n)", text)
        for block in blocks:
            lines = [ln.strip() for ln in block.strip().split("\n") if ln.strip()]
            if not lines:
                continue
            header = lines[0]
            title = header
            company = ""
            start_date = end_date = None

            # Try to extract company and dates from first 2 lines
            date_match = re.search(r"(\w+ \d{4})\s*[–—-]\s*(\w+ \d{4}|present|current)", header, re.IGNORECASE)
            if date_match:
                start_date = date_match.group(1)
                end_date = date_match.group(2)
                title = header[:date_match.start()].strip(" |–—-")

            if "|" in title:
                parts = [p.strip() for p in title.split("|")]
                company = parts[0]
                title = parts[1] if len(parts) > 1 else title

            bullets = chunk_bullets("\n".join(lines[1:]))
            experiences.append(
                StructuredExperience(
                    company=company,
                    title=title,
                    start_date=start_date,
                    end_date=end_date,
                    bullets=bullets,
                )
            )
        return experiences

    def _parse_projects(self, text: str) -> list[dict]:
        projects = []
        blocks = re.split(r"\n(?=[A-Z])", text)
        for block in blocks:
            lines = [ln.strip() for ln in block.strip().split("\n") if ln.strip()]
            if lines:
                projects.append({"title": lines[0], "bullets": chunk_bullets("\n".join(lines[1:]))})
        return projects

    def _parse_education(self, text: str) -> list[dict]:
        edu = []
        for line in text.split("\n"):
            line = line.strip()
            if line:
                edu.append({"description": line})
        return edu

    def _parse_certs(self, text: str) -> list[str]:
        return [ln.strip().lstrip("•-").strip() for ln in text.split("\n") if ln.strip()]


resume_ingestion_service = ResumeIngestionService()
