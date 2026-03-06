"""Unit tests for the scoring engine."""
from __future__ import annotations

import pytest
from app.services.scoring.engine import ScoringEngine

engine = ScoringEngine()

RESUME = {
    "summary": "Experienced data engineer with 6 years in Python, Spark, Airflow, AWS",
    "skills": ["Python", "Spark", "Airflow", "AWS", "SQL", "dbt", "Kafka"],
    "experience": [
        {"title": "Senior Data Engineer", "company": "Acme Corp", "bullets": [
            "Built scalable ETL pipelines using Spark and Airflow on AWS",
            "Designed Redshift data warehouse for analytics team",
            "Mentored junior engineers on Python best practices",
        ]},
    ],
    "projects": [],
    "education": [{"description": "BS Computer Science"}],
    "certifications": ["AWS Certified Solutions Architect"],
}

JOB_PARSED_STRONG = {
    "required_skills": ["python", "spark", "airflow", "aws", "sql"],
    "hard_skills": ["python", "spark", "sql", "dbt"],
    "preferred_skills": ["kafka", "kubernetes"],
    "tools": ["airflow", "dbt"],
    "programming_languages": ["python", "sql"],
}

JOB_PARSED_WEAK = {
    "required_skills": ["java", "go", "gcp", "bigquery", "kubernetes"],
    "hard_skills": ["java", "go"],
    "preferred_skills": ["rust"],
    "tools": ["kubernetes"],
    "programming_languages": ["java", "go"],
}


def test_strong_match_score_is_high():
    result = engine.score(RESUME, JOB_PARSED_STRONG, job_title="Senior Data Engineer")
    assert result["total_score"] >= 60, f"Expected high score, got {result['total_score']}"


def test_weak_match_score_is_low():
    result = engine.score(RESUME, JOB_PARSED_WEAK, job_title="Go Backend Engineer")
    assert result["total_score"] < 50, f"Expected low score, got {result['total_score']}"


def test_score_has_components():
    result = engine.score(RESUME, JOB_PARSED_STRONG)
    for key in ("keyword", "semantic", "skills", "bullets", "title", "education", "preferred"):
        assert key in result["component_scores"], f"Missing component: {key}"


def test_score_does_not_exceed_100():
    result = engine.score(RESUME, JOB_PARSED_STRONG)
    assert result["total_score"] <= 100


def test_custom_weights():
    weights = {"keyword": 0.5, "semantic": 0.1, "skills": 0.1, "bullets": 0.1, "title": 0.1, "education": 0.05, "preferred": 0.05}
    result = engine.score(RESUME, JOB_PARSED_STRONG, weights=weights)
    assert "weights_used" in result


def test_missing_required_are_surfaced():
    result = engine.score(RESUME, JOB_PARSED_WEAK)
    # Java and Go are not in resume — should appear in missing_required
    assert "java" in result["missing_required"] or "go" in result["missing_required"]


def test_explanation_contains_disclaimer():
    result = engine.score(RESUME, JOB_PARSED_STRONG)
    assert "ESTIMATED MATCH SCORE" in result["explanation"]
    assert "NOT an official ATS" in result["explanation"]
