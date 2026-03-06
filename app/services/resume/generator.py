"""ATS-friendly DOCX resume generator using python-docx."""
from __future__ import annotations

from pathlib import Path

from docx import Document
from docx.shared import Pt, Inches, RGBColor
from docx.enum.text import WD_ALIGN_PARAGRAPH

from app.core.config import settings
from app.core.logging import get_logger
from app.schemas.resume import StructuredResume

logger = get_logger(__name__)


def _add_heading(doc: Document, text: str, level: int = 1) -> None:
    p = doc.add_paragraph()
    run = p.add_run(text.upper())
    run.bold = True
    run.font.size = Pt(11) if level == 1 else Pt(10)
    p.paragraph_format.space_before = Pt(8)
    p.paragraph_format.space_after = Pt(2)
    # Add a bottom border via direct XML tweak
    from docx.oxml.ns import qn
    from docx.oxml import OxmlElement
    pBdr = OxmlElement("w:pBdr")
    bottom = OxmlElement("w:bottom")
    bottom.set(qn("w:val"), "single")
    bottom.set(qn("w:sz"), "4")
    bottom.set(qn("w:space"), "1")
    bottom.set(qn("w:color"), "333333")
    pBdr.append(bottom)
    p._p.get_or_add_pPr().append(pBdr)


def _add_bullet(doc: Document, text: str) -> None:
    p = doc.add_paragraph(style="List Bullet")
    p.paragraph_format.left_indent = Inches(0.25)
    p.paragraph_format.space_after = Pt(1)
    run = p.add_run(text)
    run.font.size = Pt(10)


def _set_normal_style(doc: Document) -> None:
    style = doc.styles["Normal"]
    font = style.font
    font.name = "Calibri"
    font.size = Pt(10)


class ResumeGenerator:
    """Generates ATS-safe single-column DOCX and plain-text resumes."""

    def generate_docx(
        self, resume: StructuredResume, output_path: Path, name: str = "", email: str = ""
    ) -> Path:
        doc = Document()
        _set_normal_style(doc)

        # Narrow margins for more content space
        for section in doc.sections:
            section.top_margin = Inches(0.75)
            section.bottom_margin = Inches(0.75)
            section.left_margin = Inches(0.85)
            section.right_margin = Inches(0.85)

        # Contact header
        if name:
            header = doc.add_paragraph()
            run = header.add_run(name)
            run.bold = True
            run.font.size = Pt(16)
            header.alignment = WD_ALIGN_PARAGRAPH.CENTER

        if email:
            contact = doc.add_paragraph(email)
            contact.alignment = WD_ALIGN_PARAGRAPH.CENTER
            contact.paragraph_format.space_after = Pt(6)

        # Summary
        if resume.summary:
            _add_heading(doc, "Professional Summary")
            p = doc.add_paragraph(resume.summary)
            p.paragraph_format.space_after = Pt(4)
            for run in p.runs:
                run.font.size = Pt(10)

        # Skills
        if resume.skills:
            _add_heading(doc, "Technical Skills")
            # Group in rows of ~5 for readability
            skills_str = " • ".join(resume.skills)
            p = doc.add_paragraph(skills_str)
            p.paragraph_format.space_after = Pt(4)
            for run in p.runs:
                run.font.size = Pt(10)

        # Experience
        if resume.experience:
            _add_heading(doc, "Professional Experience")
            for exp in resume.experience:
                role_line = doc.add_paragraph()
                title_run = role_line.add_run(exp.title or "")
                title_run.bold = True
                title_run.font.size = Pt(10)
                if exp.company:
                    company_run = role_line.add_run(f"  |  {exp.company}")
                    company_run.font.size = Pt(10)
                if exp.start_date:
                    date_str = f"{exp.start_date} – {exp.end_date or 'Present'}"
                    date_run = role_line.add_run(f"  |  {date_str}")
                    date_run.font.size = Pt(10)
                    date_run.italic = True
                role_line.paragraph_format.space_before = Pt(6)
                role_line.paragraph_format.space_after = Pt(1)

                for bullet in exp.bullets:
                    _add_bullet(doc, bullet)

        # Projects
        if resume.projects:
            _add_heading(doc, "Projects")
            for proj in resume.projects:
                p = doc.add_paragraph()
                r = p.add_run(proj.get("title", ""))
                r.bold = True
                r.font.size = Pt(10)
                for bullet in proj.get("bullets", []):
                    _add_bullet(doc, bullet)

        # Education
        if resume.education:
            _add_heading(doc, "Education")
            for edu in resume.education:
                p = doc.add_paragraph(edu.get("description", ""))
                p.paragraph_format.space_after = Pt(2)
                for run in p.runs:
                    run.font.size = Pt(10)

        # Certifications
        if resume.certifications:
            _add_heading(doc, "Certifications")
            for cert in resume.certifications:
                _add_bullet(doc, cert)

        output_path.parent.mkdir(parents=True, exist_ok=True)
        doc.save(str(output_path))
        logger.info("Resume DOCX generated", path=str(output_path))
        return output_path

    def generate_plaintext(self, resume: StructuredResume, output_path: Path) -> Path:
        """Plain-text ATS-safe resume."""
        lines: list[str] = []

        def section(title: str) -> None:
            lines.append(f"\n{title.upper()}")
            lines.append("=" * len(title))

        if resume.summary:
            section("Professional Summary")
            lines.append(resume.summary)

        if resume.skills:
            section("Technical Skills")
            lines.append(" | ".join(resume.skills))

        if resume.experience:
            section("Professional Experience")
            for exp in resume.experience:
                date = f"{exp.start_date} – {exp.end_date}" if exp.start_date else ""
                lines.append(f"\n{exp.title}  |  {exp.company}  |  {date}")
                for bullet in exp.bullets:
                    lines.append(f"  - {bullet}")

        if resume.projects:
            section("Projects")
            for proj in resume.projects:
                lines.append(f"\n{proj.get('title', '')}")
                for bullet in proj.get("bullets", []):
                    lines.append(f"  - {bullet}")

        if resume.education:
            section("Education")
            for edu in resume.education:
                lines.append(edu.get("description", ""))

        if resume.certifications:
            section("Certifications")
            for cert in resume.certifications:
                lines.append(f"  - {cert}")

        content = "\n".join(lines)
        output_path.parent.mkdir(parents=True, exist_ok=True)
        output_path.write_text(content, encoding="utf-8")
        logger.info("Resume TXT generated", path=str(output_path))
        return output_path


resume_generator = ResumeGenerator()
