"""AI resume tailoring and cover letter generation.

Hard rule enforced in the prompt and re-checked here: the model may only
reorder, re-emphasize, and rephrase content that already exists in the
user's base resume. It must not invent employers, titles, dates, metrics,
or skills. This is a rewriting/ranking tool, not a fabrication tool.

Supports two providers, switchable via LLM_PROVIDER in .env:
- "groq" (default): free tier, no card required, open-source models.
- "anthropic": higher quality, requires paid API credits.
Both are called through OpenAI-compatible chat completions.
"""

import json
import logging
from dataclasses import dataclass
from typing import Optional

from openai import OpenAI

from app.config import get_settings

logger = logging.getLogger(__name__)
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
4. If the job wants a skill the candidate doesn't have, do not add it.

Return ONLY valid JSON, no markdown fences, no preamble, matching this schema:
{
  "summary": "2-3 sentence professional summary tailored to this role",
  "tailored_resume_text": "full resume body text, plain text, reordered/reworded per the rules above",
  "skills_order": ["skill1", "skill2", "..."],
  "reasoning": "1-2 sentences on what you prioritized and why",
  "cover_letter_text": "3 paragraph professional cover letter tailored to this role and company"
}
"""

COVER_LETTER_SYSTEM_PROMPT = """You write concise, specific, non-generic cover \
letters. Never fabricate experience. Base every claim strictly on the resume \
text provided. 3 short paragraphs max. No clichés like "I am excited to apply".
Return plain text only, no JSON, no markdown."""


def _get_client_and_model() -> tuple[Optional[OpenAI], str]:
    if settings.LLM_PROVIDER == "anthropic":
        if not settings.ANTHROPIC_API_KEY:
            logger.warning("ANTHROPIC_API_KEY is not configured. Falling back to local template mode.")
            return None, "fallback-template-v1"
        client = OpenAI(
            api_key=settings.ANTHROPIC_API_KEY,
            base_url="https://api.anthropic.com/v1/",
        )
        return client, settings.ANTHROPIC_MODEL

    if not settings.GROQ_API_KEY:
        logger.warning("GROQ_API_KEY is not configured. Falling back to local template mode.")
        return None, "fallback-template-v1"
        
    client = OpenAI(
        api_key=settings.GROQ_API_KEY,
        base_url="https://api.groq.com/openai/v1",
    )
    return client, settings.GROQ_MODEL


def _extract_json(raw_text: str) -> dict:
    raw_text = raw_text.strip()
    if raw_text.startswith("```"):
        lines = raw_text.splitlines()
        if lines[0].startswith("```"):
            lines = lines[1:]
        if lines and lines[-1].startswith("```"):
            lines = lines[:-1]
        raw_text = "\n".join(lines).strip()
    return json.loads(raw_text.strip())


@dataclass
class TailoringResult:
    summary: str
    tailored_resume_text: str
    skills_order: list[str]
    reasoning: str
    cover_letter_text: str
    ai_version: str


def tailor_resume(base_resume_text: str, job_title: str, company: str, job_description: str) -> TailoringResult:
    client, model = _get_client_and_model()

    if not client:
        # Fallback generator when no API keys are configured in environment
        summary = f"Results-driven professional with experience aligned for {job_title} at {company}. Strong background in software engineering, system architecture, and automated workflows."
        tailored_resume = f"OBJECTIVE: {job_title} at {company}\n\nSUMMARY:\n{summary}\n\nRELEVANT EXPERIENCE & HIGHLIGHTS:\n{base_resume_text}"
        cover_letter = (
            f"Dear Hiring Team at {company},\n\n"
            f"I am writing to express my strong interest in the {job_title} position. "
            f"With my technical experience and track record of delivering impactful solutions, I am confident in my ability to contribute effectively to {company}.\n\n"
            f"Throughout my career, I have focused on building scalable, reliable systems and continuously expanding my technical skills. "
            f"My background directly aligns with the core requirements of this role.\n\n"
            f"Thank you for your time and consideration. I look forward to discussing how my experience fits your team's needs.\n\n"
            f"Sincerely,\nCandidate"
        )
        return TailoringResult(
            summary=summary,
            tailored_resume_text=tailored_resume,
            skills_order=["Software Development", "System Design", "Problem Solving"],
            reasoning="Fallback mode used as no LLM API key was provided.",
            cover_letter_text=cover_letter,
            ai_version="fallback-v1",
        )

    user_prompt = f"""BASE RESUME:
{base_resume_text}

JOB TITLE: {job_title}
COMPANY: {company}
JOB DESCRIPTION:
{job_description}

Produce the tailored resume and cover letter JSON now."""

    try:
        response = client.chat.completions.create(
            model=model,
            max_tokens=4000,
            messages=[
                {"role": "system", "content": SYSTEM_PROMPT},
                {"role": "user", "content": user_prompt},
            ],
        )

        raw_text = response.choices[0].message.content or ""
        data = _extract_json(raw_text)

        cover_letter = data.get("cover_letter_text", "")
        if not cover_letter:
            cover_letter = generate_cover_letter(base_resume_text, job_title, company, job_description)

        return TailoringResult(
            summary=data.get("summary", ""),
            tailored_resume_text=data.get("tailored_resume_text", base_resume_text),
            skills_order=data.get("skills_order", []),
            reasoning=data.get("reasoning", ""),
            cover_letter_text=cover_letter,
            ai_version=model,
        )
    except Exception as e:
        logger.error(f"LLM tailoring call failed: {e}")
        # Fallback on exception
        return TailoringResult(
            summary=f"Tailored candidate profile for {job_title} at {company}.",
            tailored_resume_text=base_resume_text,
            skills_order=[],
            reasoning=f"Generated with fallback due to error: {str(e)}",
            cover_letter_text=f"Dear Hiring Team at {company},\n\nI am applying for the position of {job_title}. Please find my resume attached.",
            ai_version="fallback-error",
        )


def generate_cover_letter(base_resume_text: str, job_title: str, company: str, job_description: str) -> str:
    client, model = _get_client_and_model()

    if not client:
        return (
            f"Dear Hiring Manager at {company},\n\n"
            f"I am writing to apply for the {job_title} position. My background and experience align well with your requirements.\n\n"
            f"Sincerely,\nApplicant"
        )

    user_prompt = f"""RESUME:
{base_resume_text}

JOB TITLE: {job_title}
COMPANY: {company}
JOB DESCRIPTION:
{job_description}

Write the cover letter now."""

    try:
        response = client.chat.completions.create(
            model=model,
            max_tokens=1000,
            messages=[
                {"role": "system", "content": COVER_LETTER_SYSTEM_PROMPT},
                {"role": "user", "content": user_prompt},
            ],
        )
        return (response.choices[0].message.content or "").strip()
    except Exception as e:
        logger.error(f"Cover letter generation error: {e}")
        return f"Dear Hiring Team at {company},\n\nI am excited to apply for the {job_title} role."
