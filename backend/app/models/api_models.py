"""Pydantic models for FastAPI request and response payloads."""

from __future__ import annotations

from typing import Any, List, Literal, Optional

from pydantic import BaseModel, Field


class ChatRequest(BaseModel):
    """Request payload for POST /api/chat."""

    session_id: str = Field(..., min_length=1, max_length=128)
    message: str = Field(..., min_length=1)


class ChatResponse(BaseModel):
    """Response payload for POST /api/chat."""

    status: Literal["needs_clarification", "result", "chitchat", "error"]
    reply: Optional[str] = None
    ambiguity_reason: Optional[str] = None
    options: Optional[List[str]] = None
    sql: Optional[str] = None
    explanation: Optional[str] = None
    columns: Optional[List[str]] = None
    rows: Optional[List[List[Any]]] = None
    row_count: Optional[int] = None
    model: Optional[str] = None
    error_type: Optional[str] = None


class ColumnInfo(BaseModel):
    """Metadata for a single database column."""

    name: str
    type: str
    is_pk: bool = False
    is_fk: bool = False
    references: Optional[str] = None


class TableInfo(BaseModel):
    """Metadata and row count for a single database table."""

    name: str
    row_count: int
    columns: List[ColumnInfo] = Field(default_factory=list)


class SchemaResponse(BaseModel):
    """Response payload for GET /api/schema."""

    tables: List[TableInfo] = Field(default_factory=list)


class ResetRequest(BaseModel):
    """Request payload for POST /api/reset."""

    session_id: str = Field(..., min_length=1, max_length=128)


class ResetResponse(BaseModel):
    """Response payload for POST /api/reset."""

    status: str = "ok"
