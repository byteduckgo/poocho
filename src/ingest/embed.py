"""Embedding helpers for chunk and query vectors."""

from __future__ import annotations

import hashlib
from functools import lru_cache

from fastembed import TextEmbedding

from src.config import get_settings

_VECTOR_DIMENSION = 1024


@lru_cache(maxsize=1)
def _model() -> TextEmbedding | None:
    settings = get_settings()
    try:
        return TextEmbedding(model_name=settings.embedding_model)
    except Exception:  # noqa: BLE001
        return None


def _hash_vector(text: str) -> list[float]:
    digest = hashlib.sha256(text.encode("utf-8")).digest()
    values = [digest[i % len(digest)] / 255.0 for i in range(_VECTOR_DIMENSION)]
    return values


def embed_texts(texts: list[str]) -> list[list[float]]:
    """Embed a batch of texts; falls back to deterministic hash vectors."""
    model = _model()
    if model is None:
        return [_hash_vector(text) for text in texts]

    embeddings = [list(vector) for vector in model.embed(texts)]
    if not embeddings:
        return [_hash_vector(text) for text in texts]
    return embeddings


def embed_query(text: str) -> list[float]:
    """Embed a single query string."""
    return embed_texts([text])[0]


def vector_dimension() -> int:
    """Dimension expected by the index."""
    return _VECTOR_DIMENSION
