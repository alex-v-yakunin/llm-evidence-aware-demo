# Trace Model

**Status:** Complete — Phase 12

---

## Overview

Phase 12 implements the **execution trace** layer of the query-to-answer pipeline. Every API response now includes a `trace_spans` field — an ordered list of per-step execution spans that make the pipeline visible in the Answer / Trace panel.

The trace model has two conceptual layers:

| Layer | Description | Phase |
|-------|-------------|-------|
| Execution trace | Step-by-step pipeline spans with timing and metadata | Phase 12 (this doc) |
| Evidentiary trace | Claim → evidence → provenance → lineage | Phases 10–11 |

---

## Span Structure

Each span is a `TraceSpan` with the following fields:

```
span_id:     Stable identifier, e.g. "span:vector_search"
span_name:   Human-readable step name (used for color-coding in the UI)
duration_ms: Wall-clock time for this step in milliseconds
inputs:      Key input metadata (query text, top_k, anchor_ids, …)
outputs:     Step result summary (hits_count, nodes_count, …)
notes:       Optional annotation (e.g. "Semantic-filtered seeds for graph expansion")
```

---

## Pipeline Steps per Mode

| Mode | Spans (in execution order) |
|------|---------------------------|
| `vector` | `vector_search`, `evidence_selection` |
| `graph` | `graph_expansion`, `evidence_selection` |
| `hybrid` | `vector_search`, `graph_expansion`, `reranking`, `evidence_selection` |
| `hybrid_with_semantic_model` | `vector_search`, `semantic_interpretation`, `graph_expansion`, `reranking`, `evidence_selection` |

### Step inputs and outputs

| Span | Inputs | Outputs |
|------|--------|---------|
| `vector_search` | query (truncated), top_k | hits_count, top_hit, top_score |
| `semantic_interpretation` | query (truncated) | canonical_concepts, resolved_aliases_count, warnings_count, excluded_doc_ids |
| `graph_expansion` | anchor_ids or seed_doc_ids, max_hops | nodes_count, doc_ids |
| `reranking` | candidates_count, top_k, doc_type_weighted | selected_count, excluded_count, selected_doc_ids |
| `evidence_selection` | query_id, mode, context_docs | claims_count, strong_support, partial_support, unsupported |

---

## Implementation

### Backend

- `backend/trace/models.py` — `TraceSpan` Pydantic model
- `backend/trace/recorder.py` — `TraceRecorder` context manager
- `backend/hybrid/orchestrator.py` — accepts optional `recorder` parameter; records vector_search, semantic_interpretation, graph_expansion, reranking spans
- `backend/api/query.py` — creates `TraceRecorder`, passes to `run_hybrid()`, wraps vector/graph/evidence_selection steps, returns `recorder.build()` as `trace_spans`
- `backend/orchestration/runner.py` — same instrumentation via `run_query()` facade

### TraceRecorder Usage

```python
recorder = TraceRecorder()

with recorder.span("vector_search", {"query": q, "top_k": 10}) as s:
    hits = vector_search(q, top_k=10)
    s.set_outputs({"hits_count": len(hits), "top_hit": hits[0]["doc_id"]})

spans = recorder.build()  # list[dict]
```

The context manager sets `duration_ms` automatically via `time.perf_counter()`.

### Frontend

- `frontend/src/state/queryStore.ts` — `TraceSpan` interface added; `QueryResult.trace_spans: TraceSpan[]`
- `frontend/src/views/AnswerTraceView.tsx` — vertical span chain with color-coded step badges, duration pills, and input/output metadata grids

---

## Demo Value

- Makes the pipeline transparent: the audience can see exactly which steps ran for each mode
- Timing makes the demo credible: spans are real wall-clock measurements, not synthetic
- Mode comparison: `semantic_interpretation` span only appears in `hybrid_with_semantic_model` mode — visually confirms when the semantic layer is active
- Span outputs show the key result: e.g. `evidence_selection` shows `unsupported: 1` for vector mode vs `unsupported: 0` for hybrid mode
