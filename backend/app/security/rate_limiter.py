"""Per-IP in-memory sliding-window rate limiter."""

from __future__ import annotations

import threading
import time
from collections import defaultdict, deque
from typing import Callable

from app.config import RATE_LIMIT_PER_MIN


class RateLimitExceededError(Exception):
    """Raised when a client exceeds the allowed request rate."""


class RateLimiter:
    """Thread-safe sliding-window per-key rate limiter."""

    def __init__(
        self,
        max_requests: int = RATE_LIMIT_PER_MIN,
        window_seconds: float = 60.0,
        clock: Callable[[], float] | None = None,
    ) -> None:
        self.max_requests = max_requests
        self.window_seconds = window_seconds
        self._clock = clock or time.monotonic
        self._hits: dict[str, deque[float]] = defaultdict(deque)
        self._lock = threading.Lock()

    def check(self, key: str) -> None:
        """Record a hit for key or raise RateLimitExceededError if limit exceeded."""
        now = self._clock()
        cutoff = now - self.window_seconds

        with self._lock:
            bucket = self._hits[key]
            while bucket and bucket[0] <= cutoff:
                bucket.popleft()

            if len(bucket) >= self.max_requests:
                raise RateLimitExceededError(
                    "Too many requests. Please wait a moment before asking another question."
                )

            bucket.append(now)


default_rate_limiter = RateLimiter()
