"""Block dangerous or administrative PostgreSQL functions in SQL AST."""

from __future__ import annotations

from sqlglot import exp

BLOCKED_FUNCTIONS: set[str] = {
    "pg_sleep",
    "pg_sleep_for",
    "pg_sleep_until",
    "pg_read_file",
    "pg_read_binary_file",
    "pg_ls_dir",
    "pg_stat_file",
    "dblink",
    "dblink_exec",
    "dblink_connect",
    "dblink_connect_u",
    "dblink_send_query",
    "set_config",
    "current_setting",
    "pg_terminate_backend",
    "pg_cancel_backend",
    "pg_reload_conf",
    "pg_rotate_logfile",
    "pg_user",
    "query_to_xml",
    "inet_server_addr",
    "inet_server_port",
}


def _extract_function_name(node: exp.Func) -> str:
    """Return normalized lowercase function name from a sqlglot Func node."""
    if isinstance(node, exp.Anonymous):
        return (node.name or "").strip().lower()
    sql_name = node.sql_name()
    if sql_name:
        return sql_name.strip().lower()
    return type(node).__name__.strip().lower()


def check_function_blocklist(ast: exp.Expression) -> None:
    """Reject calls to blocked or large-object (`lo_*`) PostgreSQL functions."""
    for func in ast.find_all(exp.Func):
        name = _extract_function_name(func)
        if name in BLOCKED_FUNCTIONS or name.startswith("lo_") or name.startswith("dblink"):
            raise ValueError(f"Function '{name}' is not allowed.")

    # Also reject bare `pg_user` keyword/identifier references (e.g. `SELECT pg_user`).
    for ident in ast.find_all((exp.Column, exp.Var)):
        ident_name = (ident.name or "").strip().lower()
        if ident_name == "pg_user":
            raise ValueError("Reference to 'pg_user' is not allowed.")
