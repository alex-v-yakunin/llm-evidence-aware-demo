"""Stage constants for the lineage model.

Defines the nine pipeline stages, job IDs per document type, and the
demo claim IDs used as lineage chain anchors for Q1, Q2, and Q3.

Stage ordering (1–9) mirrors the actual pipeline execution order:
  Stages 1–4: real events built from processed data (Phase 3–4 outputs)
  Stages 5–6: stub events marking Phase 7/8 readiness
  Stages 7–9: demo anchor events wiring the Q1/Q2/Q3 lineage chains
"""

from __future__ import annotations

# ---------------------------------------------------------------------------
# Stage name constants (SC-L1 requires all 8; SC-L3 also requires the 9th)
# ---------------------------------------------------------------------------

RAW_INGESTION = "raw_ingestion"
CHUNKING = "chunking"
ENTITY_EXTRACTION = "entity_extraction"
RELATION_CONSTRUCTION = "relation_construction"
VECTOR_INDEXING = "vector_indexing"
GRAPH_LOADING = "graph_loading"
RETRIEVAL_EXECUTION = "retrieval_execution"
EVIDENCE_SELECTION = "evidence_selection"
SEMANTIC_INTERPRETATION = "semantic_interpretation"

# Ordered list used by SC-L1 checks
STAGE_NAMES: list[str] = [
    RAW_INGESTION,
    CHUNKING,
    ENTITY_EXTRACTION,
    RELATION_CONSTRUCTION,
    VECTOR_INDEXING,
    GRAPH_LOADING,
    RETRIEVAL_EXECUTION,
    EVIDENCE_SELECTION,
    SEMANTIC_INTERPRETATION,
]

# The eight mandatory stages from SC-L1 (excludes semantic_interpretation which
# is required separately by SC-L3)
REQUIRED_STAGES_SC_L1: list[str] = [
    RAW_INGESTION,
    CHUNKING,
    ENTITY_EXTRACTION,
    RELATION_CONSTRUCTION,
    VECTOR_INDEXING,
    GRAPH_LOADING,
    RETRIEVAL_EXECUTION,
    EVIDENCE_SELECTION,
]

# ---------------------------------------------------------------------------
# Job IDs per document type (used in raw_ingestion events)
# ---------------------------------------------------------------------------

# Maps doc_type → job_id string shown in the Lineage panel
JOB_IDS: dict[str, str] = {
    "adr": "ingest-adrs",
    "system": "ingest-systems",
    "incident": "ingest-incidents",
    "policy": "ingest-policies",
    "committee": "ingest-committee",
}

# Job IDs for automated pipeline stages
CHUNK_JOB_ID = "chunk-pipeline"
ENTITY_JOB_ID = "entity-extraction-pipeline"
RELATION_JOB_ID = "relation-extraction-pipeline"
VECTOR_INDEX_JOB_ID = "vector-index-build"       # Phase 7 stub
GRAPH_LOAD_JOB_ID = "graph-store-load"            # Phase 8 stub

# ---------------------------------------------------------------------------
# Demo claim IDs (lineage chain anchors for Q1, Q2, Q3)
# ---------------------------------------------------------------------------

# Claim IDs used in the Provenance/Lineage panel and success criteria
CLAIM_Q1_02 = "CLAIM-Q1-02"
CLAIM_Q2_02 = "CLAIM-Q2-02"
CLAIM_Q3_01 = "CLAIM-Q3-01"

# Retrieval output node IDs: the "selected chunk" that feeds into evidence_selection
# Format: "{doc_id}:{field_name}" (matches stable chunk IDs from chunker)
RETRIEVAL_OUTPUT_Q1 = "INC-001:summary"
RETRIEVAL_OUTPUT_Q2 = "ADR-007:decision"
RETRIEVAL_OUTPUT_Q3 = "ADR-011:decision"

# Semantic concept node ID for Q3 semantic_interpretation → retrieval chain
SEMANTIC_CONCEPT_Q3 = "semantic:paying_active_subscribers"

# Query node IDs used as synthetic inputs for retrieval_execution events
QUERY_ID_Q1 = "query:Q1"
QUERY_ID_Q2 = "query:Q2"
QUERY_ID_Q3 = "query:Q3"

# Q2 graph path: the three documents that form the answer-to-source chain
# (INC-002 triggered COM-001 review → COM-001 produced ADR-007)
Q2_GRAPH_PATH_DOCS = ["ADR-007", "COM-001", "INC-002"]

# Q3 path docs
Q3_GRAPH_PATH_DOCS = ["ADR-011"]
