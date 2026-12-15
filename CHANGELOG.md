# Changelog

## 2.0.0 - 2026-12-15

Complete rewrite as an installable pytest plugin.

### Added
- Structured failure collection (error, traceback, page URL, screenshot, console errors, failed requests, environment, commit).
- Stable fingerprints: the same bug has the same ID across runs; occurrences are counted.
- Markdown bug report per failure with steps to reproduce, root cause and suggested fix; summary and HTML dashboard.
- Offline classifier (works with no API key) plus optional AI diagnosis (Gemini) with retries and timeout.
- Flaky-test detection from run history.
- Sharing: Slack/Discord/Teams-style webhook, GitHub issues (deduplicated, comments on repeats), GitHub job summary.
- `aitf` CLI: `list`, `show`, `summary`, `build`, `share`, `clean`.
- Secret redaction, HTML escaping, https-only network calls.
- Unit tests, CI, MIT license, contribution docs.

### Fixed (from v1)
- `cli.py` called an undefined function; reports were never written to disk.
- Invalid model name `gemini-3.8-flash`; key mismatches between analyzer, reporter and notifier.
- Reports were rendered into HTML without escaping.
- Duplicate nested copy of the project and committed `.pyc` files removed.
