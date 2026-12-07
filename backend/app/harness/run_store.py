"""In-memory registry of harness runs started through the API.

The CLI does not need this. The API uses it so a long evaluation can run in a
background task while the request returns immediately.
"""
from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime, timezone
from typing import Any


@dataclass
class RunRecord:
    run_id: str
    status: str  # queued | running | completed | failed
    selection: dict[str, Any]
    started_at: str = field(
        default_factory=lambda: datetime.now(timezone.utc).isoformat(timespec="seconds")
    )
    finished_at: str | None = None
    error: str | None = None
    summary: dict[str, Any] | None = None

    def to_dict(self) -> dict[str, Any]:
        return {
            "run_id": self.run_id,
            "status": self.status,
            "selection": self.selection,
            "started_at": self.started_at,
            "finished_at": self.finished_at,
            "error": self.error,
            "summary": self.summary.get("summary") if self.summary else None,
            "metrics": self.summary.get("metrics") if self.summary else None,
            "provider_mode": self.summary.get("provider_mode") if self.summary else None,
        }


class RunStore:
    """Process-local run state. Not a database; reports are the durable record."""

    def __init__(self) -> None:
        self._runs: dict[str, RunRecord] = {}

    def put(self, record: RunRecord) -> None:
        self._runs[record.run_id] = record

    def get(self, run_id: str) -> RunRecord | None:
        return self._runs.get(run_id)

    def list(self, limit: int = 20) -> list[RunRecord]:
        records = sorted(self._runs.values(), key=lambda item: item.started_at, reverse=True)
        return records[: max(1, limit)]

    def active(self) -> list[RunRecord]:
        return [record for record in self._runs.values() if record.status in {"queued", "running"}]


run_store = RunStore()

__all__ = ["RunRecord", "RunStore", "run_store"]
