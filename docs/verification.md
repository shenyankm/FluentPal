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
- Frontend Vitest passed: 31 test files, 138 tests.
- Frontend production build passed: 26 app routes generated.
- Backend ruff passed.
- Backend black check passed.
- Backend mypy passed: 61 source files.
- Backend pytest passed: 122 tests.
- Alembic has a single upgrade head, including the merge revision for the recommendation and rubric report feature migrations.
- Frontend coverage passed with 71.6% statements/lines, 83.79% branches, and 64.02% functions.
- Backend coverage passed with 79.74% total coverage against the 75% threshold.

## Current Coverage Quality Assessment

The current test suite is useful but not complete. Backend coverage is strongest around FastAPI integration paths: authentication, practice sessions, report generation, realtime fallback, pronunciation assessment, storage, audit logs, authorization, ownership guards, report jobs, recommendations, rubric scoring, and admin CRUD are exercised through `TestClient` against PostgreSQL-backed migrations. Frontend coverage is strongest around component and route-level behavior with mocked API seams: auth forms, dashboard, learner data pages, practice setup, practice room fallback, reports, scenario pages, pronunciation, i18n, admin guards, admin resources, hooks, and API helpers.

The main quality gaps are:

- Current Playwright smoke tests use deterministic browser-level API fixtures. They prove browser routing and user-visible flows, but they do not prove full FastAPI/PostgreSQL/Next.js cross-service startup.
- Realtime browser media behavior still needs deeper MediaRecorder/WebSocket coverage beyond the current smoke and unit tests.
- Coverage thresholds are intentionally conservative starting gates; raise them after the suite stabilizes around the remaining low-coverage UI wrappers and admin route shells.

## Completed Test Expansion

Fine-grained follow-up issues were used to keep the test expansion reviewable:

- #100 frontend shared hooks unit tests: complete.
- #101 learner history, vocabulary, mistakes, and profile page integration tests: complete.
- #102 auth and practice entry page tests: complete.
- #103 admin resource workbench integration tests: complete.
- #104 backend rate limiter unit tests: complete.
- #105 backend scoring helper unit tests: complete.
- #106 backend admin authorization negative-path tests: complete.
- #107 backend ownership guard negative-path tests: complete.
- #108 frontend and backend coverage tooling: complete.
- #109 CI coverage and E2E quality gates: complete.
- #110 testing verification documentation: complete.
- #111 Playwright core learning-flow smoke test: complete.
- #112 Playwright auth, admin, and i18n smoke tests: complete.

## Coverage Gates

Coverage tooling and CI enforcement are available through:

```bash
pnpm frontend:test:coverage
pnpm backend:test:coverage
```

Initial thresholds are conservative enough to pass the current suite while still blocking untested growth:

- Frontend: statements and lines at least 55%, branches at least 70%, functions at least 50%.
- Backend: total coverage at least 75%.

These are starting thresholds, not final goals. Raise them gradually after the remaining low-coverage wrappers and browser media paths are covered.

Generated reports must stay uncommitted:

- `frontend/coverage/`
- `backend/htmlcov/`
- `backend/coverage.xml`

## E2E Gate

Playwright is wired as a small, deterministic smoke suite rather than broad browser coverage:

- Core learner flow: login as the demo learner through the browser, reach the dashboard, create a practice session, enter the practice room, send a deterministic text turn, end the session, and reach the report page.
- Auth/admin/i18n flow: sign in as an admin, open the admin workbench, switch the settings UI to Simplified Chinese, and persist `ui_language: "zh-CN"`.

The CI E2E job:

- Uses `pnpm e2e`.
- Runs Chromium through the configured `E2E_BROWSER_CHANNEL`.
- Starts the Next.js frontend through Playwright `webServer`.
- Uses deterministic browser-level API fixtures instead of live Bailian, OSS, or microphone hardware.
- Keeps full cross-service browser startup as a future expansion path rather than a requirement for the current smoke gate.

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
