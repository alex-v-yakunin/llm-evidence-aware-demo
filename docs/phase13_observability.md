# Phase 13 — Phoenix / Observability

## Overview

Phase 13 wires OpenTelemetry (OTel) spans from every `/query` call to the
[Arize Phoenix](https://docs.arize.com/phoenix) local observability UI.
Phoenix provides a flamegraph view of the full pipeline trace, latency
breakdown per step, and side-by-side comparison of retrieval modes — directly
useful as talk screenshot assets.

---

## How to Start Phoenix

```bash
make run-observability
# → Phoenix UI: http://localhost:6006
```

The backend must also be running:

```bash
make run-backend
# → FastAPI: http://localhost:8000
```

Once both are up, every `/query` call (from the demo UI or `curl`) will appear
as a trace in the Phoenix UI.

---

## Architecture

```
FastAPI /query
   │
   ├─ OTel TracerProvider  (configured at startup via lifespan)
   │      └─ BatchSpanProcessor
   │              └─ OTLPSpanExporter ──► http://localhost:6006/v1/traces
   │
   └─ TraceRecorder  (Phase 12, in-app display)
```

The two layers are independent:

| Layer | Purpose | Destination |
|-------|---------|-------------|
| `TraceRecorder` spans | In-app Answer/Trace tab display | `trace_spans` field in JSON response |
| OTel spans | Phoenix UI, talk screenshots | OTLP → Phoenix at `:6006` |

---

## OTel Span Hierarchy Per Mode

### `vector`
```
query  [mode, query_id, trace_id]
├── vector_search      [top_k]
└── evidence_selection [mode, context_doc_count]
```

### `graph`
```
query  [mode, query_id, trace_id]
├── graph_expansion    [anchor_ids, max_hops]
└── evidence_selection [mode, context_doc_count]
```

### `hybrid`
```
query  [mode, query_id, trace_id]
├── hybrid_retrieval   [use_semantic_model=false]
└── evidence_selection [mode, context_doc_count]
```

### `hybrid_with_semantic_model`
```
query  [mode, query_id, trace_id]
├── hybrid_retrieval   [use_semantic_model=true]
└── evidence_selection [mode, context_doc_count]
```

Root span attributes set on completion: `claims_count`, `strong_support`,
`unsupported`.

---

## Graceful Degradation

If `PHOENIX_COLLECTOR_ENDPOINT` is not set in `.env`, or Phoenix is not
running, `setup_phoenix_tracing()` returns `False` and the OTel provider
falls back to the SDK no-op default. The backend works normally — no error
is raised, no spans are dropped loudly. The `BatchSpanProcessor` silently
discards spans when the endpoint is unreachable.

This ensures demo stability: the backend can run without Phoenix at all times.

---

## Configuration

In `.env` (copy from `.env.example`):

```
PHOENIX_COLLECTOR_ENDPOINT=http://localhost:6006/v1/traces
```

Leave this blank (or unset) to disable Phoenix tracing.

---

## Implementation Files

| File | Role |
|------|------|
| `backend/observability/setup.py` | `setup_phoenix_tracing(endpoint?)` — OTel provider init |
| `backend/observability/tracer.py` | `get_tracer()` — returns global OTel tracer |
| `backend/observability/__init__.py` | Package exports |
| `backend/main.py` | FastAPI `lifespan` calls `setup_phoenix_tracing()` at startup |
| `backend/api/query.py` | Parent `"query"` span + per-mode child spans |

---

## Success Criteria

| ID | Criterion | How verified |
|----|-----------|-------------|
| SC-O1 | Phoenix receives a trace for each `/query` call when running | Manual: run `make run-observability`, submit query, check Phoenix UI |
| SC-O2 | Backend works normally when Phoenix is not running | Automated: `test_all_modes_return_200` with no Phoenix endpoint |
| SC-O3 | Phase 12 `trace_spans` still populated alongside OTel | Automated: `test_trace_spans_still_populated_*` tests |
| SC-O4 | Each trace has a parent `query` span with child spans | Manual: Phoenix flamegraph view |
| SC-O5 | `phase` field is `"13"` in all API responses | Automated: `test_phase_is_13_*` tests |

---

## Demo Value

Phoenix screenshots for the talk can show:
- Full pipeline trace for a single query with step-level latency
- Span count difference: `vector` (2 spans) vs `hybrid+semantic` (5 spans in TraceRecorder, 3 OTel)
- `query_id` attribute identifying Q1/Q2/Q3 across multiple runs
- `claims_count` and `strong_support` attributes on the root span showing evidence quality
