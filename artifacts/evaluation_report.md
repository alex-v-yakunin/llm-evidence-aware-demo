# Phase 17 — Evaluation Report

Computed from 12 golden query responses in `data/snapshots/query_responses/`.
Modes: Vector | Graph | Hybrid | Hybrid+Semantic

---

## Evidence Recall

_fraction of expected docs retrieved_

| Query | Vector | Graph | Hybrid | Hybrid+Sem |
|-------|--------|-------|--------|-----------|
| Q1 | 50% | 100% | 75% | 75% |
| Q2 | 50% | 100% | 75% | 75% |
| Q3 | 67% | 100% | 67% | 67% |

## Context Precision

_fraction of retrieved docs that are relevant_

| Query | Vector | Graph | Hybrid | Hybrid+Sem |
|-------|--------|-------|--------|-----------|
| Q1 | 40% | 33% | 60% | 60% |
| Q2 | 67% | 40% | 60% | 60% |
| Q3 | 50% | 21% | 40% | 40% |

## Claim Support Coverage

_fraction of claims with any support_

| Query | Vector | Graph | Hybrid | Hybrid+Sem |
|-------|--------|-------|--------|-----------|
| Q1 | 67% | 100% | 100% | 100% |
| Q2 | 67% | 100% | 100% | 100% |
| Q3 | 100% | 100% | 100% | 100% |

## Strong Support Coverage

_fraction of claims with strong_support_

| Query | Vector | Graph | Hybrid | Hybrid+Sem |
|-------|--------|-------|--------|-----------|
| Q1 | 33% | 100% | 67% | 67% |
| Q2 | 67% | 100% | 67% | 67% |
| Q3 | 67% | 67% | 67% | 67% |

## Provenance Coverage

_fraction of context docs with provenance_

| Query | Vector | Graph | Hybrid | Hybrid+Sem |
|-------|--------|-------|--------|-----------|
| Q1 | 100% | 92% | 100% | 100% |
| Q2 | 100% | 90% | 100% | 100% |
| Q3 | 100% | 93% | 100% | 100% |

## Trace Span Count

_number of pipeline spans instrumented_

| Query | Vector | Graph | Hybrid | Hybrid+Sem |
|-------|--------|-------|--------|-----------|
| Q1 | 2 | 2 | 4 | 5 |
| Q2 | 2 | 2 | 4 | 5 |
| Q3 | 2 | 2 | 4 | 5 |

---

## Key Demo Flags

### Q1 — JWT Authentication

| Flag | Vector | Graph | Hybrid | Hybrid+Sem |
|------|--------|-------|--------|-----------|
| `INC-001_in_context` | False | True | True | True |
| `ADR-001_in_context` | True | True | True | True |
| `CLAIM-Q1-02_support` | unsupported | strong_support | strong_support | strong_support |

### Q2 — Payment Processing

| Flag | Vector | Graph | Hybrid | Hybrid+Sem |
|------|--------|-------|--------|-----------|
| `ADR-003_in_context` | True | True | True | True |
| `ADR-007_in_context` | True | True | True | True |
| `CLAIM-Q2-01_support` | strong_support | strong_support | strong_support | strong_support |

### Q3 — CDN Autoscaling

| Flag | Vector | Graph | Hybrid | Hybrid+Sem |
|------|--------|-------|--------|-----------|
| `ADR-011_in_context` | True | True | True | True |
| `ADR-005_in_context` | False | True | False | False |
| `ADR-005_excluded_by_semantic` | False | False | False | True |
| `CLAIM-Q3-01_support` | strong_support | partial_support | strong_support | strong_support |

---

## Selected Context Docs Per Mode

### Q1

Expected evidence docs: `ADR-001, INC-001, POL-001, SYS-001`

| Mode | Selected Docs |
|------|--------------|
| Vector | `ADR-001, COM-002, SYS-001, SYS-003, SYS-004` |
| Graph | `ADR-001, ADR-002, ADR-009, COM-002, COM-SEC, INC-001, INC-005, POL-001, SYS-001, SYS-002, SYS-003, SYS-004` |
| Hybrid | `ADR-001, ADR-002, INC-001, SYS-001, SYS-002` |
| Hybrid+Sem | `ADR-001, ADR-002, INC-001, SYS-001, SYS-002` |

### Q2

Expected evidence docs: `ADR-003, ADR-007, COM-001, INC-002`

| Mode | Selected Docs |
|------|--------------|
| Vector | `ADR-003, ADR-007, SYS-005` |
| Graph | `ADR-003, ADR-006, ADR-007, COM-001, COM-FIN, INC-002, POL-004, SYS-005, SYS-006, SYS-008` |
| Hybrid | `ADR-003, ADR-006, ADR-007, INC-002, SYS-008` |
| Hybrid+Sem | `ADR-003, ADR-006, ADR-007, INC-002, SYS-008` |

### Q3

Expected evidence docs: `ADR-011, INC-004, POL-003`

| Mode | Selected Docs |
|------|--------------|
| Vector | `ADR-011, COM-003, POL-003, SYS-007` |
| Graph | `ADR-002, ADR-004, ADR-005, ADR-006, ADR-008, ADR-010, ADR-011, ADR-012, COM-003, COM-ARCH, INC-004, POL-003, SYS-007, SYS-009` |
| Hybrid | `ADR-006, ADR-011, INC-004, SYS-007, SYS-009` |
| Hybrid+Sem | `ADR-006, ADR-011, INC-004, SYS-007, SYS-009` |
