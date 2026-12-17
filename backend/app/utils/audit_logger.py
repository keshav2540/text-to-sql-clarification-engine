"""Append-only audit logger writing structured query records to queries.log."""

from __future__ import annotations

import json
import threading
from datetime import datetime, timezone
from pathlib import Path

from app.config import AUDIT_LOG_PATH

_lock = threading.Lock()


def log_query_event(
    *,
    session_id: str,
    question: str,
    sql: str | None,
    status: str,
    row_count: int | None = None,
    log_path: Path = AUDIT_LOG_PATH,
) -> None:
    """Write an audit record without any credentials or sensitive secrets."""
    record = {
        "timestamp": datetime.now(timezone.utc).isoformat(),
        "session_id": session_id,
        "question": question,
        "sql": sql,
        "status": status,
        "row_count": row_count,
    }
    line = json.dumps(record, ensure_ascii=False)
    with _lock:
        log_path.parent.mkdir(parents=True, exist_ok=True)
        with log_path.open("a", encoding="utf-8") as fh:
            fh.write(line + "\n")
