# Provenance Model

> **Status:** Implemented in Phase 4.
> **Key demo moment:** ADR-003's provenance carries a dissolved-committee trust note — visible only through this layer, not in ADR-003's text.

---

## Overview

Every object produced by the ingestion pipeline — documents, chunks, entities, and relations — has a corresponding `ProvenanceRecord`. The provenance layer answers four questions for each object:

1. **Who produced it?** (`producing_agent`)
2. **What activity produced it?** (`extraction_activity`)
3. **Which source document did it come from?** (`source_document_id`)
4. **Is the provenance context trustworthy?** (`trust_note`)

The provenance is stored at `data/processed/provenance.json` and is consumed in Phase 10 (Evidence Model) and Phase 11 (Orchestration) to populate the `provenance_links` field in the `QueryResponse`.

---

## ProvenanceRecord Schema

```python
class AgentRef(BaseModel):
    agent_id: str       # "ingestion-pipeline-v1", "finance-committee", ...
    agent_type: str     # "automated" | "human" | "committee"
    description: str    # human-readable label shown in the Provenance panel

class ProvenanceRecord(BaseModel):
    record_id: str              # "prov:{object_type}:{object_id}"
    object_id: str              # e.g. "ADR-003", "ADR-001:context", "ADR-007:supersedes:ADR-003"
    object_type: str            # "document" | "chunk" | "entity" | "relation"
    source_document_id: str     # the raw YAML doc this object came from
    extraction_activity: str    # see Activity Types below
    producing_agent: AgentRef
    approving_agent: AgentRef | None   # only for document records
    run_id: str | None          # pipeline run ID; None for human-authored documents
    created_at: str             # ISO 8601 datetime string
    trust_note: str | None      # non-null when provenance context affects weight
```

### Activity Types

| `extraction_activity` | Produced By | Object Types |
|---|---|---|
| `document_authoring` | Human author / committee | `document` |
| `field_chunking` | Ingestion pipeline | `chunk` |
| `entity_extraction` | Ingestion pipeline | `entity` |
| `relation_extraction` | Ingestion pipeline | `relation` |
| `edge_list_authoring` | Human / manually authored edge list | `relation` |

---

## Agent Registry

All agents are defined in `backend/provenance/agents.py`. The full list:

| `agent_id` | `agent_type` | Description |
|---|---|---|
| `ingestion-pipeline-v1` | `automated` | Phase 3 ingestion pipeline — run-001 |
| `adr-author-plat` | `human` | Platform Engineering team — ADR author |
| `adr-author-pay` | `human` | Payments team — ADR author |
| `adr-author-stream` | `human` | Streaming team — ADR author |
| `adr-author-data` | `human` | Data team — ADR author |
| `adr-author-sec` | `human` | Security team — ADR author |
| `incident-response-team` | `human` | On-call incident response team |
| `policy-author-plat` | `human` | Platform Engineering — policy author |
| `policy-author-sec` | `human` | Security team — policy author |
| `policy-author-stream` | `human` | Streaming team — policy author |
| `policy-author-pay` | `human` | Payments team — policy author |
| `security-committee` | `committee` | COM-SEC — Security Committee (active) |
| `finance-committee` | `committee` | COM-FIN — Finance Committee (dissolved 2023-06-01) |
| `architecture-review-board` | `committee` | COM-ARCH — Architecture Review Board (active) |

### Committee ID Mapping

The `approved_by` field in ADR YAML files uses committee event IDs. These map to agent IDs as follows:

| YAML `approved_by` | `agent_id` |
|---|---|
| `COM-FIN` | `finance-committee` |
| `COM-SEC` | `security-committee` |
| `COM-ARCH` | `architecture-review-board` |
| `COM-001` | `architecture-review-board` |
| `COM-002` | `security-committee` |
| `COM-003` | `architecture-review-board` |

---

## Trust Note Rules

Trust notes are defined in `TRUST_NOTES` in `backend/provenance/agents.py`. A trust note is attached to every `ProvenanceRecord` whose `approving_agent` matches a key in this dictionary.

Currently one trust note is registered:

```python
TRUST_NOTES = {
    "finance-committee": (
        "Approving authority (Finance Committee / COM-FIN) was dissolved on 2023-06-01. "
        "This decision predates the dissolution. Historical decision authority unclear."
    ),
}
```

### Demo-Critical Instance: ADR-003

ADR-003 (`dataset/raw/adrs/ADR-003.yaml`) has `approved_by: COM-FIN`. This resolves to `finance-committee` which is in `TRUST_NOTES`. Therefore:

- `ADR-003`'s `ProvenanceRecord.trust_note` is non-null.
- The trust note text is: *"Approving authority (Finance Committee / COM-FIN) was dissolved on 2023-06-01. This decision predates the dissolution. Historical decision authority unclear."*
- This note does **not** appear anywhere in ADR-003's text — it is only visible through the provenance layer.
- In the demo this is the **Point 6 proof moment** — the audience can see that even though ADR-003 appears in retrieved results, its authority is in question.

---

## Object Type Coverage

Approximately 435 records are generated for the 33-document corpus:

| Object Type | Source | Count (approx) |
|---|---|---|
| `document` | 33 raw YAML documents | 33 |
| `chunk` | Field-level chunking (Phase 3) | 75 |
| `entity` | Regex + dictionary extraction | ~290 |
| `relation` | YAML fields + edges.json | ~37 |

Exact counts vary with the entity extractor's deduplication logic per chunk.

---

## How Provenance Is Consumed

### Phase 10 — Evidence Model

When the evidence selector identifies a set of supporting chunks for a claim, the `source_document_id` from each chunk's provenance record is used to:

1. Retrieve the document-level `ProvenanceRecord` for the source document.
2. Check if `trust_note` is non-null.
3. If yes, include the trust note as a warning alongside the evidence item.

### Phase 11 — Orchestration

The orchestrator populates the `QueryResponse.provenance_links` field by:

1. Collecting the `record_id` values for all evidence-supporting objects.
2. Loading the corresponding `ProvenanceRecord` objects from `provenance.json`.
3. Serialising them as the `provenance_links` list.

The frontend Provenance panel reads this list to render the provenance table, including the `trust_note` warning banner for ADR-003-derived evidence.

---

## Files

| File | Role |
|---|---|
| `backend/models/provenance.py` | Pydantic models: `AgentRef`, `ProvenanceRecord` |
| `backend/provenance/agents.py` | Agent registry, `TRUST_NOTES`, `APPROVED_BY_MAP`, `DOC_AUTHOR_MAP` |
| `backend/provenance/generator.py` | Generator functions for all four object types |
| `backend/storage/paths.py` | `PROVENANCE_PATH` constant |
| `backend/storage/writer.py` | `write_provenance()` |
| `backend/storage/reader.py` | `read_provenance()` |
| `data/processed/provenance.json` | Generated output (after `make run-ingestion`) |
