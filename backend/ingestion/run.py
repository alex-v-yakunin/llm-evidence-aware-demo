"""Ingestion pipeline entry point.

Run via:
    make run-ingestion
    # or directly:
    cd backend && uv run python -m ingestion.run

Steps:
  1. Chunk all 33 raw YAML documents     → data/processed/chunks.json
  2. Extract entities from all chunks    → data/processed/entities.json
  3. Extract relations from YAML + edges → data/processed/relations.json
  4. Generate provenance records         → data/processed/provenance.json
  5. Build lineage events                → data/processed/lineage.json
  6. Write semantic concept registry     → data/processed/semantic_model.json

Prints a rich summary table on completion.
"""

from __future__ import annotations

import sys
import time
from collections import Counter

from rich.console import Console
from rich.table import Table

from ingestion.chunker import chunk_all, load_all_documents
from ingestion.entity_extractor import extract_all_entities
from ingestion.relation_extractor import extract_all_relations
from lineage.builder import build_all_lineage
from provenance.generator import generate_all_provenance
from semantic.concepts import get_all_concepts
from storage.paths import (
    CHUNKS_PATH,
    ENTITIES_PATH,
    LINEAGE_PATH,
    PROVENANCE_PATH,
    RELATIONS_PATH,
    SEMANTIC_MODEL_PATH,
)
from storage.writer import (
    write_chunks,
    write_entities,
    write_lineage,
    write_provenance,
    write_relations,
    write_semantic_model,
)

console = Console()


def _step(label: str) -> None:
    console.print(f"[bold cyan]==>>[/bold cyan] {label}")


def run() -> None:
    console.rule("[bold]Phase 3–6 — Ingestion, Provenance, Lineage & Semantic Model Pipeline[/bold]")
    start = time.monotonic()

    # ------------------------------------------------------------------
    # Step 1: Chunking
    # ------------------------------------------------------------------
    _step("Chunking documents...")
    t0 = time.monotonic()
    chunks = chunk_all()
    write_chunks(chunks)
    elapsed = time.monotonic() - t0

    doc_type_counts = Counter(c.doc_type for c in chunks)
    console.print(
        f"    [green]✓[/green] {len(chunks)} chunks written to [dim]{CHUNKS_PATH}[/dim] "
        f"({elapsed:.2f}s)"
    )
    for dtype, count in sorted(doc_type_counts.items()):
        console.print(f"      [dim]{dtype}: {count}[/dim]")

    # ------------------------------------------------------------------
    # Step 2: Entity extraction
    # ------------------------------------------------------------------
    _step("Extracting entities...")
    t0 = time.monotonic()
    entities = extract_all_entities(chunks)
    write_entities(entities)
    elapsed = time.monotonic() - t0

    entity_type_counts = Counter(e.entity_type for e in entities)
    console.print(
        f"    [green]✓[/green] {len(entities)} entities written to [dim]{ENTITIES_PATH}[/dim] "
        f"({elapsed:.2f}s)"
    )
    for etype, count in sorted(entity_type_counts.items()):
        console.print(f"      [dim]{etype}: {count}[/dim]")

    # ------------------------------------------------------------------
    # Step 3: Relation extraction
    # ------------------------------------------------------------------
    _step("Extracting relations...")
    t0 = time.monotonic()
    relations = extract_all_relations()
    write_relations(relations)
    elapsed = time.monotonic() - t0

    rtype_counts = Counter(r.relation_type for r in relations)
    source_counts = Counter(r.source_field for r in relations)
    demo_role_count = sum(1 for r in relations if r.demo_role is not None)
    console.print(
        f"    [green]✓[/green] {len(relations)} relations written to [dim]{RELATIONS_PATH}[/dim] "
        f"({elapsed:.2f}s)"
    )
    for rtype, count in sorted(rtype_counts.items()):
        console.print(f"      [dim]{rtype}: {count}[/dim]")
    console.print(f"      [dim]from edges.json: {source_counts.get('edges.json', 0)}[/dim]")
    console.print(f"      [dim]with demo_role: {demo_role_count}[/dim]")

    # ------------------------------------------------------------------
    # Step 4: Provenance
    # ------------------------------------------------------------------
    _step("Generating provenance records...")
    t0 = time.monotonic()
    docs = load_all_documents()
    provenance_records = generate_all_provenance(
        docs, chunks, entities, relations, run_id="run-001"
    )
    write_provenance(provenance_records)
    elapsed = time.monotonic() - t0

    prov_type_counts = Counter(r.object_type for r in provenance_records)
    trust_notes_count = sum(1 for r in provenance_records if r.trust_note is not None)
    console.print(
        f"    [green]✓[/green] {len(provenance_records)} records written to "
        f"[dim]{PROVENANCE_PATH}[/dim] ({elapsed:.2f}s)"
    )
    for ptype, count in sorted(prov_type_counts.items()):
        console.print(f"      [dim]{ptype}: {count}[/dim]")
    if trust_notes_count:
        console.print(
            f"      [bold yellow]⚠ {trust_notes_count} record(s) carry trust notes[/bold yellow]"
        )

    # ------------------------------------------------------------------
    # Step 5: Lineage
    # ------------------------------------------------------------------
    _step("Building lineage events...")
    t0 = time.monotonic()
    lineage_events = build_all_lineage(docs, chunks, entities, relations)
    write_lineage(lineage_events)
    elapsed = time.monotonic() - t0

    stage_counts = Counter(e.stage_name for e in lineage_events)
    stub_count = sum(1 for e in lineage_events if e.notes and "Stub" in e.notes)
    demo_count = sum(1 for e in lineage_events if e.run_id is None)
    console.print(
        f"    [green]✓[/green] {len(lineage_events)} events written to "
        f"[dim]{LINEAGE_PATH}[/dim] ({elapsed:.2f}s)"
    )
    for sname, count in sorted(stage_counts.items()):
        console.print(f"      [dim]{sname}: {count}[/dim]")
    if stub_count:
        console.print(f"      [dim]{stub_count} stub events (Phases 7/8)[/dim]")
    if demo_count:
        console.print(f"      [dim]{demo_count} demo anchor events (Q1/Q2/Q3)[/dim]")

    # ------------------------------------------------------------------
    # Step 6: Semantic model
    # ------------------------------------------------------------------
    _step("Writing semantic concept registry...")
    t0 = time.monotonic()
    concepts = get_all_concepts()
    write_semantic_model(concepts)
    elapsed = time.monotonic() - t0
    console.print(
        f"    [green]✓[/green] {len(concepts)} concepts written to "
        f"[dim]{SEMANTIC_MODEL_PATH}[/dim] ({elapsed:.2f}s)"
    )

    # ------------------------------------------------------------------
    # Summary table
    # ------------------------------------------------------------------
    total_elapsed = time.monotonic() - start
    table = Table(title="Ingestion Summary", show_header=True, header_style="bold magenta")
    table.add_column("Output", style="cyan")
    table.add_column("Count", justify="right", style="green")
    table.add_column("Path", style="dim")
    repo_root = CHUNKS_PATH.parent.parent.parent
    table.add_row("Chunks", str(len(chunks)), str(CHUNKS_PATH.relative_to(repo_root)))
    table.add_row("Entities", str(len(entities)), str(ENTITIES_PATH.relative_to(repo_root)))
    table.add_row("Relations", str(len(relations)), str(RELATIONS_PATH.relative_to(repo_root)))
    table.add_row("Provenance", str(len(provenance_records)), str(PROVENANCE_PATH.relative_to(repo_root)))
    table.add_row("Lineage", str(len(lineage_events)), str(LINEAGE_PATH.relative_to(repo_root)))
    table.add_row("Semantic concepts", str(len(concepts)), str(SEMANTIC_MODEL_PATH.relative_to(repo_root)))
    console.print(table)
    console.print(f"[bold green]Done[/bold green] in {total_elapsed:.2f}s")

    # Exit non-zero if chunk count is unexpectedly low (guards against regressions)
    if len(chunks) < 70:
        console.print(
            f"[bold red]ERROR:[/bold red] Expected ≥70 chunks, got {len(chunks)}. "
            "Check that all dataset/raw/ documents are present."
        )
        sys.exit(1)


if __name__ == "__main__":
    run()
