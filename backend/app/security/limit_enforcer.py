"""Enforce an upper bound on the number of rows returned by a SELECT query."""

from __future__ import annotations

from sqlglot import exp

from app.config import MAX_ROWS


def enforce_limit(ast: exp.Expression, max_rows: int = MAX_ROWS) -> exp.Expression:
    """Add LIMIT max_rows if missing, or cap any larger/non-literal LIMIT."""
    limit_node = ast.args.get("limit")

    if limit_node is None:
        ast.set("limit", exp.Limit(expression=exp.Literal.number(max_rows)))
        return ast

    limit_expr = limit_node.expression
    if isinstance(limit_expr, exp.Literal) and limit_expr.is_int:
        current_limit = int(limit_expr.this)
        if 1 <= current_limit <= max_rows:
            return ast

    limit_node.set("expression", exp.Literal.number(max_rows))
    return ast
