# FluentPal Delivery Evidence Log

This log maps each delivered V1 concern to the issue it addressed, the pull
request(s) and merge commit that delivered it, the verification that was run,
and the known gaps or risks that remain. A reviewer should be able to audit the
continuous delivery trail from this single document.

Scope: this is a lightweight traceability record. It does not duplicate the
full setup contract in `docs/development.md`, the gate definitions in
`docs/verification.md`, or the PR-template content in
`.github/pull_request_template.md`.

## How To Read This Log

- **Concern**: the user-facing feature, fix, or infrastructure change.
- **Issue(s)**: the tracking issue(s); `n/a` when work was direct.
- **PR(s)**: the merged pull request(s) that delivered the concern.
- **Merge commit**: the squash/merge commit on `main`.
- **Verification**: the checks recorded in the PR body or `docs/verification.md`.
- **Known gaps / risks**: residual risk and any follow-up issue.

### Verification confidence

- **Verified** means the listed commands were recorded as run in the PR body or
  in `docs/verification.md` (static gates: lint, typecheck, format, unit/build,
  pytest, Alembic migrations against CI PostgreSQL).
- **Not yet run** means the check requires a live provider key, a real OSS
  bucket, or a browser session and has not been executed in CI or recorded
  locally. These are tracked as open follow-up issues, not as passing checks.

## Delivered Concerns

| Concern | Issue(s) | PR(s) | Merge commit | Verification | Known gaps / risks |
| --- | --- | --- | --- | --- | --- |
| Runnable V1 full-stack scaffold (Next.js learner + admin pages, FastAPI APIs, realtime WebSocket, seed data) | n/a | #1 | `45dabec` | Verified: root `pnpm test` gates (frontend format/typecheck/lint/test/build, backend ruff/black/mypy/pytest) per `docs/verification.md` | Live provider and browser flows not exercised; tracked by #9, #10, #18 |
| Provider model defaults aligned in env example | #5 | #6 | `e633d86` | Verified: backend pytest isolated from locally configured real provider keys | Live Bailian calls not run; see #51, #50 |
| Unused environment placeholders pruned | #7 | #8 | `2b069d1` | Verified: `.env.example` reduced to actively consumed variables; static gates | None material; env contract is documentation-only |
| Admin model settings editor matches backend contract | #15 | #19 | `1c6ab53` | Verified: frontend typecheck/lint/test/build on the settings route | Admin settings not exercised against a live admin session in a browser |
| Bilingual i18n language switching (`en-US`, `zh-CN`) | #25 | #26 | `c0c7180` | Verified: frontend typecheck/lint/test/build; locale persistence covered by component tests | Some report dimensions still unlocalized (#55); no browser smoke of the switch |
| Configurable practice setup form on `/practice/new` | #13 | #43 | `0c2ccad` | Verified: frontend gates on the practice setup route | Select labels render raw values (#53); not exercised end-to-end in a browser (#18) |
| Production-grade DB schema via Alembic migrations | #16 | #48 | `d510079` | Verified: backend runtime CI runs `alembic upgrade head` then pytest against `postgres:16-alpine` | `AUTO_MIGRATE=false` on an empty DB crashes during seeding (#54); production migration runbook not validated |
| Auth forms submit from visible buttons | #27 | #35 | `64022a4` | Verified: `pnpm --dir frontend test -- AuthForm`, typecheck, lint, build | UI submit not confirmed via a real browser session (#49 filed; verify state) |
| Windows backend startup under selector event loop | #28 | #36 | `f8bc5b0` | Verified: uvicorn shim import and backend static gates | Local Windows + Docker PostgreSQL run still reported failing (#58); needs live host verification |
| Admin workspace access gated by role | #29 | #37 | `e17ac55` | Verified: frontend gates; backend `require_admin` unchanged | Authenticated pages reported still rendering after logout (#56) |

## Continuous Delivery And CI Hardening

These PRs harden process and CI rather than ship a single user feature; grouped
for brevity.

| Concern | Issue(s) | PR(s) | Merge commit | Verification | Known gaps / risks |
| --- | --- | --- | --- | --- | --- |
| Require conventional PR titles in agent rules | n/a | #20 | `606653c` | Verified: documentation-only; static review | None |
| Backend checks verified against PostgreSQL in CI | n/a | #31 | `5822a9b` | Verified: CI workflow runs backend checks against PostgreSQL | None |
| Require scoped PR titles in contributing guide | n/a | #32 | `0998e01` | Verified: documentation-only | None |
| Harden issue intake and security reporting | #39 | #40 | `e6691f5` | Verified: issue-template and docs change; static review | None |
| Document local setup contract | n/a | #41 | `7bf348a` | Verified: documentation-only | None |
| Split frontend quality gates into matrix checks | n/a | #59 | `036500f` | Verified: frontend format/lint/typecheck/test/build run as separate CI checks | None |
| Split backend quality gates (static vs runtime) | n/a | #63 | `8f9a7fa` | Verified: backend lint/format/typecheck static checks; runtime check runs migrations + pytest on PostgreSQL | None |

## Not Delivered / Closed Without Merge

| Concern | Issue(s) | PR(s) | Status | Notes |
| --- | --- | --- | --- | --- |
| Persist fallback text turns in session reports | #30 (CLOSED) | #38 (CLOSED, not merged) | Not delivered | PR #38 was closed without merging; issue #30 is closed. Re-open or refile if fallback-turn persistence is still required. |

## Open Follow-Ups

Currently open issues capturing known gaps. Status reflects whether an open PR
exists or work is still awaiting a contributor.

| Issue | Title | Status |
| --- | --- | --- |
| #9 | Complete realtime audio relay and playback | Awaiting work; live provider gap |
| #10 | Add production-grade pronunciation assessment | Awaiting work; live provider gap |
| #11 | Move session report generation to async analysis jobs | Awaiting work |
| #12 | Migrate authentication to HttpOnly cookie sessions | Awaiting work |
| #14 | Implement scenario detail pages | Awaiting work |
| #17 | Connect dashboard and app shell to live user data | Awaiting work |
| #18 | Add browser end-to-end coverage for the core learning flow | Awaiting work; browser-smoke gap |
| #21 | Add adaptive learning recommendations from practice evidence | Awaiting work |
| #22 | Score practice reports against scenario rubrics | Awaiting work |
| #23 | Expand frontend integration coverage for critical UI states | Awaiting work; frontend integration gap |
| #49 | Login and register forms cannot be submitted from the UI | Awaiting work; browser re-verification of #35 |
| #50 | Invalid provider key breaks realtime practice instead of falling back | Awaiting work; live provider gap |
| #51 | Speech assessment provider call always returns 404 and falls back silently | Awaiting work; live provider gap |
| #52 | Fractional pronunciation metrics display as 0 or 1 | Awaiting work |
| #53 | Practice setup selects show raw values instead of labels | Awaiting work |
| #54 | Startup with `AUTO_MIGRATE=false` on empty database crashes in seeding | Awaiting work; production-migration gap |
| #55 | Report dimension `task_completion` is not localized | Awaiting work |
| #56 | Authenticated pages still render after logout | Awaiting work |
| #57 | Scenario detail start button logs Base UI nativeButton error | Awaiting work; browser-smoke gap |
| #58 | Backend cannot run locally on Windows against PostgreSQL | Awaiting work; live-host gap on top of #36 |

## Known Categories Not Yet Verified Live

These categories are deliberately not claimed as passing. They require a live
environment and are tracked above:

- **Live provider checks** (Bailian/DashScope text and realtime): #9, #10, #50,
  #51. Run with `python scripts/verify_external.py --target bailian` /
  `--target realtime` after loading a local key.
- **Browser end-to-end / smoke** of the learning flow: #18, #49, #57.
- **Production migration** runbook (`AUTO_MIGRATE=false`): #54.
- **Frontend integration coverage** of critical UI states: #23.

## Updating This Log In Future PRs

When a feature, fix, or infrastructure PR delivers or changes a tracked concern,
update this log in the same PR:

- Add or update the relevant row with the issue, PR number, merge commit
  (or `pending` until merged), and the verification you actually ran.
- Distinguish **verified** static checks from **not yet run** live provider or
  browser checks. Do not mark a live check as passing unless it was executed.
- Move a closed gap out of **Open Follow-Ups** and record the delivering PR.
- If a PR does not touch any tracked concern (for example a typo fix), state in
  the PR description that the evidence log update is not applicable.
