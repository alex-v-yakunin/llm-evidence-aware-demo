# Phase 10 — Evidence Model

## What This Phase Produces

- `backend/evidence/` package: `claims.py`, `selector.py`, `linker.py`, `__init__.py`
- `POST /query` for all four modes returns real `claims`, `answer_text`, `evidence_links`, `provenance_links`, `lineage_links`
- `phase` bumped to `"10"` in the API response
- Tests: `tests/backend/test_evidence.py` covering SC-E1 through SC-E6

---

## Core Design

Evidence is **fully deterministic** — pre-defined in a static claim registry (no LLM calls), mirroring how `semantic/concepts.py` defines canonical concepts. This guarantees stable demo behaviour across sessions.

Support strength for each claim is **computed at query time** by checking which documents appear in the `selected_context` returned by the Phase 9 retrieval pipeline. This means the same claim will show different support levels across retrieval modes — which is the demo's central point.

---

## Module Structure

### `backend/evidence/claims.py`

Defines `ClaimDefinition` (a frozen dataclass) and `CLAIM_REGISTRY` — all 9 claims for the 3 demo queries.

Each `ClaimDefinition` carries:

| Field | Purpose |
|---|---|
| `claim_id` | Stable ID (e.g. `CLAIM-Q1-02`) |
| `query_id` | Parent query: `"Q1"` / `"Q2"` / `"Q3"` |
| `claim_text` | Human-readable claim shown in the Evidence panel |
| `strong_doc_ids` | ALL must be in `selected_context` for `strong_support` |
| `partial_doc_ids` | ANY present (when strong not met) → `partial_support` |
| `contaminant_doc_ids` | If any are in context alongside strong docs, demote to `partial_support` |
| `relation_evidence_types` | Graph edge types to attach as relation evidence (SC-E6) |
| `unsupported_reason` | Explanation shown when claim is `unsupported` |

### `backend/evidence/selector.py`

**`select_evidence(query, mode, selected_context) → dict`**

Steps:
1. `_identify_query(query)` — keyword match → `"Q1"` / `"Q2"` / `"Q3"` / `"unknown"`
2. `selected_doc_ids = {c["doc_id"] for c in selected_context}`
3. For each claim: `_compute_support(claim, selected_doc_ids)` → support string
4. Build `evidence_ids` (chunk IDs for supported claims)
5. Build `evidence_links` (chunk excerpts + relation edges for SC-E6)
6. Assemble `answer_text` from static template keyed to support profile

Returns `{"claims": [...], "evidence_links": [...], "answer_text": "..."}`.

**`_compute_support` logic:**

```
all_strong_present  AND NOT contaminated → "strong_support"
all_strong_present  AND contaminated     → "partial_support"
any_relevant_present                     → "partial_support"
otherwise                                → "unsupported"
```

The contamination mechanism is used only for `CLAIM-Q3-01`: when ADR-005 is present alongside ADR-011, the context contains a conflicting metric ("active users" vs "paying active subscribers"), so the claim is demoted even though the correct document is present.

### `backend/evidence/linker.py`

**`build_provenance_links(doc_ids) → list[dict]`**

Loads `provenance.json` (lazy-cached) and returns document-level provenance records for each `doc_id`. Includes `trust_note` (non-null for ADR-003 — the dissolved Finance Committee approval).

**`build_lineage_links(context_doc_ids) → list[dict]`**

Loads `lineage.json` (lazy-cached) and returns up to `MAX_LINEAGE_EVENTS=20` lineage events that reference any of the given doc IDs. This provides the frontend with enough data to render an "ingestion → pipeline → retrieval" chain.

---

## Claim Registry

### Q1 — JWT Authentication Risk

| Claim ID | Strong docs | Partial docs | Contaminants |
|---|---|---|---|
| `CLAIM-Q1-01` | ADR-001, SYS-001 | ADR-001 | — |
| `CLAIM-Q1-02` | INC-001 | — | — |
| `CLAIM-Q1-03` | ADR-001, POL-001 | POL-001 | — |

### Q2 — Payment Processing: Superseded Decision

| Claim ID | Strong docs | Partial docs | Contaminants |
|---|---|---|---|
| `CLAIM-Q2-01` | ADR-003 | — | — |
| `CLAIM-Q2-02` | INC-002, COM-001 | INC-002 | — |
| `CLAIM-Q2-03` | ADR-007 | — | — |

### Q3 — CDN Autoscaling and Peak Load

| Claim ID | Strong docs | Partial docs | Contaminants |
|---|---|---|---|
| `CLAIM-Q3-01` | ADR-011 | — | ADR-005 |
| `CLAIM-Q3-02` | ADR-011, INC-004 | ADR-011 | — |
| `CLAIM-Q3-03` | ADR-011, POL-003 | POL-003 | — |

---

## Mode-Dependent Claim Support

The table below shows the expected support strength per retrieval mode for the three "demo-critical" claims that change across modes.

| Claim | vector | graph | hybrid | hybrid_with_semantic_model |
|---|---|---|---|---|
| `CLAIM-Q1-02` | `unsupported` | `strong_support` | `strong_support` | `strong_support` |
| `CLAIM-Q2-01` | `unsupported` | `strong_support` | `strong_support` | `strong_support` |
| `CLAIM-Q3-01` | `unsupported` | `strong_support` | `partial_support` | `strong_support` |

**Why CLAIM-Q3-01 is `partial_support` in plain hybrid:**

ADR-011 is present (correct), but ADR-005 (which uses "active users" / "registered users") is also in the top-5 context. The contamination rule downgrades the claim to signal that the context is not unambiguous — illustrating why the semantic model matters even when hybrid retrieval improves ranking.

**Why CLAIM-Q3-01 is `strong_support` in hybrid_with_semantic_model:**

The semantic filter excludes ADR-005 from the context entirely (SC-S6 / SC-H7), so the contamination condition does not fire.

---

## Evidence Link Structure

Each item in `evidence_links` is a flat dict with an `evidence_type` discriminator:

**Chunk evidence** (for supported claims):
```json
{
  "evidence_id": "ev:CLAIM-Q2-01:ADR-003",
  "claim_id": "CLAIM-Q2-01",
  "doc_id": "ADR-003",
  "doc_type": "adr",
  "evidence_type": "chunk",
  "text_excerpt": "Prior approach used synchronous direct API calls…",
  "source": "graph_recovery",
  "final_score": 0.52
}
```

**Relation evidence** (SC-E6, for claims with `relation_evidence_types`):
```json
{
  "evidence_id": "ev:CLAIM-Q2-01:rel:ADR-007:supersedes:ADR-003",
  "claim_id": "CLAIM-Q2-01",
  "doc_id": "ADR-007",
  "evidence_type": "relation",
  "relation_type": "supersedes",
  "source_id": "ADR-007",
  "target_id": "ADR-003",
  "demo_role": "critical_supersession"
}
```

**Missing evidence** (for unsupported claims):
```json
{
  "evidence_id": "ev:CLAIM-Q1-02:missing",
  "claim_id": "CLAIM-Q1-02",
  "evidence_type": "missing",
  "reason": "INC-001 was not retrieved. Its vocabulary…"
}
```

---

## SC-E Criterion Mapping

| SC | Requirement | Mechanism |
|---|---|---|
| SC-E1 | ≥3 named claims per query | Registry has exactly 3 per Q1/Q2/Q3 |
| SC-E2 | Every claim has `support_strength` | `ClaimStub` Pydantic model enforces the Literal enum |
| SC-E3 | ≥1 claim differs across modes | CLAIM-Q1-02, CLAIM-Q2-01, CLAIM-Q3-01 change by mode |
| SC-E4 | `CLAIM-Q2-01`: `unsupported` in vector, `strong_support` in hybrid | ADR-003 absent in vector (vocabulary mismatch); present in hybrid via graph recovery |
| SC-E5 | Every claim links to ≥1 evidence item (or `unsupported` + reason) | `evidence_ids` populated from selected_context; missing claims get a `reason` entry |
| SC-E6 | Chunk + relation evidence for ≥1 query | Q2 hybrid: `ADR-007 → supersedes → ADR-003` edge attached alongside chunk evidence |

---

## File Inventory

| File | Purpose |
|---|---|
| `backend/evidence/__init__.py` | Package exports |
| `backend/evidence/claims.py` | `ClaimDefinition`, `CLAIM_REGISTRY`, `CLAIMS_BY_QUERY` |
| `backend/evidence/selector.py` | `select_evidence()`, `_compute_support()`, `_identify_query()` |
| `backend/evidence/linker.py` | `build_provenance_links()`, `build_lineage_links()` |
| `backend/api/query.py` | Wires evidence + linkers; phase bumped to `"10"` |
| `tests/backend/test_evidence.py` | Unit + integration tests for SC-E1–SC-E6 |
