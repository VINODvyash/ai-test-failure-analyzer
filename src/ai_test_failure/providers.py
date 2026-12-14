"""Optional AI providers. The tool works fully without one; an AI adds a sharper diagnosis."""

from __future__ import annotations

import json
import os
import re
import time
from typing import Protocol

from .models import SEVERITIES, Diagnosis, Failure
from .redact import redact

DEFAULT_MODEL = "gemini-2.5-flash"

PROMPT = """You are a senior QA automation engineer. A pytest/Playwright test failed.
Return ONLY a JSON object with keys:
  "category": one of "Assertion Mismatch","Locator/Selector Changed","Timeout / Timing Issue","Anti-Bot / CAPTCHA","Network / API Error","Test Code Error","Environment / Setup Error","Application Bug"
  "severity": one of "Low","Medium","High","Critical"
  "root_cause": one or two sentences
  "suggested_fix": concrete steps or a short code change
  "confidence": number 0.0-1.0
  "flaky_candidate": boolean

TEST: {test_id}
PAGE URL: {page_url}
ERROR TYPE: {error_type}
ERROR MESSAGE: {error_message}
CONSOLE ERRORS: {console}
FAILED REQUESTS: {requests}
TRACEBACK:
{traceback}
"""


class Provider(Protocol):
    name: str

    def diagnose(self, failure: Failure) -> Diagnosis: ...


def build_prompt(failure: Failure) -> str:
    return PROMPT.format(
        test_id=failure.test_id,
        page_url=failure.page_url or "n/a",
        error_type=failure.error_type,
        error_message=redact(failure.error_message)[:1500],
        console="; ".join(failure.console_errors[:5]) or "none",
        requests="; ".join(failure.failed_requests[:5]) or "none",
        traceback=redact(failure.traceback)[-3000:],
    )


def parse_ai_json(text: str) -> dict:
    """Accept raw JSON, fenced JSON, or JSON with prose around it."""
    text = text.strip()
    text = re.sub(r"^```(?:json)?\s*|\s*```$", "", text, flags=re.I)
    try:
        return json.loads(text)
    except json.JSONDecodeError:
        match = re.search(r"\{.*\}", text, re.S)
        if not match:
            raise
        return json.loads(match.group(0))


def diagnosis_from_ai(data: dict, source: str) -> Diagnosis:
    severity = str(data.get("severity", "Medium")).capitalize()
    if severity not in SEVERITIES:
        severity = "Medium"
    try:
        confidence = max(0.0, min(1.0, float(data.get("confidence", 0.6))))
    except (TypeError, ValueError):
        confidence = 0.6
    return Diagnosis(
        category=str(data.get("category", "Application Bug")),
        severity=severity,
        root_cause=str(data.get("root_cause", "")),
        suggested_fix=str(data.get("suggested_fix", "")),
        confidence=confidence,
        flaky_candidate=bool(data.get("flaky_candidate", False)),
        source=source,
    )


class GeminiProvider:
    name = "gemini"

    def __init__(self, api_key: str | None = None, model: str | None = None, retries: int = 3, timeout_s: float = 60.0):
        self.api_key = api_key or os.getenv("GEMINI_API_KEY") or os.getenv("GOOGLE_API_KEY")
        self.model = model or os.getenv("AITF_MODEL", DEFAULT_MODEL)
        self.retries = retries
        self.timeout_s = timeout_s

    def available(self) -> bool:
        return bool(self.api_key)

    def diagnose(self, failure: Failure) -> Diagnosis:
        from google import genai  # lazy: only needed when AI is switched on
        from google.genai import types

        client = genai.Client(api_key=self.api_key, http_options=types.HttpOptions(timeout=int(self.timeout_s * 1000)))
        last: Exception | None = None
        for attempt in range(self.retries):
            try:
                resp = client.models.generate_content(
                    model=self.model,
                    contents=build_prompt(failure),
                    config=types.GenerateContentConfig(response_mime_type="application/json"),
                )
                return diagnosis_from_ai(parse_ai_json(resp.text or ""), f"gemini:{self.model}")
            except Exception as exc:  # network, quota, bad JSON: retry then give up
                last = exc
                time.sleep(min(2**attempt, 8))
        raise RuntimeError(f"AI diagnosis failed after {self.retries} attempts: {last}")


def get_provider(name: str | None = None) -> Provider | None:
    name = (name or os.getenv("AITF_PROVIDER") or "").lower()
    if name in ("", "none", "off"):
        return None
    if name == "gemini":
        provider = GeminiProvider()
        return provider if provider.available() else None
    raise ValueError(f"Unknown AI provider: {name!r} (supported: gemini)")
