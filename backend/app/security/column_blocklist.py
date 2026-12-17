"""Block queries referencing sensitive or restricted columns."""

from __future__ import annotations

from typing import Iterable

from sqlglot import exp


def check_column_blocklist(
    ast: exp.Expression, blocked_columns: Iterable[str]
) -> None:
    """Reject queries referencing any column in blocked_columns."""
    blocked = {col.strip().lower() for col in blocked_columns if col and col.strip()}
    if not blocked:
        return

    for column in ast.find_all(exp.Column):
        col_name = (column.name or "").strip().lower()
        if col_name in blocked:
            raise ValueError(f"Access to column '{column.name}' is not allowed.")
