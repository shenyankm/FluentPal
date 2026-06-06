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
| Runnable V1 full-stack scaffold (Next.js learner + admin pages, FastAPI APIs, realtime WebSocket, seed data) | n/a | #1 | `45dabec` | Verified: root `pnpm test` gates (frontend format/typecheck/lint/test/build, backend ruff/black/mypy/pytest) per `docs/verification.md` | Full automated browser e2e still open (#18); live provider flows since verified (#9, #10) |
| Provider model defaults aligned in env example | #5 | #6 | `e633d86` | Verified: backend pytest isolated from locally configured real provider keys | Live Bailian calls since verified 2026-06-06 (see #69, #71 comments); delivering PRs #46/#44/#71 not yet merged |
| Unused environment placeholders pruned | #7 | #8 | `2b069d1` | Verified: `.env.example` reduced to actively consumed variables; static gates | None material; env contract is documentation-only |
| Admin model settings editor matches backend contract | #15 | #19 | `1c6ab53` | Verified: frontend typecheck/lint/test/build on the settings route | Admin settings not exercised against a live admin session in a browser |
| Bilingual i18n language switching (`en-US`, `zh-CN`) | #25 | #26 | `c0c7180` | Verified: frontend typecheck/lint/test/build; locale persistence covered by component tests | `task_completion` localization fixed by #61; zh-CN SSR hydration mismatch open (#74) |
| Configurable practice setup form on `/practice/new` | #13 | #43 | `0c2ccad` | Verified: frontend gates on the practice setup route | Select labels render raw values (#53); not exercised end-to-end in a browser (#18) |
| Production-grade DB schema via Alembic migrations | #16 | #48 | `d510079` | Verified: backend runtime CI runs `alembic upgrade head` then pytest against `postgres:16-alpine` | Empty-DB `AUTO_MIGRATE=false` crash fixed by #67; pre-Alembic adoption crash open (#73); production runbook not validated |
| Auth forms submit from visible buttons | #27 | #35 | `64022a4` | Verified: `pnpm --dir frontend test -- AuthForm`, typecheck, lint, build | UI submit regression (#49) since closed by #62 (submit button-type guard) |
| Windows backend startup under selector event loop | #28 | #36 | `f8bc5b0` | Verified: uvicorn shim import and backend static gates | Local Windows + Docker PostgreSQL run still reported failing (#58); needs live host verification |
| Admin workspace access gated by role | #29 | #37 | `e17ac55` | Verified: frontend gates; backend `require_admin` unchanged | Closed: post-logout rendering fixed by #60 |
| Scenario detail pages | #14, #57 | #42 | `e6edf46` | Verified: frontend typecheck/lint/test/build on the scenario route | Both #14 and #57 (Base UI nativeButton error) closed by this PR |
| Redirect to login on expired session (post-logout render) | #56 | #60 | `5166af3` | Verified: frontend gates on the auth/session redirect path | Closes #56; not re-confirmed via a live browser session |
| Localize report dimension `task_completion` | #55 | #61 | `6206f52` | Verified: frontend gates; localized strings covered by component tests | Closes #55 |
| Guard auth submit button type (UI submit) | #49 | #62 | `dbd2b27` | Verified: `pnpm --dir frontend test -- AuthForm`, typecheck, lint, build | Closes #49 (browser re-verification of #35) |
| Fractional pronunciation metric display | #52 | #64 | `103af0c` | Verified: frontend gates; metric formatting covered by tests | Closes #52 |
| Fail fast when DB schema missing at startup (`AUTO_MIGRATE=false`) | #54 | #67 | `037c353` | Verified: backend runtime CI (migrations + pytest on PostgreSQL) | Closes #54; production migration runbook still not validated end-to-end |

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
| Assert single fallback warning on realtime provider open failure | #50 | #69 | `6a88160` | Verified: backend ruff/black/mypy/pytest (14 passed); test-only regression hardening on the realtime fallback path | Implementation that resolves #50 lands via PR #46 (open); #69 only hardens the test |

## Not Delivered / Closed Without Merge

| Concern | Issue(s) | PR(s) | Status | Notes |
| --- | --- | --- | --- | --- |
| Persist fallback text turns in session reports | #30 (CLOSED) | #38 (CLOSED, not merged) | Not delivered | PR #38 was closed without merging; issue #30 is closed. Re-open or refile if fallback-turn persistence is still required. |

## Open Follow-Ups

Snapshot as of 2026-06-06. Currently open issues capturing known gaps, each
mapped to its open PR (if any). "Open PR" is in review; "Awaiting work" has no
PR yet. Stacked PRs note their base branch, since GitHub only closes the issue
when the chain merges into `main`.

| Issue | Title | Status |
| --- | --- | --- |
| #9 | Complete realtime audio relay and playback | Open PR #46 (base `main`); fallback live-verified 2026-06-06 (see #69 comment) |
| #10 | Add production-grade pronunciation assessment | Open PR #44 (base `main`); ASR live-verified 2026-06-06 (see #71 comment) |
| #11 | Move session report generation to async analysis jobs | Open PR #47 (base `main`) |
| #12 | Migrate authentication to HttpOnly cookie sessions | Open PR #45 (base `main`) |
| #17 | Connect dashboard and app shell to live user data | Open PR #72 (base `main`) |
| #18 | Add browser end-to-end coverage for the core learning flow | Awaiting work; browser-smoke gap |
| #21 | Add adaptive learning recommendations from practice evidence | Awaiting work |
| #22 | Score practice reports against scenario rubrics | Awaiting work |
| #23 | Expand frontend integration coverage for critical UI states | Open PR #70 (base `main`) |
| #24 | Add delivery evidence log for reviewer traceability | Open PR #68 (this PR; base `main`) |
| #50 | Invalid provider key breaks realtime practice instead of falling back | Open PR #46 (base `main`); live-verified 2026-06-06 (see #69, #71 comments) |
| #51 | Speech assessment provider call always returns 404 and falls back silently | Open PR #71 (stacked on `kaelenx/issue-10-pronunciation-assessment`); live-verified 2026-06-06 (see #71 comment) |
| #53 | Practice setup selects show raw values instead of labels | Open PR #66 (base `main`) |
| #58 | Backend cannot run locally on Windows against PostgreSQL | Open PR #65 (base `main`); live-host gap on top of #36 |
| #73 | Startup migration crashes on databases initialized before Alembic adoption | Open PR #79 (base `main`) |
| #74 | SSR hydration mismatch when UI language is zh-CN | Open PR #82 (base `main`) |
| #75 | Live correction and report calls lack a JSON contract and persist empty results | Open PR #81 (base `main`) |
| #76 | Practice room shows no feedback when session end fails server-side | Open PR #84 (base `main`) |
| #77 | Missing favicon logs a 404 console error on every page | Open PR #80 (base `main`) |
| #78 | Pronunciation assess crashes with unhandled error on failing API responses | Open PR #83 (base `main`) |

## Known Categories Not Yet Verified Live

Status of categories that require a live environment, separate from the static
CI gates:

- **Live provider checks** (Bailian/DashScope realtime and ASR): live
  verification HAS now been performed on 2026-06-06 against a real
  `DASHSCOPE_API_KEY` on local Windows + Docker PostgreSQL 16. Realtime
  invalid-key fallback (#9, #50) is recorded in the PR #69 comment (4 turns, no
  reconnect loop, exactly one fallback warning); pronunciation ASR (#10, #51) is
  recorded in the PR #71 comment (`source: provider`, `qwen3-asr-flash`,
  transcript match, silence yields consistent low metrics). These remain open
  only because the delivering PRs (#46, #44, #71) have not yet merged to `main`.
- **Browser end-to-end / smoke** of the full learning flow: not yet automated;
  tracked by #18. Targeted browser repros for specific fixes have been recorded
  in their PR comments (see #69, #71).
- **Frontend integration coverage** of critical UI states: in review under
  #23 (open PR #70).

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
