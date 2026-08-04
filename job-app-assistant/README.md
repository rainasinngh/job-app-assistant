# Job Application Assistant

AI-assisted resume tailoring, ATS/match scoring, job discovery, and
application tracking. Deliberately **does not** auto-submit applications
or store LinkedIn/Naukri/Indeed credentials — see "Why no auto-apply" below.

## Stack

- Backend: FastAPI, SQLAlchemy, Alembic, PostgreSQL, JWT auth, APScheduler
- Frontend: Next.js (App Router), TypeScript, Tailwind, Recharts
- AI: Anthropic API (resume tailoring, cover letters)

## Setup

```bash
cp backend/.env.example backend/.env
# edit backend/.env:
#   - set SECRET_KEY to a random string
#   - set ANTHROPIC_API_KEY
#   - set GREENHOUSE_BOARD_TOKENS / LEVER_COMPANY_SLUGS / ASHBY_JOB_BOARD_NAMES
#     for companies you want to track (see comments in the file for how
#     to find these from a company's careers page URL)

cp frontend/.env.local.example frontend/.env.local

docker compose up --build
```

Backend: http://localhost:8000/docs (OpenAPI/Swagger)
Frontend: http://localhost:3000

## First run

1. Register a user:
   ```bash
   curl -X POST http://localhost:8000/api/auth/register \
     -H "Content-Type: application/json" \
     -d '{"email":"you@example.com","password":"changeme","full_name":"Your Name"}'
   ```
2. Log in via the frontend at localhost:3000.
3. Set your base resume text via `PUT /api/auth/me/base-resume` — this is
   the factual source of truth the AI tailoring engine rewrites from. It
   will never add anything not present in this text.
4. Click "Run job discovery" to pull jobs from the public ATS APIs
   you configured (Greenhouse/Lever/Ashby).
5. For each job: "Score" runs deterministic ATS/keyword matching for free.
   "Tailor resume + track" calls the AI to generate a tailored resume
   variant and creates a tracked application in `pending` status.
6. For LinkedIn/Naukri/Indeed/Wellfound jobs (no public API): use
   `POST /api/resumes/tailor-freeform` with the pasted job description,
   apply manually on the platform, then log it with
   `POST /api/applications`.
7. Update application status as you hear back — the dashboard charts
   pull from `applied_at` timestamps automatically.

## Why no auto-apply / credential storage

LinkedIn, Naukri, and Indeed actively detect and ban automated login and
form-submission activity — this is enforced, not theoretical, and a
suspended LinkedIn account mid-job-search is far more costly than the
time auto-apply would save. Storing your credentials for those platforms
inside this app so a bot can act as you is also a real security liability:
if the credential store or a browser-automation session leak, someone has
live access to your professional accounts.

What this system automates instead — the parts with zero platform-ToS
risk:
- Discovering new postings from companies that publish public job-board
  APIs (Greenhouse, Lever, Ashby) — no login required, nothing to detect.
- Scoring every job against your real resume (keyword/ATS/match score,
  missing-skills gap analysis) — pure text processing, no automation.
- Generating a tailored resume and cover letter per job, strictly
  constrained to reorder/reword your existing experience — never
  fabricates employers, dates, or skills.
- Tracking every application's status, resume version used, and timeline
  in one dashboard.

You still click "Apply" yourself on LinkedIn/Naukri/etc. That's the one
step this deliberately leaves manual.

## Project layout

```
backend/
  app/
    models/        SQLAlchemy models (User, Job, Resume, Application, AutomationLog)
    schemas/        Pydantic request/response schemas
    repositories/    DB access layer
    services/        Business logic (job discovery, scoring, AI tailoring, scheduler)
    api/routes/      FastAPI routers
    core/security.py JWT + password hashing
  alembic/           Migrations
frontend/
  app/               Next.js App Router pages
  lib/api.ts         Typed API client
docker-compose.yml
```

## Extending job discovery

To track a company, find its careers page and identify the ATS:
- Greenhouse: URL usually contains `boards.greenhouse.io/{token}` — the
  token goes in `GREENHOUSE_BOARD_TOKENS`.
- Lever: URL usually `jobs.lever.co/{slug}` — goes in `LEVER_COMPANY_SLUGS`.
- Ashby: URL usually `jobs.ashbyhq.com/{name}` — goes in `ASHBY_JOB_BOARD_NAMES`.

These are official public APIs published by each ATS vendor for exactly
this purpose. Add as many as you want, comma-separated.

## Tests

Run `pytest` from `backend/` — see `tests/` for scoring and tailoring
service unit tests (scoring is pure functions and fully covered;
tailoring tests mock the Anthropic client).
