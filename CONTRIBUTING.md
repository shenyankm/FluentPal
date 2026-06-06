# Contributing

## Development Flow

- Add new functionality through PRs.
- Keep each PR focused on one feature, fix, or configuration change.
- Split large features into smaller PRs that can be reviewed and verified independently.
- Keep the main branch runnable after every merge.
- Do not commit real secrets, local `.env` files, private keys, local database data, uploads, logs, or runtime state.

## Commit Message Rules

Use this standard format:

```text
type(scope): subject

body

footer
```

Rules:

- Write commit messages in English.
- Use one of these types: `feat`, `fix`, `refactor`, `docs`, `test`, `chore`, `ci`, `build`, `perf`, `style`, or `revert`.
- Write the subject in imperative mood.
- Start the subject with a lowercase letter.
- Do not end the subject with a period.
- Keep the subject around 50 characters when practical.
- Use the body to explain why the change was made, what changed, and what modules or behavior are affected.
- Use labels such as `Changes:`, `Root cause:`, `Solution:`, and `Affected modules:` when they make the body easier to review.
- Use footer lines such as `Closes #123`, `Fixes #123`, or `Resolves #123` to link issues.
- Use `BREAKING CHANGE:` in the footer when the commit removes or changes a public contract.
- Do not use vague or non-compliant subjects such as `Added login feature`, `Fix bug`, `修改登录问题`, or `更新代码`.

Examples:

```text
feat(interview): add realtime voice interview

Implement realtime AI interview workflow.

Changes:
- add voice input
- add AI response generation
- add interview scoring
- add session recording

Closes #45
```

```text
fix(voice): resolve websocket reconnect issue

Root cause:
the client did not track connection state after
network interruption.

Solution:
add retry handling, connection state tracking, and
timeout cleanup.

Fixes #78
```

```text
fix(chat): address review feedback

Changes:
- remove duplicated logic
- improve error handling
- add missing test cases
- rename confusing variables
```

## Contest Validity

- Work must match the selected topic direction and be independently completed.
- Maintain continuous PR and commit records throughout the development cycle.
- Do not import all code in a single last-day submission.
- Ensure all commit timestamps fall within the selected batch start and deadline.
- If using third-party libraries or frameworks, document them in `README.md` and describe the original feature implementation.
- If reusing your own previous code, disclose the source and scope in the PR description.

## PR Requirements

Each PR must do exactly one thing: implement or modify a single feature or concern. Large features must be split into multiple independent PRs and submitted step by step.

PR titles must use the English Conventional Commit format with a required scope:

```text
type(scope): subject
```

- Use one of these types: `feat`, `fix`, `refactor`, `docs`, `test`, `chore`, `ci`, `build`, `perf`, `style`, or `revert`.
- Always include the parenthesized scope. Do not use scope-less titles such as `ci: verify backend checks against PostgreSQL`.
- Keep the subject imperative, lowercase after the colon, and without a trailing period.
- Good examples: `ci(actions): verify backend checks against PostgreSQL`, `fix(admin): align model settings with backend contract`.

Every PR must include:

- a title that follows `type(scope): subject`;
- feature description and usage;
- implementation approach;
- test or verification method;
- third-party dependency notes;
- historical code reuse notes, if any;
- confirmation that the PR is small and focused;
- an update to `docs/delivery-evidence.md` when the PR delivers or changes a tracked concern, or a note in the description explaining why it does not apply.

Invalid PR conditions:

- the PR description is blank or seriously mismatches the actual code changes;
- a third-party library, framework, SDK, or service integration is added or used without updating `README.md` with dependency and original-work notes;
- previously written personal code is reused without disclosing the source, scope, and adaptation method in the PR description;
- the merge would leave the main branch unrunnable or prevent reviewers from reproducing the demo.

## Verification

When the relevant source exists, run the smallest checks that prove the change:

- Frontend: lint, typecheck, build.
- Backend: ruff, black check, mypy, pytest.
- Documentation/configuration: syntax checks, link/path checks, and secret scans where practical.
