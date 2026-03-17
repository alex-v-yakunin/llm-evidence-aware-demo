"""Entity — a named concept, document reference, or domain term found in a chunk.

Phase 3 extracts entities using two rule-based strategies:
  1. Document-ref regex: matches ``ADR-XXX``, ``INC-XXX``, ``SYS-XXX``, etc.
  2. Domain-term dictionary: matches a curated vocabulary of key demo concepts.

Entity IDs are stable: ``{chunk_id}:{entity_type}:{surface_form_slug}``.
"""

from __future__ import annotations

from pydantic import BaseModel, Field


class Entity(BaseModel):
    """A single entity occurrence extracted from a chunk."""

    entity_id: str = Field(
        ...,
        description=(
            "Stable identifier: '{chunk_id}:{entity_type}:{slug}' "
            "e.g. 'ADR-001:context:document_ref:INC-001'"
        ),
    )
    chunk_id: str = Field(..., description="Chunk where this entity was found")
    doc_id: str = Field(..., description="Source document ID")
    entity_type: str = Field(
        ...,
        description=(
            "Entity type: 'document_ref' | 'system_name' | 'team_ref' | 'domain_term'"
        ),
    )
    surface_form: str = Field(
        ...,
        description="Exact text as it appears in the chunk e.g. 'INC-001', 'active users'",
    )
    canonical_id: str | None = Field(
        default=None,
        description=(
            "Resolved canonical ID where applicable e.g. 'INC-001' for a document_ref. "
            "None for domain_term entities until Phase 6 semantic model."
        ),
    )
