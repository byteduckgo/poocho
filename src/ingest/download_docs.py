"""Asynchronous markdown downloader."""

from __future__ import annotations

import asyncio

import httpx

from src.models import DownloadedDocument, LinkEntry


async def _download_one(client: httpx.AsyncClient, link: LinkEntry) -> DownloadedDocument | None:
    try:
        response = await client.get(str(link.url))
        response.raise_for_status()
    except httpx.HTTPError:
        return None

    content_type = response.headers.get("content-type", "").lower()
    if "markdown" not in content_type and "text/plain" not in content_type and "text/" not in content_type:
        return None

    markdown = response.text.strip()
    if not markdown:
        return None

    return DownloadedDocument(url=link.url, title=link.title, markdown=markdown)


async def download_markdown_docs(links: list[LinkEntry], concurrency: int = 10) -> list[DownloadedDocument]:
    """Download markdown documents with bounded concurrency."""
    semaphore = asyncio.Semaphore(concurrency)

    async with httpx.AsyncClient(timeout=30.0, follow_redirects=True, http2=True) as client:
        async def guarded(link: LinkEntry) -> DownloadedDocument | None:
            async with semaphore:
                return await _download_one(client, link)

        results = await asyncio.gather(*(guarded(link) for link in links))

    return [result for result in results if result is not None]
