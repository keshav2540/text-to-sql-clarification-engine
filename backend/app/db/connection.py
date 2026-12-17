"""Open SSL PostgreSQL connections with exponential backoff retry."""

from __future__ import annotations

import time
from typing import Callable

import psycopg

from app.config import get_database_url

RETRY_DELAYS_SECONDS: tuple[int, ...] = (1, 2, 4)


def get_connection(
    sleep_fn: Callable[[float], None] = time.sleep,
) -> psycopg.Connection:
    """Connect to PostgreSQL over SSL, retrying up to 3 times on connection errors."""
    dsn = get_database_url()
    connect_kwargs: dict[str, object] = {"connect_timeout": 10}
    if "sslmode=" not in dsn.lower():
        connect_kwargs["sslmode"] = "require"

    last_error: psycopg.OperationalError | None = None
    attempts = len(RETRY_DELAYS_SECONDS) + 1

    for attempt in range(attempts):
        try:
            return psycopg.connect(dsn, **connect_kwargs)
        except psycopg.OperationalError as exc:
            last_error = exc
            if attempt < len(RETRY_DELAYS_SECONDS):
                sleep_fn(RETRY_DELAYS_SECONDS[attempt])

    assert last_error is not None
    raise last_error
