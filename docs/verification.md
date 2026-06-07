# FluentPal V1 Verification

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

Latest verified result from this backend CI split pass:

- Frontend Prettier check passed.
- Frontend typecheck passed.
- Frontend ESLint passed.
- Frontend Vitest passed: 9 test files, 24 tests.
- Frontend production build passed: 26 app routes generated.
- Backend ruff passed.
- Backend black check passed.
- Backend mypy passed: 46 source files.
- Backend pytest passed: 7 tests.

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
