"""Health check route for production liveness probes."""

from __future__ import annotations

from fastapi import APIRouter

router = APIRouter(prefix="/api", tags=["health"])


@router.get("/health")
def get_health() -> dict[str, str]:
    """Return service health status."""
    return {"status": "ok"}
