"""Deterministic scoring — no AI call needed, so it's fast, free, and
runs on every job as soon as it's discovered. AI tailoring only kicks in
for jobs the user actually wants to pursue.
"""

import re
from dataclasses import dataclass

# Reasonably broad technical skill vocabulary for infra/platform/devops roles.
# Extend this list as needed — it drives both keyword scoring and the
# missing-skills gap report.
SKILL_VOCABULARY = [
    "terraform", "kubernetes", "k8s", "aks", "eks", "gke", "docker", "ansible",
    "aws", "azure", "gcp", "google cloud", "ci/cd", "cicd", "jenkins",
    "github actions", "gitlab ci", "azure devops", "prometheus", "grafana",
    "alertmanager", "elk", "elasticsearch", "datadog", "iam", "sso",
    "workload identity", "vpc", "networking", "dns", "nginx", "load balancer",
    "python", "bash", "go", "golang", "linux", "helm", "istio", "service mesh",
    "observability", "monitoring", "logging", "sre", "site reliability",
    "infrastructure as code", "iac", "cloudformation", "pulumi", "vault",
    "secrets management", "security groups", "nacl", "firewall",
    "disaster recovery", "high availability", "autoscaling", "cost optimization",
    "finops", "microservices", "rest api", "message queue", "kafka", "redis",
]


def _tokenize(text: str) -> set[str]:
    text = (text or "").lower()
    found = set()
    for skill in SKILL_VOCABULARY:
        if skill in text:
            found.add(skill)
    return found


@dataclass
class ScoreResult:
    match_score: float
    keyword_score: float
    ats_score: float
    missing_skills: list[str]


def score_resume_against_job(resume_text: str, job_description: str) -> ScoreResult:
    resume_skills = _tokenize(resume_text)
    job_skills = _tokenize(job_description)

    if not job_skills:
        keyword_score = 0.0
        missing = []
    else:
        overlap = resume_skills & job_skills
        keyword_score = round(100 * len(overlap) / len(job_skills), 1)
        missing = sorted(job_skills - resume_skills)

    # ATS score: rewards keyword density + presence of measurable
    # achievements (numbers/%) + reasonable resume length (not too thin).
    has_numbers = bool(re.search(r"\d+%|\d+x|\$\d|\d+\s*(users|servers|requests|deployments)", resume_text or "", re.I))
    length_score = min(100, len((resume_text or "").split()) / 4)  # ~400 words -> 100
    ats_score = round(0.6 * keyword_score + 0.25 * length_score + (15 if has_numbers else 0), 1)
    ats_score = min(ats_score, 100.0)

    # Overall match score weights keyword coverage highest, since that's
    # the strongest predictor of both ATS pass-through and recruiter skim.
    match_score = round(0.7 * keyword_score + 0.3 * ats_score, 1)

    return ScoreResult(
        match_score=match_score,
        keyword_score=keyword_score,
        ats_score=ats_score,
        missing_skills=missing,
    )
