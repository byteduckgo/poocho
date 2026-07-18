"""Indexing job orchestration for source ingestion."""

from __future__ import annotations

import asyncio

from src.ingest.chunk_docs import chunk_documents
from src.ingest.download_docs import download_markdown_docs
from src.ingest.fetch_links import fetch_links_from_llms_txt
from src.ingest.index_chunks import index_chunks
from src.models import SourceIndexStatus
from src.sources.registry import SourceRegistry


async def run_indexing_job(source_id: str) -> int:
    """Run ingestion pipeline for a source and return indexed chunk count."""
    registry = SourceRegistry()
    source = registry.get(source_id)
    registry.update_status(source_id, SourceIndexStatus.indexing, last_error=None)

    try:
        links = await fetch_links_from_llms_txt(str(source.llms_txt_url))
        docs = await download_markdown_docs(links)
        chunks = chunk_documents(source_id=source_id, documents=docs)
        index_chunks(source_id=source_id, chunks=chunks)
        registry.update_status(source_id, SourceIndexStatus.ready, chunks_indexed=len(chunks))
        return len(chunks)
    except Exception as exc:  # noqa: BLE001
        registry.update_status(source_id, SourceIndexStatus.failed, last_error=str(exc))
        raise


def launch_indexing_job(source_id: str) -> asyncio.Task[int]:
    """Launch indexing as background asyncio task."""
    return asyncio.create_task(run_indexing_job(source_id))
