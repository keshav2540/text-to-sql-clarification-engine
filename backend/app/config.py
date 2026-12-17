"""Application configuration and environment validation."""

from __future__ import annotations

import os
from pathlib import Path

from dotenv import load_dotenv

PROJECT_ROOT = Path(__file__).resolve().parents[2]
BACKEND_ROOT = Path(__file__).resolve().parents[1]

# Load backend/.env first, then optional root .env without overwriting existing vars.
load_dotenv(dotenv_path=BACKEND_ROOT / ".env")
load_dotenv(dotenv_path=PROJECT_ROOT / ".env")

MODEL_NAME: str = os.getenv("GROQ_MODEL", "llama-3.3-70b-versatile").strip() or "llama-3.3-70b-versatile"
FALLBACK_MODELS: tuple[str, ...] = (
    "openai/gpt-oss-120b",
    "qwen/qwen3.8-27b",
    "openai/gpt-oss-20b",
)
MAX_ROWS: int = 100
QUERY_TIMEOUT_MS: int = 8000
MAX_MESSAGE_LEN: int = 500
RATE_LIMIT_PER_MIN: int = 20
BLOCKED_COLUMNS: set[str] = set()

_DEFAULT_CORS = "http://localhost:5173,http://127.0.0.1:5173"
CORS_ORIGINS: list[str] = [
    origin.strip().rstrip("/")
    for origin in os.getenv("CORS_ORIGINS", _DEFAULT_CORS).split(",")
    if origin.strip()
]
CORS_ORIGIN_REGEX: str | None = os.getenv("CORS_ORIGIN_REGEX", "").strip() or None

AUDIT_LOG_PATH: Path = BACKEND_ROOT / "queries.log"
FRONTEND_DIST_DIR: Path = PROJECT_ROOT / "frontend" / "dist"


def get_database_url() -> str:
    """Return DATABASE_URL from environment or raise a clear configuration error."""
    value = os.getenv("DATABASE_URL", "").strip()
    if not value:
        raise RuntimeError(
            "Missing required environment variable DATABASE_URL in .env. "
            "Set DATABASE_URL to your read-only PostgreSQL connection string."
        )
    return value


def get_groq_api_key() -> str:
    """Return GROQ_API_KEY from environment or raise a clear configuration error."""
    value = os.getenv("GROQ_API_KEY", "").strip()
    if not value:
        raise RuntimeError(
            "Missing required environment variable GROQ_API_KEY in .env. "
            "Set GROQ_API_KEY to your Groq API key."
        )
    return value


def validate_required_env() -> None:
    """Validate that all required environment variables are present."""
    get_database_url()
    get_groq_api_key()
