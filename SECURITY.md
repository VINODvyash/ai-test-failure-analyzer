# Security policy

Please report vulnerabilities privately through GitHub: **Security -> Report a vulnerability** on this repository. Do not open a public issue for security problems.

## What the tool does with your data

- Failure text is passed through `redact()` (API keys, bearer tokens, `?token=` query values, emails) before it is saved, shared or sent to an AI provider. Redaction is pattern-based: review reports before publishing them.
- Nothing leaves your machine unless you opt in with `--aitf-ai` or `--aitf-share`.
- Webhooks and GitHub calls accept `https://` URLs only.
- Tokens are read from environment variables (`GEMINI_API_KEY`, `GITHUB_TOKEN`, `AITF_WEBHOOK_URL`) and never written to disk.
