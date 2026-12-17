"""HTTP route for POST /api/reset."""

from __future__ import annotations

from fastapi import APIRouter

from app.models.api_models import ResetRequest, ResetResponse
from app.state.session_store import session_store

router = APIRouter(prefix="/api", tags=["session"])


@router.post("/reset", response_model=ResetResponse)
def reset_session(payload: ResetRequest) -> ResetResponse:
    """Clear conversation history for the given session_id."""
    session_store.reset(payload.session_id)
    return ResetResponse(status="ok")
