"""HTTP route for POST /api/chat."""

from __future__ import annotations

from fastapi import APIRouter, HTTPException, Request

from app.models.api_models import ChatRequest, ChatResponse
from app.security.rate_limiter import RateLimitExceededError
from app.services.chat_service import handle_chat_message
from app.utils.error_handler import to_user_message

router = APIRouter(prefix="/api", tags=["chat"])


@router.post("/chat", response_model=ChatResponse)
def post_chat(payload: ChatRequest, request: Request) -> ChatResponse:
    """Handle user natural-language database chat requests."""
    client_ip = request.client.host if request.client else "unknown"
    try:
        return handle_chat_message(
            session_id=payload.session_id,
            message=payload.message,
            client_ip=client_ip,
        )
    except RateLimitExceededError as exc:
        raise HTTPException(status_code=429, detail=to_user_message(exc)) from exc
