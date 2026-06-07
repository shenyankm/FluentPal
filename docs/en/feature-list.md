# FluentPal Feature List

| Document Property | Value |
| --- | --- |
| Project | FluentPal - AI English speaking practice app |
| Code Baseline | origin/main @ `555839d` (2026-06-07) |
| Purpose | Feature inventory, manual test scoping, and acceptance reference |
| Related Documents | [API design](../api-design.md), [system architecture](system-architecture.md), [flow diagram](flow-diagram.md) |

## Numbering And Status

- Feature IDs use `FP-<module code>-<two digits>`.
- Status values: Complete, Conditional, Partial, Planned.
- Conditional means the application path is implemented but depends on external credentials, network stability, provider behavior, or test environment setup.

## 1. Authentication And Account (AUTH)

| ID | Feature | Description | Frontend Entry | Backend Contract | Status |
| --- | --- | --- | --- | --- | --- |
| FP-AUTH-01 | Registration | Register with email, password, and display name; create profile and settings automatically | `/auth/register` | `POST /auth/register` | Complete |
| FP-AUTH-02 | Login | Authenticate with email/password, set HttpOnly access/refresh cookies, and echo an access token for programmatic clients | `/auth/login` | `POST /auth/login` | Complete |
| FP-AUTH-03 | Session refresh | Rotate the session through an HttpOnly refresh cookie and server-side `refresh_sessions` storage | Automatic client path | `POST /auth/refresh` | Complete |
| FP-AUTH-04 | Logout | Revoke the active refresh session and clear session cookies | Navigation | `POST /auth/logout` | Complete |
| FP-AUTH-05 | Current user | Return the signed-in user's profile | Global | `GET /me` | Complete |
| FP-AUTH-06 | Roles and guards | Separate learner/admin roles with the AdminGuard route guard | `/admin/*` | `require_admin` dependency | Complete |

Note: issue #12 is closed. The browser authentication path uses HttpOnly cookie sessions and keeps a compatible access token for programmatic clients.

## 2. Onboarding And Profile (USER)

| ID | Feature | Description | Frontend Entry | Backend Contract | Status |
| --- | --- | --- | --- | --- | --- |
| FP-USER-01 | Onboarding | Step-by-step setup for target level, learning goals, and daily minutes | `/onboarding` | `PATCH /me/profile` | Complete |
| FP-USER-02 | Profile editing | Native language, target level, industry, accent preference, and related fields | `/profile` | `PATCH /me/profile` | Complete |
| FP-USER-03 | Preferences | Audio saving, correction mode, AI voice, and UI language | `/settings` | `PATCH /me/settings` | Complete |
| FP-USER-04 | Learning dashboard | Stats, learning path, daily tasks, and quick navigation | `/dashboard` | `GET /me`, `GET /history`, `GET /learning-path`, `GET /daily-tasks` | Complete |

## 3. Scenario Content (SCEN)

| ID | Feature | Description | Frontend Entry | Backend Contract | Status |
| --- | --- | --- | --- | --- | --- |
| FP-SCEN-01 | Scenario categories | Category listing and filtering | `/scenarios` | `GET /scenario-categories` | Complete |
| FP-SCEN-02 | Scenario list | Active scenario list with pagination, category filters, and level filters | `/scenarios` | `GET /scenarios` | Complete |
| FP-SCEN-03 | Scenario detail | AI role, learner role, goals, level, and opening prompt | `/scenarios/[id]` | `GET /scenarios/{id}` | Complete |
| FP-SCEN-04 | Scenario phrases | Common phrases, translations, usage notes, and tags | Scenario detail page | `GET /scenarios/{id}/phrases` | Complete |
| FP-SCEN-05 | Scoring rubric | Scenario rubric and dimensions | Scenario detail page | `GET /scenarios/{id}/rubric` | Complete |

Note: seed data includes 3 active scenarios and 4 categories. Admin users can expand the catalog.

## 4. Practice Session (PRAC)

| ID | Feature | Description | Frontend Entry | Backend Contract | Status |
| --- | --- | --- | --- | --- | --- |
| FP-PRAC-01 | Practice setup | Scenario, duration, correction mode, AI voice, roles, and learning goals | `/practice/new` | `POST /practice/sessions` | Complete |
| FP-PRAC-02 | Realtime spoken dialogue | Browser microphone input goes through WebSocket to the backend, then returns text/audio from DashScope/Bailian or fallback | `/practice/[sessionId]` | `WS /ws/practice/{id}` | Conditional |
| FP-PRAC-03 | Realtime token | Backend issues a short-lived scoped realtime token without exposing provider secrets; WS can also use the HttpOnly session cookie | Internal | `POST /realtime/token` | Complete |
| FP-PRAC-04 | Correction cards | Generate after-turn grammar/expression corrections and push `correction.card` | Practice room | WS event `correction.card` | Conditional |
| FP-PRAC-05 | Barge-in | Learner can interrupt the current AI response | Practice room | WS event `barge_in` | Complete |
| FP-PRAC-06 | Provider fallback | Switch to deterministic fallback when the provider is unreachable, unconfigured, or fails mid-turn | Automatic | WS internal path | Complete |
| FP-PRAC-07 | Hint | Return a speaking hint during practice | Practice room | `POST .../hint` | Partial |
| FP-PRAC-08 | Regenerate reply | Regenerate the current AI reply | Practice room | `POST .../regenerate` | Partial |
| FP-PRAC-09 | End session | Mark the session ended and create or queue report analysis | Practice room | `PATCH .../end` or WS `end` | Complete |
| FP-PRAC-10 | Turns and transcripts | Conversation turns and transcript segments | Report/review pages | `GET .../turns`, `GET .../transcripts` | Complete |
| FP-PRAC-11 | Audio upload and playback | Upload audio assets and serve signed playback URLs through OSS or local fallback | Practice/history | `POST/GET .../audio-assets` | Complete |

Note: FP-PRAC-02 and FP-PRAC-04 require a valid `DASHSCOPE_API_KEY` and stable provider connectivity for live AI audio. The fallback path supports local demos and tests. FP-PRAC-07 and FP-PRAC-08 still return fixed placeholder content.

## 5. Practice Report (REPT)

| ID | Feature | Description | Frontend Entry | Backend Contract | Status |
| --- | --- | --- | --- | --- | --- |
| FP-REPT-01 | Report generation | Overall score, CEFR estimate, dimension scores, strengths, weaknesses, and recommendations | `/practice/[id]/report` | `GET .../report` | Complete |
| FP-REPT-02 | Report fallback | Keep the flow working through mock/fallback behavior when no provider is configured | Automatic | Same endpoint | Complete |
| FP-REPT-03 | Async report jobs | Create pending reports after session end, process them through Redis and `report-worker`, and expose ready/failed results; fall back locally when no worker is configured | Practice end/report page | `PATCH .../end`, `GET .../report` | Complete |

Note: issue #11 is closed. Reports now support pending/ready/failed states and idempotent retries. Rubric-weighted scoring remains planned in issue #22.

## 6. Learning Center (LEARN)

| ID | Feature | Description | Frontend Entry | Backend Contract | Status |
| --- | --- | --- | --- | --- | --- |
| FP-LEARN-01 | Practice history | Session list with report links | `/history` | `GET /history` | Complete |
| FP-LEARN-02 | Mistake notebook | Correction collection, status changes, and next review dates | `/mistakes` | `GET/PATCH /mistakes` | Complete |
| FP-LEARN-03 | Vocabulary notebook | Saved phrases and mastery management | `/vocabulary` | `GET/POST/PATCH /vocabulary` | Complete |
| FP-LEARN-04 | Pronunciation assessment | Text heuristic fallback plus optional audio asset/provider-backed assessment, persisted in `pronunciation_assessments` | `/pronunciation` | `POST /pronunciation/assess` | Conditional |
| FP-LEARN-05 | Learning path | Learning plans, review tasks, and daily task aggregation | `/dashboard` | `GET /learning-path` | Complete |
| FP-LEARN-06 | Daily tasks | User daily task list | `/dashboard` | `GET /daily-tasks` | Complete |
| FP-LEARN-07 | User feedback | Session rating and comments | Practice end | `POST /feedback` | Complete |

Note: issue #10 is closed. Real audio assessment depends on provider capability; without credentials, deterministic text heuristic fallback remains available.

## 7. Internationalization (I18N)

| ID | Feature | Description | Frontend Entry | Backend Contract | Status |
| --- | --- | --- | --- | --- | --- |
| FP-I18N-01 | Chinese/English switch | zh-CN / en site-wide language switching with persisted preference | Settings/navigation | `PATCH /me/settings` | Complete |

## 8. Admin Console (ADMIN)

| ID | Feature | Description | Frontend Entry | Backend Contract | Status |
| --- | --- | --- | --- | --- | --- |
| FP-ADMIN-01 | Admin overview | Metrics cards and workbench navigation | `/admin` | `GET /admin/analytics` | Complete |
| FP-ADMIN-02 | Scenario management | Scenario CRUD and active/inactive controls | `/admin/scenarios` | `/admin/scenarios` CRUD | Complete |
| FP-ADMIN-03 | Prompt management | Prompt version CRUD | `/admin/prompts` | `/admin/prompts` CRUD | Complete |
| FP-ADMIN-04 | Phrase management | Scenario phrase CRUD | `/admin/phrases` | `/admin/phrases` CRUD | Complete |
| FP-ADMIN-05 | Rubric management | Rubric and dimension CRUD | `/admin/rubrics` | `/admin/rubrics` CRUD | Complete |
| FP-ADMIN-06 | User management | User list and status updates | `/admin/users` | `GET/PATCH /admin/users` | Complete |
| FP-ADMIN-07 | Session audit | Full practice session review | `/admin/sessions` | `GET /admin/sessions` | Complete |
| FP-ADMIN-08 | Model call logs | Provider call records with model, latency, and status | `/admin/model-logs` | `GET /admin/model-logs` | Complete |
| FP-ADMIN-09 | Analytics | User, session, and completion summaries | `/admin/analytics` | `GET /admin/analytics` | Complete |
| FP-ADMIN-10 | Model settings | Capability-to-model mapping management | `/admin/settings` | `GET/PATCH /admin/settings` | Complete |

Note: key user and admin operations are written to `audit_logs`.

## 9. Platform And Infrastructure (INFRA)

| ID | Feature | Description | Status |
| --- | --- | --- | --- |
| FP-INFRA-01 | Health check | `GET /health` liveness probe | Complete |
| FP-INFRA-02 | API rate limiting | Redis-backed counters, default 600 requests/minute, returns 429 when exceeded | Complete |
| FP-INFRA-03 | Database migrations | Alembic-versioned schema with optional `AUTO_MIGRATE` startup migration for local/dev | Complete |
| FP-INFRA-04 | Seed data | Demo learner, admin user, categories, scenarios, phrases, rubrics, model configs, learning path, and daily tasks | Complete |
| FP-INFRA-05 | Object storage | Aliyun OSS upload and signed playback with local `storage/` fallback | Complete |
| FP-INFRA-06 | Audit logs | Records key learner/admin operations | Complete |
| FP-INFRA-07 | Windows compatibility | Selector event loop policy, `python -m uvicorn` startup contract, and Proactor fast-fail guard | Complete |
| FP-INFRA-08 | CORS / JWT / Cookie configuration | Environment-driven `BACKEND_CORS_ORIGINS`, `JWT_SECRET`, and session cookie settings | Complete |
| FP-INFRA-09 | RAG knowledge tables | `knowledge_documents` and `knowledge_chunks` schema exists without user-facing business behavior | Partial |
| FP-INFRA-10 | CI quality gates | Split frontend format/typecheck/lint/test/build and backend lint/format/typecheck/runtime checks | Complete |

## 10. Planned / Open Work

| ID | Feature | Source | Status |
| --- | --- | --- | --- |
| FP-PLAN-01 | Browser E2E coverage for the core learning flow | issue #18 | Planned |
| FP-PLAN-02 | Adaptive learning recommendations from practice evidence | issue #21 | Planned |
| FP-PLAN-03 | Practice report scoring against scenario rubrics | issue #22 | Planned |

## Summary Counts

| Status | Count |
| --- | --- |
| Complete | 51 |
| Conditional | 3 |
| Partial | 3 |
| Planned | 3 |

Recommended manual test scope: the 57 complete, conditional, and partial items. Planned items are outside the current acceptance scope.
