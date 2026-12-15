"""pytest plugin: collects every failure, builds bug reports at the end of the run."""

from __future__ import annotations

import os
import platform
import subprocess
from datetime import datetime, timezone

import pytest

from . import __version__
from .classify import classify
from .fingerprint import fingerprint
from .models import Failure
from .redact import redact
from .store import DEFAULT_DIR, Store, flaky_score


def pytest_addoption(parser):
    group = parser.getgroup("aitf", "AI Test Failure Analyzer")
    group.addoption("--aitf", action="store_true", default=False, help="collect failures and write bug reports")
    group.addoption("--aitf-dir", default=DEFAULT_DIR, help="output folder (default: %(default)s)")
    group.addoption("--aitf-ai", default=None, metavar="PROVIDER", help="AI provider for diagnosis, e.g. gemini")
    group.addoption(
        "--aitf-share",
        action="append",
        default=[],
        metavar="TARGET",
        help="after the run share reports: webhook, github-issue (repeatable)",
    )


def _git_sha() -> str:
    for var in ("GITHUB_SHA", "CI_COMMIT_SHA"):
        if os.getenv(var):
            return os.environ[var][:10]
    try:
        return subprocess.run(["git", "rev-parse", "--short", "HEAD"], capture_output=True, text=True, timeout=3).stdout.strip()
    except (OSError, subprocess.SubprocessError):
        return ""


def _environment() -> dict[str, str]:
    env = {
        "python": platform.python_version(),
        "os": f"{platform.system()} {platform.release()}",
        "tool": f"ai-test-failure-analyzer {__version__}",
        "commit": _git_sha(),
    }
    if os.getenv("GITHUB_RUN_ID") and os.getenv("GITHUB_REPOSITORY"):
        env["ci_run"] = f"https://github.com/{os.environ['GITHUB_REPOSITORY']}/actions/runs/{os.environ['GITHUB_RUN_ID']}"
    return env


class Collector:
    def __init__(self, config):
        self.config = config
        self.store = Store(config.getoption("aitf_dir"))
        self.failures: dict[str, Failure] = {}
        self.provider_name = config.getoption("aitf_ai")
        self.env = _environment()
        self.console: dict[str, list[str]] = {}
        self.bad_requests: dict[str, list[str]] = {}

    # --- Playwright evidence: attach listeners as soon as a page exists ------
    @pytest.hookimpl(hookwrapper=True)
    def pytest_runtest_call(self, item):
        page = item.funcargs.get("page") if hasattr(item, "funcargs") else None
        if page is not None:
            msgs, reqs = [], []
            self.console[item.nodeid], self.bad_requests[item.nodeid] = msgs, reqs
            try:
                page.on("console", lambda m: msgs.append(m.text) if m.type == "error" else None)
                page.on("requestfailed", lambda r: reqs.append(f"{r.method} {r.url} - {r.failure}"))
                page.on(
                    "response", lambda r: reqs.append(f"{r.request.method} {r.url} -> {r.status}") if r.status >= 400 else None
                )
            except Exception:
                pass
        yield

    @pytest.hookimpl(hookwrapper=True)
    def pytest_runtest_makereport(self, item, call):
        outcome = yield
        report = outcome.get_result()
        if report.when != "call" and not (report.when == "setup" and report.failed):
            return
        timestamp = datetime.now(timezone.utc).isoformat(timespec="seconds")
        if report.passed:
            self.store.record_run(item.nodeid, "passed", timestamp)
            return
        if report.skipped:
            return
        self.store.record_run(item.nodeid, "failed", timestamp)
        self._collect(item, call, report, timestamp)

    def _collect(self, item, call, report, timestamp):
        exc = call.excinfo
        error_type = exc.typename if exc else "Error"
        message = redact(str(exc.value) if exc else "")
        trace = redact(str(report.longrepr))
        page = item.funcargs.get("page") if hasattr(item, "funcargs") else None
        page_url, shot = None, None
        if page is not None:
            try:
                page_url = page.url
                shots = self.store.root / "screenshots"
                shots.mkdir(parents=True, exist_ok=True)
                safe = "".join(c if c.isalnum() or c in "-_" else "_" for c in item.nodeid)[:80]
                shot = str(shots / f"{safe}.png")
                page.screenshot(path=shot)
            except Exception:
                shot = None
        fid = fingerprint(item.nodeid, error_type, message)
        failure = Failure(
            id=fid,
            test_id=item.nodeid,
            test_file=str(getattr(item, "path", "")),
            error_type=error_type,
            error_message=message,
            traceback=trace,
            page_url=redact(page_url) if page_url else None,
            screenshot=shot,
            console_errors=[redact(c) for c in self.console.get(item.nodeid, [])][:20],
            failed_requests=[redact(r) for r in self.bad_requests.get(item.nodeid, [])][:20],
            duration_s=round(call.duration, 3),
            timestamp=timestamp,
            environment=self.env,
            diagnosis=classify(error_type, message, trace, page_url),
        )
        previous = self._previous(fid)
        if previous:
            failure.occurrences = previous.occurrences + 1
        outcomes = self.store.history(item.nodeid)
        failure.flaky_score = flaky_score(outcomes)
        if failure.flaky_score >= 0.4:
            failure.diagnosis.flaky_candidate = True
        self.failures[fid] = failure

    def _previous(self, fid):
        path = self.store.failures_dir / f"{fid}.json"
        if path.exists():
            try:
                import json

                return Failure.from_dict(json.loads(path.read_text(encoding="utf-8")))
            except (ValueError, TypeError):
                return None
        return None

    def pytest_sessionfinish(self, session, exitstatus):
        if not self.failures:
            return
        provider = None
        try:
            from .providers import get_provider

            provider = get_provider(self.provider_name)
            if self.provider_name and provider is None:
                self.ai_note = "AI provider requested but no API key found; used offline analysis."
        except ValueError as exc:
            self.ai_note = str(exc)
        for failure in self.failures.values():
            if provider is not None:
                try:
                    keep = failure.diagnosis.flaky_candidate
                    failure.diagnosis = provider.diagnose(failure)
                    failure.diagnosis.flaky_candidate = failure.diagnosis.flaky_candidate or keep
                except Exception as exc:
                    self.ai_note = f"AI diagnosis unavailable ({exc}); used offline analysis."
            self.store.save(failure)
        from .report import write_all

        self.written = write_all(self.store, list(self.failures.values()))
        targets = self.config.getoption("aitf_share")
        if targets:
            from .share import share_all

            self.share_log = share_all(list(self.failures.values()), targets, self.written["summary_md"])

    def pytest_terminal_summary(self, terminalreporter):
        if not self.failures:
            return
        tr = terminalreporter
        tr.section("AI Test Failure Analyzer")
        for f in self.failures.values():
            d = f.diagnosis
            flaky = " [flaky?]" if d.flaky_candidate else ""
            tr.write_line(f"[{d.severity}] {f.id}  {f.test_id}  ({d.category}, {d.source}){flaky}")
            tr.write_line(f"      cause: {d.root_cause}")
        for attr in ("ai_note",):
            if getattr(self, attr, None):
                tr.write_line(f"note: {getattr(self, attr)}")
        if getattr(self, "written", None):
            tr.write_line(f"Bug reports: {self.written['reports_dir']}  |  Dashboard: {self.written['html']}")
        for line in getattr(self, "share_log", []):
            tr.write_line(f"share: {line}")


def pytest_configure(config):
    if config.getoption("aitf", default=False) or os.getenv("AITF") == "1":
        config.pluginmanager.register(Collector(config), "aitf-collector")
