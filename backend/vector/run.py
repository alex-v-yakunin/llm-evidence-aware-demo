"""Vector index build entry point.

Run via:
    make run-vector-index
    # or directly:
    cd backend && uv run python -m vector.run

Reads chunks from data/processed/chunks.json and writes the embedding
matrix to data/processed/vector_index.npz.

Prerequisites:
    make run-ingestion   # must be run first to produce chunks.json
"""

from __future__ import annotations

import sys
import time

from rich.console import Console

from storage.paths import CHUNKS_PATH, VECTOR_INDEX_PATH
from storage.reader import read_chunks
from vector.builder import build_vector_index

console = Console()


def run() -> None:
    console.rule("[bold]Phase 7 — Vector Index Build[/bold]")
    start = time.monotonic()

    if not CHUNKS_PATH.exists():
        console.print(
            f"[bold red]ERROR:[/bold red] {CHUNKS_PATH} not found. "
            "Run 'make run-ingestion' first."
        )
        sys.exit(1)

    console.print(f"[dim]Reading chunks from {CHUNKS_PATH}...[/dim]")
    chunks = read_chunks()
    console.print(f"[dim]Loaded {len(chunks)} chunks.[/dim]")

    build_vector_index(chunks)

    total_elapsed = time.monotonic() - start
    console.print(
        f"\n[bold green]Done.[/bold green] Vector index built in {total_elapsed:.2f}s"
    )
    console.print(f"[dim]Index location: {VECTOR_INDEX_PATH}[/dim]")


if __name__ == "__main__":
    run()
