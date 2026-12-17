"""Map internal exceptions to safe, generic user-facing error messages."""

from __future__ import annotations

import logging

import psycopg
from groq import APIConnectionError, APITimeoutError, RateLimitError

from app.security.rate_limiter import RateLimitExceededError
from app.security.sql_validator import UnsafeSQLError

logger = logging.getLogger("ask_your_data")


def classify_error(exc: Exception) -> str:
    """Classify an exception for evaluation/monitoring without exposing secrets."""
    if isinstance(exc, (RateLimitError, RateLimitExceededError)):
        return "rate_limit"
    if isinstance(exc, (psycopg.OperationalError, APIConnectionError, APITimeoutError, ConnectionError, TimeoutError)):
        return "connection"
    if isinstance(exc, UnsafeSQLError):
        return "unsafe_sql"
    if isinstance(exc, ValueError):
        return "validation"
    return "error"


def to_user_message(exc: Exception) -> str:
    """Log internal exception server-side and return a generic safe message."""
    logger.warning("Handled error (%s): %s", type(exc).__name__, exc)

    if isinstance(exc, (RateLimitExceededError, RateLimitError)):
        return "You are sending requests too quickly. Please wait a minute and try again."
    if isinstance(exc, UnsafeSQLError):
        return (
            "I can only run safe read-only SELECT queries against the known database tables."
        )
    if isinstance(exc, ValueError):
        msg = str(exc)
        if "Message" in msg:
            return msg
        return "Your request could not be processed. Please rephrase your question."
    return (
        "Something went wrong while answering your question. "
        "Please try rephrasing or try again in a moment."
    )
