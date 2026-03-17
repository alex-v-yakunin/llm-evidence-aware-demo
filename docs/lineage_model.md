# Lineage Model

> **Status:** Implemented in Phase 5.
> **Key demo moments:**
> - Q2: `upstream_lineage("CLAIM-Q2-02")` reconstructs the INC-002 → COM-001 → ADR-007 chain (SC-L2, SC-L5)
> - Q3: the same traversal reaches a `semantic_interpretation` stage event, showing how the semantic model contributed (SC-L3)

---

## Overview

Every pipeline object has a `LineageEvent` that records:

1. **Which stage** processed or produced it (`stage_name`)
2. **What objects were consumed** (`input_object_ids`)
3. **What objects were produced** (`output_object_ids`)
4. **Which job and run** was responsible (`job_id`, `run_id`)

The `upstream_lineage(object_id, events)` utility walks this graph backwards from any object ID — typically a demo claim ID — to reconstruct the full answer-to-source path.

---

## LineageEvent Schema

```python
class LineageEvent(BaseModel):
    event_id: str               # "lineage:{stage_name}:{primary_object_id}"
    stage_name: str             # one of the 9 STAGE_NAMES constants
    input_object_ids: list[str] # stable IDs consumed (match chunk/prov/relation IDs — SC-L6)
    output_object_ids: list[str]# stable IDs produced
    job_id: str | None          # "ingest-adrs", "chunk-pipeline", "retrieval-hybrid", etc.
    run_id: str | None          # "run-001" for automated stages; None for demo anchor events
    created_at: str             # ISO 8601 datetime string
    notes: str | None           # human-readable annotation for the Lineage panel
```

---

## Stage Definitions

Nine stages are defined in `backend/lineage/stages.py`. The first eight are required by SC-L1; the ninth by SC-L3.

| # | `stage_name` | Event source | SC |
|---|---|---|---|
| 1 | `raw_ingestion` | One real event per source YAML document | SC-L4 |
| 2 | `chunking` | One real event per text chunk | — |
| 3 | `entity_extraction` | One real event per extracted entity | — |
| 4 | `relation_construction` | One real event per extracted relation | — |
| 5 | `vector_indexing` | Stub event per chunk (Phase 7 will overwrite) | SC-L1 |
| 6 | `graph_loading` | Stub event per relation (Phase 8 will overwrite) | SC-L1 |
| 7 | `retrieval_execution` | Demo anchor events for Q1, Q2, Q3 | SC-L1, SC-L2, SC-L5 |
| 8 | `evidence_selection` | Demo anchor events for CLAIM-Q1-02, CLAIM-Q2-02, CLAIM-Q3-01 | SC-L1, SC-L2 |
| 9 | `semantic_interpretation` | Demo anchor event for Q3 | SC-L3 |

---

## Event Counts (after `make run-ingestion`)

| Stage | Count | Notes |
|---|---|---|
| `raw_ingestion` | 33 | One per document — SC-L4 gate |
| `chunking` | 75 | One per chunk |
| `entity_extraction` | 229 | One per entity |
| `relation_construction` | 98 | One per relation |
| `vector_indexing` | 75 | Stubs; Phase 7 will replace |
| `graph_loading` | 98 | Stubs; Phase 8 will replace |
| `retrieval_execution` | 3 | Q1 hybrid, Q2 hybrid, Q3 hybrid+semantic |
| `evidence_selection` | 3 | CLAIM-Q1-02, CLAIM-Q2-02, CLAIM-Q3-01 |
| `semantic_interpretation` | 1 | Q3: paying_active_subscribers |
| **Total** | **615** | |

---

## Demo Anchor Event Design

### Q2 Chain (SC-L2, SC-L5)

```
lineage:evidence_selection:CLAIM-Q2-02
  input:  ["ADR-007:decision"]
  output: ["CLAIM-Q2-02"]

lineage:retrieval_execution:Q2:hybrid
  input:  ["query:Q2", "ADR-007", "COM-001", "INC-002"]
  output: ["ADR-007:decision"]
```

Traversal then walks into the real `raw_ingestion` events for ADR-007, COM-001, and INC-002 (produced from their YAML files), and the real `relation_construction` events linking COM-001→ADR-007 and INC-002→COM-001. This yields ≥5 distinct events (SC-L5).

`upstream_lineage("CLAIM-Q2-02")` returns (BFS order):
1. `evidence_selection:CLAIM-Q2-02`
2. `retrieval_execution:Q2:hybrid`
3. `raw_ingestion:ADR-007`, `raw_ingestion:COM-001`, `raw_ingestion:INC-002`
4. `relation_construction` events for the COM-001→ADR-007 and COM-001→INC-002 edges

### Q3 Chain (SC-L3)

```
lineage:evidence_selection:CLAIM-Q3-01
  input:  ["ADR-011:decision"]
  output: ["CLAIM-Q3-01"]

lineage:retrieval_execution:Q3:hybrid_with_semantic_model
  input:  ["query:Q3", "ADR-011", "semantic:paying_active_subscribers"]
  output: ["ADR-011:decision"]

lineage:semantic_interpretation:Q3:paying_active_subscribers
  input:  ["query:Q3"]
  output: ["semantic:paying_active_subscribers"]
```

`upstream_lineage("CLAIM-Q3-01")` reaches `semantic_interpretation:Q3:paying_active_subscribers`, satisfying SC-L3. The notes field of this event explains that "active subscribers" was resolved to the canonical concept "paying_active_subscribers" — which is why ADR-011 (not ADR-005) surfaces in the results.

---

## Store Query Utilities (`backend/lineage/store.py`)

| Function | Signature | Purpose |
|---|---|---|
| `upstream_lineage` | `(object_id, events) → list[LineageEvent]` | BFS backward traversal — SC-L2, SC-L3 |
| `events_for_stage` | `(stage_name, events) → list[LineageEvent]` | Filter by stage — SC-L1, SC-L4 |
| `events_for_object` | `(object_id, events) → list[LineageEvent]` | All events touching an object |
| `stage_names_present` | `(events) → set[str]` | SC-L1 coverage check |

### `upstream_lineage` algorithm

1. Build a reverse index: `output_object_id → [events that produced it]`
2. Initialize a BFS queue with `[object_id]`
3. For each queue item, find all events that produced it (via the reverse index)
4. Add each event's `input_object_ids` to the queue (deduplicating)
5. Return all visited events in BFS order

---

## SC-L6 Compliance

Lineage events use stable IDs that cross-reference the other processed data files:

| Lineage ID format | Matches record in |
|---|---|
| `{doc_id}` (e.g. "INC-002") | `provenance.json` → `object_id` where `object_type == "document"` |
| `{chunk_id}` (e.g. "ADR-001:context") | `chunks.json` → `chunk_id`; `provenance.json` → `object_id` where `object_type == "chunk"` |
| `{entity_id}` | `entities.json` → `entity_id` |
| `{relation_id}` | `relations.json` → `relation_id` |
| `vec:{chunk_id}` | Phase 7 vector index (stub during Phase 5) |
| `edge:{relation_id}` | Phase 8 graph store (stub during Phase 5) |

---

## How Lineage Is Consumed

### Phase 11 — Orchestration

The orchestrator populates `QueryResponse.lineage_links` by:

1. Collecting the `record_id` values for all evidence-supporting objects.
2. Calling `upstream_lineage(claim_id, events)` for each claim.
3. Serialising the returned events as `lineage_links`.

### Phase 15 — Demo UI (Lineage Panel)

The Lineage panel renders the `lineage_links` list as a visual chain:
- Each event is a node with `stage_name`, `job_id`, and `notes`.
- Edges connect output → input IDs.
- The `semantic_interpretation` stage node is highlighted in Q3 to illustrate Point 4 (semantic modeling improves interpretation).
- The `trust_note` from provenance is shown as a warning badge on any evidence node sourced from ADR-003.

---

## Files

| File | Role |
|---|---|
| `backend/models/lineage.py` | `LineageEvent` Pydantic model |
| `backend/lineage/stages.py` | Stage name constants, job IDs, demo claim IDs |
| `backend/lineage/builder.py` | Five generator functions + `build_all_lineage()` |
| `backend/lineage/store.py` | `upstream_lineage()`, `events_for_stage()`, `events_for_object()` |
| `backend/storage/paths.py` | `LINEAGE_PATH` constant |
| `backend/storage/writer.py` | `write_lineage()` |
| `backend/storage/reader.py` | `read_lineage()` |
| `data/processed/lineage.json` | Generated output (after `make run-ingestion`) |
