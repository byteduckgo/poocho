"""Chunker strategy protocol."""

from __future__ import annotations

from abc import ABC, abstractmethod


class BaseChunker(ABC):
    """Base class for chunking markdown text."""

    @abstractmethod
    def chunk(self, markdown: str) -> list[str]:
        """Split markdown into chunk strings."""
