"""Chunk downloaded documents into deterministic chunk records."""

from __future__ import annotations

import hashlib

from src.config import get_settings
from src.ingest.chunkers.fixed_size import FixedSizeChunker
from src.ingest.chunkers.semantic import SemanticChunker
from src.ingest.chunkers.structure_first import StructureFirstChunker
from src.models import Chunk, DownloadedDocument


def _build_chunker() -> FixedSizeChunker | StructureFirstChunker | SemanticChunker:
    settings = get_settings()
    strategy = settings.chunking_strategy.lower().strip()
    if strategy == "fixed":
        return FixedSizeChunker()
    if strategy == "semantic":
        return SemanticChunker()
    return StructureFirstChunker()


def chunk_documents(source_id: str, documents: list[DownloadedDocument]) -> list[Chunk]:
    """Convert downloaded docs into chunks with deterministic ids."""
    chunker = _build_chunker()
    chunks: list[Chunk] = []

    for document in documents:
        pieces = chunker.chunk(document.markdown)
        for idx, text in enumerate(pieces):
            material = f"{source_id}|{document.url}|{idx}".encode("utf-8")
            chunk_id = hashlib.sha256(material).hexdigest()
            chunks.append(
                Chunk(
                    chunk_id=chunk_id,
                    source_id=source_id,
                    source_url=document.url,
                    title=document.title,
                    chunk_index=idx,
                    text=text,
                    breadcrumb=document.title,
                )
            )

    return chunks
