"""Share failures: chat webhooks, GitHub issues (deduplicated), GitHub job summary."""

from __future__ import annotations

import json
import os
import urllib.error
import urllib.parse
import urllib.request

from .models import Failure
from .report import bug_markdown, bug_title

TIMEOUT = 15


def _request(url: str, data: dict | None = None, headers: dict | None = None, method: str | None = None):
    if not url.lower().startswith("https://"):
        raise ValueError("only https URLs are allowed")
    body = json.dumps(data).encode() if data is not None else None
    req = urllib.request.Request(
        url,
        data=body,
        method=method or ("POST" if body else "GET"),
        headers={"Content-Type": "application/json", "User-Agent": "ai-test-failure-analyzer", **(headers or {})},
    )
    with urllib.request.urlopen(req, timeout=TIMEOUT) as resp:  # noqa: S310 (https enforced above)
        raw = resp.read().decode() or "{}"
        return resp.status, json.loads(raw) if raw.strip().startswith(("{", "[")) else {}


def webhook_payload(url: str, failures: list[Failure]) -> dict:
    lines = [f"*{len(failures)} test failure(s)*"]
    for f in failures[:10]:
        lines.append(f"- [{f.diagnosis.severity}] `{f.id}` {f.test_id}: {f.diagnosis.root_cause}")
    text = "\n".join(lines)
    if "discord" in url:
        return {"content": text[:1900]}
    return {"text": text}  # Slack, Mattermost, Teams workflows accept "text"


def send_webhook(failures: list[Failure], url: str | None = None) -> str:
    url = url or os.getenv("AITF_WEBHOOK_URL") or os.getenv("AI_ANALYZER_WEBHOOK_URL")
    if not url:
        return "webhook skipped: set AITF_WEBHOOK_URL"
    status, _ = _request(url, webhook_payload(url, failures))
    return f"webhook sent (HTTP {status})"


def create_github_issues(failures: list[Failure], repo: str | None = None, token: str | None = None) -> list[str]:
    repo = repo or os.getenv("GITHUB_REPOSITORY")
    token = token or os.getenv("GITHUB_TOKEN")
    if not repo or not token:
        return ["github-issue skipped: set GITHUB_REPOSITORY and GITHUB_TOKEN"]
    headers = {"Authorization": f"Bearer {token}", "Accept": "application/vnd.github+json"}
    results = []
    for f in failures:
        marker = f"aitf:{f.id}"
        query = urllib.parse.quote(f'repo:{repo} is:issue "{marker}" in:body')
        _, found = _request(f"https://api.github.com/search/issues?q={query}", headers=headers)
        items = found.get("items", [])
        if items:
            issue = items[0]
            _request(
                f"{issue['url']}/comments",
                {"body": f"Seen again ({f.occurrences}x). Commit `{f.environment.get('commit', '')}`."},
                headers,
            )
            results.append(f"{f.id}: commented on existing issue #{issue['number']}")
            continue
        _, created = _request(
            f"https://api.github.com/repos/{repo}/issues",
            {"title": bug_title(f)[:250], "body": bug_markdown(f), "labels": ["bug", "automated-test-failure"]},
            headers,
        )
        results.append(f"{f.id}: opened issue #{created.get('number')}")
    return results


def write_job_summary(summary_path: str) -> str:
    target = os.getenv("GITHUB_STEP_SUMMARY")
    if not target:
        return "job summary skipped: not running in GitHub Actions"
    with open(summary_path, encoding="utf-8") as src, open(target, "a", encoding="utf-8") as dst:
        dst.write(src.read() + "\n")
    return "added to GitHub job summary"


def share_all(failures: list[Failure], targets: list[str], summary_path: str) -> list[str]:
    log = []
    for target in targets:
        try:
            if target == "webhook":
                log.append(send_webhook(failures))
            elif target == "github-issue":
                log.extend(create_github_issues(failures))
            elif target == "github-summary":
                log.append(write_job_summary(summary_path))
            else:
                log.append(f"unknown target {target!r} (webhook, github-issue, github-summary)")
        except (urllib.error.URLError, ValueError, OSError) as exc:
            log.append(f"{target} failed: {exc}")
    return log
