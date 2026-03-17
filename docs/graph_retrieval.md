# Graph Retrieval — Phase 8

## Overview

Phase 8 builds an in-memory knowledge graph from the 98 typed relations already
produced by the Phase 3 ingestion pipeline. A BFS traversal starting from one or
more anchor documents returns all reachable nodes within `max_hops` hops. The
result set is intentionally **unranked** — demonstrating demo Point 2 (graph-only
retrieval is not sufficient on its own due to noise).

---

## Data Flow

```
make run-ingestion               POST /query?mode=graph
       │                                  │
       ▼                                  ▼
relations.json              api/query.py → _graph_candidates(query)
  (98 Relations)                          │
       │                                  ▼
       └──→ graph/store.py        graph/traverser.py
             load_graph()         graph_search(anchors, max_hops=2)
             networkx DiGraph              │
                                          ▼
                               retrieved_candidates (all traversal nodes)
                               selected_context     (same — no reranking)
```

---

## Graph Structure

| Property | Value |
|---|---|
| Library | `networkx` (DiGraph) |
| Nodes | Document ID strings: `"ADR-001"`, `"INC-001"`, `"SYS-007"`, … |
| Edges | Typed directed relations: `affects`, `supersedes`, `justified_by`, … |
| Edge attributes | `relation_type`, `relation_id`, `demo_role` |
| Storage | In-memory only — built from `data/processed/relations.json` at startup |

The traverser uses the **undirected view** of the DiGraph so that edges are
walkable regardless of their stored direction. A relation like
`INC-001 → related_to → ADR-001` is therefore reachable when starting from
`ADR-001`.

---

## Module Structure (`backend/graph/`)

### `graph/store.py`

```python
load_graph() -> dict          # lazy-loads and caches {graph, chunk_map}
get_chunks_for_doc(doc_id)    # returns list[Chunk] for a doc
reset_graph_cache()           # clears in-memory cache (used in tests)
```

The module-level `_GRAPH` dict is populated on the first call to `load_graph()`
and reused on all subsequent calls. The `chunk_map` (`doc_id → list[Chunk]`)
enables result construction without re-reading `chunks.json` on every request.

### `graph/traverser.py`

```python
graph_search(
    anchor_doc_ids: list[str],
    max_hops: int = 2,
) -> list[dict]
```

BFS from `anchor_doc_ids` over the undirected graph view. Returns one dict per
reached document (not per chunk):

| Field | Type | Description |
|---|---|---|
| `doc_id` | `str` | Document identifier |
| `doc_type` | `str` | `adr` / `system` / `incident` / `policy` / `committee` |
| `hop_distance` | `int` | 0 = anchor, 1 = direct neighbour, 2 = 2-hop |
| `chunks` | `list[dict]` | All text chunks for this doc (`chunk_id`, `field_name`, `text`, `metadata`) |
| `relations` | `list[dict]` | All incident edges (`source_id`, `relation_type`, `target_id`, `demo_role`) |

There is **no `score` field** — graph results are deliberately unranked to
demonstrate the noise problem that hybrid retrieval (Phase 9) corrects.

---

## Anchor Resolution

Graph traversal requires a starting point. `_resolve_anchors(query)` in
`api/query.py` uses deterministic keyword matching:

| Query keywords | Anchor |
|---|---|
| `"jwt"`, `"authentication"`, `"auth service"` | `ADR-001` |
| `"payment"`, `"replaced"`, `"supersed"` | `ADR-007` |
| `"cdn"`, `"subscriber"`, `"autoscal"`, `"content delivery"` | `ADR-011` |

Multiple anchors can fire simultaneously (e.g. a query mentioning both "payment"
and "CDN" would anchor at both `ADR-007` and `SYS-007`). A fallback of `["ADR-001"]`
fires when no keyword matches.

Phase 11 (full hybrid orchestration) will replace this keyword matching with
vector-seeded anchor selection.

---

## API Integration (`backend/api/query.py`)

For `mode == "graph"`:

```python
hits = _graph_candidates(request.query, max_hops=2)
retrieved_candidates = hits   # all traversal-reached docs
selected_context = hits       # same — no reranking in graph-only mode
```

The `semantic_interpretation` field is `None` in graph mode.

---

## Demo Failure Modes (SC-G1 through SC-G6)

### SC-G1 — Q1 returns ≥ 6 distinct nodes

Starting from `ADR-001` with `max_hops=2`, the BFS reaches:
`ADR-001` (hop 0), `SYS-001`, `INC-001`, `INC-005`, `POL-001`, `ADR-009`,
`SYS-003`, `SYS-004` (hop 1), `SYS-002` and more (hop 2) — well above the 6-node
threshold.

### SC-G2 — At least 2 Q1 nodes are low-relevance

`POL-001` (Platform Security Standards — broad boilerplate) and `SYS-002`
(UserService — unrelated to the JWT decision) appear via traversal. Neither has
direct answer relevance to Q1, demonstrating the noise problem.

### SC-G3 — Q2 returns ≥ 8 distinct nodes

Starting from `ADR-007` with `max_hops=2`:
`ADR-007` (hop 0), `ADR-003`, `SYS-005`, `INC-002`, `COM-001` (hop 1),
`SYS-006`, `SYS-008`, and multiple 2-hop neighbours — 8+ nodes.

### SC-G4 — Q3 returns ADR-011 and ADR-005 with no score difference

Starting from `ADR-011` (the CDN autoscaling decision) with `max_hops=2`, both
`ADR-011` (the anchor — correct) and `ADR-005` (user tracking metrics — false
positive via `COM-ARCH` at hop 2) appear in results. `SYS-007` is also at hop 1.
Neither ADR-011 nor ADR-005 has a score — the graph returns them as equivalent
flat candidates, which is the metric ambiguity the semantic model (Phase 6 / SC-S6)
resolves.

### SC-G5 — INC-001 is present in Q1 graph results

`INC-001` is reachable via `ADR-001 → related_to → INC-001` at hop 1. This is
the **key recovery point**: INC-001 was missed by vector-only retrieval but
appears in graph results because of the explicit relation edge.

### SC-G6 — ADR-003 is present in Q2 graph results

`ADR-003` is reachable via `ADR-007 → supersedes → ADR-003` at hop 1. This
demonstrates the graph's ability to surface the superseded decision — the
document whose absence is the core Q2 vector failure mode.

---

## Build Instructions

```bash
# Ingestion pipeline must be run first (produces relations.json, chunks.json)
make run-ingestion

# No separate build step for the graph — it loads from relations.json at runtime.

# Test graph retrieval
make test-backend
```

---

## Files

| File | Role |
|---|---|
| `backend/graph/__init__.py` | Package exports |
| `backend/graph/store.py` | Lazy-loaded DiGraph + chunk lookup cache |
| `backend/graph/traverser.py` | `graph_search(anchors, max_hops)` — BFS traversal |
| `backend/api/query.py` | `_resolve_anchors()`, `_graph_candidates()`, mode routing |
| `tests/backend/test_graph.py` | SC-G1–G6 + unit tests |
