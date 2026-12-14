# Contributing

Thanks for helping! Small, focused pull requests are easiest to review.

## Set up

```bash
git clone https://github.com/VINODvyash/ai-test-failure-analyzer.git
cd ai-test-failure-analyzer
python -m venv .venv && source .venv/bin/activate   # Windows: .venv\Scripts\activate
pip install -e ".[dev]"
pytest            # unit tests, no network and no API key needed
ruff check .
```

## Ideas that are welcome

- New AI providers (implement `diagnose(failure) -> Diagnosis` in `providers.py`).
- New share targets (Jira, Linear, Teams cards, email) in `share.py`.
- Better offline rules in `classify.py` (add a test for each rule).
- Support for other runners or Selenium evidence (console logs, screenshots).

## Rules

- Add or update tests for every change. Tests must not need network access.
- Never log or store secrets: anything user-visible passes through `redact()`.
- All HTML output must escape untrusted text (see `report.html_dashboard`).
- Keep dependencies minimal; the base install needs only `pytest`.

Be kind: see [CODE_OF_CONDUCT.md](CODE_OF_CONDUCT.md).
