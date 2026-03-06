"""Job description parser using spaCy and regex heuristics."""
from __future__ import annotations

import re
from functools import lru_cache
from typing import Optional

from app.core.config import settings
from app.core.logging import get_logger
from app.utils.text import (
    clean_html,
    extract_years_of_experience,
    infer_seniority,
    normalize_text,
)

logger = get_logger(__name__)

# ── Skill & technology dictionaries ──────────────────────────────────────────

PROGRAMMING_LANGUAGES = {
    "python", "sql", "scala", "java", "go", "golang", "r", "javascript",
    "typescript", "bash", "shell", "rust", "c++", "pyspark",
}

CLOUD_PLATFORMS = {
    "aws", "azure", "gcp", "google cloud", "amazon web services",
    "microsoft azure", "databricks", "snowflake", "redshift",
    "bigquery", "athena", "s3", "ec2", "glue", "emr",
}

DATABASES = {
    "postgres", "postgresql", "mysql", "mongodb", "cassandra", "redis",
    "elasticsearch", "dynamodb", "hbase", "sqlite", "oracle",
}

BI_TOOLS = {
    "tableau", "looker", "power bi", "powerbi", "qlik", "metabase",
    "superset", "grafana", "mode", "dbt", "data build tool", "hex",
}

DATA_TOOLS = {
    "spark", "kafka", "flink", "airflow", "prefect", "dagster",
    "dbt", "great expectations", "fivetran", "stitch", "airbyte",
    "pandas", "polars", "numpy", "dask", "ray", "mlflow",
    "kubeflow", "sagemaker", "vertex ai", "feast", "docker", "kubernetes",
    "k8s", "terraform", "git", "github", "gitlab", "jenkins", "ci/cd",
}

ML_TERMS = {
    "machine learning", "deep learning", "neural network", "llm",
    "large language model", "transformer", "nlp", "natural language processing",
    "computer vision", "reinforcement learning", "feature engineering",
    "model training", "hyperparameter", "pytorch", "tensorflow", "keras",
    "xgboost", "scikit-learn", "sklearn", "hugging face", "langchain",
    "rag", "retrieval augmented", "fine-tuning",
}

SOFT_SKILLS = {
    "communication", "collaboration", "teamwork", "leadership",
    "problem solving", "analytical", "cross-functional", "stakeholder",
    "mentoring", "critical thinking", "attention to detail",
}

ROLE_FAMILIES = {
    "platform": ["data engineer", "data platform", "infrastructure", "pipeline", "etl", "elt"],
    "bi": ["business intelligence", "analytics engineer", "bi engineer", "reporting", "dashboard"],
    "ml": ["machine learning", "ml engineer", "ai engineer", "mlops", "model"],
    "ds": ["data scientist", "data science", "statistical", "experimentation", "a/b test"],
    "mixed": [],
}

VISA_PATTERNS = [
    r"visa\s+sponsorship\s+(available|provided|offered)",
    r"sponsor\s+(h[\-\s]?1b|work\s+visa|visa)",
    r"(will|does)\s+(not\s+)?sponsor",
    r"no\s+visa\s+sponsorship",
    r"authorized\s+to\s+work",
    r"must\s+be\s+eligible\s+to\s+work",
]


@lru_cache(maxsize=1)
def _load_spacy():
    """Lazy-load spaCy model."""
    try:
        import spacy
        return spacy.load(settings.spacy_model)
    except Exception as e:
        logger.warning("spaCy not available, using regex fallback", error=str(e))
        return None


class JobParser:
    """Parse and normalize a raw job description."""

    def parse(self, raw_text: str) -> dict:
        """
        Returns a dict with all extracted fields.
        Never fabricates: returns only what is found in the text.
        """
        text = clean_html(raw_text)
        text_lower = text.lower()

        return {
            "hard_skills": self._extract_hard_skills(text_lower),
            "soft_skills": self._extract_soft_skills(text_lower),
            "tools": self._extract_tools(text_lower),
            "cloud_platforms": self._extract_set(text_lower, CLOUD_PLATFORMS),
            "databases": self._extract_set(text_lower, DATABASES),
            "bi_tools": self._extract_set(text_lower, BI_TOOLS),
            "programming_languages": self._extract_set(text_lower, PROGRAMMING_LANGUAGES),
            "ml_terms": self._extract_ml_terms(text_lower),
            "required_skills": self._extract_required_skills(text),
            "preferred_skills": self._extract_preferred_skills(text),
            "required_years": extract_years_of_experience(text),
            "seniority": infer_seniority(text),
            "role_family": self._classify_role_family(text_lower),
            "education_requirements": self._extract_education(text_lower),
            "certification_requirements": self._extract_certs(text_lower),
            "visa_note": self._extract_visa_note(text),
        }

    def _extract_set(self, text: str, skill_set: set[str]) -> list[str]:
        return sorted(s for s in skill_set if s in text)

    def _extract_hard_skills(self, text: str) -> list[str]:
        found = set()
        for s in PROGRAMMING_LANGUAGES | DATA_TOOLS | CLOUD_PLATFORMS | DATABASES | BI_TOOLS:
            if s in text:
                found.add(s)
        return sorted(found)

    def _extract_soft_skills(self, text: str) -> list[str]:
        return sorted(s for s in SOFT_SKILLS if s in text)

    def _extract_tools(self, text: str) -> list[str]:
        return sorted(s for s in DATA_TOOLS if s in text)

    def _extract_ml_terms(self, text: str) -> list[str]:
        return sorted(s for s in ML_TERMS if s in text)

    def _extract_required_skills(self, text: str) -> list[str]:
        """Extract skills listed in 'Required' section."""
        sections = self._split_sections(text)
        required_text = sections.get("required", "")
        return self._extract_hard_skills(required_text.lower())

    def _extract_preferred_skills(self, text: str) -> list[str]:
        """Extract skills listed in 'Preferred / Nice to Have' section."""
        sections = self._split_sections(text)
        preferred_text = sections.get("preferred", "")
        return self._extract_hard_skills(preferred_text.lower())

    def _split_sections(self, text: str) -> dict[str, str]:
        """Naively split JD into named sections."""
        section_headers = {
            "required": r"(requirements?|qualifications?|required\s+skills?|must\s+have)",
            "preferred": r"(preferred|nice[\s-]to[\s-]have|bonus|plus)",
            "responsibilities": r"(responsibilities|what\s+you.ll\s+do|role|duties)",
            "about": r"(about\s+(the\s+)?(role|team|company|us|position))",
        }
        result: dict[str, str] = {}
        for name, pattern in section_headers.items():
            match = re.search(pattern, text, re.IGNORECASE)
            if match:
                start = match.start()
                # find next header or end of text
                end = len(text)
                for other_pattern in section_headers.values():
                    m2 = re.search(other_pattern, text[start + 1:], re.IGNORECASE)
                    if m2:
                        end = min(end, start + 1 + m2.start())
                result[name] = text[start:end]
        return result

    def _classify_role_family(self, text: str) -> str:
        scores: dict[str, int] = {}
        for family, keywords in ROLE_FAMILIES.items():
            scores[family] = sum(1 for kw in keywords if kw in text)
        top = max(scores, key=lambda k: scores[k])
        return top if scores[top] > 0 else "mixed"

    def _extract_education(self, text: str) -> list[str]:
        patterns = [
            r"bachelor.?s", r"master.?s", r"phd", r"b\.?s\.?", r"m\.?s\.?",
            r"computer science", r"statistics", r"mathematics", r"engineering",
        ]
        return [p for p in patterns if re.search(p, text)]

    def _extract_certs(self, text: str) -> list[str]:
        certs = [
            "aws certified", "google professional", "azure certified",
            "databricks certified", "cpa", "pmp", "snowpro",
        ]
        return [c for c in certs if c in text]

    def _extract_visa_note(self, text: str) -> Optional[str]:
        for pattern in VISA_PATTERNS:
            match = re.search(pattern, text, re.IGNORECASE)
            if match:
                start = max(0, match.start() - 20)
                end = min(len(text), match.end() + 80)
                return text[start:end].strip()
        return None


job_parser = JobParser()
