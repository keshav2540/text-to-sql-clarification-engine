"""Thread-safe in-memory conversation history store per session_id."""

from __future__ import annotations

import threading
from collections import defaultdict

MAX_TURNS = 10
MAX_MESSAGES = MAX_TURNS * 2


class SessionStore:
    """Stores recent chat turns per session_id in memory."""

    def __init__(self, max_turns: int = MAX_TURNS) -> None:
        self._max_messages = max_turns * 2
        self._sessions: dict[str, list[dict[str, str]]] = defaultdict(list)
        self._lock = threading.Lock()

    def get_history(self, session_id: str) -> list[dict[str, str]]:
        """Return a shallow copy of conversation messages for session_id."""
        with self._lock:
            return [dict(msg) for msg in self._sessions.get(session_id, [])]

    def append_message(self, session_id: str, role: str, content: str) -> None:
        """Append a message turn and trim history to the latest max_turns."""
        if not content:
            return
        with self._lock:
            history = self._sessions[session_id]
            history.append({"role": role, "content": content})
            if len(history) > self._max_messages:
                self._sessions[session_id] = history[-self._max_messages :]

    def reset(self, session_id: str) -> None:
        """Clear stored history for session_id."""
        with self._lock:
            self._sessions.pop(session_id, None)


session_store = SessionStore()
