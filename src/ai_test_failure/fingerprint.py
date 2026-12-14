"""Stable fingerprints so the same bug maps to the same id across runs (deduplication)."""

from __future__ import annotations

import hashlib
import re

_NORMALISERS = [
    (re.compile(r"0x[0-9a-fA-F]+"), "0xADDR"),
    (re.compile(r"\b[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}\b"), "UUID"),
    (re.compile(r"\d{4}-\d{2}-\d{2}[T ]\d{2}:\d{2}:\d{2}(\.\d+)?Z?"), "TS"),
    (re.compile(r"(?:[A-Za-z]:)?[\\/][\w .\\/-]+\.py"), "FILE.py"),
    (re.compile(r"\d+"), "N"),
    (re.compile(r"\s+"), " "),
]


def normalise(message: str) -> str:
    for pattern, repl in _NORMALISERS:
        message = pattern.sub(repl, message)
    return message.strip().lower()


def fingerprint(test_id: str, error_type: str, error_message: str) -> str:
    # Parametrised ids like test_x[chromium] keep the param so per-browser bugs stay distinct.
    key = "|".join([test_id, error_type, normalise(error_message)[:300]])
    return hashlib.sha1(key.encode("utf-8")).hexdigest()[:12]
