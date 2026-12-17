"""Serialize PostgreSQL result values into JSON-safe Python primitives."""

from __future__ import annotations

from datetime import date, datetime, time
from decimal import Decimal
from typing import Any, Iterable, Sequence
from uuid import UUID


def serialize_value(value: Any) -> Any:
    """Convert a single database cell value into a JSON-serializable value."""
    if value is None:
        return None
    if isinstance(value, bool):
        return value
    if isinstance(value, Decimal):
        return float(value)
    if isinstance(value, (datetime, date, time)):
        return value.isoformat()
    if isinstance(value, UUID):
        return str(value)
    if isinstance(value, (bytes, bytearray, memoryview)):
        return bytes(value).decode("utf-8", errors="replace")
    if isinstance(value, (list, tuple)):
        return [serialize_value(item) for item in value]
    if isinstance(value, dict):
        return {str(k): serialize_value(v) for k, v in value.items()}
    return value


def serialize_rows(rows: Iterable[Sequence[Any]]) -> list[list[Any]]:
    """Convert an iterable of database rows into JSON-safe lists."""
    return [[serialize_value(cell) for cell in row] for row in rows]
