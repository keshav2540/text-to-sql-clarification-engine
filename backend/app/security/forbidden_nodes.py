"""Reject any mutating, DDL, DCL, or procedural nodes anywhere in the SQL AST."""

from __future__ import annotations

from sqlglot import exp

_FORBIDDEN_NODE_NAMES = (
    "Insert",
    "Update",
    "Delete",
    "Drop",
    "Alter",
    "Create",
    "TruncateTable",
    "Grant",
    "Revoke",
    "Copy",
    "Set",
    "SetItem",
    "Call",
    "Do",
    "Command",
    "Merge",
    "Into",
    "Lock",
    "Transaction",
    "Commit",
    "Rollback",
    "Execute",
    "Prepare",
    "Deallocate",
)

FORBIDDEN_NODES: tuple[type[exp.Expression], ...] = tuple(
    cls for name in _FORBIDDEN_NODE_NAMES if (cls := getattr(exp, name, None)) is not None
)


def check_forbidden_nodes(ast: exp.Expression) -> None:
    """Walk the AST and raise ValueError if any forbidden statement/node is present."""
    for node in ast.walk():
        if isinstance(node, FORBIDDEN_NODES):
            raise ValueError(
                f"Forbidden SQL operation detected: '{type(node).__name__}'."
            )
