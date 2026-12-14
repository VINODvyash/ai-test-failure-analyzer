from __future__ import annotations

from dataclasses import asdict, dataclass, field
from typing import Any

SEVERITIES = ("Low", "Medium", "High", "Critical")


@dataclass
class Diagnosis:
    category: str = "Unknown"
    severity: str = "Medium"
    root_cause: str = ""
    suggested_fix: str = ""
    confidence: float = 0.0
    flaky_candidate: bool = False
    source: str = "heuristic"  # "heuristic" or the AI provider name

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


@dataclass
class Failure:
    id: str  # fingerprint: same bug -> same id across runs
    test_id: str
    test_file: str = ""
    error_type: str = ""
    error_message: str = ""
    traceback: str = ""
    page_url: str | None = None
    screenshot: str | None = None
    console_errors: list[str] = field(default_factory=list)
    failed_requests: list[str] = field(default_factory=list)
    duration_s: float = 0.0
    timestamp: str = ""
    environment: dict[str, str] = field(default_factory=dict)
    diagnosis: Diagnosis = field(default_factory=Diagnosis)
    occurrences: int = 1
    flaky_score: float = 0.0

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> Failure:
        data = dict(data)
        diag = data.pop("diagnosis", {}) or {}
        known = {k: v for k, v in data.items() if k in cls.__dataclass_fields__}
        return cls(diagnosis=Diagnosis(**{k: v for k, v in diag.items() if k in Diagnosis.__dataclass_fields__}), **known)
