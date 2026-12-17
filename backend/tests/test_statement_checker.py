"""Unit tests for statement_checker."""

import pytest

from app.security.statement_checker import check_single_select


def test_allows_simple_select() -> None:
    ast = check_single_select("SELECT customer_id, full_name FROM customers")
    assert ast is not None


def test_allows_cte_select() -> None:
    ast = check_single_select(
        "WITH top_c AS (SELECT customer_id FROM orders) SELECT * FROM top_c"
    )
    assert ast is not None


def test_rejects_chained_statements() -> None:
    with pytest.raises(ValueError):
        check_single_select("SELECT 1; DROP TABLE customers")


def test_rejects_non_select_top_level() -> None:
    for query in (
        "DROP TABLE customers",
        "DELETE FROM customers",
        "UPDATE customers SET city = 'Mumbai'",
        "INSERT INTO customers (full_name) VALUES ('x')",
    ):
        with pytest.raises(ValueError):
            check_single_select(query)


def test_rejects_empty_sql() -> None:
    with pytest.raises(ValueError):
        check_single_select("   ")
