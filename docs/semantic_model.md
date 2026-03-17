# Semantic Model — Phase 6

## Overview

The Semantic Model is a deterministic rule-and-lookup system that maps raw query strings to canonical concept identifiers, emits semantic warnings for ambiguous business terms, and excludes domain-mismatched documents from the retrieval context.

**No ML inference is involved.** Every result is fully deterministic: the same query always produces the same `SemanticInterpretation`.

This design choice is intentional for the conference demo:

- Stable, reproducible demo behaviour regardless of model availability
- All interpretation decisions are traceable to specific alias rules
- Contrasts with vector/graph modes that have no interpretation layer

---

## Data Flow

```
raw query string
      │
      ▼
semantic/interpreter.py  interpret(query)
      │
      ├── resolves aliases via semantic/concepts.py (CONCEPT_REGISTRY)
      ├── emits warnings via WARNING_RULES
      └── collects excluded_doc_ids from matched concepts
      │
      ▼
SemanticInterpretation
      │
      ├── api/query.py  ──→  QueryResponse.semantic_interpretation
      └── semantic/filter.py  apply_semantic_filter(chunks, interpretation)
                │
                ├── included_chunks  (in retrieval context)
                └── excluded_chunks  (SC-S6: removed for paying_active_subscribers)
```

---

## Pydantic Models (`backend/models/semantic.py`)

### `CanonicalConcept`

| Field | Type | Description |
|---|---|---|
| `concept_id` | `str` | Stable identifier (e.g. `paying_active_subscribers`) |
| `concept_type` | `str` | `metric` \| `relation_type` \| `component` \| `risk` \| `process` |
| `description` | `str` | Human-readable definition shown in the Semantic strip panel |
| `aliases` | `list[str]` | Lowercase raw terms that map to this concept (substring match) |
| `excludes` | `list[str]` | Mutually exclusive concept IDs (for conflict annotation) |
| `excluded_doc_ids` | `list[str]` | Doc IDs excluded from retrieval context when this concept fires |

### `SemanticInterpretation`

| Field | Type | Description |
|---|---|---|
| `raw_query` | `str` | Original unmodified query string |
| `canonical_concepts` | `list[CanonicalConcept]` | Concepts matched in query, in order |
| `resolved_aliases` | `dict[str, str]` | `alias → concept_id` map for matched terms |
| `semantic_warnings` | `list[str]` | Amber-badge strings for Semantic strip |
| `excluded_doc_ids` | `list[str]` | Union of all matched concept `excluded_doc_ids` |
| `interpretation_notes` | `str \| None` | Free-text summary for demo narration |

---

## Concept Registry (`backend/semantic/concepts.py`)

Concepts are grouped by demo query. The full registry contains **15 concepts**.

### Q1 — JWT / Authentication Risk

| concept_id | type | key aliases |
|---|---|---|
| `StatelessAuthToken` | component | `jwt`, `bearer token`, `stateless token`, `access token` |
| `AuthenticationMechanism` | process | `authentication`, `auth mechanism`, `auth` |
| `OperationalRisk` | risk | `risks`, `risk`, `known risks`, `operational risk` |

### Q2 — Superseded Payment Decision

| concept_id | type | key aliases | demo contract |
|---|---|---|---|
| `SupersededDecision` | relation_type | `original approach`, `prior approach`, `legacy design` | |
| `supersedes_relation` | relation_type | `replaced`, `deprecated`, `superseded` | SC-S1: "replaced" → this concept |
| `ActiveDecision` | process | `newer design`, `current design`, `current approach` | |
| `PaymentProcessing` | process | `payment processing`, `payment` | |
| `JustificationEvidence` | process | `justified`, `what justified`, `justification` | |

### Q3 — CDN Scaling / Paying Subscriber Load

| concept_id | type | key aliases | demo contract |
|---|---|---|---|
| `CDNService` | component | `cdn`, `content delivery`, `content delivery infrastructure` | |
| `paying_active_subscribers` | metric | `active subscribers`, `subscriber load`, `paying subscribers` | SC-S3, SC-S4, SC-S6 |
| `PeakConcurrencyEvent` | risk | `peak load`, `peak subscriber load`, `peak concurrency` | |
| `AutoscalingPolicy` | process | `scale`, `autoscaling`, `scaling policy` | |

---

## Warning Rules (`WARNING_RULES` in concepts.py)

Two warnings are defined. They fire deterministically when the associated concept matches.

### `supersedes_relation` warning (SC-S2)

> "Warning: 'deprecated' and 'superseded' are used interchangeably in this corpus. Canonical form: supersedes_relation."

**Demo purpose:** Tells the audience that the corpus uses two different words for the same relationship. Without the semantic layer, vector search may miss documents depending on which synonym appears in the query.

### `paying_active_subscribers` warning (SC-S4)

> "Warning: 'active subscribers' resolved to paying_active_subscribers. This excludes registered_users and monthly_active_users. ADR-005 (active user tracking) has been down-weighted."

**Demo purpose:** Reveals that "active subscribers" is an ambiguous term with a precise business definition. The semantic model enforces the correct interpretation and excludes the wrong document.

---

## Interpreter (`backend/semantic/interpreter.py`)

```
interpret(query: str) -> SemanticInterpretation
```

**Algorithm (pure function, no I/O):**

1. Normalize query to lowercase, strip whitespace.
2. Iterate over `ALL_CONCEPTS` in registry order.
3. For each concept, check every alias as a substring of the normalized query.
4. On match: add concept to `matched_concepts`, record `alias → concept_id` in `resolved_aliases`, emit warning if `WARNING_RULES[concept_id]` exists, accumulate `excluded_doc_ids`.
5. Deduplicate: each concept_id and each alias appear at most once.
6. Build `interpretation_notes` from matched concept IDs and exclusions.
7. Return `SemanticInterpretation`.

**Properties:**
- Pure: no side effects, no I/O, no global state mutation.
- Deterministic: same input always produces same output.
- Ordered: concepts are matched in registry insertion order.
- Additive: multiple concepts can fire for a single query.

---

## Semantic Filter (`backend/semantic/filter.py`)

```
apply_semantic_filter(
    chunks: list[Chunk],
    interpretation: SemanticInterpretation,
) -> tuple[list[Chunk], list[Chunk]]
```

Returns `(included_chunks, excluded_chunks)`. Splits based on whether `chunk.doc_id` is in `interpretation.excluded_doc_ids`.

**SC-S6 contract:** When `paying_active_subscribers` fires (Q3 in semantic mode), `excluded_doc_ids` contains `"ADR-005"`. All ADR-005 chunks appear in `excluded_chunks`, not `included_chunks`. This means the context packer in Phase 11 will not include ADR-005 content when answering Q3 in semantic mode.

---

## Storage

| File | Path | Purpose |
|---|---|---|
| `semantic_model.json` | `data/processed/semantic_model.json` | Serialized concept registry (consumed by frontend Semantic panel) |

**Written by:** `write_semantic_model(concepts)` in `storage/writer.py`  
**Read by:** `read_semantic_model()` in `storage/reader.py`  
**Generated during:** Step 6 of `ingestion/run.py`

---

## API Integration (`backend/api/query.py`)

For `hybrid_with_semantic_model` mode, the endpoint calls `interpret(request.query)` and includes the resulting `SemanticInterpretation` in `QueryResponse.semantic_interpretation`.

For all other modes (`vector`, `graph`, `hybrid`), `semantic_interpretation` is `None`.

This contrast is the core demo mechanic for proving Points 4 and 5 (semantic modeling improves interpretation quality; evidence selection is required to support answer claims).

---

## Demo Success Criteria Coverage

| SC | Criterion | Mechanism |
|---|---|---|
| SC-S1 | "replaced" → `supersedes_relation` | alias `"replaced"` in concept registry |
| SC-S2 | supersedes_relation warning emitted | `WARNING_RULES["supersedes_relation"]` |
| SC-S3 | "active subscribers" → `paying_active_subscribers` | alias `"active subscribers"` |
| SC-S4 | paying_active_subscribers warning emitted | `WARNING_RULES["paying_active_subscribers"]` |
| SC-S5 | SemanticInterpretation returned for hybrid_with_semantic_model | `interpret()` called in API handler |
| SC-S6 | ADR-005 excluded when paying_active_subscribers fires | `excluded_doc_ids=["ADR-005"]` in concept; `apply_semantic_filter` enforces |

---

## Files

| File | Role |
|---|---|
| `backend/models/semantic.py` | `CanonicalConcept`, `SemanticInterpretation` Pydantic models |
| `backend/semantic/concepts.py` | Static registry: 15 concepts, aliases, exclusions, WARNING_RULES |
| `backend/semantic/interpreter.py` | `interpret(query)` → deterministic SemanticInterpretation |
| `backend/semantic/filter.py` | `apply_semantic_filter(chunks, interpretation)` → (included, excluded) |
| `backend/semantic/__init__.py` | Package exports |
| `backend/storage/paths.py` | `SEMANTIC_MODEL_PATH` constant |
| `backend/storage/writer.py` | `write_semantic_model(concepts)` |
| `backend/storage/reader.py` | `read_semantic_model()` |
| `backend/ingestion/run.py` | Step 6: write semantic_model.json |
| `backend/api/query.py` | Real `SemanticInterpretation` in query response |
| `tests/backend/test_semantic.py` | SC-S1–SC-S6 + filter tests |
