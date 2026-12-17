"""Unit tests for forbidden_nodes."""

import pytest
import sqlglot

from app.security.forbidden_nodes import check_forbidden_nodes


def test_allows_select_join_group_by_cte() -> None:
    sql = """
    WITH completed AS (
        SELECT customer_id, order_id
        FROM orders
        WHERE status = 'completed'
    )
    SELECT c.full_name, COUNT(o.order_id) AS order_count
    FROM customers c
    JOIN completed o ON o.customer_id = c.customer_id
    GROUP BY c.full_name
    """
    ast = sqlglot.parse_one(sql, read="postgres")
    check_forbidden_nodes(ast)


def test_rejects_cte_with_delete_returning() -> None:
    sql = "WITH x AS (DELETE FROM customers RETURNING *) SELECT * FROM x"
    ast = sqlglot.parse_one(sql, read="postgres")
    with pytest.raises(ValueError):
        check_forbidden_nodes(ast)


@pytest.mark.parametrize(
    "sql",
    [
        "DROP TABLE customers",
        "DELETE FROM customers",
        "UPDATE customers SET city = 'Delhi'",
        "INSERT INTO customers (full_name) VALUES ('Test')",
        "ALTER TABLE customers ADD COLUMN foo TEXT",
        "CREATE TABLE evil (id INT)",
        "TRUNCATE TABLE customers",
        "SELECT * INTO new_tbl FROM customers",
        "SELECT * FROM customers FOR UPDATE",
    ],
)
def test_rejects_forbidden_statements_and_clauses(sql: str) -> None:
    ast = sqlglot.parse_one(sql, read="postgres")
    with pytest.raises(ValueError):
        check_forbidden_nodes(ast)
