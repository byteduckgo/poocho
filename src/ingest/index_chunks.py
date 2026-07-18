"""Qdrant indexing for chunks."""

from __future__ import annotations

import json
from pathlib import Path

from qdrant_client import QdrantClient
from qdrant_client.models import Distance, PointStruct, VectorParams

from src.config import get_settings
from src.ingest.embed import embed_texts, vector_dimension
from src.models import Chunk


def _client() -> QdrantClient:
    settings = get_settings()
    return QdrantClient(host=settings.qdrant_host, port=settings.qdrant_port)


def _fallback_index_file(source_id: str) -> Path:
    settings = get_settings()
    path = settings.data_dir / "local_index" / f"{source_id}.json"
    path.parent.mkdir(parents=True, exist_ok=True)
    return path


def ensure_collection(source_id: str) -> str:
    """Ensure per-source collection exists."""
    settings = get_settings()
    collection = settings.collection_name(source_id)
    client = _client()

    existing = {item.name for item in client.get_collections().collections}
    if collection not in existing:
        client.create_collection(
            collection_name=collection,
            vectors_config=VectorParams(size=vector_dimension(), distance=Distance.COSINE),
        )
    return collection


def index_chunks(source_id: str, chunks: list[Chunk]) -> None:
    """Upsert chunk vectors and metadata into per-source collection."""
    if not chunks:
        return

    vectors = embed_texts([chunk.text for chunk in chunks])

    points = [
        PointStruct(
            id=chunk.chunk_id,
            vector=vectors[idx],
            payload={
                "chunk_id": chunk.chunk_id,
                "source_id": chunk.source_id,
                "source_url": str(chunk.source_url),
                "title": chunk.title,
                "chunk_index": chunk.chunk_index,
                "text": chunk.text,
                "breadcrumb": chunk.breadcrumb,
            },
        )
        for idx, chunk in enumerate(chunks)
    ]

    try:
        client = _client()
        collection = ensure_collection(source_id)
        client.upsert(collection_name=collection, points=points)
        return
    except Exception:  # noqa: BLE001
        pass

    local_payload = {
        "points": [
            {
                "id": chunk.chunk_id,
                "vector": vectors[idx],
                "payload": {
                    "chunk_id": chunk.chunk_id,
                    "source_id": chunk.source_id,
                    "source_url": str(chunk.source_url),
                    "title": chunk.title,
                    "chunk_index": chunk.chunk_index,
                    "text": chunk.text,
                    "breadcrumb": chunk.breadcrumb,
                },
            }
            for idx, chunk in enumerate(chunks)
        ]
    }
    _fallback_index_file(source_id).write_text(json.dumps(local_payload), encoding="utf-8")
