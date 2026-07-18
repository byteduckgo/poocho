"""FastAPI app factory."""

from __future__ import annotations

from fastapi import FastAPI

from src.api.routes.health import router as health_router
from src.api.routes.query import router as query_router
from src.api.routes.sources import router as sources_router


def create_app() -> FastAPI:
    """Build and configure the FastAPI application."""
    app = FastAPI(title="DocSense", version="0.1.0")
    app.include_router(health_router)
    app.include_router(sources_router)
    app.include_router(query_router)
    return app


app = create_app()
