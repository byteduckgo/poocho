"""Source management endpoints."""

from __future__ import annotations

from fastapi import APIRouter, BackgroundTasks, HTTPException
from pydantic import BaseModel

from src.sources.jobs import run_indexing_job
from src.sources.registry import SourceRegistry

router = APIRouter(prefix="/sources", tags=["sources"])


class RegisterSourceRequest(BaseModel):
    """Payload for registering documentation source."""

    name: str
    llms_txt_url: str
    source_id: str | None = None


@router.get("")
def list_sources() -> list[dict]:
    """List all sources."""
    registry = SourceRegistry()
    return [source.model_dump(mode="json") for source in registry.list_sources()]


@router.post("")
def register_source(payload: RegisterSourceRequest, background_tasks: BackgroundTasks) -> dict:
    """Register source and trigger indexing in background."""
    registry = SourceRegistry()
    try:
        source = registry.register(
            name=payload.name,
            llms_txt_url=payload.llms_txt_url,
            source_id=payload.source_id,
        )
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc

    background_tasks.add_task(run_indexing_job, source.source_id)
    return source.model_dump(mode="json")


@router.get("/{source_id}/status")
def source_status(source_id: str) -> dict:
    """Get source indexing status."""
    registry = SourceRegistry()
    try:
        source = registry.get(source_id)
    except ValueError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc
    return source.model_dump(mode="json")


@router.delete("/{source_id}")
def delete_source(source_id: str) -> dict[str, str]:
    """Delete source entry."""
    registry = SourceRegistry()
    try:
        registry.delete(source_id)
    except ValueError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc
    return {"status": "deleted", "source_id": source_id}
