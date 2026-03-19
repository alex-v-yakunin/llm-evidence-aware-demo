# Demo Cases Verification

**Status:** Verified — all 8 demo cases are implemented and wired to the UI/backend.

This document maps each demo case to the implementing components and confirms the flow.

---

## 1. Vector-only miss

**Goal:** On the embedding map, show that the relevant object exists but vector-only does not include it in top-k.

| Check | Implementation |
|-------|----------------|
| Embedding map shows INC-001 | `EmbeddingMapPanel` loads `umap_coords.json`; INC-001 has `demo_role: "missed_relevant"` and symbol `diamond` (see `DEMO_ROLE_SYMBOL`). |
| Vector-only top-k excludes INC-001 | In `api/query.py`, vector mode: `retrieved_candidates = hits`, `selected_context = hits[:5]`; backend vector search returns top-10, so INC-001 (rank >10 for Q1) never appears. |
| Evidence shows unsupported claim | `EvidenceView` / `AnswerTraceView`: CLAIM-Q1-02 is `unsupported` when INC-001 is not in `selected_context` (evidence selector uses `strong_doc_ids=(INC-001,)`). |

**Flow:** Run Q1 in Vector Only → Retrieval tab: INC-001 absent from Selected Context → Corpus → Embedding Map: INC-001 visible as diamond (missed_relevant) → Evidence: CLAIM-Q1-02 Unsupported.

---

## 2. Graph-only insufficiency

**Goal:** On the graph map, show that graph-only returns related nodes but some have weak answer relevance.

| Check | Implementation |
|-------|----------------|
| Graph returns 6+ nodes for Q1 | Graph mode in `api/query.py`: `_graph_candidates(query, max_hops=2)`; `selected_context = hits` (all graph nodes). Backend graph retrieval returns 6+ nodes for Q1. |
| Graph map shows nodes and highlights | `GraphMapPanel` loads `/corpus/graph` (nodes from `relations.json` + `visualization_labels.json`). When `result` is set, `selected_context` doc_ids get class `highlighted` (gold border). |
| Weak-relevance nodes present | Demo script: POL-001, SYS-002, SYS-003, SYS-004 are structural neighbors; narrative explains “no answer relevance.” Node `demo_role` (e.g. `graph_noise` for SYS-008) is in data; optional: show in tooltip. |

**Flow:** Run Q1 in Graph Only → Retrieval: many candidates → Corpus → Graph Map: all returned nodes highlighted; presenter points out POL-001, SYS-002, etc. as weak relevance.

---

## 3. Hybrid recovery

**Goal:** Show how vector seeds + graph expansion produce a better candidate set.

| Check | Implementation |
|-------|----------------|
| Hybrid uses vector + graph | `hybrid/orchestrator.py`: vector_search → seed doc_ids → graph expansion → hybrid_rerank → selected_context (top-k). |
| INC-001 in hybrid context | Reranker gives graph-recovered docs a score from adjacent seed; INC-001 via ADR-001→INC-001 edge enters and is reranked (e.g. position 2). |
| UI shows source (vector vs graph_recovery) | `RetrievalView`: `CandidateCard` shows `item.source` with `SOURCE_BADGE["graph_recovery"]` for graph-recovered items. |
| Recovery path on graph map | After hybrid run, `selected_context` includes ADR-001 and INC-001; `GraphMapPanel` highlights both and the edge between them (connected edges among selected get `highlighted`). |
| Embedding map shows recovery | INC-001 appears in “Selected context” overlay (gold ring) when it is in `result.selected_context`. |

**Flow:** Run Q1 in Hybrid → Retrieval: INC-001 in Selected Context with “graph_recovery” badge → Corpus → Embedding Map: INC-001 in selected overlay → Graph Map: ADR-001 → INC-001 edge highlighted.

---

## 4. Semantic interpretation case

**Goal:** Show how the query was normalized to canonical concepts and how that changed retrieval.

| Check | Implementation |
|-------|----------------|
| Interpretation only in hybrid+semantic | `api/query.py`: `semantic_interpretation` set only for `hybrid_with_semantic_model`; `interpret(query)` in `hybrid/orchestrator.py`. |
| UI: raw query, concepts, aliases, warnings | `SemanticInterpretationView`: raw_query, canonical_concepts (ConceptCard), resolved_aliases, semantic_warnings. |
| Retrieval change visible | Q2: “replaced” → supersedes_relation; ADR-003 enters context. Q3: “active subscribers” → paying_active_subscribers; ADR-005 excluded, ADR-011 promoted. Shown in Retrieval + Excluded panel. |

**Flow:** Run Q2 or Q3 in Hybrid + Semantic Model → Semantic Interpretation: concepts and aliases → Retrieval: different selected/excluded set vs vector/hybrid without semantic.

---

## 5. Evidence-backed answer

**Goal:** Answer panel: claims → supporting evidence.

| Check | Implementation |
|-------|----------------|
| Claims list with support strength | `EvidenceView` and `AnswerTraceView`: `result.claims` with `support_strength` (strong_support, partial_support, weak_support, unsupported) and badges. |
| Evidence links per claim | `result.evidence_links` filtered by `claim_id` in `EvidenceView`; `EvidenceLinksForClaim` renders ChunkEvidenceRow, RelationEvidenceRow, MissingEvidenceRow. |
| Chunk and relation evidence | Evidence selector builds `evidence_links` with `evidence_type`: chunk (text_excerpt), relation (source_id, relation_type, target_id), missing (reason). |

**Flow:** After any query → Evidence tab: claims with strength and linked evidence items; Answer / Trace: same claims plus full answer text and trace.

---

## 6. Provenance case

**Goal:** Show where each evidence item came from and why it affects trust.

| Check | Implementation |
|-------|----------------|
| Provenance records for context docs | `build_provenance_links(prov_doc_ids)` in `evidence/linker.py`; `prov_doc_ids` from `selected_context`; returns records from `provenance.json`. |
| Trust note for ADR-003 | ADR-003 provenance has `trust_note` (e.g. dissolved Finance Committee); `ProvenanceLineageView` → `ProvenanceCard`: amber border and warning block when `trust_note` is present. |
| Fields shown | ProvenanceCard: object_id, object_type, producing_agent, approving_agent, created_at, trust_note. |

**Flow:** Run Q2 Hybrid → Provenance / Lineage: open ADR-003 → trust note visible with amber highlight.

---

## 7. Lineage case

**Goal:** Show how source document became chunk / relation / evidence / answerable object.

| Check | Implementation |
|-------|----------------|
| Lineage links from claims | `build_lineage_links_for_claims(claims)` in `evidence/linker.py`; returns events from `lineage.json` for claim-related objects (e.g. CLAIM-Q2-02 → INC-002 → COM-001 → ADR-007). |
| Stages and IDs | `ProvenanceLineageView`: LineageEventRow shows stage_name, job_id, notes, input_object_ids, output_object_ids; edge pills show IDs flowing between stages. |
| Semantic stage for Q3 | Q3 lineage chain includes `semantic_interpretation`; stage badge and row use violet styling (SC-L3). |

**Flow:** Run Q2 Hybrid → Provenance / Lineage → Lineage: chain from answer/claim back to raw_ingestion/chunking/relation/evidence_selection.

---

## 8. Full backstage trace

**Goal:** User sees the full pipeline from query to answer, not only the final answer.

| Check | Implementation |
|-------|----------------|
| Trace spans per mode | `TraceRecorder` in `api/query.py`: vector (vector_search, evidence_selection); graph (graph_expansion, evidence_selection); hybrid (vector_search, graph_expansion, reranking, evidence_selection); hybrid+semantic (+ semantic_interpretation). |
| UI shows pipeline | `AnswerTraceView`: answer text, claims, then “Execution Trace” with `result.trace_spans`; each SpanRow: span_name, duration_ms, inputs, outputs, notes. |

**Flow:** Run any query → Answer / Trace: read answer and claims, then scroll to Execution Trace to see each step (vector_search, semantic_interpretation, graph_expansion, reranking, evidence_selection).

---

## Data dependencies

| Case | Key data |
|------|----------|
| 1, 3 | `umap_coords.json`: INC-001 `demo_role: missed_relevant`. Vector index: INC-001 not in top-10 for Q1. |
| 2 | `relations.json` + `visualization_labels.json` for graph; graph expansion returns 6+ nodes for Q1. |
| 4 | `semantic/interpreter.py` + concepts; Q2/Q3 aliases and warnings. |
| 5 | `evidence/claims.py` registry; `evidence_links` from selector. |
| 6 | `provenance.json`: ADR-003 `trust_note`. |
| 7 | `lineage.json`: events for raw_ingestion, chunking, entity_extraction, relation_construction, retrieval_execution, evidence_selection, semantic_interpretation (Q3). |
| 8 | `TraceRecorder` in query API and hybrid orchestrator. |

---

## Optional improvements

1. **Graph map:** Show `demo_role` (e.g. “graph_noise”) in node tooltip so “weak relevance” is explicit on hover.
2. **Retrieval:** Optional side-by-side “Vector vs Hybrid” comparison for the same query (current flow: run twice and compare by switching mode).
3. **Embedding map:** Optional “Missed by vector” callout for points with `demo_role === "missed_relevant"` when the current result is vector mode and that doc is not in selected_context.

All 8 demo cases are implemented and match the demo script and success criteria.
