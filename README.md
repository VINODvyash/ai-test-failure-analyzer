# AI Test Failure Analyzer

A small pytest plugin-style toolkit that **diagnoses failing Playwright tests with Google Gemini**. When a UI test fails it captures a screenshot, sends the stack trace and screenshot to Gemini, and prints a structured root-cause report (root cause, probable fix, severity). Reports can be browsed from a CLI, compiled into an HTML dashboard, posted to Slack/Discord, or commented on a pull request from CI.

## How it works

```
pytest fails ─► conftest.py hook ─► screenshot (failures/*.png)
                                 └► analyzer.py ─► Gemini (trace + image) ─► JSON diagnosis
                                                   ├─ printed in the terminal
                                                   ├─ reports/*.json ─► cli.py / reporter.py (HTML)
                                                   ├─ notifier.py ─► Slack / Discord webhook
                                                   └─ GitHub Actions ─► PR comment
```

| File | Role |
| --- | --- |
| `conftest.py` | pytest hook: on a failed test, captures a screenshot and requests an AI diagnosis |
| `analyzer.py` | Builds the prompt, uploads the screenshot, parses Gemini's JSON answer |
| `cli.py` | `reports`, `analyze --file`, `report --html` commands |
| `reporter.py` | Compiles `reports/*.json` into a single HTML dashboard |
| `notifier.py` | Sends the diagnosis to a webhook (`AI_ANALYZER_WEBHOOK_URL`) |
| `.github/workflows/ai-analyzer.yml` | Runs the suite on pull requests and comments the report |

## Quick start

```bash
git clone https://github.com/VINODvyash/ai-test-failure-analyzer.git
cd ai-test-failure-analyzer
python -m venv .venv && source .venv/bin/activate   # Windows: .venv\Scripts\activate
pip install -r requirements.txt
playwright install chromium

export GEMINI_API_KEY="your-key"                    # PowerShell: $env:GEMINI_API_KEY="your-key"
pytest                                               # failures are diagnosed automatically
```

Optional: `export AI_ANALYZER_WEBHOOK_URL=...` to get Slack/Discord alerts.

## CLI

```bash
python cli.py reports                  # list saved diagnoses
python cli.py analyze --file reports/latest_failure.json
python cli.py report --html            # build ai_test_report.html
```

## Example output

```json
{
  "root_cause": "The page title assertion does not match the title returned by the site.",
  "probable_fix": "Update the expected title or wait for the page to finish loading before asserting.",
  "severity": "Medium"
}
```

## Notes

- Never commit your API key. It is read from `GEMINI_API_KEY`; in CI add it as a repository secret.
- The Gemini model name is set in `analyzer.py`; change it if your account uses a different model.
- `tests/test_demo.py` is a demo test that intentionally exercises the failure path.

## Tech

Python · pytest · Playwright · Google Gen AI SDK · GitHub Actions
