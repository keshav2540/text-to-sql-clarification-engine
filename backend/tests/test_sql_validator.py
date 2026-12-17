"""End-to-end unit tests for sql_validator."""

import pytest

from app.security.sql_validator import UnsafeSQLError, validate_sql

ALLOWED = {"customers", "products", "orders", "order_items"}


def test_valid_select_join_group_by() -> None:
    sql = """
    SELECT c.full_name, SUM(oi.quantity * oi.unit_price) AS revenue
    FROM customers c
    JOIN orders o ON o.customer_id = c.customer_id
    JOIN order_items oi ON oi.order_id = o.order_id
    WHERE o.status = 'completed'
    GROUP BY c.full_name
    ORDER BY revenue DESC
    """
    safe = validate_sql(sql, allowed_tables=ALLOWED)
    assert "SELECT" in safe
    assert "LIMIT 100" in safe


def test_valid_cte_query() -> None:
    sql = """
    WITH city_counts AS (
        SELECT city, COUNT(*) AS cnt FROM customers GROUP BY city
    )
    SELECT city, cnt FROM city_counts ORDER BY cnt DESC LIMIT 10
    """
    safe = validate_sql(sql, allowed_tables=ALLOWED)
    assert "LIMIT 10" in safe


@pytest.mark.parametrize(
    "bad_sql",
    [
        "DROP TABLE customers",
        "DELETE FROM customers",
        "UPDATE customers SET city = 'X'",
        "INSERT INTO customers (full_name) VALUES ('X')",
        "SELECT 1; DROP TABLE customers",
        "SELECT pg_sleep(5)",
        "SELECT * FROM pg_user",
        "SELECT * FROM information_schema.tables",
        "SELECT * FROM unknown_table",
        "SELECT * FROM customers; /* hidden */ DROP TABLE customers",
        "SEL/*bypass*/ECT * FROM customers",
        "SELECT * FROM customers -- comment\n; DELETE FROM customers",
        "WITH x AS (DELETE FROM customers RETURNING *) SELECT * FROM x",
    ],
)
def test_rejects_unsafe_and_malicious_queries(bad_sql: str) -> None:
    with pytest.raises(UnsafeSQLError):
        validate_sql(bad_sql, allowed_tables=ALLOWED)


def test_column_blocklist_enforced() -> None:
    with pytest.raises(UnsafeSQLError):
        validate_sql(
            "SELECT full_name, email FROM customers",
            allowed_tables=ALLOWED,
            blocked_columns={"email"},
        )
