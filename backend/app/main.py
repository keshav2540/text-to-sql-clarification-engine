"""FastAPI application entry point for Ask Your Data."""

from __future__ import annotations

from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles

from app.config import (
    CORS_ORIGIN_REGEX,
    CORS_ORIGINS,
    FRONTEND_DIST_DIR,
    validate_required_env,
)
from app.routes.chat_routes import router as chat_router
from app.routes.health_routes import router as health_router
from app.routes.schema_routes import router as schema_router
from app.routes.session_routes import router as session_router


@asynccontextmanager
async def lifespan(_app: FastAPI):
    """Validate required environment configuration on startup."""
    validate_required_env()
    yield


def _mount_frontend(app: FastAPI, dist_dir: Path) -> None:
    """Serve built Vite assets at '/' in production when frontend/dist exists."""
    index_file = dist_dir / "index.html"
    if not index_file.exists():
        return

    assets_dir = dist_dir / "assets"
    if assets_dir.exists():
        app.mount("/assets", StaticFiles(directory=str(assets_dir)), name="assets")

    @app.get("/", include_in_schema=False)
    def serve_index() -> FileResponse:
        return FileResponse(index_file)

    @app.get("/{full_path:path}", include_in_schema=False)
    def serve_spa(full_path: str) -> FileResponse:
        candidate = (dist_dir / full_path).resolve()
        if (
            full_path
            and not full_path.startswith("api/")
            and candidate.is_file()
            and dist_dir.resolve() in candidate.parents
        ):
            return FileResponse(candidate)
        return FileResponse(index_file)


def create_app() -> FastAPI:
    """Create and configure the FastAPI application."""
    app = FastAPI(title="QueryAI", version="1.0.0", lifespan=lifespan)

    app.add_middleware(
        CORSMiddleware,
        allow_origins=CORS_ORIGINS,
        allow_origin_regex=CORS_ORIGIN_REGEX,
        allow_credentials=("*" not in CORS_ORIGINS),
        allow_methods=["GET", "POST", "OPTIONS"],
        allow_headers=["Content-Type"],
    )

    app.include_router(health_router)
    app.include_router(chat_router)
    app.include_router(schema_router)
    app.include_router(session_router)

    _mount_frontend(app, FRONTEND_DIST_DIR)
    return app


app = create_app()
