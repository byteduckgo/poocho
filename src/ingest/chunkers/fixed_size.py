"""Naive fixed-size chunker with overlap."""

from __future__ import annotations

from src.config import get_settings
from src.ingest.chunkers.base import BaseChunker


class FixedSizeChunker(BaseChunker):
    """Split text by rough token count using words as proxy."""

    def chunk(self, markdown: str) -> list[str]:
        settings = get_settings()
        words = markdown.split()
        if not words:
            return []

        target = settings.chunk_soft_target_tokens
        overlap = settings.chunk_overlap_tokens
        chunks: list[str] = []

        start = 0
        while start < len(words):
            end = min(start + target, len(words))
            chunk_words = words[start:end]
            chunks.append(" ".join(chunk_words))
            if end >= len(words):
                break
            start = max(0, end - overlap)

        return chunks
