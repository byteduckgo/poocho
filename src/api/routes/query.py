"""Query endpoint for Phase 1 retrieval."""

from __future__ import annotations

from fastapi import APIRouter, HTTPException

from src.models import QueryRequest, QueryResponse
from src.retrieve.hybrid_search import hybrid_search
from src.sources.registry import SourceRegistry

router = APIRouter(tags=["query"])


@router.post("/query", response_model=QueryResponse)
def query(payload: QueryRequest) -> QueryResponse:
    """Run Phase 1 retrieval for a source-scoped question."""
    registry = SourceRegistry()
    try:
        source = registry.get(payload.source_id)
    except ValueError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc

    if source.status != "ready":
        raise HTTPException(status_code=409, detail=f"source not ready: {source.status}")

    chunks = hybrid_search(payload.source_id, payload.question, payload.top_k)
    return QueryResponse(source_id=payload.source_id, question=payload.question, chunks=chunks)
