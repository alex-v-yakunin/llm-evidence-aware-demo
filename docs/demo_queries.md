# Demo Queries

**Status:** Complete — Phase 1

This document defines the three canonical demo queries in full detail. It serves as the
authoritative specification for Phase 2 (dataset design), Phase 6 (semantic model), Phase 7–9
(retrieval), Phase 10 (evidence model), and Phase 15 (UI).

Every document ID, claim ID, and evidence ID in this file is an advance specification that the
dataset and backend must be built to match.

---

## Query 1 — JWT Authentication Risk

### Query text

> "Which services are affected by the decision to use JWT-based authentication, and are there any known risks?"

### Demo purpose

Demonstrates:
- **Point 1** (vector failure): a relevant incident note is missed because its language is semantically distant
- **Point 2** (graph over-fetch): graph expansion returns 6+ nodes, including 3 with no answer relevance
- **Point 3** (hybrid recovery): the missed incident note is recovered via graph expansion
- **Point 4** (semantic model): JWT → StatelessAuthToken alias improves vector seed quality

### Supporting documents (to be created in Phase 2)

| ID | Type | Title | Role |
|----|------|-------|------|
| `ADR-001` | ADR | Use JWT for Platform Authentication | Primary answer source; direct vector hit |
| `SYS-001` | System card | AuthService | Vector hit; affected service |
| `SYS-003` | System card | Mobile API Gateway | Graph neighbor; affected service |
| `SYS-004` | System card | Web API Gateway | Graph neighbor; affected service |
| `INC-001` | Incident note | JWT Token Invalidation Cascade | **The missed-relevant item** — uses "revocation registry", "stateless token", "invalidation cascade" — not "JWT" |
| `ADR-009` | ADR | API Gateway Security Hardening | Graph neighbor; partial relevance (mentions JWT expiry) |
| `POL-001` | Policy | Platform Security Standards | Graph neighbor; weak relevance (general security rules) |

### Per-mode expected behavior

#### `vector` mode
- **Retrieved (top-10):** ADR-001, SYS-001, ADR-009, POL-001, SYS-003, SYS-004, and 4 low-relevance chunks
- **Missed:** `INC-001` — not in top-10; ranks outside top-15 due to vocabulary mismatch
- **Answer quality:** Can answer which services are affected (ADR-001 + system cards). Cannot answer the risk question fully — the invalidation cascade risk from INC-001 is absent.
- **Unsupported claim:** `CLAIM-Q1-02`

#### `graph` mode
- **Starting anchor:** ADR-001
- **Traversal path:** ADR-001 → `affects` → SYS-001 → `depends_on` → SYS-003, SYS-004; ADR-001 → `mentions` → INC-001; ADR-001 → `justified_by` → POL-001; ADR-001 → `related_to` → ADR-009
- **Retrieved:** ADR-001, SYS-001, SYS-003, SYS-004, INC-001, ADR-009, POL-001, plus SYS-002 (UserService, 2 hops)
- **Noise:** SYS-002 has no answer relevance; POL-001 is broad boilerplate; SYS-003 and SYS-004 add structural detail without claim support
- **Answer quality:** INC-001 is present, so the risk claim can be made — but context is diluted with 3 low-relevance items

#### `hybrid` mode
- **Vector seeds:** ADR-001, SYS-001, ADR-009
- **Graph expansion from seeds:** Adds INC-001 (via ADR-001 → mentions → INC-001); adds SYS-003, SYS-004
- **Reranked final context:** ADR-001, INC-001, SYS-001, ADR-009, SYS-003 (5 items — POL-001 and SYS-002 dropped by reranker)
- **Answer quality:** All three claims supported. Context is compact.

#### `hybrid_with_semantic_model` mode
- **Semantic interpretation:** "JWT" → `StatelessAuthToken`; "authentication" → `AuthenticationMechanism`; "risks" → `OperationalRisk`
- **Enriched vector seeds:** ADR-001, SYS-001, INC-001 (now surfaces in top-k because StatelessAuthToken matches "stateless token" in INC-001)
- **Final context:** same as hybrid but INC-001 enters earlier (via vector, not just graph expansion)
- **Semantic warnings emitted:** none for Q1 — no ambiguous business terms
- **Answer quality:** Best coverage; INC-001 recovered both via semantic vector and graph

### Expected claims

| Claim ID | Claim text | Support in vector | Support in hybrid |
|----------|-----------|-------------------|-------------------|
| `CLAIM-Q1-01` | The AuthService, Mobile API Gateway, and Web API Gateway are directly affected by the JWT authentication decision. | strong_support (ADR-001 + SYS-001, SYS-003, SYS-004) | strong_support |
| `CLAIM-Q1-02` | A known operational risk exists: JWT tokens cannot be individually invalidated before expiry in distributed sessions, which was exposed by incident INC-001. | unsupported (INC-001 missing) | strong_support (INC-001 present) |
| `CLAIM-Q1-03` | The platform security policy (POL-001) requires JWT tokens to expire within 24 hours. | partial_support (POL-001 retrieved but claim requires cross-reference) | strong_support |

### Panel content specification

#### Semantic interpretation strip
- Raw query: "Which services are affected by the decision to use JWT-based authentication, and are there any known risks?"
- Canonical concepts resolved: `StatelessAuthToken` (from "JWT"), `AuthenticationMechanism` (from "authentication"), `OperationalRisk` (from "risks")
- Resolved aliases: `JWT → StatelessAuthToken`
- Semantic warnings: none
- Notes: "StatelessAuthToken also matches 'bearer token', 'access token', 'stateless token' in corpus"

#### Retrieval panel (vector vs hybrid comparison)
- Vector column: ADR-001 (0.91), SYS-001 (0.87), ADR-009 (0.81), POL-001 (0.74), SYS-003 (0.71)
- Hybrid column: ADR-001 (reranked 1), INC-001 (reranked 2 — graph-recovered), SYS-001 (3), ADR-009 (4), SYS-003 (5)
- Excluded/missed panel: INC-001 marked as "missed by vector — recovered by graph" with demo_role: `missed_relevant` → `graph_recovered`

#### Corpus panel (UMAP)
- INC-001 appears visually distant from the ADR-001/SYS-001/ADR-009 cluster
- INC-001 annotated with "Missed by vector" badge
- ADR-001 marked as query anchor
- Graph view: ADR-001 → INC-001 edge highlighted as the recovery path

#### Evidence panel
- CLAIM-Q1-01: strong_support badge; source chunks from ADR-001 and SYS-001
- CLAIM-Q1-02: shown as unsupported in vector mode, strong_support in hybrid (INC-001 chunk)
- CLAIM-Q1-03: partial_support; source from POL-001 section on token expiry

#### Provenance / Lineage panel
- ADR-001: approved by Security Committee on 2022-03-15; extraction_method: manual schema parse; run_id: ingestion-run-001
- INC-001: produced_by: IncidentResponseTeam; source_location: INC-001.yaml; extraction_activity: incident-ingestion
- Lineage for CLAIM-Q1-02: INC-001 ingested → chunked → entity-extracted → vector-indexed → graph-loaded → retrieved (hybrid) → evidence-selected → claim-produced

---

## Query 2 — Payment Processing: Superseded Decision

### Query text

> "Why was the original approach to payment processing replaced, and what justified the newer design?"

### Demo purpose

Demonstrates:
- **Point 1** (vector failure): ADR-003 uses "prior approach" and "legacy design", not "replaced" or "deprecated" — vector misses it
- **Point 2** (graph over-fetch): graph returns the full payment subsystem tree (10+ nodes)
- **Point 3** (hybrid recovery): hybrid retrieves both ADR-003 and ADR-007
- **Point 4** (semantic model): "replaced" → "supersedes" alias resolution
- **Point 6** (provenance): ADR-003's approving committee is dissolved — trust note is visible
- **Point 7** (lineage): INC-002 → COM-001 → ADR-007 chain is the answer-to-source lineage

### Supporting documents (to be created in Phase 2)

| ID | Type | Title | Role |
|----|------|-------|------|
| `ADR-007` | ADR | Async Payment Processing with Idempotency | Current decision; direct vector hit; supersedes ADR-003 |
| `ADR-003` | ADR | Synchronous Payment API Integration | **The missed item** — uses "prior approach", "legacy design", "point-to-point integration" — not "replaced" or "deprecated" |
| `INC-002` | Incident note | Payment Processing Failures: Duplicate Charges and Timeouts | Lineage anchor; triggered the ADR-007 review |
| `SYS-005` | System card | PaymentService | Vector hit; affected service |
| `SYS-006` | System card | LedgerService | Graph neighbor; depends on PaymentService |
| `SYS-008` | System card | NotificationService | Graph neighbor (2 hops); weak relevance |
| `COM-001` | Committee note | Emergency Payment Architecture Review | Lineage anchor; meeting that produced ADR-007; cites INC-002 |

### Per-mode expected behavior

#### `vector` mode
- **Retrieved (top-10):** ADR-007, SYS-005, INC-002 (partial match on "payment"), SYS-006, and 6 low-relevance chunks
- **Missed:** `ADR-003` — not in top-10; its language ("prior approach", "legacy design") does not match "original approach replaced"
- **Answer quality:** Can answer what the new design does (ADR-007). Cannot explain the original approach or the full justification — ADR-003 is absent. CLAIM-Q2-01 is unsupported.
- **Unsupported claims:** `CLAIM-Q2-01`

#### `graph` mode
- **Starting anchor:** ADR-007 (matched by keyword "payment processing" in graph lookup)
- **Traversal path:** ADR-007 → `supersedes` → ADR-003; ADR-007 → `affects` → SYS-005 → `depends_on` → SYS-006; ADR-007 → `justified_by` → INC-002; ADR-007 → `approved_by` → COM-001; SYS-005 → `related_to` → SYS-008
- **Retrieved:** ADR-007, ADR-003, SYS-005, SYS-006, INC-002, COM-001, SYS-008 (7 items + additional 2-hop neighbors = 10+ total)
- **Noise:** SYS-008 (NotificationService) has no relevance to the payment architecture rationale; 2-hop nodes dilute the context
- **Answer quality:** All claims technically reachable but context is very large

#### `hybrid` mode
- **Vector seeds:** ADR-007, SYS-005, INC-002
- **Graph expansion from seeds:** Adds ADR-003 (via ADR-007 → supersedes → ADR-003); adds COM-001 (via ADR-007 → approved_by → COM-001)
- **Reranked final context:** ADR-007, ADR-003, INC-002, COM-001, SYS-005 (SYS-006, SYS-008 dropped by reranker as insufficient relevance to the question)
- **Answer quality:** All three claims strongly supported.

#### `hybrid_with_semantic_model` mode
- **Semantic interpretation:** "original approach" → `SupersededDecision`; "replaced" → `supersedes_relation`; "newer design" → `ActiveDecision`
- **Enriched vector seeds:** ADR-007 (active payment decision), ADR-003 (superseded payment decision — now reachable because `SupersededDecision` concept is seeded)
- **Resolved aliases:** `replaced → supersedes_relation`, `deprecated → supersedes_relation`
- **Semantic warnings emitted:** "Note: 'deprecated' and 'superseded' are synonymous in this corpus — both refer to the supersedes_relation."
- **Final context:** ADR-007, ADR-003, INC-002, COM-001, SYS-005 — same as hybrid but with ADR-003 surfaced earlier (via semantic vector, not just graph expansion)

### Expected claims

| Claim ID | Claim text | Support in vector | Support in hybrid |
|----------|-----------|-------------------|-------------------|
| `CLAIM-Q2-01` | The original payment approach used synchronous direct API calls to the payment provider with no circuit breaker or retry mechanism. | unsupported (ADR-003 missing) | strong_support (ADR-003 chunk) |
| `CLAIM-Q2-02` | The replacement was triggered by repeated payment failures — specifically duplicate charges and timeouts — documented in INC-002. | partial_support (INC-002 partially retrieved) | strong_support (INC-002 + COM-001) |
| `CLAIM-Q2-03` | The newer design routes payments through an async queue with idempotency keys, eliminating duplicate charge risk. | strong_support (ADR-007) | strong_support |

### Panel content specification

#### Semantic interpretation strip
- Raw query: "Why was the original approach to payment processing replaced, and what justified the newer design?"
- Canonical concepts resolved: `SupersededDecision` (from "original approach"), `supersedes_relation` (from "replaced"), `ActiveDecision` (from "newer design"), `PaymentProcessing` (from "payment processing")
- Resolved aliases: `replaced → supersedes_relation`, `deprecated → supersedes_relation` (proactive note)
- Semantic warnings: "Warning: 'deprecated' and 'superseded' are used interchangeably in this corpus. Canonical form: supersedes_relation."
- Notes: "ADR-003 identified as a SupersededDecision matching the 'original approach' concept"

#### Retrieval panel (vector vs hybrid comparison)
- Vector column: ADR-007 (0.93), SYS-005 (0.85), INC-002 (0.79), SYS-006 (0.72)
- Hybrid column: ADR-007 (1), ADR-003 (2 — graph-recovered via supersedes edge), INC-002 (3), COM-001 (4), SYS-005 (5)
- Excluded/missed: ADR-003 marked "missed by vector — recovered via ADR-007 → supersedes → ADR-003"
- demo_role for ADR-003: `missed_relevant` → `graph_recovered`

#### Corpus panel (UMAP)
- ADR-007 and ADR-003 appear in different regions of the embedding space (different language clusters)
- ADR-003 annotated with "Missed by vector — language: 'prior approach', 'legacy design'" badge
- Graph view: ADR-007 → ADR-003 supersedes edge highlighted as the recovery path

#### Evidence panel
- CLAIM-Q2-01: unsupported in vector mode (ADR-003 absent); strong_support in hybrid (ADR-003 chunk with "point-to-point integration, no circuit breaker")
- CLAIM-Q2-02: partial in vector (INC-002 alone); strong in hybrid (INC-002 + COM-001 together)
- CLAIM-Q2-03: strong_support in both modes (ADR-007 directly states idempotency key design)

#### Provenance / Lineage panel

**Provenance focus for ADR-003:**
- source_document: ADR-003.yaml
- extraction_activity: adr-ingestion-run-001
- produced_by_agent: ingestion-pipeline-v1
- run_id: ingestion-run-001
- timestamp: [ingestion date]
- **trust note: "Approving authority (Finance Committee) dissolved 2023-06-01. Historical decision — authority no longer active."**

**Lineage focus (Q2 answer-to-source chain):**
```
answer → CLAIM-Q2-02
  → evidence: INC-002 (payment failure incident)
    → lineage: INC-002 ingested (stage: raw_ingestion, job: ingest-incidents)
    → lineage: INC-002 triggered COM-001 review
      → lineage: COM-001 meeting produced ADR-007 (stage: relation_construction)
        → lineage: ADR-007 retrieved (stage: retrieval_execution, mode: hybrid)
          → lineage: ADR-007 selected as evidence (stage: evidence_selection)
            → answer generated
```

---

## Query 3 — CDN Scaling and Peak Subscriber Load

### Query text

> "How does the platform's content delivery infrastructure scale to handle peak subscriber load?"

### Demo purpose

Demonstrates:
- **Point 1** (vector failure): metric vocabulary mismatch causes ADR-005 (wrong document) to rank above ADR-011 (correct document)
- **Point 2** (graph over-fetch): graph returns CDN + user account components together with equal weight
- **Point 3** (hybrid recovery): hybrid + semantic resolves the metric and targets the right ADR
- **Point 4** (semantic model): "active subscribers" → "paying_active_subscribers" canonical metric — the clearest semantic showcase

### Supporting documents (to be created in Phase 2)

| ID | Type | Title | Role |
|----|------|-------|------|
| `ADR-011` | ADR | CDN Autoscaling Based on Paying Subscriber Concurrency | **Correct answer** — uses "paying active subscribers", "subscriber concurrency", "paying user tier" |
| `ADR-005` | ADR | User Account Management and Active User Tracking | **False positive** — uses "active users" 8+ times; high embedding similarity to "active subscriber load" |
| `SYS-007` | System card | CDNService | Graph neighbor; correct |
| `SYS-009` | System card | StreamingOrchestrator | Graph neighbor; correct (depends on CDN) |
| `SYS-002` | System card | UserService | Graph neighbor of ADR-005; false positive neighbor |
| `INC-004` | Incident note | Peak Load Event: CDN Capacity Exhaustion | Lineage anchor; triggered CDN autoscaling decision |
| `POL-003` | Policy | Streaming SLA and Uptime Requirements | Graph neighbor; SLA claim support |

### Per-mode expected behavior

#### `vector` mode
- **Retrieved (top-10):** ADR-005 (0.88 — "active users" matches "subscriber load"), SYS-002 (0.82 — UserService), ADR-011 (0.71 — correct but lower score due to "paying active subscribers" vs "active subscriber"), SYS-007 (0.69), INC-004 (0.67)
- **Ordering problem:** ADR-005 ranks above ADR-011. The answer from this context will incorrectly frame scaling in terms of "registered active users" rather than "paying active subscribers."
- **Answer quality:** Factually wrong framing. CLAIM-Q3-01 either unsupported or misstated.
- **Unsupported / misstated claims:** `CLAIM-Q3-01`

#### `graph` mode
- **Starting anchor:** SYS-007 (CDNService, matched by "content delivery infrastructure")
- **Traversal path:** SYS-007 → `depends_on` → SYS-009; SYS-007 → `justified_by` → ADR-011; SYS-007 → `related_to` → INC-004; ADR-011 → `related_to` → POL-003
- **Retrieved:** SYS-007, SYS-009, ADR-011, INC-004, POL-003, and 2-hop neighbors including ADR-005 (via SYS-002 → related_to → ADR-005)
- **Noise:** ADR-005 and SYS-002 both appear via 2-hop traversal from UserService neighbor; they dilute the metric context
- **Answer quality:** ADR-011 is present (correct), but so is ADR-005 (incorrect metric framing) — ambiguity is not resolved

#### `hybrid` mode (without semantic model)
- **Vector seeds:** ADR-005 (high score), SYS-002 (high score), ADR-011 (lower score), SYS-007
- **Graph expansion:** SYS-007 → ADR-011 brings ADR-011 up; INC-004 added via graph
- **Reranked context:** ADR-011 (reranked 1 — CDN-specific), SYS-007 (2), INC-004 (3), POL-003 (4), ADR-005 (5 — still present, lower rank)
- **Answer quality:** Improved — ADR-011 is now first, but ADR-005 is still in context and may influence the answer

#### `hybrid_with_semantic_model` mode
- **Semantic interpretation:** "active subscribers" → canonical metric `paying_active_subscribers`; "content delivery infrastructure" → `CDNService`; "peak load" → `PeakConcurrencyEvent`
- **Ambiguity warning emitted:** "Warning: 'active subscribers' is ambiguous. Resolved to `paying_active_subscribers`. Do not confuse with `registered_users` (ADR-005 domain) or `monthly_active_users`."
- **Enriched vector seeds:** ADR-011 now surfaces in top-3 because `paying_active_subscribers` is a direct token match; ADR-005 drops because `registered_users` != `paying_active_subscribers`
- **Final context (reranked):** ADR-011 (1), SYS-007 (2), INC-004 (3), POL-003 (4) — ADR-005 excluded
- **Answer quality:** Correct metric framing. All three claims supported. ADR-005 excluded from context.

### Expected claims

| Claim ID | Claim text | Support in vector | Support in hybrid+semantic |
|----------|-----------|-------------------|---------------------------|
| `CLAIM-Q3-01` | The CDN autoscales based on **paying active subscriber** concurrency, not on total registered user count. | unsupported / misstated (ADR-005 frames this in terms of "active users") | strong_support (ADR-011 explicitly states "paying active subscribers") |
| `CLAIM-Q3-02` | Peak load is defined as 3× the 30-day rolling average paying active subscriber concurrency, based on the capacity model validated during INC-004. | partial_support (ADR-011 retrieved but not top-ranked) | strong_support (ADR-011 + INC-004) |
| `CLAIM-Q3-03` | The SLA requires 99.9% streaming uptime during peak windows, as defined in POL-003. | partial_support (POL-003 may or may not be retrieved) | strong_support (POL-003 graph-recovered) |

### Panel content specification

#### Semantic interpretation strip
- Raw query: "How does the platform's content delivery infrastructure scale to handle peak subscriber load?"
- Canonical concepts resolved: `CDNService` (from "content delivery infrastructure"), `paying_active_subscribers` (from "subscriber load"), `PeakConcurrencyEvent` (from "peak load"), `AutoscalingPolicy` (from "scale")
- Resolved aliases: `active subscribers → paying_active_subscribers`
- **Semantic warnings: "Warning: 'active subscribers' resolved to paying_active_subscribers. This excludes registered_users and monthly_active_users. ADR-005 (active user tracking) has been down-weighted."**
- Notes: "This resolution materially changes which documents are retrieved. Compare vector-only vs hybrid+semantic modes."

#### Retrieval panel (vector vs hybrid+semantic comparison)
- Vector column: ADR-005 (0.88 — WRONG, metric mismatch), SYS-002 (0.82), ADR-011 (0.71), SYS-007 (0.69)
- Hybrid+semantic column: ADR-011 (1 — CORRECT), SYS-007 (2), INC-004 (3), POL-003 (4)
- Excluded: ADR-005 annotated with "Excluded: metric domain mismatch (registered_users ≠ paying_active_subscribers)"
- demo_role for ADR-005: `semantic_focus` (shows the semantic model's impact)
- demo_role for ADR-011: `semantic_focus` (promoted by semantic interpretation)

#### Corpus panel (UMAP)
- ADR-005 and ADR-011 appear close together in embedding space (both use "user" and "active" language) — this is the key visual point
- After semantic interpretation, ADR-011 moves to the "correct" region conceptually; ADR-005 is de-annotated
- Semantic highlighting: `paying_active_subscribers` concept group highlighted — ADR-011 is in it; ADR-005 is not
- Ambiguity annotation: a callout on the embedding map showing where the "active user" / "active subscriber" cluster sits

#### Evidence panel
- CLAIM-Q3-01: unsupported or misstated in vector mode; strong_support in hybrid+semantic (ADR-011 chunk: "scaling threshold is set per paying active subscriber concurrency")
- CLAIM-Q3-02: partial in vector (ADR-011 lower-ranked); strong in hybrid+semantic (ADR-011 + INC-004)
- CLAIM-Q3-03: strong in hybrid+semantic (POL-003 graph-recovered); partial/missing in vector

#### Provenance / Lineage panel

**Lineage focus (Q3 answer-to-source chain):**
```
answer → CLAIM-Q3-01
  → evidence: ADR-011 chunk (paying active subscriber autoscaling rule)
    → lineage: ADR-011 ingested (stage: raw_ingestion)
    → lineage: ADR-011 chunked (stage: chunking, chunk_id: ADR-011-chunk-002)
    → lineage: chunk embedded (stage: vector_indexing)
    → lineage: semantic interpretation resolved paying_active_subscribers (stage: semantic_interpretation)
    → lineage: ADR-011 retrieved (stage: retrieval_execution, mode: hybrid_with_semantic_model)
    → lineage: ADR-011 selected as evidence (stage: evidence_selection)
      → answer generated
```

**Lineage focus (INC-004 → ADR-011 trigger chain):**
```
INC-004 (CDN capacity exhaustion incident)
  → lineage: INC-004 ingested
  → lineage: INC-004 related_to ADR-011 (relation_construction stage)
    → ADR-011 created as response to INC-004
```

---

## Query-to-Evidence Matrix

This matrix records the expected evidence coverage for each query across retrieval modes.
Used as the acceptance check for Phases 7, 8, 9, and 10.

| Evidence item | Needed for | vector | graph | hybrid | hybrid+semantic |
|---------------|-----------|--------|-------|--------|-----------------|
| ADR-001 | Q1 claims | yes | yes | yes | yes |
| INC-001 | Q1-CLAIM-02 | **no** | yes | yes | yes |
| POL-001 | Q1-CLAIM-03 | yes | yes | yes | yes |
| ADR-007 | Q2 claims | yes | yes | yes | yes |
| ADR-003 | Q2-CLAIM-01 | **no** | yes | yes | yes |
| INC-002 | Q2-CLAIM-02 | partial | yes | yes | yes |
| COM-001 | Q2-CLAIM-02 | **no** | yes | yes | yes |
| ADR-011 | Q3 claims | low rank | yes | yes (reranked) | yes (top) |
| ADR-005 | Q3 false positive | **yes (wrong)** | yes | yes (lower) | **excluded** |
| INC-004 | Q3-CLAIM-02 | partial | yes | yes | yes |
| POL-003 | Q3-CLAIM-03 | partial | yes | yes | yes |
