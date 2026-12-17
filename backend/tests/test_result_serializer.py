"""Unit tests for result_serializer."""

from datetime import date, datetime, time, timezone
from decimal import Decimal
from uuid import UUID

from app.db.result_serializer import serialize_rows, serialize_value


def test_serializes_decimal_and_temporal_types() -> None:
    uid = UUID("12345678-1234-5678-1234-567812345678")
    dt = datetime(2026, 12, 17, 10, 30, 0, tzinfo=timezone.utc)
    d = date(2026, 12, 17)
    t = time(10, 30, 0)

    rows = [
        (1, Decimal("199.95"), dt, d, t, uid, None, True),
    ]
    result = serialize_rows(rows)
    assert result == [
        [
            1,
            199.95,
            "2026-12-17T10:30:00+00:00",
            "2026-12-17",
            "10:30:00",
            "12345678-1234-5678-1234-567812345678",
            None,
            True,
        ]
    ]


def test_serializes_bytes() -> None:
    assert serialize_value(b"hello") == "hello"
