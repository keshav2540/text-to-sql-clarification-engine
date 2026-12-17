"""Parse and validate LLM JSON output into AgentResponse with one retry."""

from __future__ import annotations

import json
from typing import Callable

from pydantic import ValidationError

from app.models.agent_response import AgentResponse

RETRY_NUDGE = "Your previous output was invalid. Return valid JSON only matching the required schema."


class ResponseParseError(ValueError):
    """Raised when LLM output cannot be parsed into AgentResponse after retry."""


def _strip_code_fences(raw_text: str) -> str:
    """Remove surrounding markdown code fences if present."""
    text = raw_text.strip()
    if text.startswith("```"):
        lines = text.splitlines()
        if len(lines) >= 2 and lines[-1].strip().startswith("```"):
            lines = lines[1:-1]
        elif len(lines) >= 1:
            lines = lines[1:]
        text = "\n".join(lines).strip()
    return text


def _try_parse(raw_text: str) -> AgentResponse:
    cleaned = _strip_code_fences(raw_text)
    data = json.loads(cleaned)
    return AgentResponse.model_validate(data)


def parse_agent_response(
    raw_text: str,
    retry_fn: Callable[[list[dict[str, str]]], str] | None = None,
    messages: list[dict[str, str]] | None = None,
) -> AgentResponse:
    """Parse raw JSON text into AgentResponse; retry once with JSON-only nudge on failure."""
    try:
        return _try_parse(raw_text)
    except (json.JSONDecodeError, ValidationError) as first_exc:
        if retry_fn is None or messages is None:
            raise ResponseParseError(f"Invalid agent response JSON: {first_exc}") from first_exc

        retry_messages = [
            *messages,
            {"role": "assistant", "content": raw_text},
            {"role": "user", "content": RETRY_NUDGE},
        ]
        second_raw = retry_fn(retry_messages)
        try:
            return _try_parse(second_raw)
        except (json.JSONDecodeError, ValidationError) as second_exc:
            raise ResponseParseError(
                f"Invalid agent response JSON after retry: {second_exc}"
            ) from second_exc
