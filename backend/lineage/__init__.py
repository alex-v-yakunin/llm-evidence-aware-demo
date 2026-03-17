"""Lineage package — stage constants, event builder, and store query utilities."""

from lineage.builder import (
    build_all_lineage,
    build_chunking_events,
    build_entity_extraction_events,
    build_raw_ingestion_events,
    build_relation_construction_events,
    build_stub_and_demo_events,
)
from lineage.stages import (
    STAGE_NAMES,
    REQUIRED_STAGES_SC_L1,
    JOB_IDS,
    RAW_INGESTION,
    CHUNKING,
    ENTITY_EXTRACTION,
    RELATION_CONSTRUCTION,
    VECTOR_INDEXING,
    GRAPH_LOADING,
    RETRIEVAL_EXECUTION,
    EVIDENCE_SELECTION,
    SEMANTIC_INTERPRETATION,
    CLAIM_Q1_02,
    CLAIM_Q2_02,
    CLAIM_Q3_01,
)
from lineage.store import (
    events_for_object,
    events_for_stage,
    stage_names_present,
    upstream_lineage,
)

__all__ = [
    # Builder
    "build_all_lineage",
    "build_chunking_events",
    "build_entity_extraction_events",
    "build_raw_ingestion_events",
    "build_relation_construction_events",
    "build_stub_and_demo_events",
    # Stage constants
    "STAGE_NAMES",
    "REQUIRED_STAGES_SC_L1",
    "JOB_IDS",
    "RAW_INGESTION",
    "CHUNKING",
    "ENTITY_EXTRACTION",
    "RELATION_CONSTRUCTION",
    "VECTOR_INDEXING",
    "GRAPH_LOADING",
    "RETRIEVAL_EXECUTION",
    "EVIDENCE_SELECTION",
    "SEMANTIC_INTERPRETATION",
    "CLAIM_Q1_02",
    "CLAIM_Q2_02",
    "CLAIM_Q3_01",
    # Store
    "events_for_object",
    "events_for_stage",
    "stage_names_present",
    "upstream_lineage",
]
