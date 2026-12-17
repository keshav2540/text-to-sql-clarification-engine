"""Orchestrate the end-to-end QueryAI chat flow."""

from __future__ import annotations

from app.db.query_runner import QueryExecutionError, run_readonly_query
from app.db.result_serializer import serialize_rows
from app.db.schema_loader import load_schema
from app.db.value_sampler import sample_low_cardinality_values
from app.llm.groq_client import call_groq_json, get_last_model
from app.llm.prompt_builder import build_messages
from app.llm.response_parser import parse_agent_response
from app.llm.sql_repair import repair_sql
from app.models.api_models import ChatResponse, SchemaResponse
from app.security.input_sanitizer import sanitize_input
from app.security.rate_limiter import RateLimitExceededError, default_rate_limiter
from app.security.sql_validator import UnsafeSQLError, validate_sql
from app.state.session_store import session_store
from app.utils.audit_logger import log_query_event
from app.utils.error_handler import classify_error, to_user_message


def _execute_validated_sql(
    *,
    raw_sql: str,
    user_question: str,
    schema: SchemaResponse,
    sample_values: dict[str, dict[str, list[str]]],
) -> tuple[str, list[str], list[list[object]], str | None]:
    """Validate SQL, run in read-only mode, and perform at most one LLM repair on DB error."""
    allowed_tables = {table.name.lower() for table in schema.tables}
    safe_sql = validate_sql(raw_sql, allowed_tables=allowed_tables)

    try:
        columns, raw_rows = run_readonly_query(safe_sql)
        return safe_sql, columns, serialize_rows(raw_rows), None
    except QueryExecutionError as first_db_err:
        repaired = repair_sql(
            user_question=user_question,
            failed_sql=safe_sql,
            db_error=str(first_db_err),
            schema=schema,
            sample_values=sample_values,
        )
        if not repaired.sql_query:
            raise first_db_err
        repaired_sql = validate_sql(repaired.sql_query, allowed_tables=allowed_tables)
        columns, raw_rows = run_readonly_query(repaired_sql)
        return repaired_sql, columns, serialize_rows(raw_rows), repaired.explanation


def handle_chat_message(
    *,
    session_id: str,
    message: str,
    client_ip: str,
) -> ChatResponse:
    """Process one user chat turn and return a structured ChatResponse."""
    executed_sql: str | None = None

    try:
        clean_message = sanitize_input(message)
        default_rate_limiter.check(client_ip)

        history = session_store.get_history(session_id)
        schema = load_schema()
        samples = sample_low_cardinality_values(schema)

        messages = build_messages(clean_message, schema, samples, history)
        raw_llm = call_groq_json(messages)
        agent_resp = parse_agent_response(
            raw_llm, retry_fn=call_groq_json, messages=messages
        )
        model_used = get_last_model()

        if agent_resp.status == "needs_clarification":
            options = [opt.strip() for opt in agent_resp.clarifying_questions if opt.strip()]
            reason = agent_resp.ambiguity_reason or "Could you clarify what you mean?"
            session_store.append_message(session_id, "user", clean_message)
            session_store.append_message(
                session_id,
                "assistant",
                f"Clarification asked: {reason} Options: {'; '.join(options)}",
            )
            log_query_event(
                session_id=session_id,
                question=clean_message,
                sql=None,
                status="needs_clarification",
            )
            return ChatResponse(
                status="needs_clarification",
                ambiguity_reason=reason,
                options=options,
                reply=reason,
                model=model_used,
            )

        if agent_resp.status == "chitchat":
            reply_text = agent_resp.reply or "Hello! Ask me a question about your database."
            session_store.append_message(session_id, "user", clean_message)
            session_store.append_message(session_id, "assistant", reply_text)
            log_query_event(
                session_id=session_id,
                question=clean_message,
                sql=None,
                status="chitchat",
            )
            return ChatResponse(status="chitchat", reply=reply_text, model=model_used)

        if not agent_resp.sql_query:
            raise UnsafeSQLError("No SQL query was generated.")

        executed_sql, columns, rows, repaired_explanation = _execute_validated_sql(
            raw_sql=agent_resp.sql_query,
            user_question=clean_message,
            schema=schema,
            sample_values=samples,
        )
        model_used = get_last_model() or model_used
        explanation = repaired_explanation or agent_resp.explanation or ""

        session_store.append_message(session_id, "user", clean_message)
        session_store.append_message(
            session_id,
            "assistant",
            f"Executed SQL: {executed_sql}. Explanation: {explanation}",
        )
        log_query_event(
            session_id=session_id,
            question=clean_message,
            sql=executed_sql,
            status="result",
            row_count=len(rows),
        )
        return ChatResponse(
            status="result",
            sql=executed_sql,
            explanation=explanation,
            columns=columns,
            rows=rows,
            row_count=len(rows),
            model=model_used,
        )
    except RateLimitExceededError:
        log_query_event(
            session_id=session_id,
            question=message[:100],
            sql=executed_sql,
            status="rate_limited",
        )
        raise
    except Exception as exc:
        log_query_event(
            session_id=session_id,
            question=message[:500],
            sql=executed_sql,
            status="error",
        )
        return ChatResponse(
            status="error",
            reply=to_user_message(exc),
            model=get_last_model(),
            error_type=classify_error(exc),
        )
