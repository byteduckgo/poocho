"""Persistent source registry management."""

from __future__ import annotations

import json
import re
from datetime import datetime, timezone
from pathlib import Path

from src.config import get_settings
from src.models import Source, SourceIndexStatus

_SLUG_PATTERN = re.compile(r"[^a-z0-9]+")


class SourceRegistry:
    """Registry CRUD using a local JSON backing file."""

    def __init__(self, storage_file: Path | None = None) -> None:
        settings = get_settings()
        self._storage_file = storage_file or settings.sources_registry_file
        self._storage_file.parent.mkdir(parents=True, exist_ok=True)
        if not self._storage_file.exists():
            self._save_all([])

    def register(self, name: str, llms_txt_url: str, source_id: str | None = None) -> Source:
        """Create a new source entry with pending status."""
        sources = self.list_sources()
        resolved_source_id = source_id or self._slugify(name)
        if any(existing.source_id == resolved_source_id for existing in sources):
            raise ValueError(f"source_id already exists: {resolved_source_id}")

        source = Source(
            source_id=resolved_source_id,
            name=name,
            llms_txt_url=llms_txt_url,
            status=SourceIndexStatus.pending,
        )
        sources.append(source)
        self._save_all(sources)
        return source

    def list_sources(self) -> list[Source]:
        """Return all registered sources."""
        payload = json.loads(self._storage_file.read_text(encoding="utf-8"))
        return [Source.model_validate(item) for item in payload]

    def get(self, source_id: str) -> Source:
        """Return source by id or raise ValueError."""
        for source in self.list_sources():
            if source.source_id == source_id:
                return source
        raise ValueError(f"source not found: {source_id}")

    def delete(self, source_id: str) -> None:
        """Delete source by id."""
        before = self.list_sources()
        after = [source for source in before if source.source_id != source_id]
        if len(before) == len(after):
            raise ValueError(f"source not found: {source_id}")
        self._save_all(after)

    def update_status(
        self,
        source_id: str,
        status: SourceIndexStatus,
        *,
        chunks_indexed: int | None = None,
        last_error: str | None = None,
    ) -> Source:
        """Update source status and optional index metadata."""
        sources = self.list_sources()
        for idx, source in enumerate(sources):
            if source.source_id != source_id:
                continue
            updated = source.model_copy(
                update={
                    "status": status,
                    "updated_at": datetime.now(timezone.utc).isoformat(),
                    "chunks_indexed": chunks_indexed if chunks_indexed is not None else source.chunks_indexed,
                    "last_error": last_error,
                }
            )
            sources[idx] = updated
            self._save_all(sources)
            return updated
        raise ValueError(f"source not found: {source_id}")

    def _save_all(self, sources: list[Source]) -> None:
        data = [source.model_dump(mode="json") for source in sources]
        self._storage_file.write_text(json.dumps(data, indent=2), encoding="utf-8")

    @staticmethod
    def _slugify(value: str) -> str:
        normalized = _SLUG_PATTERN.sub("-", value.strip().lower()).strip("-")
        if not normalized:
            return "source"
        return normalized
