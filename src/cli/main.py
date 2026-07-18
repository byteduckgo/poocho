"""Typer CLI for DocSense Phase 1 workflows."""

from __future__ import annotations

import asyncio
import json

import typer
import uvicorn

from src.api.app import app as fastapi_app
from src.config import get_settings
from src.models import QueryRequest
from src.retrieve.hybrid_search import hybrid_search
from src.sources.jobs import run_indexing_job
from src.sources.registry import SourceRegistry

cli = typer.Typer(help="DocSense CLI")
source_cmd = typer.Typer(help="Source management")
cli.add_typer(source_cmd, name="sources")


@cli.command("serve")
def serve() -> None:
    """Start local API server."""
    settings = get_settings()
    uvicorn.run("src.api.app:app", host=settings.api_host, port=settings.api_port, reload=False)


@source_cmd.command("add")
def add_source(name: str, url: str, source_id: str | None = None) -> None:
    """Register a source and trigger indexing immediately."""
    registry = SourceRegistry()
    source = registry.register(name=name, llms_txt_url=url, source_id=source_id)
    typer.echo(f"registered source: {source.source_id}")
    asyncio.run(run_indexing_job(source.source_id))
    status = registry.get(source.source_id)
    typer.echo(json.dumps(status.model_dump(mode="json"), indent=2))


@source_cmd.command("list")
def list_sources() -> None:
    """List all sources."""
    registry = SourceRegistry()
    payload = [source.model_dump(mode="json") for source in registry.list_sources()]
    typer.echo(json.dumps(payload, indent=2))


@source_cmd.command("status")
def source_status(source_id: str) -> None:
    """Get status for one source."""
    registry = SourceRegistry()
    source = registry.get(source_id)
    typer.echo(json.dumps(source.model_dump(mode="json"), indent=2))


@source_cmd.command("delete")
def delete_source(source_id: str) -> None:
    """Delete source from registry."""
    registry = SourceRegistry()
    registry.delete(source_id)
    typer.echo(f"deleted source: {source_id}")


@cli.command("query")
def query(source_id: str, question: str, top_k: int = 5) -> None:
    """Run retrieval-only query for Phase 1."""
    payload = QueryRequest(source_id=source_id, question=question, top_k=top_k)
    chunks = hybrid_search(payload.source_id, payload.question, payload.top_k)
    output = {
        "source_id": payload.source_id,
        "question": payload.question,
        "chunks": [chunk.model_dump(mode="json") for chunk in chunks],
    }
    typer.echo(json.dumps(output, indent=2))


@cli.command("demo")
def demo() -> None:
    """Run a small end-to-end demo using Stripe docs source."""
    registry = SourceRegistry()
    source_id = "stripe"
    try:
        registry.get(source_id)
    except ValueError:
        registry.register(name="Stripe API Docs", llms_txt_url="https://docs.stripe.com/llms.txt", source_id=source_id)

    asyncio.run(run_indexing_job(source_id))
    chunks = hybrid_search(source_id, "How do I refund a partial charge?", 5)
    typer.echo(json.dumps([chunk.model_dump(mode="json") for chunk in chunks], indent=2))


def main() -> None:
    """CLI entrypoint."""
    cli()


if __name__ == "__main__":
    main()
