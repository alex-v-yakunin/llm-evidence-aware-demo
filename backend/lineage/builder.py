"""Lineage event builder — produces LineageEvent objects for all pipeline stages.

Five generator functions cover the nine pipeline stages:

  1. ``build_raw_ingestion_events``  — one per document (real, SC-L4)
  2. ``build_chunking_events``       — one per chunk (real)
  3. ``build_entity_extraction_events`` — one per entity (real)
  4. ``build_relation_construction_events`` — one per relation (real)
  5. ``build_stub_and_demo_events``  — vector_indexing stubs (Phase 7),
                                       graph_loading stubs (Phase 8),
                                       and hardcoded demo anchor events for
                                       Q1/Q2/Q3 retrieval, evidence selection,
                                       and semantic interpretation chains.

``build_all_lineage()`` calls all five and returns the merged list.

The INGESTION_TIMESTAMP constant mirrors the one in provenance.generator so
all automated events carry the same stable timestamp (deterministic replays).
"""

from __future__ import annotations

from collections.abc import Sequence
from typing import Any

from lineage.stages import (
    CHUNK_JOB_ID,
    CLAIM_Q1_02,
    CLAIM_Q2_02,
    CLAIM_Q3_01,
    ENTITY_JOB_ID,
    GRAPH_LOAD_JOB_ID,
    JOB_IDS,
    Q2_GRAPH_PATH_DOCS,
    QUERY_ID_Q1,
    QUERY_ID_Q2,
    QUERY_ID_Q3,
    RELATION_JOB_ID,
    RETRIEVAL_OUTPUT_Q1,
    RETRIEVAL_OUTPUT_Q2,
    RETRIEVAL_OUTPUT_Q3,
    SEMANTIC_CONCEPT_Q3,
    VECTOR_INDEX_JOB_ID,
    CHUNKING,
    ENTITY_EXTRACTION,
    EVIDENCE_SELECTION,
    GRAPH_LOADING,
    RAW_INGESTION,
    RELATION_CONSTRUCTION,
    RETRIEVAL_EXECUTION,
    SEMANTIC_INTERPRETATION,
    VECTOR_INDEXING,
)
from models.chunk import Chunk
from models.entity import Entity
from models.lineage import LineageEvent
from models.relation import Relation

INGESTION_TIMESTAMP = "2026-03-17T00:00:00Z"

# ID-field name per doc_type (mirrors chunker._ID_FIELD)
_ID_FIELD: dict[str, str] = {
    "adr": "adr_id",
    "system": "system_id",
    "incident": "incident_id",
    "policy": "policy_id",
    "committee": "event_id",
}


# ---------------------------------------------------------------------------
# 1. Raw ingestion — one event per source document
# ---------------------------------------------------------------------------


def build_raw_ingestion_events(
    docs: Sequence[tuple[str, dict[str, Any]]],
) -> list[LineageEvent]:
    """One LineageEvent per raw YAML document (SC-L4).

    input_object_ids: ["{doc_id}.yaml"] — represents the source file
    output_object_ids: [doc_id]
    """
    events: list[LineageEvent] = []
    for doc_type, doc in docs:
        id_field = _ID_FIELD[doc_type]
        doc_id: str = doc.get(id_field, "")
        if not doc_id:
            continue
        events.append(
            LineageEvent(
                event_id=f"lineage:{RAW_INGESTION}:{doc_id}",
                stage_name=RAW_INGESTION,
                input_object_ids=[f"{doc_id}.yaml"],
                output_object_ids=[doc_id],
                job_id=JOB_IDS.get(doc_type, "ingest-unknown"),
                run_id="run-001",
                created_at=INGESTION_TIMESTAMP,
                notes=None,
            )
        )
    return events


# ---------------------------------------------------------------------------
# 2. Chunking — one event per chunk
# ---------------------------------------------------------------------------


def build_chunking_events(chunks: Sequence[Chunk]) -> list[LineageEvent]:
    """One LineageEvent per text chunk.

    input_object_ids: [doc_id]
    output_object_ids: [chunk_id]
    """
    events: list[LineageEvent] = []
    for chunk in chunks:
        events.append(
            LineageEvent(
                event_id=f"lineage:{CHUNKING}:{chunk.chunk_id}",
                stage_name=CHUNKING,
                input_object_ids=[chunk.doc_id],
                output_object_ids=[chunk.chunk_id],
                job_id=CHUNK_JOB_ID,
                run_id="run-001",
                created_at=INGESTION_TIMESTAMP,
                notes=None,
            )
        )
    return events


# ---------------------------------------------------------------------------
# 3. Entity extraction — one event per entity
# ---------------------------------------------------------------------------


def build_entity_extraction_events(entities: Sequence[Entity]) -> list[LineageEvent]:
    """One LineageEvent per extracted entity.

    input_object_ids: [chunk_id]
    output_object_ids: [entity_id]
    """
    events: list[LineageEvent] = []
    for entity in entities:
        events.append(
            LineageEvent(
                event_id=f"lineage:{ENTITY_EXTRACTION}:{entity.entity_id}",
                stage_name=ENTITY_EXTRACTION,
                input_object_ids=[entity.chunk_id],
                output_object_ids=[entity.entity_id],
                job_id=ENTITY_JOB_ID,
                run_id="run-001",
                created_at=INGESTION_TIMESTAMP,
                notes=None,
            )
        )
    return events


# ---------------------------------------------------------------------------
# 4. Relation construction — one event per relation
# ---------------------------------------------------------------------------


def build_relation_construction_events(
    relations: Sequence[Relation],
) -> list[LineageEvent]:
    """One LineageEvent per extracted relation.

    input_object_ids: [source_id, target_id]
    output_object_ids: [relation_id]
    """
    events: list[LineageEvent] = []
    for relation in relations:
        events.append(
            LineageEvent(
                event_id=f"lineage:{RELATION_CONSTRUCTION}:{relation.relation_id}",
                stage_name=RELATION_CONSTRUCTION,
                input_object_ids=[relation.source_id, relation.target_id],
                output_object_ids=[relation.relation_id],
                job_id=RELATION_JOB_ID,
                run_id="run-001",
                created_at=INGESTION_TIMESTAMP,
                notes=None,
            )
        )
    return events


# ---------------------------------------------------------------------------
# 5. Stubs and demo anchor events
# ---------------------------------------------------------------------------


def build_stub_and_demo_events(
    chunks: Sequence[Chunk],
    relations: Sequence[Relation],
) -> list[LineageEvent]:
    """Build stub events for Phases 7/8 and hardcoded demo anchor events.

    Stub events (vector_indexing, graph_loading) satisfy SC-L1 by ensuring
    all eight mandatory stages are present in the lineage store before Phases
    7 and 8 populate them with real data.

    Demo anchor events (retrieval_execution, evidence_selection,
    semantic_interpretation) wire the Q1/Q2/Q3 lineage chains so that
    upstream_lineage() can reconstruct the answer-to-source paths for SC-L2,
    SC-L3, and SC-L5.
    """
    events: list[LineageEvent] = []

    # ------------------------------------------------------------------
    # 5a. vector_indexing stubs — one per chunk (Phase 7 will overwrite)
    # ------------------------------------------------------------------
    for chunk in chunks:
        events.append(
            LineageEvent(
                event_id=f"lineage:{VECTOR_INDEXING}:{chunk.chunk_id}",
                stage_name=VECTOR_INDEXING,
                input_object_ids=[chunk.chunk_id],
                output_object_ids=[f"vec:{chunk.chunk_id}"],
                job_id=VECTOR_INDEX_JOB_ID,
                run_id="run-001",
                created_at=INGESTION_TIMESTAMP,
                notes="Stub — Phase 7 vector index not yet built.",
            )
        )

    # ------------------------------------------------------------------
    # 5b. graph_loading stubs — one per relation (Phase 8 will overwrite)
    # ------------------------------------------------------------------
    for relation in relations:
        events.append(
            LineageEvent(
                event_id=f"lineage:{GRAPH_LOADING}:{relation.relation_id}",
                stage_name=GRAPH_LOADING,
                input_object_ids=[relation.relation_id],
                output_object_ids=[f"edge:{relation.relation_id}"],
                job_id=GRAPH_LOAD_JOB_ID,
                run_id="run-001",
                created_at=INGESTION_TIMESTAMP,
                notes="Stub — Phase 8 graph store not yet built.",
            )
        )

    # ------------------------------------------------------------------
    # 5c. Demo retrieval_execution events — Q1, Q2, Q3
    # ------------------------------------------------------------------

    # Q1: hybrid mode — INC-001 retrieved via graph recovery
    events.append(
        LineageEvent(
            event_id=f"lineage:{RETRIEVAL_EXECUTION}:Q1:hybrid",
            stage_name=RETRIEVAL_EXECUTION,
            input_object_ids=[QUERY_ID_Q1, "INC-001", "ADR-001"],
            output_object_ids=[RETRIEVAL_OUTPUT_Q1],
            job_id="retrieval-hybrid",
            run_id=None,
            created_at=INGESTION_TIMESTAMP,
            notes=(
                "Hybrid retrieval for Q1: ADR-001 was a vector seed; "
                "INC-001 was recovered via ADR-001 → INC-001 graph edge."
            ),
        )
    )

    # Q2: hybrid mode — ADR-007 retrieved; chain includes COM-001 and INC-002
    events.append(
        LineageEvent(
            event_id=f"lineage:{RETRIEVAL_EXECUTION}:Q2:hybrid",
            stage_name=RETRIEVAL_EXECUTION,
            input_object_ids=[QUERY_ID_Q2] + Q2_GRAPH_PATH_DOCS,
            output_object_ids=[RETRIEVAL_OUTPUT_Q2],
            job_id="retrieval-hybrid",
            run_id=None,
            created_at=INGESTION_TIMESTAMP,
            notes=(
                "Hybrid retrieval for Q2: ADR-003 was a vector seed; "
                "ADR-007 was recovered via supersedes edge. "
                "COM-001 and INC-002 form the justification chain."
            ),
        )
    )

    # Q3: hybrid+semantic mode — ADR-011 retrieved after semantic resolution
    events.append(
        LineageEvent(
            event_id=f"lineage:{RETRIEVAL_EXECUTION}:Q3:hybrid_with_semantic_model",
            stage_name=RETRIEVAL_EXECUTION,
            input_object_ids=[QUERY_ID_Q3, "ADR-011", SEMANTIC_CONCEPT_Q3],
            output_object_ids=[RETRIEVAL_OUTPUT_Q3],
            job_id="retrieval-hybrid-semantic",
            run_id=None,
            created_at=INGESTION_TIMESTAMP,
            notes=(
                "Hybrid+semantic retrieval for Q3: query term 'active subscribers' was "
                "resolved to 'paying_active_subscribers' by semantic model; "
                "ADR-011 retrieved because it uses that canonical term."
            ),
        )
    )

    # ------------------------------------------------------------------
    # 5d. Demo evidence_selection events — CLAIM-Q1-02, CLAIM-Q2-02, CLAIM-Q3-01
    # ------------------------------------------------------------------

    events.append(
        LineageEvent(
            event_id=f"lineage:{EVIDENCE_SELECTION}:{CLAIM_Q1_02}",
            stage_name=EVIDENCE_SELECTION,
            input_object_ids=[RETRIEVAL_OUTPUT_Q1],
            output_object_ids=[CLAIM_Q1_02],
            job_id="evidence-selector",
            run_id=None,
            created_at=INGESTION_TIMESTAMP,
            notes=(
                f"INC-001:summary selected as strong evidence for {CLAIM_Q1_02}. "
                "Only reachable via hybrid retrieval (graph recovery), "
                "not by vector-only retrieval."
            ),
        )
    )

    events.append(
        LineageEvent(
            event_id=f"lineage:{EVIDENCE_SELECTION}:{CLAIM_Q2_02}",
            stage_name=EVIDENCE_SELECTION,
            input_object_ids=[RETRIEVAL_OUTPUT_Q2],
            output_object_ids=[CLAIM_Q2_02],
            job_id="evidence-selector",
            run_id=None,
            created_at=INGESTION_TIMESTAMP,
            notes=(
                f"ADR-007:decision selected as strong evidence for {CLAIM_Q2_02}. "
                "Justification chain: INC-002 triggered COM-001 review → "
                "COM-001 produced ADR-007."
            ),
        )
    )

    events.append(
        LineageEvent(
            event_id=f"lineage:{EVIDENCE_SELECTION}:{CLAIM_Q3_01}",
            stage_name=EVIDENCE_SELECTION,
            input_object_ids=[RETRIEVAL_OUTPUT_Q3],
            output_object_ids=[CLAIM_Q3_01],
            job_id="evidence-selector",
            run_id=None,
            created_at=INGESTION_TIMESTAMP,
            notes=(
                f"ADR-011:decision selected as strong evidence for {CLAIM_Q3_01}. "
                "Requires semantic resolution of 'active subscribers' → "
                "'paying_active_subscribers' to surface the correct document."
            ),
        )
    )

    # ------------------------------------------------------------------
    # 5e. Demo semantic_interpretation event — Q3 only (SC-L3)
    # ------------------------------------------------------------------

    events.append(
        LineageEvent(
            event_id=f"lineage:{SEMANTIC_INTERPRETATION}:Q3:paying_active_subscribers",
            stage_name=SEMANTIC_INTERPRETATION,
            input_object_ids=[QUERY_ID_Q3],
            output_object_ids=[SEMANTIC_CONCEPT_Q3],
            job_id="semantic-model",
            run_id=None,
            created_at=INGESTION_TIMESTAMP,
            notes=(
                "Semantic model resolved query term 'active subscribers' → "
                "canonical concept 'paying_active_subscribers'. "
                "This resolution is required to surface ADR-011 over ADR-005."
            ),
        )
    )

    return events


# ---------------------------------------------------------------------------
# Top-level convenience function
# ---------------------------------------------------------------------------


def build_all_lineage(
    docs: Sequence[tuple[str, dict[str, Any]]],
    chunks: Sequence[Chunk],
    entities: Sequence[Entity],
    relations: Sequence[Relation],
) -> list[LineageEvent]:
    """Build all lineage events for the full pipeline.

    Returns events in order:
    raw_ingestion → chunking → entity_extraction → relation_construction
    → vector_indexing (stub) → graph_loading (stub)
    → retrieval_execution (demo) → evidence_selection (demo)
    → semantic_interpretation (demo)
    """
    events: list[LineageEvent] = []
    events.extend(build_raw_ingestion_events(docs))
    events.extend(build_chunking_events(chunks))
    events.extend(build_entity_extraction_events(entities))
    events.extend(build_relation_construction_events(relations))
    events.extend(build_stub_and_demo_events(chunks, relations))
    return events
