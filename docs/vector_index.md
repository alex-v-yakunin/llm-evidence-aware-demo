# Vector Index — Phase 7

## Overview

The vector index embeds all 75 pipeline chunks using `sentence-transformers` and persists the embedding matrix to a numpy archive. At query time, the same model encodes the raw query string, and cosine similarity against all chunk embeddings identifies the top-k most relevant chunks.

**No external vector database is required.** The corpus is small (~75 chunks), so a brute-force matrix-vector multiply (`embeddings @ query_vec`) is fast enough for a local demo (<5ms on CPU).

---

## Data Flow

```
make run-ingestion          make run-vector-index        POST /query?mode=vector
      │                             │                             │
      ▼                             ▼                             ▼
chunks.json              vector_index.npz              vector/searcher.py
  (75 Chunks)         (embeddings + chunk_ids)         vector_search(query)
                                                               │
                              ┌────────────────────────────────┘
                              ▼
                    retrieved_candidates (top-10)
                    selected_context (top-5)
```

---

## Embedding Model

| Property | Value |
|---|---|
| Model | `all-MiniLM-L6-v2` (sentence-transformers) |
| Dimensions | 384 |
| Parameters | 22M |
| Inference | CPU only, no GPU required |
| Normalisation | L2-normalised (cosine = dot product) |

The model name is configurable via the `EMBEDDING_MODEL` environment variable (`.env`). The default is `all-MiniLM-L6-v2`.

---

## Storage

| File | Path | Format |
|---|---|---|
| Vector index | `data/processed/vector_index.npz` | NumPy archive |

The `.npz` archive contains two parallel arrays:

| Key | Shape | dtype | Description |
|---|---|---|---|
| `embeddings` | `(75, 384)` | `float32` | L2-normalised embedding matrix |
| `chunk_ids` | `(75,)` | `object` | Stable chunk ID strings (parallel to rows) |

---

## Module Structure (`backend/vector/`)

### `vector/builder.py`

```python
build_vector_index(chunks: list[Chunk]) -> None
```

Embeds all `chunk.text` strings with `model.encode(..., normalize_embeddings=True)` and writes `vector_index.npz` via `numpy.savez`. Logs progress via `rich`.

### `vector/store.py`

```python
load_index() -> dict               # lazy load + cache
get_chunk_by_id(chunk_id) -> Chunk | None
reset_index_cache() -> None        # used in tests
```

Module-level `_INDEX` cache. First call reads `vector_index.npz` + `chunks.json` and builds `chunk_map: dict[chunk_id → Chunk]`. Subsequent calls return cached value.

### `vector/searcher.py`

```python
vector_search(query: str, top_k: int = 10) -> list[dict]
```

Embeds query, computes `scores = embeddings @ query_vec`, returns top-k sorted by descending score.

Result dict schema:

| Field | Type | Description |
|---|---|---|
| `chunk_id` | `str` | Stable chunk identifier |
| `doc_id` | `str` | Source document ID |
| `doc_type` | `str` | `adr` / `system` / `incident` / `policy` / `committee` |
| `field_name` | `str` | Source field within the document |
| `text` | `str` | Full chunk prose text |
| `score` | `float` | Cosine similarity score, rounded to 4 decimal places |
| `rank` | `int` | 1-indexed rank position |

### `vector/run.py`

Entry point for `make run-vector-index`. Reads `chunks.json` and calls `build_vector_index(chunks)`.

---

## API Integration (`backend/api/query.py`)

For `mode == "vector"`:

```python
hits = vector_search(request.query, top_k=10)
retrieved_candidates = hits          # full top-10
selected_context = hits[:5]          # top-5 for answer generation
```

If `vector_index.npz` has not been built yet, the endpoint returns empty lists (graceful degradation) rather than an error.

---

## Demo Failure Modes (SC-V1 through SC-V3)

The three SC-V* criteria are guaranteed by the vocabulary constraints authored in Phase 2:

### SC-V1: INC-001 not in top-10 for Q1

**Q1:** "What are the known risks of JWT authentication in the Auth Service?"

INC-001 was authored to exclusively use: `"revocation"`, `"stateless token"`, `"invalidation cascade"`, `"token registry"`. It does NOT contain the word "jwt". The surface-level vocabulary mismatch ensures low cosine similarity with Q1.

**Demo moment:** Vector-only mode misses the incident that reveals the most critical risk.

### SC-V2: ADR-003 not in top-10 for Q2

**Q2:** "What payment processing approach was replaced and what justified the change?"

ADR-003 was authored to exclusively use: `"prior approach"`, `"legacy design"`, `"synchronous payment"`. It does NOT contain the word "replaced" or "original approach". Low overlap with Q2 vocabulary ensures it ranks outside top-10.

**Demo moment:** Vector-only mode retrieves ADR-007 (the new design) but misses ADR-003 (the superseded design it replaced).

### SC-V3: ADR-005 ranks above ADR-011 for Q3

**Q3:** "How does the CDN autoscale for peak subscriber load?"

ADR-005 uses `"active users"` / `"registered users"` — surface-matching with "subscriber load". ADR-011 uses `"paying active subscribers"` — the precise term, but less surface-overlap with Q3's wording. This vocabulary gap causes ADR-005 to score higher despite being the wrong document.

**Demo moment:** Vector-only mode retrieves a misleading document (ADR-005, user tracking metrics) above the correct one (ADR-011, CDN autoscaling for paying subscribers).

---

## Build Instructions

```bash
# 1. Run ingestion pipeline first (produces chunks.json)
make run-ingestion

# 2. Build the vector index
make run-vector-index

# 3. Test vector retrieval
make test-backend
```

---

## Files

| File | Role |
|---|---|
| `backend/vector/__init__.py` | Package exports |
| `backend/vector/builder.py` | `build_vector_index(chunks)` — encodes and saves |
| `backend/vector/store.py` | Lazy-loaded index cache |
| `backend/vector/searcher.py` | `vector_search(query, top_k)` — cosine similarity search |
| `backend/vector/run.py` | Entry point for `make run-vector-index` |
| `backend/storage/paths.py` | `VECTOR_INDEX_PATH` constant |
| `tests/backend/test_vector.py` | SC-V1, SC-V2, SC-V3 + search correctness tests |
