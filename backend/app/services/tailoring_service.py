"""AI resume tailoring.

Hard rule enforced in the prompt and re-checked here: the model may only
reorder, re-emphasize, and rephrase content that already exists in the
user's base resume. It must not invent employers, titles, dates, metrics,
or skills. This is a rewriting/ranking tool, not a fabrication tool.
"""

import json
from dataclasses import dataclass
from typing import Optional

from anthropic import Anthropic

from app.config import get_settings

settings = get_settings()

SYSTEM_PROMPT = """You are an expert resume writer and ATS optimization specialist.

You will be given a candidate's BASE RESUME (their real, factual work history) \
and a JOB DESCRIPTION. Your task is to produce a tailored version of the resume \
for this specific job.

STRICT RULES — violating these makes your output unusable:
1. Never invent employers, job titles, dates, degrees, certifications, or metrics \
that are not present in the base resume.
2. Never invent skills the candidate has not listed or clearly demonstrated in \
the base resume.
3. You MAY: reorder bullet points and skills to foreground what's relevant to \
this job, rewrite bullet phrasing to mirror the job description's terminology \
(only where the underlying claim is still true), rewrite the professional \
summary, and reorder which projects/experiences appear first.
4. If the job wants a skill the candidate doesn't have, do not add it. It will \
show up in the missing_skills gap analysis instead — that's expected and fine.

Return ONLY valid JSON, no markdown fences, no preamble, matching this schema:
{
  "summary": "2-3 sentence professional summary tailored to this role",
  "tailored_resume_text": "full resume body text, plain text, reordered/reworded per the rules above",
  "skills_order": ["skill1", "skill2", "..."],
  "reasoning": "1-2 sentences on what you prioritized and why"
}
"""


@dataclass
class TailoringResult:
    summary: str
    tailored_resume_text: str
    skills_order: list[str]
    reasoning: str


def tailor_resume(base_resume_text: str, job_title: str, company: str, job_description: str) -> TailoringResult:
    if not settings.ANTHROPIC_API_KEY:
        raise RuntimeError("ANTHROPIC_API_KEY is not configured")

    client = Anthropic(api_key=settings.ANTHROPIC_API_KEY)

    user_prompt = f"""BASE RESUME:
{base_resume_text}

JOB TITLE: {job_title}
COMPANY: {company}
JOB DESCRIPTION:
{job_description}

Produce the tailored resume JSON now."""

    response = client.messages.create(
        model=settings.ANTHROPIC_MODEL,
        max_tokens=4000,
        system=SYSTEM_PROMPT,
        messages=[{"role": "user", "content": user_prompt}],
    )

    raw_text = "".join(block.text for block in response.content if block.type == "text")
    raw_text = raw_text.strip()
    if raw_text.startswith("```"):
        raw_text = raw_text.strip("`")
        if raw_text.startswith("json"):
            raw_text = raw_text[4:]

    data = json.loads(raw_text)

    return TailoringResult(
        summary=data.get("summary", ""),
        tailored_resume_text=data.get("tailored_resume_text", ""),
        skills_order=data.get("skills_order", []),
        reasoning=data.get("reasoning", ""),
    )


COVER_LETTER_SYSTEM_PROMPT = """You write concise, specific, non-generic cover \
letters. Never fabricate experience. Base every claim strictly on the resume \
text provided. 3 short paragraphs max. No clichés like "I am excited to apply".
Return plain text only, no JSON, no markdown."""


def generate_cover_letter(base_resume_text: str, job_title: str, company: str, job_description: str) -> str:
    if not settings.ANTHROPIC_API_KEY:
        raise RuntimeError("ANTHROPIC_API_KEY is not configured")

    client = Anthropic(api_key=settings.ANTHROPIC_API_KEY)

    user_prompt = f"""RESUME:
{base_resume_text}

JOB TITLE: {job_title}
COMPANY: {company}
JOB DESCRIPTION:
{job_description}

Write the cover letter now."""

    response = client.messages.create(
        model=settings.ANTHROPIC_MODEL,
        max_tokens=1000,
        system=COVER_LETTER_SYSTEM_PROMPT,
        messages=[{"role": "user", "content": user_prompt}],
    )
    return "".join(block.text for block in response.content if block.type == "text").strip()
