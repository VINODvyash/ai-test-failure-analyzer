import json

PLAIN = """
def test_ok():
    assert True

def test_bad():
    assert 1 == 2, "api_key=supersecretvalue123"
"""

FAKE_PAGE = """
import pytest

class Page:
    url = "https://example.test/?token=abc123"
    def __init__(self): self.handlers = {}
    def on(self, name, fn): self.handlers[name] = fn
    def screenshot(self, path): open(path, "wb").write(b"png")

@pytest.fixture
def page():
    return Page()

def test_ui(page):
    class M: type = "error"; text = "TypeError in app.js"
    page.handlers["console"](M())
    assert False, "button missing"
"""


def run(pytester, src, *args):
    pytester.makepyfile(src)
    return pytester.runpytest_subprocess("--aitf", *args)


def test_off_by_default(pytester):
    pytester.makepyfile(PLAIN)
    pytester.runpytest_subprocess()
    assert not (pytester.path / "aitf-results").exists()


def test_collects_and_redacts(pytester):
    result = run(pytester, PLAIN)
    result.stdout.fnmatch_lines(["*AI Test Failure Analyzer*"])
    files = list((pytester.path / "aitf-results" / "failures").glob("*.json"))
    assert len(files) == 1
    data = json.loads(files[0].read_text())
    assert "supersecretvalue123" not in json.dumps(data)
    assert (pytester.path / "aitf-results" / "dashboard.html").exists()
    assert (pytester.path / "aitf-results" / "bug-reports" / f"{data['id']}.md").exists()


def test_occurrences_increase_and_ids_are_stable(pytester):
    run(pytester, PLAIN)
    run(pytester, PLAIN)
    files = list((pytester.path / "aitf-results" / "failures").glob("*.json"))
    assert len(files) == 1
    assert json.loads(files[0].read_text())["occurrences"] == 2


def test_playwright_style_evidence(pytester):
    run(pytester, FAKE_PAGE)
    f = next((pytester.path / "aitf-results" / "failures").glob("*.json"))
    data = json.loads(f.read_text())
    assert data["console_errors"] == ["TypeError in app.js"]
    assert "abc123" not in (data["page_url"] or "")
    assert data["screenshot"] and (pytester.path / data["screenshot"]).exists()


def test_ai_requested_without_key_falls_back(pytester, monkeypatch):
    monkeypatch.delenv("GEMINI_API_KEY", raising=False)
    monkeypatch.delenv("GOOGLE_API_KEY", raising=False)
    result = run(pytester, PLAIN, "--aitf-ai=gemini")
    result.stdout.fnmatch_lines(["*no API key found*"])


def test_no_failures_writes_nothing(pytester):
    pytester.makepyfile("def test_ok():\n    assert True\n")
    pytester.runpytest_subprocess("--aitf")
    assert not (pytester.path / "aitf-results" / "failures").exists()
