# FluentPal

[![CI](https://github.com/shenyankm/FluentPal/actions/workflows/ci.yml/badge.svg)](https://github.com/shenyankm/FluentPal/actions/workflows/ci.yml)

[中文文档 (Chinese README)](README.zh-CN.md)

> **CI status note**: CI runs for recent commits show as failed on GitHub because the GitHub Actions free-tier quota for this account was exhausted, so the workflow jobs could not be executed by GitHub-hosted runners. The same verification suite ([Testing and Verification](#testing-and-verification)) was run locally and passed before each of those commits was pushed.

FluentPal is an AI English oral-practice platform for realistic scenario training — interviews, supervision, and meetings — with realtime spoken conversation, pronunciation feedback, grammar and expression correction, and post-practice reports.

This repository contains the runnable V1 implementation: frontend routes, backend APIs, the full V1 schema, WebSocket practice flow, recording assets, mock/fallback AI behavior, tests, and CI configuration.

## Demo

Video walkthrough of the running application (Bilibili):

- <https://www.bilibili.com/video/BV1DQEx6MEKV/>

## Features

- **Scenario practice** — guided practice sessions over an authenticated WebSocket flow with live transcripts, AI replies, and correction cards.
- **Realtime voice** — continuous browser microphone capture (AudioWorklet) relayed through a backend-owned Qwen-Omni realtime connection, with reconnect/barge-in handling and a deterministic fallback when no provider key is configured.
- **Pronunciation assessment** — audio-driven scoring through the Bailian speech model, falling back to a deterministic text heuristic.
- **Reports and progress** — async session reports scored against scenario rubrics, adaptive learning recommendations, history, vocabulary, and mistake tracking.
- **Admin workbench** — scenario/prompt/rubric/phrase management, analytics, audit logs, and model logs.
- **Production-minded operations** — HttpOnly cookie sessions with refresh-token rotation, rate limiting, audit logging, and i18n (English / 简体中文).

## Tech Stack

| Layer | Technology |
| --- | --- |
| Frontend | Next.js 15, React 19, TypeScript, Tailwind CSS |
| Backend | FastAPI, SQLAlchemy 2 (async), Alembic |
| Database / cache | PostgreSQL 16, Redis 7 |
| AI provider | Aliyun Bailian / DashScope (OpenAI-compatible HTTP + Qwen-Omni realtime), deterministic mock fallback |
| Object storage | Aliyun OSS, with local storage fallback |
| Tooling | pnpm, Docker Compose, GitHub Actions |

## Project Structure

```text
frontend/  # Next.js application
backend/   # FastAPI service, Alembic migrations, tests
infra/     # Docker Compose local infrastructure
docs/      # Project documentation (en / zh-CN)
scripts/   # Local verification helpers
```

## Quick Start

Prerequisites: Node.js 22, pnpm 10, Python 3.12, Docker Compose v2. See [docs/development.md](docs/development.md) for the full environment contract and troubleshooting.

### 1. Configure environment

```bash
cp .env.example .env
```

`.env.example` is the environment-variable contract. Keep real secrets — database passwords, `DASHSCOPE_API_KEY`, OSS keys — in local environment variables only; never commit them.

### 2. Install dependencies

```bash
pnpm install
python -m pip install -r backend/requirements.txt -r backend/requirements-dev.txt
```

### 3. Start PostgreSQL and Redis

```bash
docker compose -f infra/docker-compose.yml up postgres redis
```

### 4. Apply database migrations

```bash
python -m alembic -c backend/alembic.ini upgrade head
```

The schema is owned by reviewed Alembic revisions. For local convenience the app also applies migrations on startup while `AUTO_MIGRATE=true` (the default); in production set `AUTO_MIGRATE=false` and run `alembic upgrade head` as an explicit deploy step.

### 5. Run backend and frontend

```bash
# macOS / Linux
uvicorn backend.app.main:app --reload --host 0.0.0.0 --port 8000

# Windows: run from the repo root, without --reload
python -m uvicorn backend.app.main:app --host 0.0.0.0 --port 8000
```

```bash
pnpm --dir frontend dev
```

Backend: `http://127.0.0.1:8000` (health check at `/health`) · Frontend: `http://127.0.0.1:3000`

On Windows the entry point auto-selects the asyncio selector event loop policy required by async psycopg; see [docs/development.md](docs/development.md#run-the-backend) for why the launch command differs.

### Run everything with Docker Compose

```bash
docker compose -f infra/docker-compose.yml up --build
```

### Demo accounts

| Role | Email | Password |
| --- | --- | --- |
| Learner | `demo@example.com` | `DemoPassword123!` |
| Admin | `admin@example.com` | `AdminPassword123!` |

## Testing and Verification

Run the full quality gate (frontend format/typecheck/lint/test/build, backend ruff/black/mypy/pytest):

```bash
pnpm test
```

Backend pytest requires the `fluentpal_test` PostgreSQL database, created automatically on first Docker volume initialization. If you reuse an older volume, create it once:

```bash
docker compose -f infra/docker-compose.yml exec postgres createdb -U fluentpal fluentpal_test
```

Browser E2E smoke tests run on Playwright with deterministic browser-level API fixtures, so they need no live database, AI provider, or microphone:

```bash
pnpm exec playwright install chromium   # once, if Chromium is missing
pnpm e2e -- core-learning
pnpm e2e -- auth-admin-i18n
```

If the bundled browser download is unavailable, set `E2E_BROWSER_CHANNEL=chrome` to use system Chrome instead.

To verify the external Bailian and OSS providers (reads secrets from environment variables only; never prints key values):

```bash
python scripts/verify_external.py --target all
```

See [docs/verification.md](docs/verification.md) for quality gates, coverage thresholds, and the test taxonomy.

## Documentation

| Document | Purpose |
| --- | --- |
| [docs/development.md](docs/development.md) | Development guide: required versions, env vars, ports, troubleshooting |
| [docs/verification.md](docs/verification.md) | Quality gates, coverage thresholds, E2E strategy |
| [docs/api-design.md](docs/api-design.md) | V1 API design |
| [docs/en/](docs/en/) · [docs/zh-CN/](docs/zh-CN/) | System architecture, feature list, ER/flow/sequence/use-case diagrams |
| [docs/delivery-evidence.md](docs/delivery-evidence.md) | Issue/PR delivery evidence log |
| [docs/72-hour-v1-development-plan.md](docs/72-hour-v1-development-plan.md) | V1 development plan |

## Dependencies and Originality

Every PR that adds or uses a third-party library, framework, SDK, or service integration must update this section with the dependency name and purpose, its layer (frontend, backend, AI, database, storage, CI, or development tooling), and which part of the submitted work is original implementation.

### Third-party dependencies

- **Frontend runtime**: Next.js, React, Tailwind CSS, lucide-react, TanStack Query, Zustand, React Hook Form, Zod, Recharts.
- **Frontend tooling**: TypeScript, ESLint, Prettier, Vitest, Testing Library, @vitest/coverage-v8 (local coverage reports), Playwright (browser E2E smoke tests).
- **Backend runtime**: FastAPI, Uvicorn, Pydantic Settings, SQLAlchemy 2 Async, Alembic, psycopg, aiosqlite, Redis client, PyJWT, passlib, httpx, websockets, structlog.
- **Backend tooling**: pytest, pytest-cov (local coverage reports), ruff, black, mypy.
- **Infrastructure**: PostgreSQL, Redis, Docker Compose.

### Service integrations

- **AI (Aliyun Bailian / DashScope)**: accessed through backend-only environment variables and an OpenAI-compatible HTTP client, with a deterministic mock fallback for tests and demos. Pronunciation assessment (`POST /api/v1/pronunciation/assess`) sends an owned recording (`audio_asset_id`) to the Bailian speech model and persists the provider score; without a key it falls back to the deterministic text heuristic. A submitted `audio_asset_id` must belong to the submitted `session_id`, otherwise the request is rejected with HTTP 400.
- **Realtime relay**: realtime spoken practice uses a backend-owned, long-lived Qwen-Omni realtime relay over the existing `websockets` client; no new third-party dependency.
- **Realtime browser audio**: continuous microphone capture uses the native browser AudioWorklet API (`frontend/public/worklets/pcm-capture-worklet.js`) and a native Web Audio playback queue; both are platform APIs and add no package dependency.
- **Object storage (Aliyun OSS)**: a `StorageService` abstraction with local fallback, recording upload APIs, signed playback URLs, and OSS environment variables in `.env.example`.
- **Async report jobs**: session report generation is queued on the existing Redis client (no new dependency) and processed by an optional `report-worker` Docker Compose service running `python -m backend.app.services.report_jobs`; without a worker the job runs in-process as a local fallback.
- **Cookie sessions**: the cookie-session migration reuses the existing PyJWT and passlib libraries plus the Python standard library (`secrets`, `hashlib`) for opaque refresh tokens, and the browser's `fetch` `credentials: "include"` behavior on the frontend; no new dependency.

### Original implementation

- **Backend**: the FastAPI async API surface, SQLAlchemy 2 Async V1 schema access, HttpOnly cookie session authentication with server-side refresh-token rotation and logout invalidation, WebSocket practice gateway, recording asset flow, rate limiter, audit logging, scoring heuristics, mock/fallback Bailian client, and the Redis-backed asynchronous session-report job pipeline with pending/failed report states and idempotent retries.
- **Realtime audio**: the long-lived realtime audio relay and deterministic fallback session, the browser AudioWorklet PCM capture path and Web Audio playback queue, and reconnect/barge-in handling.
- **Frontend**: the Next.js user routes and admin routes.
- **Testing and CI**: the Playwright core-learner and auth/admin/i18n smoke harnesses with deterministic API fixtures, the test suites, CI, and project configuration.

## Contributing

See [AGENTS.md](AGENTS.md), [CONTRIBUTING.md](CONTRIBUTING.md), and the [PR template](.github/pull_request_template.md) before opening a PR. The project requires continuous PR and commit records throughout the development cycle; one-time final-day code imports are invalid.
