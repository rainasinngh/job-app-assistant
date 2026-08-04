from app.services.scoring_service import score_resume_against_job


SAMPLE_RESUME = """
Cloud Infrastructure Engineer with experience in Terraform, Kubernetes (AKS),
Docker, Ansible, and Azure. Built a Grafana-Prometheus-Alertmanager observability
stack monitoring 200+ servers, reducing incident detection time by 40%. Automated
IAM/SSO with Azure Workload Identity Federation across 15 deployments. Proficient
in Python and Bash scripting, CI/CD via Azure DevOps Pipelines and GitHub Actions.
"""

SAMPLE_JOB_DESCRIPTION_STRONG_MATCH = """
We are looking for a Platform Engineer with strong Terraform and Kubernetes
experience. You will manage our AKS clusters, build out observability with
Prometheus and Grafana, and own IAM/SSO across our Azure environment. CI/CD
experience with GitHub Actions is a plus. Python scripting required.
"""

SAMPLE_JOB_DESCRIPTION_WEAK_MATCH = """
We need a Java backend engineer experienced in Spring Boot, Kafka, and
PostgreSQL to build our core transaction processing service. Experience with
microservices and REST APIs required.
"""


def test_strong_match_produces_high_scores():
    result = score_resume_against_job(SAMPLE_RESUME, SAMPLE_JOB_DESCRIPTION_STRONG_MATCH)
    assert result.keyword_score >= 70
    assert result.match_score >= 60
    assert result.ats_score > 0
    assert "terraform" not in result.missing_skills  # already covered


def test_weak_match_produces_low_keyword_score_and_reports_gaps():
    result = score_resume_against_job(SAMPLE_RESUME, SAMPLE_JOB_DESCRIPTION_WEAK_MATCH)
    assert result.keyword_score < 40
    assert "kafka" in result.missing_skills


def test_empty_job_description_returns_zero_keyword_score():
    result = score_resume_against_job(SAMPLE_RESUME, "")
    assert result.keyword_score == 0.0
    assert result.missing_skills == []


def test_empty_resume_still_scores_without_crashing():
    result = score_resume_against_job("", SAMPLE_JOB_DESCRIPTION_STRONG_MATCH)
    assert result.keyword_score == 0.0
    assert result.ats_score >= 0
    assert len(result.missing_skills) > 0


def test_scores_are_bounded_zero_to_hundred():
    result = score_resume_against_job(SAMPLE_RESUME * 5, SAMPLE_JOB_DESCRIPTION_STRONG_MATCH)
    assert 0 <= result.match_score <= 100
    assert 0 <= result.keyword_score <= 100
    assert 0 <= result.ats_score <= 100
