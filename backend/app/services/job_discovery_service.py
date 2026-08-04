"""Job discovery via public, unauthenticated ATS job-board APIs.

Deliberately scoped to sources that publish official public JSON APIs
for their job boards. No login, no scraping of LinkedIn/Naukri/Indeed —
those require authenticated sessions and automating them violates their
terms of service and risks account bans. Manual JD paste-in covers those.
"""

import re
from datetime import datetime
from typing import Optional

import httpx
from sqlalchemy.orm import Session
from tenacity import retry, stop_after_attempt, wait_exponential

from app.config import get_settings
from app.models.job import Job, JobSource
from app.repositories.job_repo import JobRepository
from app.services.log_service import log_step

settings = get_settings()

HTTP_TIMEOUT = 15.0


def _strip_html(html: str) -> str:
    text = re.sub(r"<[^>]+>", " ", html or "")
    return re.sub(r"\s+", " ", text).strip()


def _matches_keywords(title: str, description: str, keywords: list[str]) -> bool:
    if not keywords:
        return True
    haystack = f"{title} {description}".lower()
    return any(kw.strip().lower() in haystack for kw in keywords if kw.strip())


def _matches_location(location: str, remote: bool, locations: list[str]) -> bool:
    if not locations:
        return True
    loc_lower = (location or "").lower()
    for target in locations:
        target = target.strip().lower()
        if not target:
            continue
        if target == "remote" and remote:
            return True
        if target in loc_lower:
            return True
    return False


@retry(stop=stop_after_attempt(3), wait=wait_exponential(multiplier=1, min=1, max=8))
def _fetch(client: httpx.Client, url: str) -> Optional[dict]:
    resp = client.get(url, timeout=HTTP_TIMEOUT)
    if resp.status_code == 404:
        return None
    resp.raise_for_status()
    return resp.json()


def fetch_greenhouse_jobs(client: httpx.Client, board_token: str) -> list[dict]:
    data = _fetch(client, f"https://boards-api.greenhouse.io/v1/boards/{board_token}/jobs?content=true")
    if not data:
        return []
    jobs = []
    for j in data.get("jobs", []):
        location = (j.get("location") or {}).get("name", "")
        description = _strip_html(j.get("content", ""))
        jobs.append({
            "source": JobSource.greenhouse,
            "external_id": str(j["id"]),
            "title": j.get("title", ""),
            "company": board_token,
            "location": location,
            "remote": "remote" in location.lower(),
            "description": description,
            "apply_url": j.get("absolute_url", ""),
            "posted_at": _parse_dt(j.get("updated_at")),
        })
    return jobs


def fetch_lever_jobs(client: httpx.Client, company_slug: str) -> list[dict]:
    data = _fetch(client, f"https://api.lever.co/v0/postings/{company_slug}?mode=json")
    if not data:
        return []
    jobs = []
    for j in data:
        categories = j.get("categories", {})
        location = categories.get("location", "")
        description = _strip_html(j.get("descriptionPlain") or j.get("description", ""))
        jobs.append({
            "source": JobSource.lever,
            "external_id": j.get("id", ""),
            "title": j.get("text", ""),
            "company": company_slug,
            "location": location,
            "remote": "remote" in (location or "").lower(),
            "description": description,
            "apply_url": j.get("hostedUrl", ""),
            "posted_at": _parse_epoch_ms(j.get("createdAt")),
        })
    return jobs


def fetch_ashby_jobs(client: httpx.Client, job_board_name: str) -> list[dict]:
    data = _fetch(client, f"https://api.ashbyhq.com/posting-api/job-board/{job_board_name}")
    if not data:
        return []
    jobs = []
    for j in data.get("jobs", []):
        location = j.get("location", "")
        description = _strip_html(j.get("descriptionPlain") or j.get("descriptionHtml", ""))
        jobs.append({
            "source": JobSource.ashby,
            "external_id": j.get("id", ""),
            "title": j.get("title", ""),
            "company": job_board_name,
            "location": location,
            "remote": bool(j.get("isRemote")),
            "description": description,
            "apply_url": j.get("jobUrl", ""),
            "posted_at": _parse_dt(j.get("publishedAt")),
        })
    return jobs


def _parse_dt(value: Optional[str]) -> Optional[datetime]:
    if not value:
        return None
    try:
        return datetime.fromisoformat(value.replace("Z", "+00:00")).replace(tzinfo=None)
    except ValueError:
        return None


def _parse_epoch_ms(value: Optional[int]) -> Optional[datetime]:
    if not value:
        return None
    try:
        return datetime.utcfromtimestamp(value / 1000)
    except (ValueError, OSError):
        return None


def run_job_discovery(db: Session, keywords: Optional[list[str]] = None, locations: Optional[list[str]] = None) -> dict:
    """Fetch jobs from all configured public ATS boards, dedupe, and persist new ones."""
    keywords = keywords or [k for k in settings.SEARCH_KEYWORDS.split(",") if k.strip()]
    locations = locations or [l for l in settings.SEARCH_LOCATIONS.split(",") if l.strip()]

    repo = JobRepository(db)
    found, created, duplicates = 0, 0, 0

    greenhouse_tokens = [t.strip() for t in settings.GREENHOUSE_BOARD_TOKENS.split(",") if t.strip()]
    lever_slugs = [s.strip() for s in settings.LEVER_COMPANY_SLUGS.split(",") if s.strip()]
    ashby_boards = [b.strip() for b in settings.ASHBY_JOB_BOARD_NAMES.split(",") if b.strip()]

    with httpx.Client() as client:
        raw_jobs: list[dict] = []

        for token in greenhouse_tokens:
            try:
                raw_jobs.extend(fetch_greenhouse_jobs(client, token))
            except httpx.HTTPError as e:
                log_step(db, "job_discovery", f"Greenhouse fetch failed for {token}: {e}", level="warning")

        for slug in lever_slugs:
            try:
                raw_jobs.extend(fetch_lever_jobs(client, slug))
            except httpx.HTTPError as e:
                log_step(db, "job_discovery", f"Lever fetch failed for {slug}: {e}", level="warning")

        for board in ashby_boards:
            try:
                raw_jobs.extend(fetch_ashby_jobs(client, board))
            except httpx.HTTPError as e:
                log_step(db, "job_discovery", f"Ashby fetch failed for {board}: {e}", level="warning")

    for rj in raw_jobs:
        found += 1
        if not _matches_keywords(rj["title"], rj["description"], keywords):
            continue
        if not _matches_location(rj["location"], rj["remote"], locations):
            continue

        if repo.exists(rj["source"].value, rj["external_id"]):
            duplicates += 1
            continue

        job = Job(
            source=rj["source"],
            external_id=rj["external_id"],
            title=rj["title"],
            company=rj["company"],
            location=rj["location"],
            remote=rj["remote"],
            description=rj["description"],
            apply_url=rj["apply_url"],
            posted_at=rj["posted_at"],
        )
        repo.create(job)
        created += 1

    log_step(
        db, "job_discovery",
        f"Discovery run complete: {found} fetched, {created} new, {duplicates} duplicates",
        context={"found": found, "created": created, "duplicates": duplicates},
    )
    return {"found": found, "created": created, "duplicates": duplicates}
