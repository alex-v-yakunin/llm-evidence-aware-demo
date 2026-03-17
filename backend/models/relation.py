"""Relation — a typed directional link between two documents.

Phase 3 extracts relations from two sources:
  1. Structured YAML fields: ``supersedes``, ``related_risks``, ``affected_systems``,
     ``dependencies``, ``approved_by``, ``related_decisions``, ``impacted_objects``.
  2. Authored edge list: ``dataset/generated/edges.json`` (carries ``demo_role`` labels).

Relation IDs are stable: ``{source_id}:{relation_type}:{target_id}``.
When duplicate relations appear from both sources, the edge-list version takes
precedence so that ``demo_role`` is preserved.
"""

from __future__ import annotations

from pydantic import BaseModel, Field


class Relation(BaseModel):
    """A single typed directional relation between two document IDs."""

    relation_id: str = Field(
        ...,
        description=(
            "Stable identifier: '{source_id}:{relation_type}:{target_id}' "
            "e.g. 'ADR-007:supersedes:ADR-003'"
        ),
    )
    source_id: str = Field(..., description="ID of the source document e.g. 'ADR-007'")
    relation_type: str = Field(
        ...,
        description=(
            "Relation type e.g. 'supersedes' | 'affects' | 'justified_by' | 'approved_by' | "
            "'depends_on' | 'related_to' | 'mentions' | 'constrains' | 'produced' | "
            "'references' | 'related_decisions' | 'impacted_objects'"
        ),
    )
    target_id: str = Field(..., description="ID of the target document e.g. 'ADR-003'")
    source_field: str = Field(
        ...,
        description=(
            "Which source produced this relation: a YAML field name "
            "e.g. 'supersedes', 'related_risks' or 'edges.json'"
        ),
    )
    demo_role: str | None = Field(
        default=None,
        description=(
            "Demo role label from edges.json e.g. 'q1_recovery_edge', 'q2_lineage'. "
            "None if derived from a YAML field only."
        ),
    )
