import pytest

from ai_test_failure import share
from ai_test_failure.cli import main
from ai_test_failure.store import Store
from tests.test_core import _failure


def test_webhook_payload_shapes():
    f = [_failure()]
    assert "text" in share.webhook_payload("https://hooks.slack.com/x", f)
    assert "content" in share.webhook_payload("https://discord.com/api/webhooks/x", f)


def test_http_urls_rejected():
    with pytest.raises(ValueError):
        share._request("http://insecure.example")


def test_webhook_skipped_without_url(monkeypatch):
    monkeypatch.delenv("AITF_WEBHOOK_URL", raising=False)
    monkeypatch.delenv("AI_ANALYZER_WEBHOOK_URL", raising=False)
    assert "skipped" in share.send_webhook([_failure()])


def test_github_issue_dedupes(monkeypatch):
    calls = []

    def fake(url, data=None, headers=None, method=None):
        calls.append((url, data))
        if "search/issues" in url:
            return 200, {"items": [{"number": 7, "url": "https://api.github.com/repos/o/r/issues/7"}]}
        return 201, {"number": 8}

    monkeypatch.setattr(share, "_request", fake)
    out = share.create_github_issues([_failure()], repo="o/r", token="t")
    assert "existing issue #7" in out[0]
    assert not any(u.endswith("/issues") and d for u, d in calls)


def test_github_issue_creates_when_new(monkeypatch):
    def fake(url, data=None, headers=None, method=None):
        if "search/issues" in url:
            return 200, {"items": []}
        return 201, {"number": 9}

    monkeypatch.setattr(share, "_request", fake)
    assert "opened issue #9" in share.create_github_issues([_failure()], repo="o/r", token="t")[0]


def test_github_issue_skipped_without_token(monkeypatch):
    monkeypatch.delenv("GITHUB_TOKEN", raising=False)
    assert "skipped" in share.create_github_issues([_failure()], repo="o/r")[0]


def test_job_summary(tmp_path, monkeypatch):
    src = tmp_path / "s.md"
    src.write_text("hello")
    out = tmp_path / "out.md"
    monkeypatch.setenv("GITHUB_STEP_SUMMARY", str(out))
    share.write_job_summary(str(src))
    assert "hello" in out.read_text()


def test_cli_flow(tmp_path, capsys):
    Store(tmp_path).save(_failure())
    assert main(["--dir", str(tmp_path), "list"]) == 0
    assert "abc123" in capsys.readouterr().out
    assert main(["--dir", str(tmp_path), "show", "abc"]) == 0
    assert main(["--dir", str(tmp_path), "show", "nope"]) == 1
    assert main(["--dir", str(tmp_path), "build"]) == 0
    assert (tmp_path / "dashboard.html").exists()
    assert main(["--dir", str(tmp_path), "clean"]) == 2
    assert main(["--dir", str(tmp_path), "clean", "--yes"]) == 0
    assert not tmp_path.exists()
