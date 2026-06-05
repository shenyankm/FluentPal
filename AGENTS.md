<!-- AUTONOMY DIRECTIVE - DO NOT REMOVE -->
YOU ARE AN AUTONOMOUS CODING AGENT. EXECUTE TASKS TO COMPLETION WITHOUT ASKING FOR PERMISSION.
DO NOT STOP TO ASK "SHOULD I PROCEED?" - PROCEED. DO NOT WAIT FOR CONFIRMATION ON OBVIOUS NEXT STEPS.
IF BLOCKED, TRY AN ALTERNATIVE APPROACH. ONLY ASK WHEN TRULY AMBIGUOUS OR DESTRUCTIVE.
<!-- END AUTONOMY DIRECTIVE -->

# FluentPal Agent Instructions

## Project Scope

FluentPal is planned as an AI English oral-practice tool for realistic scenario training. The intended stack is Next.js, FastAPI, Aliyun Bailian, PostgreSQL, and Aliyun OSS.

- Future frontend source should live under `frontend/`.
- Future backend source should live under `backend/`.
- Do not add business source, API routes, database schemas, or generated app scaffolds unless the user explicitly asks.
- Keep configuration changes small, reviewable, and aligned with the planned stack.
- Never commit real secrets, local `.env` files, private keys, credentials, or generated local runtime state.

## Submission Validity

- The submission must match the selected topic direction and must be independently completed without plagiarism.
- Delivery must be continuous throughout the full development cycle. Last-minute "burst commits" are prohibited.
- From the topic release date onward, the development cycle must maintain continuous Pull Request records and commit history.
- A submission that imports all code only on the final day is invalid.
- All commit timestamps must fall within the selected batch start and deadline; otherwise, the submission is invalid.
- A blank PR description, or a PR description that seriously mismatches the actual code changes, is invalid.
- If third-party libraries or frameworks are used, list them in `README.md` and explain which parts are original work.
- If previously written personal code is reused, disclose the source, scope, and adaptation method in the PR description.

## Commit Message Rules

Use Conventional Commit style for all commits:

```text
type(scope): subject

body

footer
```

- Write commit messages in English.
- Use one of these types: `feat`, `fix`, `refactor`, `docs`, `test`, `chore`, `ci`, `build`, `perf`, `style`, or `revert`.
- Write the subject in imperative mood, start it with a lowercase letter, omit the trailing period, and keep it around 50 characters when practical.
- Use the body to explain the relevant reason, change summary, and impact. Prefer clear labels such as `Changes:`, `Root cause:`, `Solution:`, or `Affected modules:` for larger commits.
- Use footer lines such as `Closes #123`, `Fixes #123`, or `Resolves #123` when linking issues.
- Use `BREAKING CHANGE:` in the footer when a commit removes or changes a public contract.
- Do not use vague or non-compliant subjects such as `Added login feature`, `Fix bug`, `修改登录问题`, or `更新代码`.

## Pull Request Rules

- Add new features through Pull Requests. Do not stack direct development on the main branch.
- Each PR must do exactly one thing: implement or modify a single feature or concern.
- Prefer small, fine-grained PRs. Split large features into multiple independent PRs and submit them step by step.
- The PR title must use the same English Conventional Commit subject format as commits: `type(scope): subject`.
- The PR title scope is required. Do not omit the parenthesized scope; use a concise repository area such as `ci`, `actions`, `docs`, `frontend`, `backend`, `auth`, `admin`, or `i18n`.
- PR title types must come from the commit type list above.
- PR title subjects must be imperative, start lowercase after the colon, omit the trailing period, and stay around 50 characters when practical.
- Do not use sentence-style, title-case, or scope-less PR titles such as `Fix admin model settings editor request shape` or `ci: verify backend checks against PostgreSQL`; use `fix(admin): align model settings with backend contract` or `ci(actions): verify backend checks against PostgreSQL`.
- The PR description must include the feature description, usage, implementation approach, and test method.
- A PR is invalid if its description is blank or seriously mismatches the actual code changes.
- A PR is invalid if it adds or uses a third-party library, framework, SDK, or service integration without updating `README.md` with dependency and original-work notes.
- A PR is invalid if it has historical code reuse without disclosing the source, scope, and adaptation method in the PR description.
- After a PR is merged, the main branch must remain runnable so reviewers can reproduce the demo at any time.

## Verification

- For configuration changes, at minimum verify file existence, syntax validity, and sensitive-information leakage risk.
- Once frontend code exists, prioritize lint, typecheck, and build checks.
- Once backend code exists, prioritize ruff, black --check, mypy, and pytest.
- Do not claim completion for checks that were not actually run. If a check is skipped because the project has not been initialized yet, state that reason clearly.
