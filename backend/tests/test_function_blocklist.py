"""Unit tests for function_blocklist."""

import pytest
import sqlglot

from app.security.function_blocklist import check_function_blocklist


def test_allows_safe_aggregate_functions() -> None:
    ast = sqlglot.parse_one(
        "SELECT COUNT(*), SUM(price), COALESCE(city, 'Unknown') FROM customers",
        read="postgres",
    )
    check_function_blocklist(ast)


@pytest.mark.parametrize(
    "sql",
    [
        "SELECT pg_sleep(5)",
        "SELECT * FROM (SELECT pg_sleep(1)) t",
        "SELECT pg_read_file('/etc/passwd')",
        "SELECT pg_ls_dir('.')",
        "SELECT dblink('dbname=test', 'SELECT 1')",
        "SELECT lo_import('/etc/passwd')",
        "SELECT set_config('log_statement', 'all', false)",
        "SELECT current_setting('is_superuser')",
        "SELECT pg_terminate_backend(1234)",
        "SELECT pg_user",
    ],
)
def test_rejects_dangerous_functions(sql: str) -> None:
    ast = sqlglot.parse_one(sql, read="postgres")
    with pytest.raises(ValueError):
        check_function_blocklist(ast)
