from ai_test_failure.classify import classify
from ai_test_failure.fingerprint import fingerprint
from ai_test_failure.models import Failure
from ai_test_failure.providers import diagnosis_from_ai, parse_ai_json
from ai_test_failure.redact import redact
from ai_test_failure.report import bug_markdown, html_dashboard, summary_markdown
from ai_test_failure.store import Store, flaky_score


def test_redact_removes_secrets():
    text = "api_key=AIzaSyA1234567890123456789012345678901 Authorization: Bearer abcdef123456 mail me@x.com ?token=zzz"
    out = redact(text)
    assert "AIza" not in out and "abcdef123456" not in out and "me@x.com" not in out and "zzz" not in out


def test_fingerprint_ignores_numbers_and_paths():
    a = fingerprint("t::x", "AssertionError", "got 12 at /tmp/a/b.py line 3")
    b = fingerprint("t::x", "AssertionError", "got 99 at /home/u/c.py line 77")
    c = fingerprint("t::y", "AssertionError", "got 12 at /tmp/a/b.py line 3")
    assert a == b and a != c


def test_classifier_categories():
    assert classify("TimeoutError", "Timeout 2000ms exceeded").category == "Timeout / Timing Issue"
    assert classify("AssertionError", "assert 1 == 2").category == "Assertion Mismatch"
    assert classify("NameError", "name x is not defined").category == "Test Code Error"
    assert classify("Weird", "???").category == "Application Bug"


def test_parse_ai_json_variants():
    assert parse_ai_json('{"a": 1}') == {"a": 1}
    assert parse_ai_json('```json\n{"a": 1}\n```') == {"a": 1}
    assert parse_ai_json('Sure! {"a": 1} hope it helps') == {"a": 1}


def test_diagnosis_from_ai_sanitises():
    d = diagnosis_from_ai({"severity": "weird", "confidence": 7, "category": "X"}, "gemini")
    assert d.severity == "Medium" and d.confidence == 1.0


def test_flaky_score():
    assert flaky_score(["failed"] * 5) == 0.0
    assert flaky_score(["passed", "failed", "passed", "failed"]) == 1.0
    assert flaky_score(["passed", "failed"]) == 0.0


def _failure(**kw):
    base = dict(
        id="abc123",
        test_id="tests/t.py::test_x",
        error_type="AssertionError",
        error_message="boom",
        traceback="tb",
        timestamp="2026-12-15T00:00:00+00:00",
        environment={"commit": "deadbeef"},
    )
    base.update(kw)
    f = Failure(**base)
    f.diagnosis = classify("AssertionError", "boom")
    return f


def test_markdown_has_dedupe_marker_and_steps():
    md = bug_markdown(_failure())
    assert "<!-- aitf:abc123 -->" in md and "Steps to reproduce" in md and "deadbeef" in md


def test_html_is_escaped():
    page = html_dashboard([_failure(error_message="<script>alert(1)</script>", test_id="<img onerror=x>")])
    assert "<script>alert" not in page and "&lt;script&gt;" in page and "<img onerror" not in page


def test_summary_empty_and_filled():
    assert "No failures" in summary_markdown([])
    assert "abc123" in summary_markdown([_failure()])


def test_store_roundtrip_and_prefix_lookup(tmp_path):
    s = Store(tmp_path)
    s.save(_failure())
    assert s.get("abc").id == "abc123"
    assert s.get("zzz") is None
    (s.failures_dir / "bad.json").write_text("{not json")
    assert len(s.load_all()) == 1


def test_environment_error_classified():
    assert classify("Error", "BrowserType.launch: Executable doesn't exist").category == "Environment / Setup Error"
