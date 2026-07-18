"""Shared Pydantic data models."""

from __future__ import annotations

from datetime import datetime, timezone
from enum import Enum

from pydantic import BaseModel, Field, HttpUrl


def utc_now_iso() -> str:
	"""Return current UTC timestamp as ISO8601 string."""
	return datetime.now(timezone.utc).isoformat()


class SourceIndexStatus(str, Enum):
	"""Current indexing state for a source."""

	pending = "pending"
	indexing = "indexing"
	ready = "ready"
	failed = "failed"


class Source(BaseModel):
	"""Registered documentation source."""

	source_id: str
	name: str
	llms_txt_url: HttpUrl
	status: SourceIndexStatus = SourceIndexStatus.pending
	created_at: str = Field(default_factory=utc_now_iso)
	updated_at: str = Field(default_factory=utc_now_iso)
	last_error: str | None = None
	chunks_indexed: int = 0


class LinkEntry(BaseModel):
	"""A documentation page entry discovered from llms.txt."""

	title: str
	url: HttpUrl


class DownloadedDocument(BaseModel):
	"""Downloaded markdown document ready for chunking."""

	url: HttpUrl
	title: str
	markdown: str


class Chunk(BaseModel):
	"""Text chunk stored in Qdrant."""

	chunk_id: str
	source_id: str
	source_url: HttpUrl
	title: str
	chunk_index: int
	text: str
	breadcrumb: str


class RetrievedChunk(BaseModel):
	"""Chunk returned from retrieval."""

	chunk_id: str
	source_url: str
	title: str
	text: str
	breadcrumb: str
	score: float


class QueryRequest(BaseModel):
	"""Runtime query request payload."""

	source_id: str
	question: str
	top_k: int = 5


class QueryResponse(BaseModel):
	"""Phase 1 retrieval-only response payload."""

	source_id: str
	question: str
	chunks: list[RetrievedChunk]
