"""Chunk — a text segment extracted from a source document.

Each document field that carries meaningful prose is emitted as a separate chunk.
Chunk IDs are stable across ingestion runs: ``{doc_id}:{field_name}``.
"""

from __future__ import annotations

from pydantic import BaseModel, Field


class Chunk(BaseModel):
    """A single text segment produced by the ingestion chunker."""

    chunk_id: str = Field(
        ...,
        description="Stable identifier: '{doc_id}:{field_name}' e.g. 'ADR-001:context'",
    )
    doc_id: str = Field(..., description="Source document ID e.g. 'ADR-001'")
    doc_type: str = Field(
        ...,
        description="Document type: 'adr' | 'system' | 'incident' | 'policy' | 'committee'",
    )
    field_name: str = Field(
        ...,
        description="Source field within the document e.g. 'context', 'decision', 'summary'",
    )
    text: str = Field(..., description="Full prose text of this chunk")
    metadata: dict = Field(
        default_factory=dict,
        description=(
            "Structured metadata from the source YAML: title, date, status, owner, etc."
        ),
    )
