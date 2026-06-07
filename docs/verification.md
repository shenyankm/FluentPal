# FluentPal V1 Verification And Test Coverage Plan

Last reviewed: 2026-06-07.

## Automated Gates

Current root quality gate:

```bash
pnpm test
```

It runs:

- `pnpm --dir frontend format:check`
- `pnpm --dir frontend typecheck`
- `pnpm --dir frontend lint`
- `pnpm --dir frontend test`
- `pnpm --dir frontend build`
- `ruff check backend`
- `black --check backend`
- `mypy backend --config-file backend/pyproject.toml`
- `python -m pytest backend/app/tests`

Backend pytest requires PostgreSQL. By default it uses `postgresql+psycopg://fluentpal:fluentpal@localhost:5432/fluentpal_test`; start Docker PostgreSQL with `docker compose -f infra/docker-compose.yml up postgres` or point `DATABASE_URL` at another local PostgreSQL test database.

Latest verified result from the current `main` baseline:

- Frontend Prettier check passed.
- Frontend typecheck passed.
- Frontend ESLint passed.
- Frontend Vitest passed: 20 test files, 95 tests.
- Frontend production build passed: 26 app routes generated.
- Backend ruff passed.
- Backend black check passed.
- Backend mypy passed: 61 source files.
- Backend pytest passed: 10 test files, 73 tests.

## Current Coverage Quality Assessment

The current test suite is useful but not yet complete. Backend coverage is strongest around FastAPI integration paths: authentication, practice sessions, report generation, realtime fallback, pronunciation assessment, storage, audit logs, and admin CRUD are exercised through `TestClient` against PostgreSQL-backed migrations. Frontend coverage is strongest around component and route-level behavior with mocked API seams: auth forms, dashboard, practice setup, practice room fallback, reports, scenario pages, i18n, admin guards, and API helpers.

The main quality gaps are:

- No browser E2E gate is currently wired into CI, so real routing, cookies, browser APIs, and cross-service startup are still not automatically proven.
- Existing CI checks test pass/fail status but do not enforce coverage thresholds on `main`.
- Several learner/admin pages still need page-level tests in pending test-expansion PRs.
- Backend authorization coverage needs more negative-path tests for admin-only access and ownership guards.
- Realtime browser media behavior still needs fake WebSocket/MediaRecorder component coverage plus Playwright smoke coverage.

## Active Test Expansion

Fine-grained follow-up issues track independent testing concerns so each PR stays reviewable:

- #100 frontend shared hooks unit tests.
- #101 learner history, vocabulary, mistakes, and profile page integration tests.
- #102 auth and practice entry page tests.
- #103 admin resource workbench integration tests.
- #104 backend rate limiter unit tests.
- #105 backend scoring helper unit tests.
- #106 backend admin authorization negative-path tests.
- #107 backend ownership guard negative-path tests.
- #108 frontend and backend coverage tooling.
- #109 CI coverage and E2E quality gates.
- #110 testing verification documentation.
- #111 Playwright core learning-flow smoke test.
- #112 Playwright auth, admin, and i18n smoke tests.

## Coverage Gate Plan

Coverage tooling is tracked separately from CI enforcement so the first coverage PR remains small. The intended commands are:

```bash
pnpm frontend:test:coverage
pnpm backend:test:coverage
```

Initial thresholds should be conservative enough to pass the current suite while still blocking untested growth:

- Frontend: statements and lines at least 55%, branches at least 70%, functions at least 50%.
- Backend: total coverage at least 75%.

These are starting thresholds, not final goals. Raise them after the learner-page, admin-resource, auth/practice, and ownership PRs merge and stabilize.

Generated reports must stay uncommitted:

- `frontend/coverage/`
- `backend/htmlcov/`
- `backend/coverage.xml`

## E2E Gate Plan

Playwright should start with a small, deterministic smoke suite rather than broad browser coverage:

- Core learner flow: login as seeded demo learner, load a live learner route, create a practice session from a seeded scenario, enter the practice room, and reach a stable post-session/report state when available.
- Auth/admin/i18n flow: verify unauthenticated redirects or auth entry behavior, admin access as seeded admin, and language switching persistence.

The CI E2E job should:

- Start PostgreSQL with the same test credentials used by backend runtime CI.
- Start the FastAPI backend with deterministic test settings and no required live provider keys.
- Start the Next.js frontend against the local backend.
- Run the smallest Chromium-only Playwright smoke set first.
- Upload Playwright artifacts on failure once the job is stable.

## Recommended Test Taxonomy

Use the following split when adding future tests:

- **Unit tests**: pure helpers and hooks such as scoring, rate limiting, request payload builders, translation helpers, and small UI utilities.
- **Integration tests**: FastAPI routes against PostgreSQL, frontend route/component behavior with mocked API seams, and authorization/ownership matrices.
- **E2E tests**: one or two critical browser journeys that prove real routing, cookies, service startup, and user-visible flows.

Do not use E2E tests to replace focused unit or integration tests. E2E coverage should stay small, stable, and user-flow oriented.

## Backend Test Coverage

`backend/app/tests/test_api.py` verifies:

- Login and token issuance.
- Scenario listing.
- Practice session creation.
- Session ending and report generation.
- History retrieval.
- Pronunciation assessment metrics.
- Vocabulary creation.
- Daily task retrieval.
- Admin analytics and settings.
- OpenAPI route exposure for representative V1 endpoints.
- Admin scenario, prompt, rubric, and phrase CRUD.
- Realtime token issuance without exposing provider keys.
- Session audio asset upload, signed URL lookup, and session asset listing.
- OSS configured branch behavior with a fake private bucket, object upload, and signed URL generation.
- SQLAlchemy 2 AsyncSession request handling and async seed/startup behavior.
- Windows SelectorEventLoopPolicy support for async psycopg.
- Redis-first/in-memory fallback rate limiting module type checks.
- Audit log writes for key user, practice, audio, feedback, pronunciation, and admin mutations.
- Authenticated WebSocket practice flow.
- WebSocket transcript, AI reply, correction card, and session-ended events.
- Model log visibility in admin.

## Runtime Smoke

Manual runtime smoke checklist:

- Backend: `http://127.0.0.1:8000`
- Frontend: `http://127.0.0.1:3000`

Expected smoke checks:

- `GET /health` returns `{"status":"ok","service":"fluentpal-backend"}`.
- Demo login returns a JWT.
- `GET /api/v1/scenarios` returns seeded scenarios.
- `GET /` returns a page containing `FluentPal`.
- `GET /pronunciation` returns a page containing `Pronunciation training`.

Additional runtime checks to run after starting the standard dev ports:

- `POST /api/v1/practice/sessions` creates a ready session.
- `POST /api/v1/realtime/token` returns a backend-scoped realtime token and does not expose a provider API key.
- `POST /api/v1/practice/sessions/{session_id}/audio-assets` returns a local signed playback URL.
- `GET /api/v1/practice/sessions/{session_id}/audio-assets` returns uploaded assets.
- Browser smoke reaches the practice room, mic button, report page, transcript section, and recordings section without failed API responses.
- Live Bailian HTTP verification can be run with `python scripts/verify_external.py --target bailian` after loading a local provider key.
- Live Bailian Realtime verification can be run with `python scripts/verify_external.py --target realtime` after loading a local provider key.
- Live OSS verification can be run with `python scripts/verify_external.py --target oss` after loading OSS endpoint, bucket, and access key variables.

## Secret Handling

The user-provided model key is not written to committed files. The backend reads model keys from local environment variables:

- `DASHSCOPE_API_KEY`

The repository scan found no committed `sk-...` key pattern.
