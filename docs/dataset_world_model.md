# Dataset World Model

**Status:** Complete — Phase 1 (IDs and structure defined; document text created in Phase 2)

This document defines the synthetic world for the StreamCore demo dataset. It serves as the
authoritative specification for Phase 2 (document authoring). Every document, system, team,
incident, and relation must be consistent with this world model.

---

## The StreamCore Platform

StreamCore is a fictional B2C subscription streaming platform delivering video and audio content
to paying subscribers across web, mobile, and smart TV clients.

**Business model:** Monthly and annual subscription tiers. Revenue depends on paying active
subscriber retention and content delivery uptime.

**Timeline:** The corpus covers 2021–2024. The platform launched in 2021, scaled through 2022,
experienced a payment incident in 2022, a JWT-related incident in 2023, and a CDN capacity
crisis in 2023.

---

## Teams and Actors

These are the human agents referenced in ADRs, provenance records, and committee notes.

| Actor ID | Name | Role | Active period | Notes |
|----------|------|------|---------------|-------|
| `TEAM-PLAT` | Platform Engineering | Core infrastructure | 2021–present | Owns AuthService, CDNService, API Gateways |
| `TEAM-DATA` | Data Team | Analytics, user metrics | 2021–present | Owns UserService, metric definitions |
| `TEAM-PAY` | Payments Team | Payment processing | 2021–present | Owns PaymentService, LedgerService |
| `TEAM-SEC` | Security Team | Security standards | 2022–present | Authors POL-001, approves security ADRs |
| `TEAM-STREAM` | Streaming Team | CDN, content delivery | 2022–present | Owns CDNService, StreamingOrchestrator |
| `COM-SEC` | Security Committee | ADR approval | 2022–present | Approves security-related ADRs |
| `COM-FIN` | Finance Committee | ADR approval | 2021–2023-06-01 | **Dissolved June 2023**. Approved ADR-003. |
| `COM-ARCH` | Architecture Review Board | ADR approval | 2023–present | Replaced Finance Committee for technical decisions |

---

## Systems and Components

These are the technical systems referenced in system cards and ADRs.

| System ID | Name | Role | Owner | Domain | Key dependencies |
|-----------|------|------|-------|--------|-----------------|
| `SYS-001` | AuthService | Handles authentication, issues and validates JWT tokens | TEAM-PLAT | auth | SYS-003, SYS-004 |
| `SYS-002` | UserService | Manages user accounts, registration, user lifecycle | TEAM-DATA | users | SYS-001 |
| `SYS-003` | Mobile API Gateway | API gateway for mobile clients; enforces JWT validation | TEAM-PLAT | auth, api | SYS-001 |
| `SYS-004` | Web API Gateway | API gateway for web clients; enforces JWT validation | TEAM-PLAT | auth, api | SYS-001 |
| `SYS-005` | PaymentService | Processes subscription payments; queues payment jobs | TEAM-PAY | payments | SYS-006 |
| `SYS-006` | LedgerService | Records payment transactions; idempotency validation | TEAM-PAY | payments | SYS-005 |
| `SYS-007` | CDNService | Content delivery; autoscales based on subscriber load | TEAM-STREAM | cdn | SYS-009 |
| `SYS-008` | NotificationService | Sends transactional emails and push notifications | TEAM-PLAT | notifications | SYS-005 |
| `SYS-009` | StreamingOrchestrator | Manages streaming sessions; depends on CDN for delivery | TEAM-STREAM | streaming | SYS-007 |

---

## Document Registry

### Architecture Decision Records (ADRs)

| ADR ID | Title | Status | Date | Supersedes | Approved by | Demo role |
|--------|-------|--------|------|-----------|-------------|-----------|
| `ADR-001` | Use JWT for Platform Authentication | accepted | 2022-03-15 | — | COM-SEC | vector_hit (Q1 primary) |
| `ADR-002` | API Versioning Strategy | accepted | 2022-01-10 | — | COM-ARCH | neutral |
| `ADR-003` | Synchronous Payment API Integration | superseded | 2021-09-20 | — | COM-FIN | missed_relevant (Q2), provenance_focus |
| `ADR-004` | Data Retention Policy for User Events | accepted | 2022-06-01 | — | COM-ARCH | neutral |
| `ADR-005` | User Account Management and Active User Tracking | accepted | 2022-04-10 | — | COM-ARCH | semantic_focus (Q3 false positive) |
| `ADR-006` | Mobile Push Notification Architecture | accepted | 2022-08-15 | — | COM-ARCH | neutral |
| `ADR-007` | Async Payment Processing with Idempotency | accepted | 2023-02-01 | ADR-003 | COM-ARCH | vector_hit (Q2 primary), lineage_focus |
| `ADR-008` | Content Recommendation Engine Selection | accepted | 2023-05-01 | — | COM-ARCH | neutral |
| `ADR-009` | API Gateway Security Hardening | accepted | 2023-01-20 | — | COM-SEC | graph_recovered (Q1 partial) |
| `ADR-010` | Database Sharding for User Profiles | accepted | 2023-07-01 | — | COM-ARCH | neutral |
| `ADR-011` | CDN Autoscaling Based on Paying Subscriber Concurrency | accepted | 2023-11-01 | — | COM-ARCH | semantic_focus (Q3 correct), hybrid_evidence |
| `ADR-012` | Search Index Architecture | accepted | 2024-01-15 | — | COM-ARCH | neutral |

### System / Component Cards

| SYS ID | Title | Demo role |
|--------|-------|-----------|
| `SYS-001` | AuthService | vector_hit (Q1) |
| `SYS-002` | UserService | semantic_focus (Q3 false positive neighbor) |
| `SYS-003` | Mobile API Gateway | graph_recovered (Q1) |
| `SYS-004` | Web API Gateway | graph_recovered (Q1) |
| `SYS-005` | PaymentService | vector_hit (Q2) |
| `SYS-006` | LedgerService | graph_recovered (Q2) |
| `SYS-007` | CDNService | hybrid_evidence (Q3) |
| `SYS-008` | NotificationService | neutral (Q2 graph noise) |
| `SYS-009` | StreamingOrchestrator | hybrid_evidence (Q3) |

### Incident / Risk Notes

| INC ID | Title | Date | Related ADR | Demo role |
|--------|-------|------|-------------|-----------|
| `INC-001` | JWT Token Invalidation Cascade | 2023-06-15 | ADR-001 | missed_relevant (Q1 primary) |
| `INC-002` | Payment Processing Failures: Duplicate Charges and Timeouts | 2022-11-03 | ADR-007 | lineage_focus (Q2) |
| `INC-003` | UserService Database Deadlocks Under Load | 2022-09-10 | ADR-010 | neutral |
| `INC-004` | Peak Load Event: CDN Capacity Exhaustion | 2023-08-20 | ADR-011 | lineage_focus (Q3) |
| `INC-005` | API Gateway Timeout Storm During Auth Outage | 2023-06-16 | ADR-001, ADR-009 | neutral (Q1 minor) |

### Policy / Standard Notes

| POL ID | Title | Scope | Related ADRs | Demo role |
|--------|-------|-------|-------------|-----------|
| `POL-001` | Platform Security Standards | Auth, API, data at rest | ADR-001, ADR-009 | graph_recovered (Q1 partial) |
| `POL-002` | Data Privacy and Retention Policy | User data | ADR-004 | neutral |
| `POL-003` | Streaming SLA and Uptime Requirements | CDN, streaming | ADR-011 | graph_recovered (Q3) |
| `POL-004` | Payment Compliance and PCI-DSS Scope | Payments | ADR-007 | neutral (Q2 minor) |

### Committee / Change Notes

| COM ID | Title | Date | Participants | Demo role |
|--------|-------|------|-------------|-----------|
| `COM-001` | Emergency Payment Architecture Review | 2023-01-10 | TEAM-PAY, TEAM-PLAT, COM-ARCH | lineage_focus (Q2) |
| `COM-002` | Security Architecture Quarterly Review Q1 2022 | 2022-03-10 | TEAM-SEC, COM-SEC | neutral |
| `COM-003` | CDN Capacity Planning Review — Q4 2023 | 2023-10-15 | TEAM-STREAM, COM-ARCH | lineage_focus (Q3) |

---

## Relation Map

These are the structural relations between documents. They form the edges of the knowledge graph.

| Source | Relation | Target | Demo role |
|--------|---------|--------|-----------|
| `ADR-001` | `affects` | `SYS-001` | Q1 structural |
| `ADR-001` | `affects` | `SYS-003` | Q1 structural |
| `ADR-001` | `affects` | `SYS-004` | Q1 structural |
| `ADR-001` | `mentions` | `INC-001` | **Q1 recovery edge** — graph finds missed item |
| `ADR-001` | `justified_by` | `POL-001` | Q1 graph neighbor |
| `ADR-001` | `related_to` | `ADR-009` | Q1 graph neighbor |
| `ADR-003` | `affects` | `SYS-005` | Q2 structural |
| `ADR-003` | `approved_by` | `COM-FIN` | Provenance relation (Q2) |
| `ADR-007` | `supersedes` | `ADR-003` | **Q2 recovery edge** — graph finds superseded ADR |
| `ADR-007` | `affects` | `SYS-005` | Q2 structural |
| `ADR-007` | `justified_by` | `INC-002` | Q2 lineage |
| `ADR-007` | `approved_by` | `COM-001` | Q2 lineage |
| `ADR-009` | `affects` | `SYS-003` | Q1 graph neighbor |
| `ADR-009` | `affects` | `SYS-004` | Q1 graph neighbor |
| `ADR-011` | `affects` | `SYS-007` | Q3 structural |
| `ADR-011` | `justified_by` | `INC-004` | Q3 lineage |
| `ADR-011` | `related_to` | `POL-003` | Q3 graph neighbor |
| `ADR-005` | `affects` | `SYS-002` | Q3 false positive structural |
| `COM-001` | `references` | `INC-002` | Q2 lineage |
| `COM-001` | `produced` | `ADR-007` | Q2 lineage |
| `COM-003` | `produced` | `ADR-011` | Q3 lineage |
| `INC-001` | `related_to` | `ADR-001` | Q1 |
| `INC-002` | `related_to` | `ADR-007` | Q2 lineage |
| `INC-004` | `related_to` | `ADR-011` | Q3 lineage |
| `POL-001` | `constrains` | `ADR-001` | Q1 graph neighbor |
| `POL-003` | `constrains` | `ADR-011` | Q3 graph neighbor |
| `SYS-005` | `depends_on` | `SYS-006` | Q2 structural |
| `SYS-007` | `depends_on` | `SYS-009` | Q3 structural |
| `SYS-001` | `depends_on` | `SYS-003` | Q1 structural |
| `SYS-001` | `depends_on` | `SYS-004` | Q1 structural |

---

## Controlled Vocabulary Constraints

These constraints must be enforced when authoring document text in Phase 2.
Violating them breaks the demo failure cases.

### INC-001 (JWT Token Invalidation Cascade)
- MUST use: "revocation", "stateless token", "invalidation cascade", "token registry", "distributed session"
- MUST NOT use: "JWT authentication", "JWT token", "JWT-based"
- Purpose: ensures vector-only retrieval for Q1 misses this document

### ADR-003 (Synchronous Payment API Integration — superseded)
- MUST use: "prior approach", "legacy design", "point-to-point integration", "synchronous API calls", "direct third-party integration"
- MUST NOT use: "deprecated", "replaced", "superseded" (those words belong in ADR-007's reference to ADR-003)
- Purpose: ensures "why was the original approach replaced" does not find this document via vector

### ADR-005 (User Account Management and Active User Tracking)
- MUST use: "active users", "registered users", "monthly active users", "user activation rate" — at least 8 occurrences total
- MUST NOT use: "paying subscribers", "paying active subscribers", "subscriber concurrency"
- Purpose: creates the false positive that ranks above ADR-011 in vector-only Q3

### ADR-011 (CDN Autoscaling Based on Paying Subscriber Concurrency)
- MUST use: "paying active subscribers", "paying subscriber concurrency", "subscriber tier", "paying user"
- MUST NOT use: "active users", "monthly active users", "registered users"
- Purpose: ensures it is NOT the top vector hit for Q3 without semantic interpretation

---

## Metric Definitions (for semantic model, Phase 6)

These definitions will be formalized as canonical semantic objects in Phase 6.

| Term | Canonical metric ID | Definition | Exclude |
|------|--------------------|-----------|----|
| paying active subscribers | `paying_active_subscribers` | Users with an active paid subscription who have streamed content in the last 30 days | registered_users, monthly_active_users |
| registered users | `registered_users` | All users who have created an account, regardless of subscription status | paying_active_subscribers |
| monthly active users | `monthly_active_users` | All users who have logged in within the last 30 days, regardless of subscription | paying_active_subscribers |
| active users | `registered_users` or `monthly_active_users` | **Ambiguous** — must be resolved by context; default to monthly_active_users if unresolved | — |
| subscribers | `paying_active_subscribers` | When used in infrastructure/capacity context; ambiguous in user management context | — |

---

## Provenance Actors (for Phase 4)

| Agent ID | Agent type | Description |
|----------|-----------|-------------|
| `ingestion-pipeline-v1` | automated | Phase 3 ingestion pipeline, run-001 |
| `ingestion-pipeline-v2` | automated | Phase 3 ingestion pipeline, run-002 (if rerun) |
| `adr-author-plat` | human | Platform Engineering team ADR author |
| `adr-author-pay` | human | Payments team ADR author |
| `adr-author-stream` | human | Streaming team ADR author |
| `incident-response-team` | human | On-call team that authored incident notes |
| `security-committee` | committee | COM-SEC — approves security ADRs |
| `finance-committee` | committee | COM-FIN — dissolved 2023-06-01 |
| `architecture-review-board` | committee | COM-ARCH — approves non-security ADRs |
