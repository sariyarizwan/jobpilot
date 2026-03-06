"""Unit tests for the JD parser."""
from __future__ import annotations

import pytest
from app.services.jobs.parser import JobParser

parser = JobParser()


FIXTURE_JOBS = [
    {
        "name": "Senior Data Engineer",
        "text": """
        We are looking for a Senior Data Engineer with 5+ years of experience.
        Required: Python, Spark, Airflow, AWS, Redshift, SQL, dbt
        Preferred: Kafka, Kubernetes, Terraform
        You will design and build scalable data pipelines on AWS.
        BS in Computer Science or related field required.
        """,
        "expect_required": ["python", "sql"],
        "expect_seniority": "senior",
    },
    {
        "name": "BI Engineer",
        "text": """
        BI Engineer role at a fast-growing startup.
        Required: Looker, SQL, dbt, Python, BigQuery
        Preferred: Tableau, Metabase
        Build and maintain dashboards and data models.
        3-5 years experience required.
        """,
        "expect_required": ["sql", "python"],
        "expect_seniority": "mid",
    },
    {
        "name": "ML Engineer",
        "text": """
        Machine Learning Engineer (Staff level).
        Must have: PyTorch, TensorFlow, Python, MLflow, Kubernetes
        Nice to have: Kubeflow, Ray, Feature engineering
        7+ years of machine learning engineering experience.
        PhD or Masters preferred.
        """,
        "expect_required": ["python"],
        "expect_seniority": "staff",
    },
    {
        "name": "Data Scientist",
        "text": """
        Data Scientist — Experimentation & A/B Testing
        Requirements: Python, R, SQL, scikit-learn, statistical modeling
        Preferred: PySpark, Databricks
        Entry level to 2 years experience.
        """,
        "expect_required": ["python", "sql"],
        "expect_seniority": "entry",
    },
    {
        "name": "Analytics Engineer",
        "text": """
        Analytics Engineer with dbt, Snowflake, SQL, Python.
        Build and maintain transformation layers.
        2-4 years experience in data/analytics.
        Visa sponsorship available for qualified candidates.
        """,
        "expect_required": ["sql", "python"],
        "expect_seniority": "mid",
    },
]


@pytest.mark.parametrize("fixture", FIXTURE_JOBS)
def test_parser_extracts_programming_languages(fixture):
    result = parser.parse(fixture["text"])
    for lang in fixture["expect_required"]:
        assert lang in result["hard_skills"] or lang in result["programming_languages"], \
            f"Expected '{lang}' in hard_skills for '{fixture['name']}'"


@pytest.mark.parametrize("fixture", FIXTURE_JOBS)
def test_parser_infers_seniority(fixture):
    result = parser.parse(fixture["text"])
    assert result["seniority"] == fixture["expect_seniority"], \
        f"Expected seniority '{fixture['expect_seniority']}' for '{fixture['name']}', got '{result['seniority']}'"


def test_parser_extracts_years_of_experience():
    result = parser.parse("We need 5+ years of experience in Python.")
    assert result["required_years"] == 5


def test_parser_detects_visa_note():
    result = parser.parse("Visa sponsorship available for qualified H1B candidates.")
    assert result["visa_note"] is not None


def test_parser_classifies_bi_role_family():
    result = parser.parse("Build dashboards in Looker and Tableau. BI engineer role.")
    assert result["role_family"] == "bi"


def test_parser_classifies_ml_role_family():
    result = parser.parse("Train machine learning models with PyTorch and MLflow.")
    assert result["role_family"] == "ml"
