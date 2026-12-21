# Job Application Assistant

AI-assisted resume tailoring, ATS/match scoring, job discovery, and
application tracking. 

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

# docker-compose.yaml pulls the images from Artifact Keeper.
# Set its required Compose variables and log into the registry before starting it.
docker compose up -d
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

## Jenkins CI and Coolify deployment

The root `Jenkinsfile` runs backend pytest, frontend TypeScript and production
compilation checks, and a GitLeaks secret scan in short lived Docker
containers. It archives check logs, the GitLeaks JSON report, and the backend
JUnit report under `ci-artifacts/`, then builds the backend and frontend Docker
images only after all checks pass. The pipeline removes its check containers
on success, failure, or interruption. The GitLeaks scan examines the Git
history available in the Jenkins checkout; configure Jenkins for a full clone
if the scan needs to cover all repository history.

The equivalent GitHub Actions workflow is `.github/workflows/ci.yml`. It runs
on pushes, pull requests, or manual dispatch, scans full Git history, and
uploads the check logs and reports as a workflow artifact (kept for 14 days).
It builds both Docker images after the check stages run and pushes them to
JFrog Artifactory on pushes to `main`. Pull requests and manual runs build but
do not push images. The image names are `job-app-assistant-backend` and
`job-app-assistant-frontend`; main branch pushes publish the `latest` tag.
Set these repository variables and secrets in GitHub before pushes can publish
images:

- Variables: `ARTIFACTORY_REGISTRY` (host and optional port, without `https://`)
  and `ARTIFACTORY_DOCKER_REPOSITORY` (the Docker repository key).
- Secrets: `ARTIFACTORY_USERNAME` and `ARTIFACTORY_ACCESS_TOKEN` (an Artifactory
  access token with permission to push to that repository).
- SonarQube: set `SONAR_HOST_URL` as a repository variable and `SONAR_TOKEN` as
  a repository secret. Create a project with key `job-app-assistant` on that
  server and grant the token analysis permission. The SonarQube scan uploads
  analysis on pushes and manual dispatches; it is skipped on pull requests
  until the server edition and PR analysis support are known.

During initial setup, backend tests, frontend checks, GitLeaks, and SonarQube
are advisory in GitHub Actions: failures are shown in their logs but do not
block image builds. Each check has a time limit, and the overall job is limited
to 30 minutes. Image build and configured Artifactory push failures still fail
the workflow.

Images are published under
`<registry>/<repository>/job-app-assistant-backend:latest` and
`<registry>/<repository>/job-app-assistant-frontend:latest`. The workflow does
not trigger Coolify deployment.

The workflow targets a self-hosted Linux runner with Docker CLI and daemon
access, permission to mount the runner workspace into containers, and network
access to package registries, GitHub Container Registry, and your Artifactory
host. It repairs workspace ownership from prior runs before checkout, runs
workspace-writing containers as the runner user, and removes its check
containers, local image tags, and Artifactory Docker login at the end of each
run.

Configure a Jenkins agent with Docker CLI access to its Docker daemon and
permission to mount the checked out workspace into containers. No Jenkins
Docker Pipeline plugin is required. The images are currently tagged locally
with the Git commit (or build number); add registry credentials and a push
stage if Coolify will deploy prebuilt images from a registry.

For Coolify, use the root `docker-compose.yaml`, configure the Artifact Keeper
registry credentials on the Coolify deployment server, and set the required
Compose variables in Coolify. `IMAGE_TAG` defaults to `latest`. Configure
Coolify domains for `frontend:3000` and `backend:8000`; set
`NEXT_PUBLIC_API_BASE_URL` to the public API URL and `CORS_ORIGINS` to the
public frontend origin. Required deployment variables are
`ARTIFACTORY_REGISTRY`, `ARTIFACTORY_DOCKER_REPOSITORY`, `POSTGRES_PASSWORD`,
`SECRET_KEY`, `NEXT_PUBLIC_API_BASE_URL`, and `CORS_ORIGINS`. Generate
`POSTGRES_PASSWORD` with `openssl rand -hex 32` so it is safe to embed in the
internal database URL. Set optional LLM provider credentials (`GROQ_API_KEY`
or `ANTHROPIC_API_KEY`) in Coolify as needed.
