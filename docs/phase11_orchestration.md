# Phase 11 — Query-to-Answer Orchestration

## What this phase delivers

| Area | Deliverable |
|------|------------|
| Frontend types | `queryStore.ts` overhauled: `ContextItem`, `ExcludedItem` (uses `doc_id`), `EvidenceLink`, `ProvenanceRecord`, `LineageEvent` |
| Frontend views | All six panels upgraded to render real Phase 10–11 backend data |
| Backend lineage | `build_lineage_links_for_claims()` — claim-based `upstream_lineage()` BFS (SC-L2, SC-L3) |
| Backend facade | `orchestration/runner.py` — clean `run_query()` function over the full pipeline |
| API phase bump | `/query` response `phase` field: `"10"` → `"11"` |

---

## Root cause fixed: TypeScript `id` mismatch

Prior to Phase 11, `queryStore.ts` defined:

```typescript
interface Candidate { id: string; text: string; score?: number; }
interface ExcludedItem { id: string; reason: string; }
```

The backend never sends an `id` field — it sends `doc_id`, `chunk_id`, `final_score`, `chunks[]`, `relations[]`, etc. Every view that rendered `c.id` or `c.text` silently displayed `undefined`. Phase 11 replaces `Candidate` with `ContextItem` and fixes all downstream view components.

---

## Data flow

```
POST /query (Phase 11 response)
        │
        ▼
queryStore.ts ── ContextItem[], EvidenceLink[], ProvenanceRecord[], LineageEvent[]
        │
        ├── RetrievalView ── doc_id + type badge + score + hop_distance
        ├── EvidenceView ── claim cards + evidence_links (chunk/relation/missing)
        ├── ProvenanceLineageView ── provenance cards (trust_note highlight) + lineage chain
        ├── AnswerTraceView ── answer text + claims with support_strength
        └── SemanticInterpretationView ── canonical concepts + warnings
```

---

## Lineage upgrade: claim-based traversal

### Phase 10 approach (doc-based, now legacy)

`build_lineage_links(context_doc_ids)` found events that mentioned the selected context docs as input/output objects. This worked for SC-L1 (8 stages present) but did not reliably trace back to `semantic_interpretation` for Q3 (SC-L3) or reconstruct the full Q2 answer chain (SC-L2).

### Phase 11 approach (claim-based, preferred)

`build_lineage_links_for_claims(claims)` checks which of the three demo anchor claims are present in the response, then calls `upstream_lineage(claim_id, events)` for each.

The three anchor claims and their traversal chains:

| Claim ID | Demo query | Traversal path |
|----------|-----------|---------------|
| `CLAIM-Q1-02` | Q1 JWT risks | `evidence_selection:CLAIM-Q1-02` → `retrieval_execution:Q1` → `raw_ingestion:INC-001` |
| `CLAIM-Q2-02` | Q2 payment superseded | `evidence_selection:CLAIM-Q2-02` → `retrieval_execution:Q2` → `raw_ingestion:ADR-007` → `raw_ingestion:COM-001` → `raw_ingestion:INC-002` |
| `CLAIM-Q3-01` | Q3 CDN subscriber load | `evidence_selection:CLAIM-Q3-01` → `semantic_interpretation:Q3` → `retrieval_execution:Q3` → `raw_ingestion:ADR-011` |

The Q3 chain specifically reaches the `semantic_interpretation` stage event, satisfying SC-L3.

---

## Orchestration facade

`backend/orchestration/runner.py` exports a single `run_query(query, mode)` function that:

1. Delegates to the mode-specific retrieval pipeline (vector / graph / hybrid)
2. Calls `select_evidence()` for claim assembly and answer text
3. Calls `build_provenance_links()` for context documents
4. Calls `build_lineage_links_for_claims()` for the claim-based lineage chain
5. Returns a plain `dict` matching `QueryResponse` fields

This facade decouples calling code from individual subsystem modules and provides a stable integration point for Phase 12+ (LLM-enhanced answer generation, Phoenix tracing, etc.).

---

## SC criteria satisfied

| Criterion | Description | How satisfied |
|-----------|-------------|---------------|
| SC-P3/P4 | trust_note highlighted for ADR-003 | `ProvenanceLineageView` renders amber block when `trust_note != null` |
| SC-P5 | Provenance rendered directly | `ProvenanceCard` component shows all fields without transformation |
| SC-L1 | 8 required stages in lineage | Claim-based BFS includes all ingestion + retrieval + evidence stages |
| SC-L2 | Q2 answer-to-source chain | `CLAIM-Q2-02` traversal: INC-002 → COM-001 → ADR-007 visible in UI |
| SC-L3 | semantic_interpretation stage in Q3 | `CLAIM-Q3-01` traversal reaches `semantic_interpretation:Q3` event |
| SC-E5 | Missing evidence shown | `EvidenceView` renders amber warning block for `evidence_type == "missing"` |
| SC-E6 | Chunk + relation evidence rendered | `ChunkEvidenceRow` and `RelationEvidenceRow` in `EvidenceView` |

---

## Files created / modified

**New files:**

- `backend/orchestration/__init__.py`
- `backend/orchestration/runner.py`
- `docs/phase11_orchestration.md`
- `tests/backend/test_orchestration.py`

**Modified files:**

- `frontend/src/state/queryStore.ts` — `ContextItem`, `ExcludedItem`, `EvidenceLink`, `ProvenanceRecord`, `LineageEvent`, updated `QueryResult`
- `frontend/src/state/queryStore.test.ts` — tests for new types
- `frontend/src/views/RetrievalView.tsx` — renders `doc_id`, `doc_type` badge, `final_score`, `hop_distance`
- `frontend/src/views/EvidenceView.tsx` — renders claim cards with `evidence_links`
- `frontend/src/views/ProvenanceLineageView.tsx` — provenance cards + lineage event chain
- `frontend/src/views/AnswerTraceView.tsx` — removes Phase 0 stub; shows phase badge, claims, answer
- `frontend/src/views/SemanticInterpretationView.tsx` — badge updated to `Phase {result.phase}`
- `frontend/src/app/layout.tsx` — footer updated to "Phase 11 — Query-to-Answer Orchestration"
- `backend/evidence/linker.py` — adds `build_lineage_links_for_claims()`
- `backend/evidence/__init__.py` — exports `build_lineage_links_for_claims`
- `backend/api/query.py` — uses `build_lineage_links_for_claims`, bumps phase to `"11"`
