"""Orchestrate all SQL security checks and return sanitized PostgreSQL SQL."""

from __future__ import annotations

from typing import Iterable

from app.config import BLOCKED_COLUMNS, MAX_ROWS
from app.security.column_blocklist import check_column_blocklist
from app.security.comment_stripper import strip_sql_comments
from app.security.forbidden_nodes import check_forbidden_nodes
from app.security.function_blocklist import check_function_blocklist
from app.security.limit_enforcer import enforce_limit
from app.security.statement_checker import check_single_select
from app.security.table_allowlist import check_table_allowlist


class UnsafeSQLError(ValueError):
    """Raised when generated SQL fails any security validation check."""


def validate_sql(
    raw_sql: str,
    allowed_tables: Iterable[str],
    blocked_columns: Iterable[str] = BLOCKED_COLUMNS,
    max_rows: int = MAX_ROWS,
) -> str:
    """Validate raw SQL through all security checks and return safe SQL."""
    try:
        cleaned = strip_sql_comments(raw_sql)
        ast = check_single_select(cleaned)
        check_forbidden_nodes(ast)
        check_table_allowlist(ast, allowed_tables)
        check_function_blocklist(ast)
        check_column_blocklist(ast, blocked_columns)
        bounded_ast = enforce_limit(ast, max_rows=max_rows)
        return bounded_ast.sql(dialect="postgres")
    except UnsafeSQLError:
        raise
    except ValueError as exc:
        raise UnsafeSQLError(str(exc)) from exc
