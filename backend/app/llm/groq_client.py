"""Groq API client wrapper configured for JSON responses."""

from __future__ import annotations

import logging
import threading
import time

from groq import APIError, Groq, NotFoundError, RateLimitError

from app.config import FALLBACK_MODELS, MODEL_NAME, get_groq_api_key

logger = logging.getLogger("ask_your_data")

_lock = threading.Lock()
_thread_local = threading.local()
_unavailable_models: set[str] = set()
_client: Groq | None = None


def _get_client() -> Groq:
    """Return a cached Groq client instance for connection reuse."""
    global _client
    with _lock:
        if _client is None:
            _client = Groq(api_key=get_groq_api_key(), max_retries=1)
        return _client


def get_last_model() -> str | None:
    """Return the Groq model name that served the most recent call on this thread."""
    return getattr(_thread_local, "last_model", None)


def _is_daily_limit(exc: RateLimitError) -> bool:
    text = str(exc).lower()
    return "requests per day" in text or "rpd" in text


def call_groq_json(
    messages: list[dict[str, str]],
    model: str = MODEL_NAME,
    temperature: float = 0.0,
) -> str:
    """Call Groq Chat Completions API in JSON mode (temperature=0) and log the model."""
    _ = temperature  # Enforced to 0 for reproducible evaluation.
    _thread_local.last_model = None
    client = _get_client()
    all_candidates = [model, *(fb for fb in FALLBACK_MODELS if fb != model)]
    with _lock:
        candidates = [m for m in all_candidates if m not in _unavailable_models]
    if not candidates:
        candidates = all_candidates

    last_error: APIError | None = None

    for candidate in candidates:
        try:
            completion = client.chat.completions.create(
                model=candidate,
                messages=messages,
                response_format={"type": "json_object"},
                temperature=0,
            )
            _thread_local.last_model = candidate
            logger.info("Groq call answered by model '%s'", candidate)
            content = completion.choices[0].message.content
            return content or ""
        except NotFoundError as exc:
            last_error = exc
            with _lock:
                _unavailable_models.add(candidate)
            logger.warning("Groq model '%s' unavailable; trying fallback.", candidate)
        except RateLimitError as exc:
            last_error = exc
            if _is_daily_limit(exc):
                with _lock:
                    _unavailable_models.add(candidate)
                logger.warning("Groq model '%s' daily RPD exhausted; trying fallback.", candidate)
            else:
                logger.warning("Groq model '%s' rate-limited; trying fallback.", candidate)
                time.sleep(1.5)

    assert last_error is not None
    raise last_error
