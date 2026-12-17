"""Sample distinct values from low-cardinality text columns to guide LLM SQL."""

from __future__ import annotations

import threading
import time

from psycopg import sql

from app.db.connection import get_connection
from app.models.api_models import SchemaResponse

_TEXT_TYPES = {"text", "character varying", "character", "varchar", "char", "user-defined"}
_CACHE_TTL_SECONDS = 300.0
_lock = threading.Lock()
_cached_samples: dict[str, dict[str, list[str]]] | None = None
_cached_at: float = 0.0


def sample_low_cardinality_values(
    schema: SchemaResponse,
    max_distinct: int = 12,
    force_refresh: bool = False,
) -> dict[str, dict[str, list[str]]]:
    """Return {table: {column: [distinct values]}} for low-cardinality text columns."""
    global _cached_samples, _cached_at
    now = time.monotonic()

    with _lock:
        if (
            not force_refresh
            and _cached_samples is not None
            and (now - _cached_at) < _CACHE_TTL_SECONDS
        ):
            return _cached_samples

    samples: dict[str, dict[str, list[str]]] = {}
    with get_connection() as conn:
        try:
            with conn.cursor() as cur:
                cur.execute("SET TRANSACTION READ ONLY;")
                for table in schema.tables:
                    for col in table.columns:
                        if col.type.lower() not in _TEXT_TYPES:
                            continue
                        query = sql.SQL(
                            "SELECT DISTINCT {col}::text FROM public.{tbl} "
                            "WHERE {col} IS NOT NULL ORDER BY 1 LIMIT %s;"
                        ).format(
                            col=sql.Identifier(col.name),
                            tbl=sql.Identifier(table.name),
                        )
                        cur.execute(query, (max_distinct + 1,))
                        vals = [str(row[0]) for row in cur.fetchall()]
                        if 0 < len(vals) <= max_distinct:
                            samples.setdefault(table.name, {})[col.name] = vals
        finally:
            try:
                conn.rollback()
            except Exception:
                pass

    with _lock:
        _cached_samples = samples
        _cached_at = time.monotonic()
    return samples
