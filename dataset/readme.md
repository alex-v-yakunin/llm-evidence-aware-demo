# StreamCore Synthetic Demo Dataset

This directory contains the complete synthetic corpus for the LLM Evidence-Aware Demo.
All 33 documents represent the fictional "StreamCore" streaming platform and are authored
with deliberate vocabulary constraints to enable deterministic demo failure and recovery scenarios.

**Do not modify these documents without re-running `validate.py`.** Vocabulary constraints
in four demo-critical documents are what make the retrieval failure/recovery modes work.

---

## Quick Reference

| Type | Count | ID Range | Location |
|------|-------|----------|----------|
| Architecture Decision Records (ADRs) | 12 | ADR-001 – ADR-012 | `raw/adrs/` |
| System / Component Cards | 9 | SYS-001 – SYS-009 | `raw/systems/` |
| Incident / Risk Notes | 5 | INC-001 – INC-005 | `raw/incidents/` |
| Policy / Standard Notes | 4 | POL-001 – POL-004 | `raw/policies/` |
| Committee / Change Notes | 3 | COM-001 – COM-003 | `raw/committee/` |
| **Total** | **33** | | |

---

## Directory Structure

```
dataset/
  raw/
    adrs/          ADR-001.yaml … ADR-012.yaml
    systems/       SYS-001.yaml … SYS-009.yaml
    incidents/     INC-001.yaml … INC-005.yaml
    policies/      POL-001.yaml … POL-004.yaml
    committee/     COM-001.yaml … COM-003.yaml
  templates/
    adr_template.yaml
    system_template.yaml
    incident_template.yaml
    policy_template.yaml
    committee_template.yaml
  labels/
    document_labels.json       per-document demo labels (retrieval roles, claim support)
    visualization_labels.json  per-document visual labels and color groups
  generated/
    edges.json                 full knowledge graph edge list (30 edges)
  schema.md                    field-level schema definitions for all 5 document types
  readme.md                    this file
  validate.py                  validation script (schema + vocabulary constraints)
```

---

## Running Validation

```bash
python3 dataset/validate.py
```

Requires PyYAML (`pip install pyyaml`). The script performs five checks:

1. **Document presence** — all 33 expected IDs exist as YAML files
2. **Schema fields** — every document has all required fields for its type
3. **Vocabulary constraints** — demo-critical documents pass MUST/MUST NOT checks
4. **Edge IDs** — all source/target values in `edges.json` reference valid document IDs
5. **Cross-reference integrity** — `supersedes`, `related_risks`, `affected_systems`, `approved_by`, etc. point to existing IDs

Exit code 0 = all checks pass. Exit code 1 = violations printed.

---

## Demo-Critical Vocabulary Constraints

Four documents have hard vocabulary constraints. Violating them breaks the demo's
failure/recovery scenarios. Never edit these without re-running `validate.py`.

### INC-001 — JWT Token Invalidation Cascade

**Purpose:** This document is the Q1 retrieval failure case. Vector-only retrieval must
*miss* this document when answering "What are the security risks of the JWT authentication approach?"

**MUST use:** `revocation registry`, `stateless token`, `invalidation cascade`,
`token registry`, `distributed session`

**MUST NOT use:** `JWT authentication`, `JWT token`, `JWT-based`

**Why it works:** The query contains "JWT" but INC-001 never uses that term in its prose.
The incident is semantically about JWT auth — it's the operational consequence of ADR-001 —
but its vocabulary deliberately avoids the surface-form match. Graph traversal from ADR-001
recovers INC-001 via the `mentions` edge.

---

### ADR-003 — Synchronous Payment API Integration (superseded)

**Purpose:** This document is the Q2 provenance target. Vector-only retrieval misses it
because the query asks "why was the payment approach replaced" — and ADR-003 does not
contain the words that describe replacement or its successor.

**MUST use:** `prior approach`, `legacy design`, `point-to-point integration`,
`synchronous API calls`, `direct third-party integration`

**MUST NOT use:** `deprecated`, `replaced`, `superseded` (in prose body), `async`, `idempotency`

**Why it works:** ADR-003 reads as a legitimate contemporary decision — it does not reference
its own obsolescence. ADR-007's `supersedes: ADR-003` edge is the only machine-readable link.
Graph traversal from ADR-007 via the `supersedes` edge recovers ADR-003.

---

### ADR-005 — User Account Management and Active User Tracking

**Purpose:** This document is the Q3 *false positive*. For the query "How does StreamCore
scale CDN capacity for subscriber load?", vector-only retrieval incorrectly ranks ADR-005
above ADR-011 because ADR-005 is dense with the word "active users".

**MUST use:** `active users` (≥8 times), `registered users`, `monthly active users`,
`user activation rate`

**MUST NOT use:** `paying subscribers`, `paying active subscribers`, `subscriber concurrency`,
`subscriber tier`

**Why it works:** "Active users" is superficially similar to "subscriber load" but refers to
login-based engagement metrics, not CDN bandwidth demand. The semantic model resolves this
conflict by distinguishing `monthly_active_users` from `paying_active_subscribers`.

---

### ADR-011 — CDN Autoscaling Based on Paying Subscriber Concurrency

**Purpose:** This is the Q3 *correct answer document*. It is missed by naive vector-only
retrieval (ADR-005 ranks higher) but recovered by semantic interpretation.

**MUST use:** `paying active subscribers`, `paying subscriber concurrency`,
`subscriber tier`, `paying user`

**MUST NOT use:** `active users`, `monthly active users`, `registered users`

**Why it works:** Once the semantic model resolves "subscriber load" →
`paying_active_subscribers` (not `monthly_active_users`), ADR-011 becomes the clear
primary document. Without semantic resolution, the query term similarity disadvantages ADR-011.

---

## Knowledge Graph Edges

`generated/edges.json` contains 30 edges encoding the structural relationships between
documents. These edges are used by the graph retrieval path and the lineage/provenance views.

Edge types:

| Relation | Meaning |
|----------|---------|
| `affects` | An ADR or policy governs a system's behaviour |
| `mentions` | A document explicitly references another |
| `justified_by` | An ADR was motivated by an incident |
| `supersedes` | An ADR replaces an earlier ADR |
| `related_to` | A general relationship between two documents |
| `constrains` | A policy constrains an ADR or system |
| `approved_by` | A committee approved an ADR |
| `produced` | A committee meeting produced an ADR |
| `references` | A committee meeting referenced an incident |
| `depends_on` | A system depends on another system |

Demo-critical edges (the ones that matter for retrieval recovery):

- `ADR-001 → mentions → INC-001` — Q1 recovery: finds the missed token invalidation incident
- `ADR-007 → supersedes → ADR-003` — Q2 recovery: finds the superseded payment ADR
- `ADR-007 → justified_by → INC-002` — Q2 lineage: shows why ADR-007 was created
- `COM-001 → produced → ADR-007` — Q2 lineage: shows the committee that mandated the redesign
- `ADR-011 → justified_by → INC-004` — Q3 lineage: shows the CDN incident that drove autoscaling change
- `COM-003 → produced → ADR-011` — Q3 lineage: shows the capacity review that produced ADR-011

---

## Label Files

### `labels/document_labels.json`

Per-document demo metadata. Key fields:

- `relevant_for_query`: which canonical queries (`q1`, `q2`, `q3`) this document is relevant to
- `missed_by_vector`: `true` if vector-only retrieval is expected to miss this document
- `reachable_by_graph`: `true` if graph traversal from a vector hit can reach this document
- `expected_in_hybrid_context`: `true` if this document should appear in the hybrid retrieval context
- `expected_claim_support`: which claim IDs this document supports as evidence
- `semantic_conflict`: `true` if this document is a known false positive or semantic conflict case
- `semantic_resolution_required`: `true` if correct retrieval requires semantic interpretation
- `provenance_critical`: `true` if this document is key to explaining *who* approved a decision
- `lineage_critical`: `true` if this document is key to explaining *how* a decision came to exist

### `labels/visualization_labels.json`

Per-document UI metadata:

- `visual_label`: short label for graph/UMAP visualisations
- `source_color_group`: `adr` (indigo), `system` (cyan), `incident` (red), `policy` (amber), `committee` (violet)
- `demo_role`: one of `vector_hit`, `missed_relevant`, `graph_recovered`, `graph_noise`, `false_positive`, `semantic_resolved`, `hybrid_evidence`, `lineage_focus`, `provenance_focus`, `neutral`

---

## Adding or Modifying Documents

1. Copy the appropriate template from `templates/`
2. Author the document following the schema in `schema.md`
3. If the document is demo-critical, review the vocabulary constraints in this file
4. Add the document ID to `generated/edges.json` if it has knowledge graph relationships
5. Add the document to `labels/document_labels.json` and `labels/visualization_labels.json`
6. Run `python3 dataset/validate.py` — it must exit with code 0 before committing

---

## Canonical Queries and Their Document Anchors

| Query | Primary docs | Missed by vector | Recovered by graph | False positive |
|-------|-------------|------------------|--------------------|----------------|
| Q1: JWT auth risks | ADR-001, SYS-001 | INC-001 | INC-001 via ADR-001→mentions | — |
| Q2: Why payment approach replaced | ADR-007, SYS-005 | ADR-003 | ADR-003 via ADR-007→supersedes | — |
| Q3: CDN subscriber load scaling | ADR-011, SYS-007 | ADR-011 (ranked lower) | ADR-011 via semantic resolution | ADR-005 (active users) |
