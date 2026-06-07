# FluentPal

[中文文档 (Chinese README)](README.zh-CN.md)

FluentPal is a planned AI English oral-practice tool for realistic scenario training, including interviews, supervision, meetings, pronunciation feedback, grammar and expression correction, and post-practice summaries.

## Demo

Video walkthrough of the running application (Bilibili):

- <https://www.bilibili.com/video/BV1DQEx6MEKV/>

## CI Status Note

The CI runs for the most recent five commits show as failed on GitHub. The root cause is that the GitHub Actions free-tier quota for this account was exhausted, so the workflow jobs could not be executed by GitHub-hosted runners. The same verification suite (frontend format/typecheck/lint/test/build and backend ruff/black/mypy/pytest, see [Verification](#verification)) was run locally and passed before each of those commits was pushed.

## Planned Stack

- Frontend: Next.js + TypeScript
- Backend: FastAPI
- AI provider: Aliyun Bailian / DashScope
- Database: PostgreSQL
- Object storage: Aliyun OSS

## Repository Status

This repository now contains a runnable V1 implementation scaffold with frontend routes, backend APIs, full V1 schema, mock/fallback AI behavior, WebSocket practice flow, recording assets, rate limiting, audit logs, tests, and CI configuration.

Source layout:

```text
frontend/  # Next.js application
backend/   # FastAPI service
infra/     # Docker Compose and local infrastructure
```

## Environment

Use `.env.example` as the environment-variable contract. Copy it to a local `.env` file or service-specific env file and replace placeholders locally. Real secrets must never be committed.

The Bailian/DashScope API key must be provided through the local `DASHSCOPE_API_KEY` environment variable. Do not write real keys into committed files.

## Local Development

Install dependencies:

```bash
pnpm install
python -m pip install -r backend/requirements.txt -r backend/requirements-dev.txt
```

Run local PostgreSQL and Redis:

```bash
docker compose -f infra/docker-compose.yml up postgres redis
```

Provision the database schema with Alembic migrations:

```bash
python -m alembic -c backend/alembic.ini upgrade head
```

Run backend:

```bash
uvicorn backend.app.main:app --reload --host 0.0.0.0 --port 8000
```

On Windows, the backend entry point automatically selects the asyncio
selector event loop policy, because psycopg's async driver rejects the
Windows-default ProactorEventLoop when DATABASE_URL points at PostgreSQL.
No extra flag is needed; importing `backend.app.main` applies the policy.

The schema is owned by reviewed Alembic revisions, not runtime metadata
creation. For local/dev convenience the app applies migrations on startup when
`AUTO_MIGRATE=true` (the default). In production, set `AUTO_MIGRATE=false` and
run `alembic upgrade head` as an explicit deploy step so application startup
never mutates the schema.

Run frontend:

```bash
pnpm --dir frontend dev
```

Run the full local app with Docker Compose:

```bash
docker compose -f infra/docker-compose.yml up --build
```

Verify external Bailian and OSS providers after setting local environment variables:

```bash
python scripts/verify_external.py --target all
```

The verification script reads secrets only from environment variables and does not print key values.

Run the browser E2E smoke tests:

```bash
pnpm e2e -- core-learning
pnpm e2e -- auth-admin-i18n
```

If Chromium is not installed locally, install it once with:

```bash
pnpm exec playwright install chromium
```

If the bundled browser download is unavailable but system Chrome is installed,
run the same smoke with:

```bash
E2E_BROWSER_CHANNEL=chrome pnpm e2e -- core-learning
E2E_BROWSER_CHANNEL=chrome pnpm e2e -- auth-admin-i18n
```

The E2E harness starts the frontend dev server through Playwright `webServer` and
uses deterministic browser-level API fixtures for the core learner and
auth/admin/i18n smoke tests. This keeps the smokes independent from PostgreSQL,
WebSocket, report workers, and external AI services while still exercising real
browser routing and frontend API contracts.

Demo accounts seeded by the backend:

- Learner: `demo@example.com` / `DemoPassword123!`
- Admin: `admin@example.com` / `AdminPassword123!`

## Verification

```bash
pnpm --dir frontend format:check
pnpm --dir frontend typecheck
pnpm --dir frontend lint
pnpm --dir frontend test
pnpm --dir frontend build
ruff check backend
black --check backend
mypy backend --config-file backend/pyproject.toml
python -m pytest backend/app/tests -q
```

Backend pytest requires a PostgreSQL test database. The default is `postgresql+psycopg://fluentpal:fluentpal@localhost:5432/fluentpal_test`, which Docker Compose creates on first PostgreSQL volume initialization. If you reuse an older local volume, create it once with:

```bash
docker compose -f infra/docker-compose.yml exec postgres createdb -U fluentpal fluentpal_test
```

## Dependency And Originality Notes

Every PR that adds or uses a third-party library, framework, SDK, or service integration must update this section with:

- dependency name and purpose;
- whether it is frontend, backend, AI, database, storage, CI, or development tooling;
- which part of the submitted work is original implementation.

Current V1 dependencies:

- Frontend runtime: Next.js, React, Tailwind CSS, lucide-react, TanStack Query, Zustand, React Hook Form, Zod, Recharts.
- Frontend tooling: TypeScript, ESLint, Prettier, Vitest, Testing Library, @vitest/coverage-v8 for local frontend coverage reports, Playwright for browser E2E smoke tests.
- Backend runtime: FastAPI, Uvicorn, Pydantic Settings, SQLAlchemy 2 Async, Alembic, psycopg, aiosqlite, Redis client, PyJWT, passlib, httpx, websockets, structlog.
- Backend tooling: pytest, pytest-cov for local backend coverage reports, ruff, black, mypy.
- Infrastructure: PostgreSQL, Redis, Docker Compose.
- AI/provider integration: Aliyun Bailian/DashScope through backend-only environment variables and an OpenAI-compatible HTTP client, with deterministic mock fallback for tests and demos. The pronunciation assessment endpoint (`POST /api/v1/pronunciation/assess`) sends an owned recording (`audio_asset_id`) to the Bailian speech model and persists the provider score; when no key is configured it falls back to the deterministic text heuristic. A submitted `audio_asset_id` must belong to the submitted `session_id`, otherwise the request is rejected with HTTP 400. Realtime spoken practice uses a backend-owned, long-lived Qwen-Omni realtime relay over the existing `websockets` client; no new third-party dependency was introduced.
- Realtime browser audio: continuous microphone capture uses the native browser AudioWorklet API (`frontend/public/worklets/pcm-capture-worklet.js`) and a native Web Audio playback queue; both are platform APIs and add no new package dependency.
- Object storage integration: `StorageService` abstraction with local fallback, recording upload APIs, signed playback URLs, and Aliyun OSS environment variables in `.env.example`.
- Async report jobs: session report generation is queued on the existing Redis client (no new dependency) and processed by an optional `report-worker` Docker Compose service running `python -m backend.app.services.report_jobs`. When no worker is configured the job runs in-process as a local fallback.

Original implementation in this repository includes the FastAPI async API surface, SQLAlchemy 2 Async V1 schema access, HttpOnly cookie session authentication with server-side refresh-token rotation and logout invalidation, WebSocket practice gateway, the long-lived realtime audio relay and deterministic fallback session, the browser AudioWorklet PCM capture path and Web Audio playback queue, reconnect/barge-in handling, recording asset flow, rate limiter, audit logging, scoring heuristics, mock/fallback Bailian client, the Redis-backed asynchronous session-report job pipeline with pending/failed report states and idempotent retries, Next.js user routes, Next.js admin routes, the Playwright core learner and auth/admin/i18n smoke harnesses with deterministic API fixtures, test suite, CI, and project configuration.

The cookie-session migration adds no new third-party dependency: it reuses the existing PyJWT and passlib backend libraries and the Python standard library (`secrets`, `hashlib`) for opaque refresh tokens, and relies on the existing `fetch` `credentials: "include"` browser behavior on the frontend.

## Contribution Rules

See `AGENTS.md`, `CONTRIBUTING.md`, and `.github/pull_request_template.md` before opening a PR. The project requires continuous PR and commit records throughout the development cycle; one-time final-day code imports are invalid.
