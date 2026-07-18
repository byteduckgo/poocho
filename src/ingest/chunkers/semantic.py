"""Semantic-ish chunker using paragraph boundaries."""

from __future__ import annotations

from src.config import get_settings
from src.ingest.chunkers.base import BaseChunker


class SemanticChunker(BaseChunker):
    """Approximate semantic boundaries by joining neighboring paragraphs."""

    def chunk(self, markdown: str) -> list[str]:
        paragraphs = [part.strip() for part in markdown.split("\n\n") if part.strip()]
        if not paragraphs:
            return []

        settings = get_settings()
        target = settings.chunk_soft_target_tokens

        chunks: list[str] = []
        current: list[str] = []
        current_words = 0

        for paragraph in paragraphs:
            words = paragraph.split()
            next_size = current_words + len(words)
            if current and next_size > target:
                chunks.append("\n\n".join(current))
                current = [paragraph]
                current_words = len(words)
            else:
                current.append(paragraph)
                current_words = next_size

        if current:
            chunks.append("\n\n".join(current))

        return chunks
