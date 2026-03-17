# Success Criteria

**Status:** Complete — Phase 1

This document defines what "passing" looks like for each of the seven demo thesis points.
Each criterion is expressed as a concrete, testable observation — not a vague quality statement.

All criteria reference specific document IDs, claim IDs, and query IDs defined in `demo_queries.md`.

---

## How to Use This Document

At each relevant phase, verify the acceptance criteria listed for that phase.
At Phase 17 (evaluation), verify all criteria across all queries and record the results.
For the live demo, every criterion in the "Demo-visible" column must be satisfied.

---

## Point 1 — Vector-Only Retrieval Is Not Sufficient

**Definition of failure:** A document that is relevant to the answer is absent from the
top-10 vector retrieval results due to vocabulary mismatch, not because the document is
actually irrelevant.

### Pass criteria

| ID | Criterion | How to verify | Demo-visible |
|----|-----------|---------------|--------------|
| SC-V1 | `INC-001` does NOT appear in the top-10 vector-only results for Query 1 | Check retrieval snapshot Q1/vector; INC-001 rank must be > 10 | Yes — shown in Retrieval panel, vector column |
| SC-V2 | `ADR-003` does NOT appear in the top-10 vector-only results for Query 2 | Check retrieval snapshot Q2/vector; ADR-003 rank must be > 10 | Yes — shown in Retrieval panel, vector column |
| SC-V3 | `ADR-005` ranks ABOVE `ADR-011` in vector-only results for Query 3 | Check retrieval snapshot Q3/vector; ADR-005 rank < ADR-011 rank | Yes — visible in Retrieval panel ordering |
| SC-V4 | `CLAIM-Q1-02` is marked `unsupported` in vector-only mode for Query 1 | Check evidence bundle Q1/vector; CLAIM-Q1-02.support_strength == "unsupported" | Yes — shown in Evidence panel |
| SC-V5 | `CLAIM-Q2-01` is marked `unsupported` in vector-only mode for Query 2 | Check evidence bundle Q2/vector; CLAIM-Q2-01.support_strength == "unsupported" | Yes — shown in Evidence panel |
| SC-V6 | `CLAIM-Q3-01` is marked `unsupported` or `weak_support` in vector-only mode for Query 3 | Check evidence bundle Q3/vector; support_strength != "strong_support" | Yes — shown in Evidence panel |

### Fail conditions (demo breaks if these occur)

- INC-001 appears in top-10 vector results for Q1 — this would eliminate the contrast
- ADR-003 appears in top-10 vector results for Q2 — eliminates the superseded-language demo
- ADR-011 ranks above ADR-005 in vector-only Q3 — eliminates the metric ambiguity demo

**Mitigation:** Dataset vocabulary is controlled in Phase 2. INC-001 must use "revocation", "stateless token", "invalidation cascade" exclusively. ADR-003 must use "prior approach", "legacy design" exclusively. ADR-005 must use "active users" not "active subscribers".

---

## Point 2 — Graph-Only Retrieval Is Not Sufficient

**Definition of failure:** Graph traversal retrieves the correct evidence item but surrounds
it with structural neighbors that have no answer relevance, making the result set too broad
and too noisy to use without further ranking.

### Pass criteria

| ID | Criterion | How to verify | Demo-visible |
|----|-----------|---------------|--------------|
| SC-G1 | Graph-only retrieval for Query 1 returns 6 or more distinct nodes | Check retrieval snapshot Q1/graph; node count >= 6 | Yes — shown in Retrieval panel, graph column |
| SC-G2 | At least 2 of the graph-only nodes for Query 1 have no relevance to the answer (e.g., POL-001, SYS-002) | Manual review of graph snapshot; confirm low-relevance nodes present | Yes — annotated in Retrieval panel |
| SC-G3 | Graph-only retrieval for Query 2 returns 8 or more distinct nodes | Check retrieval snapshot Q2/graph; node count >= 8 | Yes |
| SC-G4 | Graph-only retrieval for Query 3 returns both `ADR-011` (correct) and `ADR-005` (false positive) without distinguishing their relevance | Check Q3/graph snapshot; both present with no score difference | Yes — shown in graph column |
| SC-G5 | `INC-001` is present in graph-only results for Query 1 | Confirms graph finds what vector missed | Yes — key contrast point |
| SC-G6 | `ADR-003` is present in graph-only results for Query 2 | Confirms graph finds superseded decision | Yes |

### Fail conditions

- Graph-only returns fewer than 5 nodes for Q1 — reduces the noise contrast
- ADR-005 is absent from graph-only results for Q3 — eliminates the graph-noise story

---

## Point 3 — Hybrid Retrieval Provides Better Candidate Knowledge

**Definition of improvement:** The hybrid final context contains the critical evidence item
that was absent in vector-only mode, while being smaller and better-ranked than the raw
graph output.

### Pass criteria

| ID | Criterion | How to verify | Demo-visible |
|----|-----------|---------------|--------------|
| SC-H1 | `INC-001` is in the final hybrid context for Query 1 | Check retrieval snapshot Q1/hybrid; INC-001 in selected_context | Yes |
| SC-H2 | `INC-001` ranks in top-5 of hybrid reranked context for Query 1 | INC-001.rerank_position <= 5 | Yes — visible in Retrieval panel order |
| SC-H3 | `ADR-003` is in the final hybrid context for Query 2 | Check Q2/hybrid; ADR-003 in selected_context | Yes |
| SC-H4 | Hybrid final context for Query 2 contains 5 or fewer items (vs 8+ in graph-only) | context_size <= 5 in Q2/hybrid snapshot | Yes — visible as context size comparison |
| SC-H5 | `ADR-011` ranks above `ADR-005` in hybrid (without semantic model) context for Query 3 | Check Q3/hybrid; ADR-011.rank < ADR-005.rank | Yes |
| SC-H6 | `CLAIM-Q1-02` is marked `strong_support` in hybrid mode | evidence bundle Q1/hybrid; CLAIM-Q1-02.support_strength == "strong_support" | Yes |
| SC-H7 | `CLAIM-Q2-01` is marked `strong_support` in hybrid mode | evidence bundle Q2/hybrid | Yes |

### Fail conditions

- INC-001 not recovered by hybrid for Q1 — eliminates the recovery story
- Hybrid context for Q2 is larger than graph-only context — eliminates the compactness argument

---

## Point 4 — Semantic Modeling Improves Interpretation Quality

**Definition of improvement:** The semantic model resolves at least one alias or ambiguity
that changes which documents are retrieved, and the difference is visible in the semantic
interpretation strip.

### Pass criteria

| ID | Criterion | How to verify | Demo-visible |
|----|-----------|---------------|--------------|
| SC-S1 | Semantic interpretation for Query 2 emits a resolved alias: `replaced → supersedes_relation` | Check semantic_interpretation artifact for Q2; resolved_aliases contains this entry | Yes — Semantic strip |
| SC-S2 | Semantic interpretation for Query 2 emits a warning about "deprecated" / "superseded" synonymy | semantic_warnings non-empty for Q2 | Yes — Semantic strip, amber warning badge |
| SC-S3 | Semantic interpretation for Query 3 emits a resolved alias: `active subscribers → paying_active_subscribers` | semantic_interpretation.resolved_aliases for Q3 | Yes — Semantic strip |
| SC-S4 | Semantic interpretation for Query 3 emits a warning about `registered_users` vs `paying_active_subscribers` | semantic_warnings non-empty for Q3 | Yes — Semantic strip, amber warning badge |
| SC-S5 | `ADR-011` ranks higher in `hybrid_with_semantic_model` than in `hybrid` (without semantic) for Query 3 | Compare rank snapshots; ADR-011.rank_semantic < ADR-011.rank_hybrid | Yes — visible in mode comparison |
| SC-S6 | `ADR-005` is excluded from the final context in `hybrid_with_semantic_model` for Query 3 | ADR-005 NOT in selected_context for Q3/hybrid_with_semantic_model | Yes — shown in Excluded panel |
| SC-S7 | `CLAIM-Q3-01` is `strong_support` in `hybrid_with_semantic_model` but NOT `strong_support` in `vector` mode | Evidence bundle comparison | Yes — Evidence panel shows mode difference |

### Fail conditions

- Semantic interpretation does not emit the alias for Q2 or Q3 — eliminates the semantic story
- ADR-005 remains in the final context in semantic mode for Q3 — the metric contrast disappears

---

## Point 5 — Evidence Selection Is Required

**Definition:** Every answer is decomposed into individual claims. Each claim has a linked
evidence item or is explicitly marked unsupported. The unsupported state is visible in the UI.

### Pass criteria

| ID | Criterion | How to verify | Demo-visible |
|----|-----------|---------------|--------------|
| SC-E1 | Every query answer is decomposed into 3 or more named claims | Check evidence bundles for Q1, Q2, Q3; each has >= 3 claims | Yes — Evidence panel claim list |
| SC-E2 | Every claim has a `support_strength` field that is one of: strong_support, partial_support, weak_support, unsupported | Schema validation on evidence bundles | Yes |
| SC-E3 | At least one claim per query is marked differently across retrieval modes | Compare evidence bundles across modes for each query | Yes — Evidence panel mode-specific state |
| SC-E4 | `CLAIM-Q2-01` is `unsupported` in vector mode and `strong_support` in hybrid mode | Evidence bundle comparison | Yes — strongest single demonstration |
| SC-E5 | Every claim links to at least one evidence item by ID (or is explicitly marked unsupported with a reason) | Schema validation | Yes |
| SC-E6 | Evidence items include both chunk evidence and relation evidence for at least one query | Check evidence bundles; evidence_type variety | Yes — Evidence panel source types |

### Fail conditions

- All claims are supported in all modes — eliminates the unsupported claim story
- Claims are not decomposed (only one claim per query) — loses the granularity point

---

## Point 6 — Provenance Must Show Where Evidence Came From

**Definition:** Every evidence item has a provenance record. At least one provenance record
carries information that materially affects how a claim should be trusted.

### Pass criteria

| ID | Criterion | How to verify | Demo-visible |
|----|-----------|---------------|--------------|
| SC-P1 | Every chunk has a provenance record with: source_document_id, extraction_activity_id, produced_by_agent, run_id, timestamp | Schema validation on provenance records | Yes — Provenance panel |
| SC-P2 | Every relation/edge has a provenance record | Schema validation | Backend verification |
| SC-P3 | `ADR-003` has a provenance record with a non-empty trust note about the dissolved Finance Committee | provenance[ADR-003].trust_note non-empty | Yes — Provenance panel, trust note highlight |
| SC-P4 | The trust note for `ADR-003` explicitly states that the approving authority is no longer active | Text content of trust_note | Yes — visible as a highlighted warning in UI |
| SC-P5 | Provenance information for any evidence item can be displayed in the Provenance panel without additional data transformation | UI renders provenance fields directly from the provenance record | Yes |
| SC-P6 | At least one evidence item has a different `produced_by_agent` value than others (shows provenance variety) | Review provenance records across document types | Yes |

### Fail conditions

- ADR-003 provenance trust note is empty — eliminates the authority provenance story
- Provenance records require transformation before UI display — breaks the direct-render requirement

---

## Point 7 — Lineage Must Show How Source Data Became Answerable Evidence

**Definition:** Every answer claim can be traced through a lineage chain from source document
through processing stages to the final answer. The chain is walkable in the Lineage panel.

### Pass criteria

| ID | Criterion | How to verify | Demo-visible |
|----|-----------|---------------|--------------|
| SC-L1 | At least 8 lineage event stages are defined and populated: raw_ingestion, chunking, entity_extraction, relation_construction, vector_indexing, graph_loading, retrieval_execution, evidence_selection | Check lineage store; stage_names present | Yes — Lineage panel stage list |
| SC-L2 | The lineage chain for `CLAIM-Q2-02` can be reconstructed: answer → evidence:INC-002 → COM-001 → ADR-007 | Lineage utility `upstream_lineage(CLAIM-Q2-02)` returns this path | Yes — Lineage panel path for Q2 |
| SC-L3 | The lineage chain for `CLAIM-Q3-01` includes a `semantic_interpretation` stage | Lineage utility returns semantic stage in chain for Q3 | Yes — shows semantic model's lineage contribution |
| SC-L4 | Every document in the corpus has a `raw_ingestion` lineage event | Count lineage events with stage_name == "raw_ingestion"; must equal document count | Backend verification |
| SC-L5 | The `answer-to-source` lineage path for Q2 spans at least 5 distinct lineage events | Path length >= 5 | Yes — Lineage panel visual chain |
| SC-L6 | Lineage events link input_object_ids to output_object_ids using stable IDs that match provenance, chunk, and retrieval records | Cross-reference check across lineage, provenance, and chunk stores | Backend verification |

### Fail conditions

- answer-to-source lineage for Q2 cannot be reconstructed past the retrieval stage — lineage story breaks
- Lineage stages don't include `semantic_interpretation` — the semantic model's lineage contribution is invisible

---

## Phase Acceptance Gates

These are the per-phase checkpoints. A phase is complete when all its gates pass.

| Gate | Phase | Criteria covered |
|------|-------|-----------------|
| Phase 2 complete | Dataset created | Vocabulary control verified: INC-001, ADR-003, ADR-005 use controlled language |
| Phase 3 complete | Chunks and entities | Stable IDs assigned; provenance hooks in place |
| Phase 4 complete | Provenance | SC-P1 through SC-P6 |
| Phase 5 complete | Lineage | SC-L1 through SC-L6 |
| Phase 6 complete | Semantic model | SC-S1 through SC-S7 |
| Phase 7 complete | Vector retrieval | SC-V1 through SC-V6 |
| Phase 8 complete | Graph retrieval | SC-G1 through SC-G6 |
| Phase 9 complete | Hybrid retrieval | SC-H1 through SC-H7 |
| Phase 10 complete | Evidence model | SC-E1 through SC-E6 |
| Phase 17 complete | Evaluation | All SC-* criteria verified and documented |

---

## Minimum Demo-Viable Criteria

If time pressure forces a cut, these are the criteria that MUST pass for the demo to work
as a talk artifact:

- SC-V1: INC-001 missing in vector mode for Q1
- SC-V3: ADR-005 above ADR-011 in vector mode for Q3
- SC-H1: INC-001 in hybrid context for Q1
- SC-H5: ADR-011 above ADR-005 in hybrid for Q3
- SC-S4: Semantic warning on "active subscribers" for Q3
- SC-S6: ADR-005 excluded in semantic mode for Q3
- SC-E4: CLAIM-Q2-01 unsupported in vector, supported in hybrid
- SC-P3: ADR-003 provenance trust note present
- SC-L2: Q2 answer-to-source lineage chain walkable
