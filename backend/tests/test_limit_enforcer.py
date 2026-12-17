"""Unit tests for limit_enforcer."""

import sqlglot

from app.security.limit_enforcer import enforce_limit


def test_adds_limit_when_missing() -> None:
    ast = sqlglot.parse_one("SELECT * FROM customers", read="postgres")
    bounded = enforce_limit(ast, max_rows=100)
    assert "LIMIT 100" in bounded.sql(dialect="postgres")


def test_preserves_smaller_limit() -> None:
    ast = sqlglot.parse_one("SELECT * FROM customers LIMIT 5", read="postgres")
    bounded = enforce_limit(ast, max_rows=100)
    assert "LIMIT 5" in bounded.sql(dialect="postgres")


def test_caps_larger_limit() -> None:
    ast = sqlglot.parse_one("SELECT * FROM customers LIMIT 5000", read="postgres")
    bounded = enforce_limit(ast, max_rows=100)
    sql = bounded.sql(dialect="postgres")
    assert "LIMIT 100" in sql
    assert "5000" not in sql


def test_caps_limit_all() -> None:
    ast = sqlglot.parse_one("SELECT * FROM customers LIMIT ALL", read="postgres")
    bounded = enforce_limit(ast, max_rows=100)
    sql = bounded.sql(dialect="postgres")
    assert "LIMIT 100" in sql
