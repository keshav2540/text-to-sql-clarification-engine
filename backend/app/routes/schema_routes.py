"""HTTP route for GET /api/schema."""

from __future__ import annotations

from fastapi import APIRouter, HTTPException

from app.db.schema_loader import load_schema
from app.models.api_models import SchemaResponse
from app.utils.error_handler import to_user_message

router = APIRouter(prefix="/api", tags=["schema"])


@router.get("/schema", response_model=SchemaResponse)
def get_schema() -> SchemaResponse:
    """Return discovered public tables, columns, keys, and row counts."""
    try:
        return load_schema()
    except Exception as exc:
        raise HTTPException(status_code=500, detail=to_user_message(exc)) from exc
