"""Hybrid retrieval using dense search plus lexical fusion."""

from __future__ import annotations

import json
import math
from collections import defaultdict
from pathlib import Path

from qdrant_client import QdrantClient

from src.config import get_settings
from src.ingest.embed import embed_query
from src.models import RetrievedChunk


def _tokenize(text: str) -> set[str]:
    return {part.lower() for part in text.split() if part.strip()}


def _cosine(a: list[float], b: list[float]) -> float:
    dot = sum(x * y for x, y in zip(a, b))
    norm_a = math.sqrt(sum(x * x for x in a))
    norm_b = math.sqrt(sum(y * y for y in b))
    if norm_a == 0.0 or norm_b == 0.0:
        return 0.0
    return dot / (norm_a * norm_b)


def _fallback_index_file(source_id: str) -> Path:
    settings = get_settings()
    return settings.data_dir / "local_index" / f"{source_id}.json"


class _LocalHit:
    def __init__(self, point_id: str, payload: dict, score: float) -> None:
        self.id = point_id
        self.payload = payload
        self.score = score


def _load_local_hits(source_id: str, question_vector: list[float], limit: int) -> list[_LocalHit]:
    path = _fallback_index_file(source_id)
    if not path.exists():
        return []

    data = json.loads(path.read_text(encoding="utf-8"))
    points = data.get("points", [])
    ranked = sorted(
        [
            _LocalHit(
                point_id=str(point.get("id", "")),
                payload=point.get("payload", {}),
                score=_cosine(question_vector, point.get("vector", [])),
            )
            for point in points
        ],
        key=lambda hit: hit.score,
        reverse=True,
    )
    return ranked[:limit]


def hybrid_search(source_id: str, question: str, top_k: int = 5) -> list[RetrievedChunk]:
    """Retrieve top chunks by fusing dense ranking and lexical overlap ranking."""
    settings = get_settings()
    collection = settings.collection_name(source_id)

    query_vector = embed_query(question)
    candidate_limit = max(top_k * 4, 20)

    try:
        client = QdrantClient(host=settings.qdrant_host, port=settings.qdrant_port)
        dense_hits = client.search(
            collection_name=collection,
            query_vector=query_vector,
            limit=candidate_limit,
            with_payload=True,
        )
    except Exception:  # noqa: BLE001
        dense_hits = _load_local_hits(source_id, query_vector, candidate_limit)

    if not dense_hits:
        return []

    question_tokens = _tokenize(question)
    lexical_rank = sorted(
        dense_hits,
        key=lambda hit: len(question_tokens.intersection(_tokenize(hit.payload.get("text", "")))),
        reverse=True,
    )

    scores: dict[str, float] = defaultdict(float)
    dense_order = {str(hit.id): idx for idx, hit in enumerate(dense_hits, start=1)}
    lexical_order = {str(hit.id): idx for idx, hit in enumerate(lexical_rank, start=1)}

    for point_id, rank in dense_order.items():
        scores[point_id] += 1.0 / (60.0 + rank)
    for point_id, rank in lexical_order.items():
        scores[point_id] += 1.0 / (60.0 + rank)

    by_id = {str(hit.id): hit for hit in dense_hits}
    fused = sorted(scores.items(), key=lambda pair: pair[1], reverse=True)[:top_k]

    result: list[RetrievedChunk] = []
    for point_id, score in fused:
        hit = by_id[point_id]
        payload = hit.payload or {}
        result.append(
            RetrievedChunk(
                chunk_id=str(payload.get("chunk_id", point_id)),
                source_url=str(payload.get("source_url", "")),
                title=str(payload.get("title", "")),
                text=str(payload.get("text", "")),
                breadcrumb=str(payload.get("breadcrumb", "")),
                score=float(score),
            )
        )

    return result
