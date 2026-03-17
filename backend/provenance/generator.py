"""Provenance generator — produces ProvenanceRecord objects for all pipeline objects.

Four generators cover the full pipeline output:

  1. ``generate_document_provenance``  — one record per raw YAML document
  2. ``generate_chunk_provenance``     — one record per text chunk
  3. ``generate_entity_provenance``    — one record per extracted entity
  4. ``generate_relation_provenance``  — one record per extracted relation

``generate_all_provenance`` runs all four and returns the merged list.

Document dates from YAML are used as ``created_at`` for document records.
All automated pipeline records use ``INGESTION_TIMESTAMP`` (fixed for
deterministic replays across demo sessions).
"""

from __future__ import annotations

from collections.abc import Sequence
from typing import Any

from models.chunk import Chunk
from models.entity import Entity
from models.provenance import AgentRef, ProvenanceRecord
from models.relation import Relation
from provenance.agents import (
    APPROVED_BY_MAP,
    DOC_AUTHOR_MAP,
    get_agent,
    get_trust_note,
)

# Fixed ingestion timestamp — stable across demo runs so provenance records
# are deterministic even when the pipeline is re-run.
INGESTION_TIMESTAMP = "2026-03-17T00:00:00Z"

_PIPELINE_AGENT: AgentRef = get_agent("ingestion-pipeline-v1")

# Mapping from doc_type → id field in the YAML
_ID_FIELD: dict[str, str] = {
    "adr": "adr_id",
    "system": "system_id",
    "incident": "incident_id",
    "policy": "policy_id",
    "committee": "event_id",
}

# Mapping from doc_type → date field in the YAML (may be absent)
_DATE_FIELD: dict[str, str] = {
    "adr": "date",
    "system": "",
    "incident": "",
    "policy": "",
    "committee": "",
}


def _doc_date(doc: dict[str, Any], doc_type: str) -> str:
    """Return the document date as an ISO string, or the ingestion timestamp if absent."""
    date_key = _DATE_FIELD.get(doc_type, "")
    if date_key:
        val = doc.get(date_key)
        if val:
            # YAML may parse dates as datetime.date objects
            return str(val) if not hasattr(val, "isoformat") else val.isoformat()
    return INGESTION_TIMESTAMP


# ---------------------------------------------------------------------------
# 1. Document provenance
# ---------------------------------------------------------------------------


def generate_document_provenance(
    docs: Sequence[tuple[str, dict[str, Any]]],
) -> list[ProvenanceRecord]:
    """Generate one ProvenanceRecord for each raw YAML document.

    For ADRs the approving committee is read from the ``approved_by`` field.
    If that committee has a trust note (currently only ``COM-FIN``), the note
    is propagated to ``trust_note``.
    """
    records: list[ProvenanceRecord] = []

    for doc_type, doc in docs:
        id_field = _ID_FIELD[doc_type]
        doc_id: str = doc.get(id_field, "")
        if not doc_id:
            continue

        author_agent_id = DOC_AUTHOR_MAP.get(doc_id, "adr-author-plat")
        producing_agent = get_agent(author_agent_id)

        # Resolve approving agent (ADRs only)
        approving_agent: AgentRef | None = None
        trust_note: str | None = None

        approved_by_raw: str | None = doc.get("approved_by")
        if approved_by_raw:
            approving_agent_id = APPROVED_BY_MAP.get(str(approved_by_raw).strip())
            if approving_agent_id:
                approving_agent = get_agent(approving_agent_id)
                trust_note = get_trust_note(approving_agent_id)

        records.append(
            ProvenanceRecord(
                record_id=f"prov:document:{doc_id}",
                object_id=doc_id,
                object_type="document",
                source_document_id=doc_id,
                extraction_activity="document_authoring",
                producing_agent=producing_agent,
                approving_agent=approving_agent,
                run_id=None,
                created_at=_doc_date(doc, doc_type),
                trust_note=trust_note,
            )
        )

    return records


# ---------------------------------------------------------------------------
# 2. Chunk provenance
# ---------------------------------------------------------------------------


def generate_chunk_provenance(
    chunks: Sequence[Chunk],
    run_id: str = "run-001",
) -> list[ProvenanceRecord]:
    """Generate one ProvenanceRecord for each text chunk.

    All chunks are produced by the ingestion pipeline (automated extraction).
    """
    records: list[ProvenanceRecord] = []
    for chunk in chunks:
        records.append(
            ProvenanceRecord(
                record_id=f"prov:chunk:{chunk.chunk_id}",
                object_id=chunk.chunk_id,
                object_type="chunk",
                source_document_id=chunk.doc_id,
                extraction_activity="field_chunking",
                producing_agent=_PIPELINE_AGENT,
                approving_agent=None,
                run_id=run_id,
                created_at=INGESTION_TIMESTAMP,
                trust_note=None,
            )
        )
    return records


# ---------------------------------------------------------------------------
# 3. Entity provenance
# ---------------------------------------------------------------------------


def generate_entity_provenance(
    entities: Sequence[Entity],
    run_id: str = "run-001",
) -> list[ProvenanceRecord]:
    """Generate one ProvenanceRecord for each extracted entity."""
    records: list[ProvenanceRecord] = []
    for entity in entities:
        records.append(
            ProvenanceRecord(
                record_id=f"prov:entity:{entity.entity_id}",
                object_id=entity.entity_id,
                object_type="entity",
                source_document_id=entity.doc_id,
                extraction_activity="entity_extraction",
                producing_agent=_PIPELINE_AGENT,
                approving_agent=None,
                run_id=run_id,
                created_at=INGESTION_TIMESTAMP,
                trust_note=None,
            )
        )
    return records


# ---------------------------------------------------------------------------
# 4. Relation provenance
# ---------------------------------------------------------------------------


def generate_relation_provenance(
    relations: Sequence[Relation],
    run_id: str = "run-001",
) -> list[ProvenanceRecord]:
    """Generate one ProvenanceRecord for each extracted relation.

    Relations sourced from ``edges.json`` use ``'edge_list_authoring'`` as
    their extraction activity (manually authored, not automated extraction).
    YAML-derived relations use ``'relation_extraction'``.
    """
    records: list[ProvenanceRecord] = []
    for relation in relations:
        if relation.source_field == "edges.json":
            activity = "edge_list_authoring"
        else:
            activity = "relation_extraction"

        records.append(
            ProvenanceRecord(
                record_id=f"prov:relation:{relation.relation_id}",
                object_id=relation.relation_id,
                object_type="relation",
                source_document_id=relation.source_id,
                extraction_activity=activity,
                producing_agent=_PIPELINE_AGENT,
                approving_agent=None,
                run_id=run_id,
                created_at=INGESTION_TIMESTAMP,
                trust_note=None,
            )
        )
    return records


# ---------------------------------------------------------------------------
# Top-level convenience function
# ---------------------------------------------------------------------------


def generate_all_provenance(
    docs: Sequence[tuple[str, dict[str, Any]]],
    chunks: Sequence[Chunk],
    entities: Sequence[Entity],
    relations: Sequence[Relation],
    run_id: str = "run-001",
) -> list[ProvenanceRecord]:
    """Generate provenance records for every pipeline object.

    Returns the combined list in the order:
    documents → chunks → entities → relations.
    """
    records: list[ProvenanceRecord] = []
    records.extend(generate_document_provenance(docs))
    records.extend(generate_chunk_provenance(chunks, run_id=run_id))
    records.extend(generate_entity_provenance(entities, run_id=run_id))
    records.extend(generate_relation_provenance(relations, run_id=run_id))
    return records
