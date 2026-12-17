"""Enforce that queries only reference discovered user tables (and CTE aliases)."""

from __future__ import annotations

from typing import Iterable

from sqlglot import exp

_BLOCKED_SCHEMAS = {
    "pg_catalog",
    "information_schema",
    "pg_toast",
    "pg_temp",
}


def check_table_allowlist(
    ast: exp.Expression, allowed_tables: Iterable[str]
) -> None:
    """Reject system catalogs, other schemas, and any table not in allowed_tables."""
    allowed = {t.strip().lower() for t in allowed_tables if t and t.strip()}
    cte_names = {
        cte.alias_or_name.strip().lower()
        for cte in ast.find_all(exp.CTE)
        if cte.alias_or_name
    }

    for table in ast.find_all(exp.Table):
        catalog = (table.catalog or "").strip().lower()
        schema = (table.db or "").strip().lower()
        name = (table.name or "").strip().lower()

        if catalog:
            raise ValueError(f"Catalog-qualified table '{table.sql()}' is not allowed.")

        if schema:
            if schema in _BLOCKED_SCHEMAS or schema.startswith("pg_"):
                raise ValueError(f"Access to system schema '{schema}' is not allowed.")
            if schema != "public":
                raise ValueError(f"Access to schema '{schema}' is not allowed.")

        if not name:
            raise ValueError("Unnamed table reference is not allowed.")

        if name.startswith("pg_") or name == "information_schema":
            raise ValueError(f"Access to system table '{name}' is not allowed.")

        # A schema-qualified reference like public.cte_name must be a real table.
        is_cte = not schema and name in cte_names
        if not is_cte and name not in allowed:
            raise ValueError(f"Table '{name}' is not in the allowed schema.")
