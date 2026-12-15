"""Turn stored failures into Markdown bug reports, a summary, and an HTML dashboard."""

from __future__ import annotations

import html
from collections import Counter

from .models import Failure
from .store import Store

_ORDER = {"Critical": 0, "High": 1, "Medium": 2, "Low": 3}


def sort_failures(failures: list[Failure]) -> list[Failure]:
    return sorted(failures, key=lambda f: (_ORDER.get(f.diagnosis.severity, 9), -f.occurrences, f.test_id))


def _fence(text: str, lang: str = "") -> str:
    fence = "````" if "```" in text else "```"
    return f"{fence}{lang}\n{text.strip()}\n{fence}"


def bug_title(f: Failure) -> str:
    first = (f.error_message or f.error_type).strip().splitlines()[0][:90] if (f.error_message or f.error_type) else "failure"
    return f"[{f.diagnosis.severity}] {f.test_id}: {first}"


def bug_markdown(f: Failure) -> str:
    d = f.diagnosis
    lines = [
        f"# {bug_title(f)}",
        "",
        "| Field | Value |",
        "|---|---|",
        f"| Bug ID | `{f.id}` |",
        f"| Severity | {d.severity} |",
        f"| Category | {d.category} |",
        f"| Confidence | {int(d.confidence * 100)}% ({d.source}) |",
        f"| Seen | {f.occurrences} time(s), last {f.timestamp} |",
        f"| Flaky | {'likely (score ' + str(f.flaky_score) + ')' if d.flaky_candidate else 'no'} |",
        f"| Page | {f.page_url or 'n/a'} |",
        f"| Duration | {f.duration_s}s |",
        "",
        "## Steps to reproduce",
        "",
        f"1. Check out commit `{f.environment.get('commit', 'unknown')}`.",
        f'2. Run `pytest "{f.test_id}"`.',
        "3. Observe the failure below.",
        "",
        "## Expected vs actual",
        "",
        "Expected: the test passes.",
        "",
        "Actual:",
        "",
        _fence(f.error_message or f.error_type),
        "",
        "## Root cause",
        "",
        d.root_cause or "Not determined.",
        "",
        "## Suggested fix",
        "",
        d.suggested_fix or "Not determined.",
        "",
    ]
    if f.console_errors:
        lines += ["## Browser console errors", ""] + [f"- `{c[:200]}`" for c in f.console_errors[:10]] + [""]
    if f.failed_requests:
        lines += ["## Failed network requests", ""] + [f"- `{r[:200]}`" for r in f.failed_requests[:10]] + [""]
    if f.screenshot:
        lines += ["## Screenshot", "", f"`{f.screenshot}`", ""]
    lines += ["## Environment", ""] + [f"- {k}: {v}" for k, v in f.environment.items() if v] + [""]
    lines += [
        "<details><summary>Traceback</summary>",
        "",
        _fence(f.traceback, "text"),
        "",
        "</details>",
        "",
        f"<!-- aitf:{f.id} -->",
        "",
    ]
    return "\n".join(lines)


def summary_markdown(failures: list[Failure]) -> str:
    failures = sort_failures(failures)
    sev = Counter(f.diagnosis.severity for f in failures)
    cat = Counter(f.diagnosis.category for f in failures)
    lines = [
        "# Test failure summary",
        "",
        f"**{len(failures)} unique failure(s)** - " + ", ".join(f"{k}: {v}" for k, v in sev.most_common()),
        "",
    ]
    if not failures:
        return "\n".join(lines + ["No failures recorded. :tada:", ""])
    lines += ["| Severity | Bug | Test | Category | Seen | Flaky |", "|---|---|---|---|---|---|"]
    for f in failures:
        lines.append(
            f"| {f.diagnosis.severity} | `{f.id}` | {f.test_id} | {f.diagnosis.category} | "
            f"{f.occurrences} | {'yes' if f.diagnosis.flaky_candidate else 'no'} |"
        )
    lines += ["", "## By category", ""] + [f"- {k}: {v}" for k, v in cat.most_common()] + [""]
    lines += ["## Details", ""]
    for f in failures:
        lines += [f"### `{f.id}` {f.test_id}", f"- Cause: {f.diagnosis.root_cause}", f"- Fix: {f.diagnosis.suggested_fix}", ""]
    return "\n".join(lines)


def html_dashboard(failures: list[Failure]) -> str:
    esc = html.escape  # every field is untrusted text, always escape it
    cards = []
    for f in sort_failures(failures):
        d = f.diagnosis
        cards.append(
            f"<section class='card sev-{esc(d.severity.lower())}'><header><strong>{esc(f.test_id)}</strong>"
            f"<span class='badge'>{esc(d.severity)}</span></header>"
            f"<p class='meta'>ID {esc(f.id)} | {esc(d.category)} | seen {f.occurrences}x | {esc(d.source)}"
            f"{' | flaky?' if d.flaky_candidate else ''}</p>"
            f"<h4>Root cause</h4><p>{esc(d.root_cause)}</p><h4>Suggested fix</h4><p>{esc(d.suggested_fix)}</p>"
            f"<details><summary>Error and traceback</summary><pre>{esc(f.error_message)}\n\n{esc(f.traceback)}</pre></details></section>"
        )
    body = "\n".join(cards) or "<p>No failures recorded.</p>"
    return f"""<!doctype html><html lang="en"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1"><title>Test failure dashboard</title>
<style>:root{{--bg:#0f172a;--card:#1e293b;--fg:#f8fafc;--mut:#94a3b8;--b:#334155}}
@media(prefers-color-scheme:light){{:root{{--bg:#f8fafc;--card:#fff;--fg:#0f172a;--mut:#475569;--b:#e2e8f0}}}}
body{{font-family:system-ui,sans-serif;background:var(--bg);color:var(--fg);margin:0;padding:20px}}
main{{max-width:960px;margin:auto}}.card{{background:var(--card);border:1px solid var(--b);border-left:5px solid #f59e0b;border-radius:8px;padding:16px;margin:14px 0}}
.sev-critical,.sev-high{{border-left-color:#ef4444}}.sev-low{{border-left-color:#22c55e}}
header{{display:flex;justify-content:space-between;gap:8px}}.badge{{font-size:.75rem;border:1px solid var(--b);padding:2px 8px;border-radius:99px}}
.meta{{color:var(--mut);font-size:.85rem}}pre{{overflow:auto;background:#0003;padding:10px;border-radius:6px;font-size:.8rem}}</style></head>
<body><main><h1>Test failure dashboard</h1><p class="meta">{len(failures)} unique failure(s)</p>{body}</main></body></html>"""


def write_all(store: Store, new_failures: list[Failure] | None = None) -> dict[str, str]:
    failures = store.load_all()
    reports_dir = store.root / "bug-reports"
    reports_dir.mkdir(parents=True, exist_ok=True)
    for f in failures:
        (reports_dir / f"{f.id}.md").write_text(bug_markdown(f), encoding="utf-8")
    summary = store.root / "summary.md"
    summary.write_text(summary_markdown(failures), encoding="utf-8")
    page = store.root / "dashboard.html"
    page.write_text(html_dashboard(failures), encoding="utf-8")
    return {"reports_dir": str(reports_dir), "summary_md": str(summary), "html": str(page)}
