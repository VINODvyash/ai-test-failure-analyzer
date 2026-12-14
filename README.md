# AI Test Failure Analyzer v2

[![CI](https://github.com/VINODvyash/ai-test-failure-analyzer/actions/workflows/ci.yml/badge.svg)](https://github.com/VINODvyash/ai-test-failure-analyzer/actions/workflows/ci.yml)
[![License: MIT](https://img.shields.io/badge/license-MIT-green.svg)](LICENSE)

A pytest plugin that turns every failing test (Playwright or plain pytest) into a **ready-to-file bug report** and shares it with your team. It works offline with built-in rules, and gets sharper if you switch on an AI provider.

```
pytest --aitf
```

## What you get after a failing run

| Output | Where |
| --- | --- |
| One Markdown bug report per unique failure (title, severity, steps to reproduce, expected vs actual, root cause, fix, console errors, failed requests, environment, traceback) | `aitf-results/bug-reports/<id>.md` |
| Summary table ranked by severity | `aitf-results/summary.md` |
| HTML dashboard | `aitf-results/dashboard.html` |
| Raw structured data | `aitf-results/failures/<id>.json` |
| Screenshots (Playwright) | `aitf-results/screenshots/` |

See a real one: [docs/sample-bug-report.md](docs/sample-bug-report.md).

## Features

- **Collects evidence**: error, traceback, page URL, screenshot, browser console errors, failed or 4xx/5xx network requests, duration, Python/OS, git commit and CI run link.
- **Deduplicates**: each bug gets a stable ID (fingerprint), so the same failure on the next run increments its counter instead of creating a duplicate.
- **Flaky detection**: keeps run history and flags tests that flip between pass and fail.
- **Works with no AI**: an offline classifier labels the category (assertion, locator, timeout, network, anti-bot, test-code error, environment error) and gives a fix hint.
- **Optional AI diagnosis** (`--aitf-ai=gemini`): better root cause and fix, with retries and a timeout; falls back to offline analysis if the call fails.
- **Shares each failure**: chat webhook (Slack, Discord, Teams/Mattermost style), GitHub issues (opens one per bug, comments on repeats), GitHub Actions job summary.
- **Safe by default**: secrets and emails are redacted before saving or sending, HTML output is escaped, only `https://` is allowed, nothing is sent unless you opt in.

## Install

```bash
pip install ai-test-failure-analyzer            # offline mode
pip install "ai-test-failure-analyzer[ai]"      # + Gemini support
# from source:
git clone https://github.com/VINODvyash/ai-test-failure-analyzer && cd ai-test-failure-analyzer && pip install -e ".[dev]"
```

## Use

```bash
pytest --aitf                                  # collect failures + write bug reports
pytest --aitf --aitf-ai=gemini                 # AI diagnosis (needs GEMINI_API_KEY)
pytest --aitf --aitf-share github-summary      # add to the Actions job summary
pytest --aitf --aitf-share github-issue        # open/update GitHub issues (GITHUB_TOKEN, GITHUB_REPOSITORY)
pytest --aitf --aitf-share webhook             # post to AITF_WEBHOOK_URL
```

You can also set `AITF=1` instead of passing `--aitf`.

### CLI

```bash
aitf list                 # failures, worst first
aitf show <id>            # print one bug report (id prefix is enough)
aitf summary              # summary markdown
aitf build                # rebuild reports and dashboard
aitf share webhook github-issue
aitf clean --yes
```

### Environment variables

| Variable | Purpose |
| --- | --- |
| `GEMINI_API_KEY` | enables `--aitf-ai=gemini` |
| `AITF_MODEL` | model name (default `gemini-2.5-flash`) |
| `AITF_WEBHOOK_URL` | Slack/Discord/Teams webhook for `webhook` sharing |
| `GITHUB_TOKEN`, `GITHUB_REPOSITORY` | for `github-issue` (token needs `issues: write`) |

### GitHub Actions

Copy [docs/github-actions-example.yml.txt](docs/github-actions-example.yml.txt) into your project's workflows.

## Try the demo

```bash
pip install -e . pytest-playwright && playwright install chromium
pytest examples --aitf         # these tests fail on purpose
aitf list
```

## How it works

```
test fails ─► plugin hook ─► evidence (screenshot, console, network) ─► redact secrets
           ─► fingerprint (dedupe) ─► offline classifier ─► optional AI provider
           ─► aitf-results/ (JSON, Markdown, HTML) ─► webhook / GitHub issue / job summary
```

Code map: `plugin.py` (pytest hooks), `classify.py`, `providers.py`, `fingerprint.py`, `redact.py`, `report.py`, `share.py`, `store.py`, `cli.py`.

## Limits

- Redaction is pattern based; review reports before publishing them.
- Evidence capture (console, network, screenshot) needs the Playwright `page` fixture; other tests get traceback-only reports.
- Only Gemini is built in for AI; adding a provider is a small class (see CONTRIBUTING).

## Contributing and license

Pull requests welcome: [CONTRIBUTING.md](CONTRIBUTING.md), [CODE_OF_CONDUCT.md](CODE_OF_CONDUCT.md), [SECURITY.md](SECURITY.md). Licensed under the [MIT License](LICENSE).
