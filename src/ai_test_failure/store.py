"""Plain-file storage: one JSON per unique failure plus an append-only run history."""

from __future__ import annotations

import json
from pathlib import Path

from .models import Failure

DEFAULT_DIR = "aitf-results"


class Store:
    def __init__(self, root: str | Path = DEFAULT_DIR):
        self.root = Path(root)
        self.failures_dir = self.root / "failures"
        self.history_file = self.root / "history.jsonl"

    def save(self, failure: Failure) -> Path:
        self.failures_dir.mkdir(parents=True, exist_ok=True)
        path = self.failures_dir / f"{failure.id}.json"
        path.write_text(json.dumps(failure.to_dict(), indent=2), encoding="utf-8")
        return path

    def load_all(self) -> list[Failure]:
        if not self.failures_dir.exists():
            return []
        out = []
        for path in sorted(self.failures_dir.glob("*.json")):
            try:
                out.append(Failure.from_dict(json.loads(path.read_text(encoding="utf-8"))))
            except (ValueError, TypeError):
                continue  # skip a corrupt file rather than break the report
        return out

    def get(self, failure_id: str) -> Failure | None:
        matches = [f for f in self.load_all() if f.id.startswith(failure_id)]
        return matches[0] if len(matches) == 1 else None

    # ---- history & flakiness -------------------------------------------------
    def record_run(self, test_id: str, outcome: str, timestamp: str) -> None:
        self.root.mkdir(parents=True, exist_ok=True)
        with self.history_file.open("a", encoding="utf-8") as fh:
            fh.write(json.dumps({"test": test_id, "outcome": outcome, "ts": timestamp}) + "\n")

    def history(self, test_id: str, last: int = 20) -> list[str]:
        if not self.history_file.exists():
            return []
        outcomes = []
        for line in self.history_file.read_text(encoding="utf-8").splitlines():
            try:
                row = json.loads(line)
            except ValueError:
                continue
            if row.get("test") == test_id:
                outcomes.append(row.get("outcome", ""))
        return outcomes[-last:]


def flaky_score(outcomes: list[str]) -> float:
    """0..1. A test that flips between pass and fail is flaky; always-failing is not."""
    if len(outcomes) < 3:
        return 0.0
    flips = sum(1 for a, b in zip(outcomes, outcomes[1:], strict=False) if a != b)
    return round(min(1.0, flips / (len(outcomes) - 1)), 2)
