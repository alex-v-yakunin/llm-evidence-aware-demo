# Phase 9 — Hybrid Retrieval

## What This Phase Produces

- `backend/hybrid/` package: `reranker.py`, `orchestrator.py`, `__init__.py`
- `POST /query` for `mode == "hybrid"` and `mode == "hybrid_with_semantic_model"` with real pipeline results
- `phase` bumped to `"9"` in the API response
- Tests: `tests/backend/test_hybrid.py` covering SC-H1 through SC-H5

---

## Demo Goal

The hybrid retrieval phase must prove **two things**:

1. **Graph recovery without semantic model** (SC-H1, SC-H2): `INC-001` is NOT returned by vector search alone (SC-V1 holds), but IS included in the hybrid top-5 because graph expansion from ADR-001 (a vector seed) recovers it.
2. **Semantic filtering eliminates the right document** (SC-H5, SC-H6/H7): In `hybrid_with_semantic_model` mode for Q3 ("active subscribers / CDN autoscaling"), ADR-005 is excluded and ADR-011 ranks first.

---

## Data Flow

```
raw query
    │
    ├─ vector_search(top_k=10)           → chunk-level hits
    │
    ├─ [semantic only] interpret(query)   → SemanticInterpretation
    │                                       (excluded_doc_ids, warnings)
    │
    ├─ [semantic only] exclude flagged    → filtered vector doc IDs
    │  vector doc_ids
    │
    ├─ deduplicate → top-5 unique doc_ids → graph seeds
    │
    ├─ graph_search(seeds, max_hops=1)    → graph nodes (doc-level)
    │
    ├─ [semantic only] exclude flagged    → filtered graph nodes
    │  graph nodes
    │
    └─ hybrid_rerank(vector_hits,         → (selected_context[:5],
       graph_nodes, top_k=5,                excluded_relevant_items)
       excluded_doc_ids)
```

`hybrid` mode skips the `interpret` and exclusion steps entirely — a deliberate design choice so users can see the contrast between hybrid and hybrid_with_semantic_model results.

---

## Module Structure

### `backend/hybrid/reranker.py`

**Function:** `hybrid_rerank(vector_hits, graph_nodes, top_k, excluded_doc_ids) → (selected_context, excluded_relevant_items)`

**Document type weights:**

| doc_type  | weight | rationale |
|-----------|--------|-----------|
| adr       | 1.0    | Decision records — highest information density |
| incident  | 0.9    | Incident notes — high evidence value |
| system    | 0.7    | System cards — structural context |
| committee | 0.4    | Approval artifacts — low direct relevance |
| policy    | 0.3    | General constraints — lowest direct relevance |
| unknown   | 0.5    | Fallback |

**Scoring formula:**

- For **vector-hit docs**: `final_score = v_score × type_weight`
- For **graph-only recovered docs**: `final_score = max(adjacent_seed_v_score) × type_weight`

**Why INC-001 makes the top-5 for Q1:**

Actual Q1 vector scores (observed in Phase 7):
```
SYS-001 = 0.62,  COM-002 = 0.56,  SYS-004 = 0.56
SYS-003 = 0.53,  ADR-001 = 0.52,  POL-001 = 0.50,  ADR-009 = 0.41
INC-001 = NOT IN TOP-10 (SC-V1 holds)
```

After type-weighting:
```
ADR-001: 0.52 × 1.0 = 0.52  (vector)
INC-001: 0.52 × 0.9 = 0.47  (graph-recovery, adjacent to ADR-001)
SYS-001: 0.62 × 0.7 = 0.43  (vector)
ADR-009: 0.41 × 1.0 = 0.41  (vector)
SYS-003: 0.53 × 0.7 = 0.37  (vector)
COM-002: 0.56 × 0.4 = 0.22  ← dropped below top-5
POL-001: 0.50 × 0.3 = 0.15  ← dropped below top-5
```

SC-H1 and SC-H2 are satisfied: INC-001 is recovered and ranked in the top-5.

### `backend/hybrid/orchestrator.py`

**Function:** `run_hybrid(query, *, use_semantic_model, top_k, vector_top_k, graph_max_hops) → dict`

**Returns:**
```python
{
    "semantic_interpretation": SemanticInterpretation | None,
    "retrieved_candidates": list[dict],   # display summary: all candidates
    "selected_context": list[dict],       # top-k reranked items
    "excluded_relevant_items": list[dict] # items removed, with reason
}
```

**Key design difference from Phase 8 graph-only mode:**

In Phase 8, graph anchors were **keyword-based** (hardcoded mapping from query words to doc IDs). In Phase 9, graph anchors come from the **top-5 unique doc_ids of the vector search** — entirely driven by the query's semantic content. This produces tighter, more relevant graph expansions.

---

## API Integration

`POST /query` with `mode == "hybrid"` or `mode == "hybrid_with_semantic_model"`:

```json
{
    "query": "Why was JWT chosen for authentication?",
    "mode": "hybrid"
}
```

**Response shape** (key fields):
```json
{
    "phase": "9",
    "selected_context": [
        {
            "doc_id": "ADR-001",
            "doc_type": "adr",
            "final_score": 0.52,
            "source": "vector",
            "score_breakdown": {"v_score": 0.52, "type_weight": 1.0, "final_score": 0.52}
        },
        {
            "doc_id": "INC-001",
            "doc_type": "incident",
            "final_score": 0.47,
            "source": "graph_recovery",
            "score_breakdown": {"adj_seed_score": 0.52, "type_weight": 0.9, "final_score": 0.47}
        }
    ],
    "excluded_relevant_items": [
        {"doc_id": "COM-002", "reason": "low_rerank_score", "final_score": 0.22},
        {"doc_id": "POL-001", "reason": "low_rerank_score", "final_score": 0.15}
    ]
}
```

---

## Success Criteria Mapping

### SC-H1 — INC-001 absent from vector top-5 (holds from SC-V1)

Vector mode returns `SYS-001`, `COM-002`, `SYS-004`, `SYS-003`, `ADR-001` for Q1. `INC-001` does not appear. This is unchanged from Phase 7.

**Test:** `test_sc_h1_inc001_absent_from_vector_top5`

### SC-H2 — INC-001 present in hybrid top-5 for Q1

Hybrid graph expansion from `ADR-001` (vector seed, hop-distance 0 → `INC-001` at hop-distance 1) recovers `INC-001`. After doc-type reranking, it reaches position 2.

**Test:** `test_sc_h2_inc001_present_in_hybrid_top5`

### SC-H3 — ADR-003 present in hybrid top-5 for Q2

ADR-003 is vector rank 1 for Q2 (score ~0.54). It remains in top-5 after reranking.

**Test:** `test_sc_h3_adr003_in_hybrid_top5_q2`

### SC-H4 — hybrid selected_context length ≤ 5

The `top_k=5` parameter is enforced in `hybrid_rerank`.

**Test:** `test_sc_h4_selected_context_max_5`

### SC-H5 — ADR-011 ranks above ADR-005 in hybrid Q3 (no semantic model)

ADR-011 is Q3 vector rank 1 (~0.81 × 1.0 = 0.81). ADR-005 has much lower vector score (~0.35 × 1.0 = 0.35). Ordering is naturally preserved.

**Test:** `test_sc_h5_adr011_above_adr005_hybrid_no_semantic`

### SC-H6/H7 — ADR-005 excluded in hybrid_with_semantic_model Q3

SC-H6 (ADR-005 present in hybrid_with_semantic_model retrieved_candidates) and SC-H7 (ADR-005 absent from selected_context) require verifying the semantic filter functions as expected in hybrid mode. ADR-005 is listed in `excluded_relevant_items` with `reason == "semantic_exclusion"`.

**Tests:** `test_sc_h6_adr005_in_candidates_hybrid_semantic`, `test_sc_h7_adr005_excluded_from_context_hybrid_semantic`

---

## Graph Anchoring: Phase 8 vs Phase 9

| Aspect | Phase 8 (graph-only) | Phase 9 (hybrid) |
|--------|----------------------|------------------|
| Anchor origin | Keyword lookup in query | Top-5 unique doc_ids from vector search |
| Anchor quality | Fixed mapping; misses unseen phrasings | Semantically grounded; adapts to query |
| Hops | max_hops=2 (broad) | max_hops=1 (tight) |
| Ranking | None (demo: noise is the point) | Doc-type weighted |
| Semantic exclusion | Not applied | Applied in `hybrid_with_semantic_model` |

---

## File Inventory

| File | Purpose |
|------|---------|
| `backend/hybrid/__init__.py` | Package exports: `run_hybrid`, `hybrid_rerank`, `DOC_TYPE_WEIGHTS` |
| `backend/hybrid/reranker.py` | `hybrid_rerank()` function with scoring logic |
| `backend/hybrid/orchestrator.py` | `run_hybrid()` orchestration pipeline |
| `backend/api/query.py` | Wires hybrid modes; phase bumped to `"9"` |
| `tests/backend/test_hybrid.py` | Unit + integration tests for SC-H1 to SC-H5 |
