"""Vector index build entry point.

Run via:
    make run-vector-index
    # or directly:
    cd backend && uv run python -m vector.run

Reads chunks from PostgreSQL and writes embeddings back to the
chunks.embedding column via pgvector.

Prerequisites:
    make run-ingestion   # must be run first to populate the chunks table
"""

from __future__ import annotations

import sys
import time

from rich.console import Console

from storage.reader import read_chunks
from vector.builder import build_vector_index

console = Console()


def run() -> None:
    console.rule("[bold]Phase 7 — Vector Index Build[/bold]")
    start = time.monotonic()

    console.print("[dim]Reading chunks from PostgreSQL...[/dim]")
    try:
        chunks = read_chunks()
    except Exception as exc:
        console.print(
            f"[bold red]ERROR:[/bold red] Could not read chunks from database: {exc}\n"
            "Run 'make run-ingestion' first and ensure PostgreSQL is running."
        )
        sys.exit(1)

    if not chunks:
        console.print(
            "[bold red]ERROR:[/bold red] No chunks found in the database. "
            "Run 'make run-ingestion' first."
        )
        sys.exit(1)

    console.print(f"[dim]Loaded {len(chunks)} chunks.[/dim]")
    build_vector_index(chunks)

    total_elapsed = time.monotonic() - start
    console.print(
        f"\n[bold green]Done.[/bold green] Vector embeddings written in {total_elapsed:.2f}s"
    )
    console.print("[dim]Embeddings stored in PostgreSQL chunks.embedding column.[/dim]")


if __name__ == "__main__":
    run()
