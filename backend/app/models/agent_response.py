"""Pydantic model representing the structured response from the LLM agent."""

from __future__ import annotations

from typing import Any, List, Literal, Optional

from pydantic import BaseModel, Field, field_validator


class AgentResponse(BaseModel):
    """Structured JSON output expected from the Groq LLM."""

    status: Literal["needs_clarification", "ready_to_query", "chitchat"]
    ambiguity_reason: Optional[str] = None
    clarifying_questions: List[str] = Field(default_factory=list)
    sql_query: Optional[str] = None
    explanation: Optional[str] = None
    reply: Optional[str] = None

    @field_validator("clarifying_questions", mode="before")
    @classmethod
    def _coerce_null_questions(cls, value: Any) -> list[str]:
        """Treat null clarifying_questions from LLM JSON as an empty list."""
        if value is None:
            return []
        return value
