"""Verify that SQL contains exactly one top-level SELECT statement."""

from __future__ import annotations

import sqlglot
from sqlglot import exp
from sqlglot.errors import ParseError


def check_single_select(sql: str) -> exp.Expression:
    """Parse SQL and ensure it is exactly one top-level SELECT (CTEs/set-ops allowed)."""
    if not sql or not sql.strip():
        raise ValueError("SQL query cannot be empty.")

    try:
        statements = sqlglot.parse(sql, read="postgres")
    except ParseError as exc:
        raise ValueError(f"Invalid SQL syntax: {exc}") from exc

    non_empty = [stmt for stmt in statements if stmt is not None]
    if len(non_empty) != 1:
        raise ValueError("Only a single SQL statement is allowed.")

    ast = non_empty[0]
    allowed_top_level = (exp.Select, exp.Union, exp.Intersect, exp.Except)
    if not isinstance(ast, allowed_top_level):
        raise ValueError(
            f"Only SELECT statements are allowed, got '{type(ast).__name__}'."
        )

    return ast
