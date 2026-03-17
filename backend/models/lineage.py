"""Lineage model — records the pipeline stage each object passed through.

Every `LineageEvent` answers:
  - which pipeline stage processed an object (`stage_name`)
  - what objects were consumed (`input_object_ids`)
  - what objects were produced (`output_object_ids`)
  - which job and run produced the event (`job_id`, `run_id`)

The lineage store enables answer-to-source path reconstruction: starting from
a claim ID, `upstream_lineage()` walks backwards through the event graph to
the original YAML source documents.

Demo-critical chains:
  - ``CLAIM-Q2-02`` — spans ≥5 events covering raw_ingestion through evidence_selection (SC-L2, SC-L5)
  - ``CLAIM-Q3-01`` — chain includes a ``semantic_interpretation`` stage event (SC-L3)
"""

from __future__ import annotations

from pydantic import BaseModel, Field


class LineageEvent(BaseModel):
    """A single lineage event recording one pipeline stage's effect on an object."""

    event_id: str = Field(
        ...,
        description=(
            "Stable event identifier. Format: 'lineage:{stage_name}:{primary_object_id}'"
        ),
    )
    stage_name: str = Field(
        ...,
        description=(
            "Pipeline stage that produced this event. "
            "One of the nine STAGE_NAMES constants defined in lineage.stages."
        ),
    )
    input_object_ids: list[str] = Field(
        default_factory=list,
        description=(
            "Stable IDs of objects consumed by this stage. "
            "IDs match records in chunks.json, entities.json, relations.json, and provenance.json (SC-L6)."
        ),
    )
    output_object_ids: list[str] = Field(
        default_factory=list,
        description=(
            "Stable IDs of objects produced by this stage. "
            "These become the input_object_ids of the next downstream event."
        ),
    )
    job_id: str | None = Field(
        default=None,
        description=(
            "Job name for display in the Lineage panel. "
            "Examples: 'ingest-adrs', 'chunk-pipeline', 'vector-index-build'."
        ),
    )
    run_id: str | None = Field(
        default=None,
        description=(
            "'run-001' for automated pipeline events. "
            "None for manually-authored demo anchor events (retrieval, evidence, semantic)."
        ),
    )
    created_at: str = Field(
        ...,
        description="ISO 8601 datetime string — INGESTION_TIMESTAMP for automated stages.",
    )
    notes: str | None = Field(
        default=None,
        description=(
            "Human-readable annotation for the Lineage panel. "
            "Set on demo anchor events to narrate the retrieval/evidence/semantic step."
        ),
    )
