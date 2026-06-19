"""Append-only audit log (JSONL).

Every write-back to the knowledge base is recorded as one JSON object per line.
The log is append-only and human-greppable. Used to answer "who changed what,
when, and was it approved".
"""

from __future__ import annotations

import json
from datetime import datetime, timezone
from pathlib import Path
from typing import Any


def _utc_now_iso() -> str:
    return datetime.now(timezone.utc).isoformat()


def append_audit(log_path: Path, event: dict[str, Any]) -> dict[str, Any]:
    """Append one audit event (with a UTC timestamp) to the JSONL log.

    Returns the full record that was written (including the injected timestamp),
    so callers can display or assert on it. Parent directories are created on
    demand.
    """
    record = {"ts": _utc_now_iso(), **event}
    log_path.parent.mkdir(parents=True, exist_ok=True)
    with log_path.open("a", encoding="utf-8") as fh:
        fh.write(json.dumps(record, ensure_ascii=False) + "\n")
    return record


def read_audit(log_path: Path) -> list[dict[str, Any]]:
    """Read all audit records. Returns [] if the log does not exist yet."""
    if not log_path.exists():
        return []
    records: list[dict[str, Any]] = []
    with log_path.open("r", encoding="utf-8") as fh:
        for line in fh:
            line = line.strip()
            if line:
                records.append(json.loads(line))
    return records
