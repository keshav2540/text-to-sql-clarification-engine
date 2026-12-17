"""Load and cache PostgreSQL table, column, PK, FK, and row count metadata."""

from __future__ import annotations

import threading
import time

from psycopg import sql

from app.db.connection import get_connection
from app.models.api_models import ColumnInfo, SchemaResponse, TableInfo

_CACHE_TTL_SECONDS = 300.0
_lock = threading.Lock()
_cached_schema: SchemaResponse | None = None
_cached_at: float = 0.0

_COLUMNS_SQL = """
SELECT
    c.table_name,
    c.column_name,
    c.data_type
FROM information_schema.columns c
JOIN information_schema.tables t
  ON t.table_schema = c.table_schema
 AND t.table_name = c.table_name
WHERE c.table_schema = 'public'
  AND t.table_type = 'BASE TABLE'
ORDER BY c.table_name, c.ordinal_position;
"""

_PK_SQL = """
SELECT
    kcu.table_name,
    kcu.column_name
FROM information_schema.table_constraints tc
JOIN information_schema.key_column_usage kcu
  ON tc.constraint_name = kcu.constraint_name
 AND tc.table_schema = kcu.table_schema
WHERE tc.constraint_type = 'PRIMARY KEY'
  AND tc.table_schema = 'public';
"""

_FK_SQL = """
SELECT
    kcu.table_name,
    kcu.column_name,
    ccu.table_name AS foreign_table_name,
    ccu.column_name AS foreign_column_name
FROM information_schema.table_constraints tc
JOIN information_schema.key_column_usage kcu
  ON tc.constraint_name = kcu.constraint_name
 AND tc.table_schema = kcu.table_schema
JOIN information_schema.constraint_column_usage ccu
  ON ccu.constraint_name = tc.constraint_name
 AND ccu.table_schema = tc.table_schema
WHERE tc.constraint_type = 'FOREIGN KEY'
  AND tc.table_schema = 'public';
"""


def _fetch_schema_from_db() -> SchemaResponse:
    """Query information_schema and table row counts from PostgreSQL."""
    with get_connection() as conn:
        try:
            with conn.cursor() as cur:
                cur.execute("SET TRANSACTION READ ONLY;")
                cur.execute(_COLUMNS_SQL)
                col_rows = cur.fetchall()

                cur.execute(_PK_SQL)
                pk_pairs = {(row[0], row[1]) for row in cur.fetchall()}

                cur.execute(_FK_SQL)
                fk_map = {
                    (row[0], row[1]): f"{row[2]}.{row[3]}" for row in cur.fetchall()
                }

                tables_dict: dict[str, list[ColumnInfo]] = {}
                for table_name, column_name, data_type in col_rows:
                    ref = fk_map.get((table_name, column_name))
                    col = ColumnInfo(
                        name=column_name,
                        type=data_type,
                        is_pk=(table_name, column_name) in pk_pairs,
                        is_fk=ref is not None,
                        references=ref,
                    )
                    tables_dict.setdefault(table_name, []).append(col)

                table_infos: list[TableInfo] = []
                for table_name, cols in tables_dict.items():
                    cur.execute(
                        sql.SQL("SELECT COUNT(*) FROM public.{};").format(
                            sql.Identifier(table_name)
                        )
                    )
                    row_count = int(cur.fetchone()[0])
                    table_infos.append(
                        TableInfo(name=table_name, row_count=row_count, columns=cols)
                    )

                return SchemaResponse(tables=table_infos)
        finally:
            try:
                conn.rollback()
            except Exception:
                pass


def load_schema(force_refresh: bool = False) -> SchemaResponse:
    """Return cached PostgreSQL schema metadata, refreshing when expired."""
    global _cached_schema, _cached_at
    now = time.monotonic()

    with _lock:
        if (
            not force_refresh
            and _cached_schema is not None
            and (now - _cached_at) < _CACHE_TTL_SECONDS
        ):
            return _cached_schema

    schema = _fetch_schema_from_db()
    with _lock:
        _cached_schema = schema
        _cached_at = time.monotonic()
    return schema


def get_allowed_table_names(force_refresh: bool = False) -> set[str]:
    """Return lowercase names of all discovered user tables."""
    schema = load_schema(force_refresh=force_refresh)
    return {table.name.lower() for table in schema.tables}
