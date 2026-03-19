# Phase 17 — Evaluation Findings (Slide-Ready)

Six findings, one per demo thesis. Each includes the supporting metric,
SC-* criterion, and a slide caption.

---

## Finding 1 — Vector-only retrieval misses critical evidence

- Q1 evidence recall: **50% (vector) → 75% (hybrid)**
  INC-001 is absent from vector results; graph recovery brings it in.
- Q2 evidence recall: **50% (vector) → 75% (hybrid)**
  ADR-003 uses 'prior approach' / 'legacy design' — not 'replaced'; vector misses it.
- CLAIM-Q1-02 (token invalidation risk): **33% strong support in vector** vs
  higher in hybrid.
- SC: SC-V1 (INC-001 absent in Q1 vector), SC-V2 (ADR-003 absent in Q2 vector)

> **Slide caption:** 'Vector search retrieved 50% of the evidence for Q1 — the token invalidation risk incident was invisible to similarity search alone.'

---

## Finding 2 — Graph-only retrieval over-fetches without ranking

- Graph mode retrieves structurally connected documents broadly (≥ 6 docs for Q1,
  ≥ 8 for Q2) without evidence-grade ranking.
- Many graph-retrieved docs are structurally related but not answer-relevant.
- Evidence recall is high in graph mode but context precision drops — the candidate
  pool is too large and too noisy for direct answer assembly.
- SC: SC-G1 (Q1 graph over-fetch), SC-G4 (Q3 graph returns both ADR-011 and ADR-005)

> **Slide caption:** 'Graph traversal finds connected documents — but connectivity
  is not the same as relevance. Both the right answer and its semantic competitor
  arrive together.'

---

## Finding 3 — Hybrid retrieval recovers missed evidence and improves precision

- Q1: CLAIM-Q1-02 (INC-001) moves from **33%** strong support (vector)
  to higher in hybrid — INC-001 recovered via ADR-001 → INC-001 graph edge.
- Q2: CLAIM-Q2-01 (ADR-003) moves from **strong_support** (vector)
  to **strong_support** (hybrid).
- Q1 evidence recall: **50% → 75%**
- Q2 evidence recall: **50% → 75%**
- SC: SC-H1 (INC-001 recovered for Q1), SC-H2 (ADR-003 recovered for Q2), SC-H5/E4

> **Slide caption:** 'Hybrid mode recovered the token invalidation incident via the
  knowledge graph — a document that vector search could not find because it uses
  different vocabulary.'

---

## Finding 4 — Semantic model resolves metric ambiguity

- Q3 without semantic model: ADR-005 **absent**
  in selected context. CLAIM-Q3-01 support: **strong_support**.
- Q3 with semantic model: ADR-005 **excluded**
  — semantic interpreter maps 'subscriber load' → paying_active_subscribers, which
  excludes ADR-005 (uses registered_users / monthly_active_users).
- CLAIM-Q3-01 support after semantic: **strong_support**.
- Semantic warning generated: 'active subscribers resolved to paying_active_subscribers;
  ADR-005 down-weighted'.
- SC: SC-S4 (semantic warning for Q3), SC-S6 (ADR-005 excluded), SC-S7 (ADR-005
  absent from selected context in hybrid_with_semantic_model)

> **Slide caption:** 'Without the semantic model, the CDN autoscaling question retrieved
  a document about a different metric — and the answer was contaminated.'

---

## Finding 5 — Provenance makes trust visible

- Provenance coverage in Q2 hybrid: **100%** of selected context docs
  have a provenance record.
- ADR-003 carries a trust note: 'Approving authority (Finance Committee) dissolved
  2023-06-01. This ADR has no active owner. Treat as archived reference only.'
- INC-001's provenance shows extraction_activity: 'incident_ingestion' and
  source_location identifying the incident YAML field.
- Provenance records are directly renderable in the UI without transformation.
- SC: SC-P2 (every chunk has provenance), SC-P3 (ADR-003 trust note non-empty),
  SC-P6 (provenance displayable in UI)

> **Slide caption:** 'The answer cites ADR-003 — but provenance shows its approving
  authority no longer exists. That changes how much you should trust this decision.'

---

## Finding 6 — Lineage traces the path from source to answer

- Every answerable claim can be traced upstream: answer → evidence chunk →
  source document → ingestion stage → raw file.
- Q2 hybrid lineage chain: INC-002 → COM-001 → ADR-007 walkable in lineage_links.
- Q3 hybrid_with_semantic lineage includes a `semantic_interpretation` stage,
  showing where the metric disambiguation was applied.
- Q1 hybrid has **4 trace spans** vs **2** in vector mode —
  each extra span represents a pipeline stage made explicit.
- SC: SC-L2 (Q2 answer-to-source chain walkable), SC-L5 (semantic stage visible
  in Q3 lineage), SC-L6 (lineage displayable in UI)

> **Slide caption:** 'Lineage is not logging — it is the proof that this answer was
  assembled from a specific document, ingested on a specific date, by a specific
  pipeline stage.'
