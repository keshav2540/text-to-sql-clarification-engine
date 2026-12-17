"""One-time LLM self-correction when PostgreSQL rejects a generated SQL query."""

from __future__ import annotations

from app.llm.groq_client import call_groq_json
from app.llm.prompt_builder import format_schema_context
from app.llm.response_parser import parse_agent_response
from app.models.agent_response import AgentResponse
from app.models.api_models import SchemaResponse


def repair_sql(
    *,
    user_question: str,
    failed_sql: str,
    db_error: str,
    schema: SchemaResponse,
    sample_values: dict[str, dict[str, list[str]]],
) -> AgentResponse:
    """Ask the LLM once to fix a failed PostgreSQL SELECT query using the DB error."""
    schema_text = format_schema_context(schema, sample_values)
    messages = [
        {
            "role": "system",
            "content": (
                "You fix PostgreSQL SELECT queries that failed execution. "
                "Return valid JSON only with status='ready_to_query', sql_query, and explanation. "
                "Use ONLY tables and columns from the schema below.\n\n"
                f"DATABASE SCHEMA:\n{schema_text}"
            ),
        },
        {
            "role": "user",
            "content": (
                f"Original question: {user_question}\n"
                f"Failed SQL:\n{failed_sql}\n\n"
                f"PostgreSQL error:\n{db_error}\n\n"
                "Provide a corrected PostgreSQL SELECT query."
            ),
        },
    ]
    raw_reply = call_groq_json(messages)
    return parse_agent_response(raw_reply, retry_fn=call_groq_json, messages=messages)
