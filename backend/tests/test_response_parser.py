"""Unit tests for response_parser."""

import pytest

from app.llm.response_parser import RETRY_NUDGE, ResponseParseError, parse_agent_response


def test_parses_clarification_json() -> None:
    raw = """
    {
      "status": "needs_clarification",
      "ambiguity_reason": "What does 'best customer' mean?",
      "clarifying_questions": [
        "Best by total revenue (completed orders only)",
        "Best by number of orders"
      ],
      "sql_query": null,
      "explanation": null,
      "reply": null
    }
    """
    resp = parse_agent_response(raw)
    assert resp.status == "needs_clarification"
    assert len(resp.clarifying_questions) == 2


def test_parses_markdown_fenced_json() -> None:
    raw = '```json\n{"status": "chitchat", "reply": "Hi there!"}\n```'
    resp = parse_agent_response(raw)
    assert resp.status == "chitchat"
    assert resp.reply == "Hi there!"


def test_coerces_null_clarifying_questions() -> None:
    raw = '{"status": "ready_to_query", "clarifying_questions": null, "sql_query": "SELECT 1 LIMIT 1"}'
    resp = parse_agent_response(raw)
    assert resp.status == "ready_to_query"
    assert resp.clarifying_questions == []


def test_retries_once_on_invalid_json() -> None:
    calls: list[list[dict[str, str]]] = []

    def fake_retry(messages: list[dict[str, str]]) -> str:
        calls.append(messages)
        return '{"status": "ready_to_query", "sql_query": "SELECT 1 LIMIT 1", "explanation": "ok"}'

    resp = parse_agent_response(
        "not valid json",
        retry_fn=fake_retry,
        messages=[{"role": "user", "content": "hi"}],
    )
    assert resp.status == "ready_to_query"
    assert len(calls) == 1
    assert calls[0][-1]["content"] == RETRY_NUDGE


def test_raises_after_failed_retry() -> None:
    def bad_retry(_messages: list[dict[str, str]]) -> str:
        return "still broken"

    with pytest.raises(ResponseParseError):
        parse_agent_response(
            "broken",
            retry_fn=bad_retry,
            messages=[{"role": "user", "content": "hi"}],
        )
