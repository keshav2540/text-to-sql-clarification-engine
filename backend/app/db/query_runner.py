"""Execute validated SQL inside a read-only PostgreSQL transaction with timeout."""

from __future__ import annotations

from typing import Any

from app.config import MAX_ROWS, QUERY_TIMEOUT_MS
from app.db.connection import get_connection


class QueryExecutionError(Exception):
    """Raised when PostgreSQL fails to execute a validated read-only query."""


def run_readonly_query(
    sql: str,
    timeout_ms: int = QUERY_TIMEOUT_MS,
    max_rows: int = MAX_ROWS,
) -> tuple[list[str], list[list[Any]]]:
    """Run SQL in a READ ONLY transaction with SET LOCAL statement_timeout and rollback."""
    with get_connection() as conn:
        try:
            with conn.cursor() as cur:
                cur.execute("SET TRANSACTION READ ONLY;")
                cur.execute(f"SET LOCAL statement_timeout = {int(timeout_ms)};")
                cur.execute(sql)
                columns = [desc.name for desc in cur.description] if cur.description else []
                fetched = cur.fetchmany(max_rows) if cur.description else []
                rows = [list(row) for row in fetched]
                return columns, rows
        except Exception as exc:
            raise QueryExecutionError(str(exc)) from exc
        finally:
            try:
                conn.rollback()
            except Exception:
                pass
