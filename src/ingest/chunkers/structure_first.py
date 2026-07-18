"""Structure-first chunker preserving markdown heading hierarchy."""

from __future__ import annotations

import re

from src.config import get_settings
from src.ingest.chunkers.base import BaseChunker

_HEADING_PATTERN = re.compile(r"^(#{1,6})\s+(.+)\s*$")


class StructureFirstChunker(BaseChunker):
    """Chunk by heading section first, then split long sections by size."""

    def chunk(self, markdown: str) -> list[str]:
        sections = self._split_sections(markdown)
        if not sections:
            return []

        settings = get_settings()
        target = settings.chunk_soft_target_tokens
        overlap = settings.chunk_overlap_tokens

        chunks: list[str] = []
        for section in sections:
            words = section.split()
            if len(words) <= target:
                chunks.append(section.strip())
                continue

            start = 0
            while start < len(words):
                end = min(start + target, len(words))
                chunks.append(" ".join(words[start:end]).strip())
                if end >= len(words):
                    break
                start = max(0, end - overlap)

        return [chunk for chunk in chunks if chunk]

    def _split_sections(self, markdown: str) -> list[str]:
        lines = markdown.splitlines()
        if not lines:
            return []

        sections: list[str] = []
        current: list[str] = []

        for line in lines:
            if _HEADING_PATTERN.match(line) and current:
                sections.append("\n".join(current).strip())
                current = [line]
            else:
                current.append(line)

        if current:
            sections.append("\n".join(current).strip())

        return sections
