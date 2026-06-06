# Security Policy

## Supported Versions

FluentPal has not published a stable release or versioned tag yet.

Security fixes currently target the `main` branch. After the project starts
publishing releases, this section will be updated with the supported release
versions and any end-of-support notes.

## Reporting Security Vulnerabilities

Please do not open a public GitHub issue that includes security-sensitive
details.

Preferred reporting path: use GitHub Private Vulnerability Reporting if this
repository's Security and quality page shows a "Report a vulnerability" option:
https://github.com/shenyankm/FluentPal/security/advisories/new

If GitHub does not offer that private report form, open only a non-sensitive
public issue titled "Security contact request" and ask the maintainers to enable
or provide a private reporting channel. Do not include exploit details, secrets,
tokens, logs with credentials, or affected user data in that public request.

Security-sensitive reports include leaked secrets, authentication bypasses,
authorization failures, sensitive data exposure, remote code execution,
dependency vulnerabilities with exploitable impact, or other issues that should
not be disclosed publicly before triage.

For ordinary bugs and feature requests, use the GitHub issue templates.

## What to Include

When using a private reporting channel, include enough information for maintainers
to assess and reproduce the issue:

- The vulnerability type and affected feature, API, workflow, or dependency.
- The affected branch, commit, version, or environment, if known.
- Reproduction steps, proof of impact, and expected versus actual behavior.
- Whether any secrets, credentials, tokens, personal data, or user data may have
  been exposed.
- Any known mitigations or temporary workarounds.

Do not include live secrets, reusable tokens, personal data, or complete exploit
chains in a public issue, pull request, discussion, or commit message.

## Response Expectations

Maintainers aim to acknowledge private security reports within 3 business days
and provide an initial assessment within 7 business days.

High-severity reports may require private coordination while a fix, advisory, or
mitigation is prepared. Timelines can vary based on reproducibility, impact, and
maintainer availability.

## Coordinated Disclosure

Please do not publicly disclose vulnerability details until maintainers have
confirmed the impact and either released a fix, published an advisory, or
determined that the report does not affect the project.

After triage, maintainers may publish a GitHub security advisory, release notes,
or another public summary that credits reporters when appropriate and permitted.
