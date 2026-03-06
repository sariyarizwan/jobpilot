"""Match scoring engine — transparent, configurable, non-deceptive."""
from __future__ import annotations

from typing import Optional

from app.core.config import settings
from app.core.logging import get_logger

logger = get_logger(__name__)


class ScoringEngine:
    """
    Computes an estimated match score between a resume and a job description.

    SCORING FORMULA (default weights):
      30% – Exact required keyword coverage
      20% – Semantic similarity (TF-IDF fallback, sentence-transformers if enabled)
      15% – Skills section alignment
      15% – Experience bullet alignment
      10% – Title / seniority match
       5% – Education / certification alignment
       5% – Preferred qualifications coverage

    This is labeled 'Estimated Match Score' — NOT an official ATS score.
    """

    def score(
        self,
        resume: dict,
        job_parsed: dict,
        job_title: str = "",
        weights: Optional[dict] = None,
    ) -> dict:
        w = weights or {
            "keyword": settings.weight_keyword,
            "semantic": settings.weight_semantic,
            "skills": settings.weight_skills,
            "bullets": settings.weight_bullets,
            "title": settings.weight_title,
            "education": settings.weight_education,
            "preferred": settings.weight_preferred,
        }

        # Normalize weights to sum to 1.0
        total_w = sum(w.values())
        w = {k: v / total_w for k, v in w.items()}

        resume_text = self._flatten_resume(resume)
        resume_skills = {s.lower() for s in resume.get("skills", [])}
        resume_bullets = self._get_bullets(resume)

        required_skills = set(job_parsed.get("required_skills", []) + job_parsed.get("hard_skills", []))
        preferred_skills = set(job_parsed.get("preferred_skills", []))
        seniority = job_parsed.get("seniority", "")
        role_family = job_parsed.get("role_family", "")

        # ── Component scores (each 0–1) ─────────────────────────────────────

        keyword_score = self._keyword_coverage(resume_text, required_skills)
        semantic_score = self._semantic_similarity(resume_text, job_parsed)
        skills_score = self._skills_alignment(resume_skills, required_skills)
        bullets_score = self._bullets_alignment(resume_bullets, required_skills)
        title_score = self._title_alignment(resume, job_title, seniority)
        edu_score = self._education_alignment(resume, job_parsed)
        preferred_score = self._keyword_coverage(resume_text, preferred_skills)

        components = {
            "keyword": round(keyword_score * 100, 1),
            "semantic": round(semantic_score * 100, 1),
            "skills": round(skills_score * 100, 1),
            "bullets": round(bullets_score * 100, 1),
            "title": round(title_score * 100, 1),
            "education": round(edu_score * 100, 1),
            "preferred": round(preferred_score * 100, 1),
        }

        total = (
            w["keyword"] * keyword_score
            + w["semantic"] * semantic_score
            + w["skills"] * skills_score
            + w["bullets"] * bullets_score
            + w["title"] * title_score
            + w["education"] * edu_score
            + w["preferred"] * preferred_score
        ) * 100

        total = round(min(total, 100.0), 1)

        # ── Evidence & gaps ─────────────────────────────────────────────────

        matched_kw = sorted(
            s for s in required_skills if s in resume_text.lower()
        )
        missing_required = sorted(
            s for s in required_skills if s not in resume_text.lower()
        )
        missing_preferred = sorted(
            s for s in preferred_skills if s not in resume_text.lower()
        )
        matched_bullets = [
            b for b in resume_bullets if any(s in b.lower() for s in required_skills)
        ]

        weak_spots = []
        if keyword_score < 0.4:
            weak_spots.append("Low exact keyword match — many required skills not in resume text")
        if skills_score < 0.4:
            weak_spots.append("Skills section coverage is low for this role")
        if bullets_score < 0.3:
            weak_spots.append("Experience bullets have limited alignment with JD requirements")

        suggestions = []
        for skill in missing_required[:5]:
            suggestions.append(
                f"Add '{skill}' to your skills section if you have genuine experience with it"
            )
        if total < 50:
            suggestions.append(
                "Consider if this role is a strong target — significant skill gaps exist"
            )

        explanation = self._build_explanation(total, components, w, matched_kw, missing_required)

        return {
            "total_score": total,
            "component_scores": components,
            "weights_used": w,
            "explanation": explanation,
            "missing_required": missing_required,
            "missing_preferred": missing_preferred,
            "weak_spots": weak_spots,
            "suggestions": suggestions,
            "matched_keywords": matched_kw,
            "matched_bullets": matched_bullets[:10],
        }

    # ── Component scorers ─────────────────────────────────────────────────────

    def _keyword_coverage(self, resume_text: str, skills: set[str]) -> float:
        if not skills:
            return 1.0
        lower = resume_text.lower()
        matched = sum(1 for s in skills if s in lower)
        return matched / len(skills)

    def _semantic_similarity(self, resume_text: str, job_parsed: dict) -> float:
        if settings.enable_semantic_similarity:
            return self._semantic_via_transformers(resume_text, job_parsed)
        return self._tfidf_similarity(resume_text, job_parsed)

    def _tfidf_similarity(self, resume_text: str, job_parsed: dict) -> float:
        try:
            from sklearn.feature_extraction.text import TfidfVectorizer
            from sklearn.metrics.pairwise import cosine_similarity

            jd_text = " ".join(
                job_parsed.get("required_skills", [])
                + job_parsed.get("hard_skills", [])
                + job_parsed.get("tools", [])
                + job_parsed.get("programming_languages", [])
            )
            if not jd_text.strip():
                return 0.5

            vectorizer = TfidfVectorizer(ngram_range=(1, 2))
            matrix = vectorizer.fit_transform([resume_text, jd_text])
            sim = cosine_similarity(matrix[0:1], matrix[1:2])[0][0]
            return float(sim)
        except Exception as e:
            logger.warning("TF-IDF scoring failed", error=str(e))
            return 0.5

    def _semantic_via_transformers(self, resume_text: str, job_parsed: dict) -> float:
        try:
            from sentence_transformers import SentenceTransformer, util

            model = SentenceTransformer(settings.sentence_transformers_model)
            jd_text = " ".join(
                job_parsed.get("required_skills", []) + job_parsed.get("tools", [])
            )
            embeddings = model.encode([resume_text[:1500], jd_text])
            sim = util.cos_sim(embeddings[0], embeddings[1]).item()
            return float(max(0.0, min(1.0, sim)))
        except Exception as e:
            logger.warning("sentence-transformers failed, falling back to TF-IDF", error=str(e))
            return self._tfidf_similarity(resume_text, job_parsed)

    def _skills_alignment(self, resume_skills: set[str], required: set[str]) -> float:
        if not required:
            return 0.8
        matched = sum(1 for s in required if s in resume_skills)
        return matched / len(required)

    def _bullets_alignment(self, bullets: list[str], required: set[str]) -> float:
        if not bullets or not required:
            return 0.5
        matched_bullets = sum(
            1 for b in bullets if any(s in b.lower() for s in required)
        )
        return matched_bullets / len(bullets)

    def _title_alignment(self, resume: dict, job_title: str, seniority: str) -> float:
        score = 0.5  # default
        # Check experience titles for similarity
        experience = resume.get("experience", [])
        if experience:
            from difflib import SequenceMatcher
            titles = [exp.get("title", "") for exp in experience]
            best_sim = max(
                SequenceMatcher(None, t.lower(), job_title.lower()).ratio()
                for t in titles
            )
            score = max(score, best_sim)
        return score

    def _education_alignment(self, resume: dict, job_parsed: dict) -> float:
        edu_reqs = job_parsed.get("education_requirements", [])
        cert_reqs = job_parsed.get("certification_requirements", [])
        if not edu_reqs and not cert_reqs:
            return 1.0

        resume_text = self._flatten_resume(resume).lower()
        matched = sum(1 for r in edu_reqs + cert_reqs if r.lower() in resume_text)
        total = len(edu_reqs) + len(cert_reqs)
        return matched / total if total else 1.0

    # ── Helpers ───────────────────────────────────────────────────────────────

    def _flatten_resume(self, resume: dict) -> str:
        parts = []
        parts.append(resume.get("summary", ""))
        parts.extend(resume.get("skills", []))
        for exp in resume.get("experience", []):
            parts.append(exp.get("title", ""))
            parts.append(exp.get("company", ""))
            parts.extend(exp.get("bullets", []))
        for proj in resume.get("projects", []):
            parts.append(proj.get("title", ""))
            parts.extend(proj.get("bullets", []))
        for edu in resume.get("education", []):
            parts.append(edu.get("description", ""))
        parts.extend(resume.get("certifications", []))
        return " ".join(parts)

    def _get_bullets(self, resume: dict) -> list[str]:
        bullets = []
        for exp in resume.get("experience", []):
            bullets.extend(exp.get("bullets", []))
        return bullets

    def _build_explanation(
        self,
        total: float,
        components: dict,
        weights: dict,
        matched_kw: list,
        missing: list,
    ) -> str:
        lines = [
            f"⚠️  ESTIMATED MATCH SCORE: {total:.0f}/100 — This is NOT an official ATS score.",
            "",
            "Score breakdown:",
            f"  • Keyword match:      {components['keyword']:.0f}/100 (weight {weights['keyword']:.0%})",
            f"  • Semantic similarity: {components['semantic']:.0f}/100 (weight {weights['semantic']:.0%})",
            f"  • Skills alignment:    {components['skills']:.0f}/100 (weight {weights['skills']:.0%})",
            f"  • Bullet alignment:    {components['bullets']:.0f}/100 (weight {weights['bullets']:.0%})",
            f"  • Title/seniority:     {components['title']:.0f}/100 (weight {weights['title']:.0%})",
            f"  • Education/certs:     {components['education']:.0f}/100 (weight {weights['education']:.0%})",
            f"  • Preferred quals:     {components['preferred']:.0f}/100 (weight {weights['preferred']:.0%})",
            "",
            f"Matched keywords ({len(matched_kw)}): {', '.join(matched_kw[:10]) or 'none'}",
            f"Missing required skills ({len(missing)}): {', '.join(missing[:8]) or 'none'}",
        ]
        if total == 100:
            lines.append("\nNote: A score of 100 reflects full keyword coverage; it does not guarantee interview selection.")
        return "\n".join(lines)


scoring_engine = ScoringEngine()
