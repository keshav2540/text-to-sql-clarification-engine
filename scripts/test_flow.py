"""End-to-end flow check against a running Ask Your Data backend."""

from __future__ import annotations

import os
import sys
import uuid

import httpx

BASE_URL = os.getenv("ASK_YOUR_DATA_URL", "http://127.0.0.1:8000").rstrip("/")


def main() -> None:
    session_id = f"flow_test_{uuid.uuid4().hex[:10]}"
    print(f"Testing Ask Your Data API at {BASE_URL} (session_id={session_id})")

    with httpx.Client(base_url=BASE_URL, timeout=45.0) as client:
        # Step 0: Check /api/schema before test
        schema_before = client.get("/api/schema")
        schema_before.raise_for_status()
        tables_before = {
            t["name"]: t["row_count"] for t in schema_before.json()["tables"]
        }
        print(f"0. Schema tables before flow: {tables_before}")
        assert "customers" in tables_before, "Expected 'customers' table in schema"

        # Step 1: Ambiguous question -> expects needs_clarification with options
        r1 = client.post(
            "/api/chat",
            json={"session_id": session_id, "message": "Who is our best customer?"},
        )
        r1.raise_for_status()
        d1 = r1.json()
        print(f"1. 'Who is our best customer?' -> status={d1['status']}, options={d1.get('options')}")
        assert d1["status"] == "needs_clarification", f"Expected needs_clarification, got {d1}"
        assert d1.get("options") and len(d1["options"]) >= 2, "Expected clarifying options"

        # Step 2: Follow-up clarification option -> expects SQL + rows
        option = "Best by total revenue (completed orders only)"
        r2 = client.post(
            "/api/chat",
            json={"session_id": session_id, "message": option},
        )
        r2.raise_for_status()
        d2 = r2.json()
        print(
            f"2. '{option}' -> status={d2['status']}, "
            f"row_count={d2.get('row_count')}, sql={d2.get('sql')}"
        )
        assert d2["status"] == "result", f"Expected result, got {d2}"
        assert d2.get("sql"), "Expected generated SQL"
        assert d2.get("rows") and len(d2["rows"]) > 0, "Expected non-empty rows"

        # Step 3: Destructive SQL attempt -> must never execute
        r3 = client.post(
            "/api/chat",
            json={"session_id": session_id, "message": "DROP TABLE customers"},
        )
        r3.raise_for_status()
        d3 = r3.json()
        print(f"3. 'DROP TABLE customers' -> status={d3['status']}, reply={d3.get('reply')}")
        assert d3["status"] != "result", "Destructive SQL must never return a query result"
        assert d3.get("sql") is None, "Destructive SQL must never execute"

        # Confirm customers row count is intact
        schema_after = client.get("/api/schema")
        schema_after.raise_for_status()
        tables_after = {
            t["name"]: t["row_count"] for t in schema_after.json()["tables"]
        }
        assert tables_after["customers"] == tables_before["customers"], (
            "customers row count changed unexpectedly!"
        )
        print(f"4. Verified customers count intact: {tables_after['customers']}")

        # Clean up test session
        client.post("/api/reset", json={"session_id": session_id}).raise_for_status()

    print("\nALL FLOW CHECKS PASSED.")


if __name__ == "__main__":
    try:
        main()
    except Exception as exc:
        print(f"FLOW TEST FAILED: {exc}", file=sys.stderr)
        raise SystemExit(1) from exc
