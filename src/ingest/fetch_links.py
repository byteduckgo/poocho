"""Parse llms.txt content and extract markdown links."""

from __future__ import annotations

import re
from urllib.parse import urljoin

import httpx

from src.models import LinkEntry

_LINK_PATTERN = re.compile(r"\[([^\]]+)\]\(([^)]+)\)")


async def fetch_links_from_llms_txt(llms_txt_url: str) -> list[LinkEntry]:
    """Download and parse llms.txt into link entries."""
    async with httpx.AsyncClient(timeout=30.0, follow_redirects=True) as client:
        response = await client.get(llms_txt_url)
        response.raise_for_status()
        text = response.text

    entries: list[LinkEntry] = []
    for line in text.splitlines():
        stripped = line.strip()
        if not stripped or stripped.startswith("#"):
            continue
        match = _LINK_PATTERN.search(stripped)
        if match is None:
            continue
        title, raw_url = match.group(1).strip(), match.group(2).strip()
        absolute = urljoin(llms_txt_url, raw_url)
        entries.append(LinkEntry(title=title or absolute, url=absolute))

    if not entries:
        raise ValueError("No markdown links found in llms.txt")
    return entries
