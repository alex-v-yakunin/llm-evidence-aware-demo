# Observability — Phoenix

This project uses [Arize Phoenix](https://docs.arize.com/phoenix) for local LLM pipeline
observability. Phoenix runs entirely locally — no account, no API key required.

Full instrumentation is implemented in **Phase 13**. This document describes how to run
and access Phoenix from Phase 0 onward.

---

## Quick Start

```bash
# From the project root:
make run-observability

# Or manually:
cd backend && uv run python -m phoenix.server.main --port 6006
```

Phoenix UI will be available at: **http://localhost:6006**

---

## What Phoenix Captures (Phase 13+)

Once instrumentation is wired in Phase 13, Phoenix will capture spans for:

| Span | Description |
|------|-------------|
| `semantic_interpretation` | Query → canonical concepts, resolved aliases, warnings |
| `vector_retrieval` | Embedding search, top-k candidates, scores |
| `graph_expansion` | Graph traversal, hop count, expanded nodes |
| `reranking` | Candidate reranking, context budget selection |
| `evidence_assembly` | Claim extraction, evidence bundle construction |
| `prompt_assembly` | Context packing, prompt template rendering |
| `llm_call` | LM Studio call, token usage, latency |

Each span includes:
- `query` — raw and canonical
- `mode` — retrieval mode
- `chunk_ids` — chunks considered
- `evidence_ids` — evidence items selected
- `semantic_object_ids` — semantic model objects used
- `provenance_ids` — provenance records referenced
- `lineage_event_ids` — lineage events triggered
- `latency_ms` — wall-clock time for the span
- `token_usage` — prompt and completion tokens (if available from LM Studio)

---

## OpenTelemetry Configuration

The backend sends traces to Phoenix via OTLP:

```
PHOENIX_COLLECTOR_ENDPOINT=http://localhost:6006/v1/traces
```

This is configured in `.env` (see `.env.example`).

---

## Useful for the Talk

Phoenix screenshots can be used as talk assets to show:
- Full pipeline trace for a single query
- Latency breakdown per step
- Token usage comparison across retrieval modes
- Span-level differences between vector-only and hybrid+semantic runs

---

## Troubleshooting

**Phoenix fails to start:**
```bash
cd backend && uv run pip install arize-phoenix
```

**No traces appearing in Phoenix:**
- Ensure the backend is running and sending traces
- Check `PHOENIX_COLLECTOR_ENDPOINT` in `.env`
- Instrumentation is only active from Phase 13 onward

**Port 6006 already in use:**
Change `PHOENIX_PORT` in `.env` and update `make run-observability` accordingly.
