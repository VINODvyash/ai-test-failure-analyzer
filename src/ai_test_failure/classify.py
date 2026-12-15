"""Offline classifier: gives every failure a category, severity and fix hint without any AI call."""

from __future__ import annotations

from .models import Diagnosis

# (category, keywords, severity, root cause, fix)
_RULES = [
    (
        "Environment / Setup Error",
        ("executable doesn't exist", "browsertype.launch", "playwright install", "fixture '", "connection to the browser"),
        "High",
        "The test environment is not ready (missing browser, missing fixture or setup failure), so the test never ran.",
        "Run `playwright install chromium` (or fix the fixture named in the error) and re-run.",
    ),
    (
        "Locator/Selector Changed",
        ("strict mode violation", "waiting for locator", "element not found", "no such element", "resolved to 0 elements"),
        "Medium",
        "The element the test looks for is missing, renamed, duplicated or not yet rendered.",
        "Re-inspect the page, prefer role/test-id locators (page.get_by_role / get_by_test_id) and rely on Playwright auto-waiting.",
    ),
    (
        "Timeout / Timing Issue",
        ("timeout", "timed out", "exceeded"),
        "Medium",
        "An action or wait exceeded its time limit; the page, API or animation was slower than expected.",
        "Wait for a concrete condition (expect(locator).to_be_visible(), wait_for_response) instead of fixed sleeps; raise the timeout only if the app is legitimately slow.",
    ),
    (
        "Network / API Error",
        ("net::err", "connection refused", "connection reset", "502", "503", "504", "dns", "ssl", "econn"),
        "High",
        "A network call failed or the target environment was unreachable.",
        "Check that the environment is up, the URL is correct and no proxy/VPN blocks it. Retry only after the service is healthy.",
    ),
    (
        "Anti-Bot / CAPTCHA",
        ("captcha", "access denied", "403 forbidden", "robot check", "unusual traffic"),
        "Low",
        "The site blocked automation (bot protection or CAPTCHA).",
        "Test against a staging/demo environment you control, or whitelist the test runner.",
    ),
    (
        "Assertion Mismatch",
        ("assertionerror", "assert ", "expected", "to have text", "to_have_text", "to_have_title"),
        "Medium",
        "The application returned a value different from what the test expects.",
        "Decide which side is wrong: update the expectation if the product changed on purpose, otherwise file an application bug.",
    ),
    (
        "Test Code Error",
        ("nameerror", "attributeerror", "typeerror", "importerror", "modulenotfounderror", "syntaxerror", "keyerror"),
        "Low",
        "The test or its helper code has a programming error, not an application bug.",
        "Fix the exception shown in the traceback; it will fail the same way every run.",
    ),
]


def classify(error_type: str, error_message: str, traceback: str = "", page_url: str | None = None) -> Diagnosis:
    haystack = f"{error_type} {error_message} {traceback[-1500:]}".lower()
    for category, keywords, severity, cause, fix in _RULES:
        if any(k in haystack for k in keywords):
            return Diagnosis(
                category=category, severity=severity, root_cause=cause, suggested_fix=fix, confidence=0.5, source="heuristic"
            )
    return Diagnosis(
        category="Application Bug",
        severity="Medium",
        root_cause="The failure does not match a known pattern; it may be a real application defect.",
        suggested_fix="Reproduce manually using the steps in this report and attach the screenshot to a bug ticket.",
        confidence=0.3,
        source="heuristic",
    )
