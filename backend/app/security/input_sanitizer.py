"""Sanitize and validate user chat messages before processing."""

from __future__ import annotations

import re

from app.config import MAX_MESSAGE_LEN

_CONTROL_CHARS_RE = re.compile(r"[\x00-\x08\x0b\x0c\x0e-\x1f\x7f]")
_WHITESPACE_RE = re.compile(r"\s+")


def sanitize_input(message: str, max_length: int = MAX_MESSAGE_LEN) -> str:
    """Trim, strip control characters, and enforce length limits on user input."""
    if not isinstance(message, str):
        raise ValueError("Message must be text.")

    cleaned = _CONTROL_CHARS_RE.sub("", message)
    cleaned = _WHITESPACE_RE.sub(" ", cleaned).strip()

    if not cleaned:
        raise ValueError("Message cannot be empty.")

    if len(cleaned) > max_length:
        raise ValueError(
            f"Message is too long ({len(cleaned)} characters). Maximum allowed is {max_length}."
        )

    return cleaned
