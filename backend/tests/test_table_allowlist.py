"""Unit tests for table_allowlist."""

import pytest
import sqlglot

from app.security.table_allowlist import check_table_allowlist

ALLOWED = {"customers", "products", "orders", "order_items"}


def test_allows_discovered_tables_and_ctes() -> None:
    sql = """
    WITH recent_orders AS (
        SELECT customer_id, order_id FROM orders
    )
    SELECT c.full_name, r.order_id
    FROM public.customers c
    JOIN recent_orders r ON r.customer_id = c.customer_id
    """
    ast = sqlglot.parse_one(sql, read="postgres")
    check_table_allowlist(ast, ALLOWED)


@pytest.mark.parametrize(
    "sql",
    [
        "SELECT * FROM secret_table",
        "SELECT * FROM information_schema.tables",
        "SELECT * FROM pg_catalog.pg_tables",
        "SELECT * FROM pg_user",
        "SELECT * FROM pg_stat_activity",
        "SELECT * FROM private.customers",
    ],
)
def test_rejects_system_and_unknown_tables(sql: str) -> None:
    ast = sqlglot.parse_one(sql, read="postgres")
    with pytest.raises(ValueError):
        check_table_allowlist(ast, ALLOWED)
