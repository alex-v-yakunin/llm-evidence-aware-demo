"""Provenance model — records the origin of every ingested object.

Every document, chunk, entity, and relation in the pipeline has a
``ProvenanceRecord`` that answers: who produced it, which activity produced
it, which source document it came from, and when.

The demo-critical case: ``ADR-003``'s document record carries a non-null
``trust_note`` because its approving authority (Finance Committee / COM-FIN)
was dissolved on 2023-06-01. That information is not in ADR-003's text — it
is only visible through the provenance layer.
"""

from __future__ import annotations

from pydantic import BaseModel, Field


class AgentRef(BaseModel):
    """A reference to a known agent in the provenance registry."""

    agent_id: str = Field(
        ...,
        description=(
            "Stable agent identifier e.g. 'ingestion-pipeline-v1', 'finance-committee'"
        ),
    )
    agent_type: str = Field(
        ...,
        description="Agent type: 'automated' | 'human' | 'committee'",
    )
    description: str = Field(
        ...,
        description="Human-readable label for display in the Provenance panel",
    )


class ProvenanceRecord(BaseModel):
    """The complete provenance record for a single pipeline object."""

    record_id: str = Field(
        ...,
        description="Stable ID: 'prov:{object_type}:{object_id}'",
    )
    object_id: str = Field(
        ...,
        description=(
            "ID of the object being described — chunk_id, doc_id, entity_id, or relation_id"
        ),
    )
    object_type: str = Field(
        ...,
        description="One of: 'document' | 'chunk' | 'entity' | 'relation'",
    )
    source_document_id: str = Field(
        ...,
        description="ID of the raw source YAML document this object was derived from",
    )
    extraction_activity: str = Field(
        ...,
        description=(
            "Activity that produced this object: "
            "'document_authoring' | 'field_chunking' | 'entity_extraction' | "
            "'relation_extraction' | 'edge_list_authoring'"
        ),
    )
    producing_agent: AgentRef = Field(
        ...,
        description="The agent responsible for producing this object",
    )
    approving_agent: AgentRef | None = Field(
        default=None,
        description=(
            "The agent that approved or ratified this object. "
            "Populated for document records only."
        ),
    )
    run_id: str | None = Field(
        default=None,
        description=(
            "Pipeline run ID for automated extraction (e.g. 'run-001'). "
            "None for human-authored documents."
        ),
    )
    created_at: str = Field(
        ...,
        description="ISO 8601 datetime string — when this object was produced or ingested",
    )
    trust_note: str | None = Field(
        default=None,
        description=(
            "Non-null when the provenance context materially affects how much weight "
            "to give this object. Currently populated only for ADR-003 "
            "(dissolved approving committee)."
        ),
    )
