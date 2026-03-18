"""Evidence claim registry — static definitions of all 9 demo claims.

The registry is the authoritative source for claim text, the evidence documents
required for each support level, and any documents whose presence contaminates
a claim's context (flipping strong_support → partial_support).

Design mirrors semantic/concepts.py: fully deterministic, no LLM inference.

## Claim definitions by query

### Q1 — JWT Authentication Risk
  CLAIM-Q1-01  Services affected by JWT decision (always strong — ADR-001 always retrieved)
  CLAIM-Q1-02  Invalidation-cascade risk exposed by INC-001 (missing in vector mode)
  CLAIM-Q1-03  POL-001 requires 24h expiry (partial in vector, strong in hybrid)

### Q2 — Payment Processing Superseded Decision
  CLAIM-Q2-01  Original approach: sync calls, no circuit breaker (ADR-003 missing in vector)
  CLAIM-Q2-02  Replacement triggered by INC-002 failures (partial in vector; full needs COM-001)
  CLAIM-Q2-03  New design: async queue with idempotency keys (ADR-007 always retrieved)

### Q3 — CDN Autoscaling and Peak Load
  CLAIM-Q3-01  Scaling metric is paying_active_subscribers, NOT registered users
               (contaminated in hybrid without semantic; strong only when ADR-005 absent)
  CLAIM-Q3-02  Peak = 3× 30-day rolling avg paying subscriber concurrency (INC-004 needed)
  CLAIM-Q3-03  SLA: 99.9% streaming uptime during peak, per POL-003
"""

from __future__ import annotations

from dataclasses import dataclass, field


@dataclass(frozen=True)
class ClaimDefinition:
    """Specification for a single demo claim.

    Fields
    ------
    claim_id          : Stable ID (e.g. "CLAIM-Q1-02")
    query_id          : Parent query ("Q1" | "Q2" | "Q3")
    claim_text        : Human-readable claim shown in the Evidence panel
    strong_doc_ids    : ALL must be in selected_context → strong_support
    partial_doc_ids   : ANY present (when strong not met) → partial_support
    contaminant_doc_ids: If any are in context alongside strong_doc_ids, demote
                         strong → partial (demo: ADR-005 pollutes Q3 metric)
    relation_evidence_types: Graph relation types to include as relation evidence
                              for SC-E6 (e.g. ["supersedes"])
    unsupported_reason: Explanation shown when support_strength == "unsupported"
    """

    claim_id: str
    query_id: str
    claim_text: str
    strong_doc_ids: tuple[str, ...] = field(default_factory=tuple)
    partial_doc_ids: tuple[str, ...] = field(default_factory=tuple)
    contaminant_doc_ids: tuple[str, ...] = field(default_factory=tuple)
    relation_evidence_types: tuple[str, ...] = field(default_factory=tuple)
    unsupported_reason: str = ""


# ---------------------------------------------------------------------------
# Q1 — JWT Authentication Risk
# ---------------------------------------------------------------------------

CLAIM_Q1_01 = ClaimDefinition(
    claim_id="CLAIM-Q1-01",
    query_id="Q1",
    claim_text=(
        "The AuthService, Mobile API Gateway, and Web API Gateway are directly "
        "affected by the JWT authentication decision."
    ),
    strong_doc_ids=("ADR-001", "SYS-001"),
    partial_doc_ids=("ADR-001",),
    contaminant_doc_ids=(),
    relation_evidence_types=("affects",),
    unsupported_reason="",
)

CLAIM_Q1_02 = ClaimDefinition(
    claim_id="CLAIM-Q1-02",
    query_id="Q1",
    claim_text=(
        "A known operational risk exists: JWT tokens cannot be individually invalidated "
        "before expiry in distributed sessions. This risk was exposed by incident INC-001 "
        "(JWT Token Invalidation Cascade)."
    ),
    strong_doc_ids=("INC-001",),
    partial_doc_ids=(),
    contaminant_doc_ids=(),
    relation_evidence_types=("mentions",),
    unsupported_reason=(
        "INC-001 (JWT Token Invalidation Cascade) was not retrieved. "
        "Its vocabulary — 'revocation registry', 'stateless token', 'invalidation cascade' — "
        "does not overlap with 'JWT' in this retrieval mode."
    ),
)

CLAIM_Q1_03 = ClaimDefinition(
    claim_id="CLAIM-Q1-03",
    query_id="Q1",
    claim_text=(
        "The platform security policy (POL-001) requires JWT tokens to expire "
        "within 24 hours of issuance."
    ),
    strong_doc_ids=("ADR-001", "POL-001"),
    partial_doc_ids=("POL-001",),
    contaminant_doc_ids=(),
    relation_evidence_types=("justified_by",),
    unsupported_reason="POL-001 was not retrieved in this mode.",
)

# ---------------------------------------------------------------------------
# Q2 — Payment Processing: Superseded Decision
# ---------------------------------------------------------------------------

CLAIM_Q2_01 = ClaimDefinition(
    claim_id="CLAIM-Q2-01",
    query_id="Q2",
    claim_text=(
        "The original payment approach used synchronous direct API calls to the "
        "payment provider with no circuit breaker or retry mechanism."
    ),
    strong_doc_ids=("ADR-003",),
    partial_doc_ids=(),
    contaminant_doc_ids=(),
    relation_evidence_types=("supersedes",),
    unsupported_reason=(
        "ADR-003 (Synchronous Payment API Integration) was not retrieved. "
        "Its vocabulary — 'prior approach', 'legacy design', 'point-to-point integration' — "
        "does not match 'original approach replaced' in this retrieval mode."
    ),
)

CLAIM_Q2_02 = ClaimDefinition(
    claim_id="CLAIM-Q2-02",
    query_id="Q2",
    claim_text=(
        "The replacement was triggered by repeated payment failures — specifically "
        "duplicate charges and timeouts documented in INC-002 — which led to an "
        "emergency architecture review (COM-001) that produced the current design."
    ),
    strong_doc_ids=("INC-002", "COM-001"),
    partial_doc_ids=("INC-002",),
    contaminant_doc_ids=(),
    relation_evidence_types=("justified_by", "approved_by"),
    unsupported_reason="Neither INC-002 nor COM-001 was retrieved in this mode.",
)

CLAIM_Q2_03 = ClaimDefinition(
    claim_id="CLAIM-Q2-03",
    query_id="Q2",
    claim_text=(
        "The newer payment design routes transactions through an async message queue "
        "with idempotency keys, eliminating duplicate charge risk."
    ),
    strong_doc_ids=("ADR-007",),
    partial_doc_ids=(),
    contaminant_doc_ids=(),
    relation_evidence_types=(),
    unsupported_reason="ADR-007 was not retrieved in this mode.",
)

# ---------------------------------------------------------------------------
# Q3 — CDN Autoscaling and Peak Load
# ---------------------------------------------------------------------------

CLAIM_Q3_01 = ClaimDefinition(
    claim_id="CLAIM-Q3-01",
    query_id="Q3",
    claim_text=(
        "The CDN autoscales based on paying active subscriber concurrency, "
        "not on total registered user count or monthly active user metrics."
    ),
    strong_doc_ids=("ADR-011",),
    partial_doc_ids=(),
    # ADR-005 in context introduces the wrong metric (registered_users /
    # monthly_active_users) which contaminates this claim even when ADR-011 is present.
    contaminant_doc_ids=("ADR-005",),
    relation_evidence_types=("justified_by",),
    unsupported_reason=(
        "ADR-011 (CDN Autoscaling Based on Paying Subscriber Concurrency) was not "
        "the primary retrieved source. The retrieved context may frame scaling in "
        "terms of registered users (ADR-005) rather than paying subscribers."
    ),
)

CLAIM_Q3_02 = ClaimDefinition(
    claim_id="CLAIM-Q3-02",
    query_id="Q3",
    claim_text=(
        "Peak load is defined as 3× the 30-day rolling average of paying active "
        "subscriber concurrency, based on the capacity model validated during INC-004."
    ),
    strong_doc_ids=("ADR-011", "INC-004"),
    partial_doc_ids=("ADR-011",),
    contaminant_doc_ids=(),
    relation_evidence_types=("related_to",),
    unsupported_reason="ADR-011 and/or INC-004 were not retrieved in this mode.",
)

CLAIM_Q3_03 = ClaimDefinition(
    claim_id="CLAIM-Q3-03",
    query_id="Q3",
    claim_text=(
        "The SLA (POL-003) requires 99.9% streaming uptime during peak subscriber "
        "windows."
    ),
    strong_doc_ids=("ADR-011", "POL-003"),
    partial_doc_ids=("POL-003",),
    contaminant_doc_ids=(),
    relation_evidence_types=(),
    unsupported_reason="POL-003 was not retrieved in this mode.",
)

# ---------------------------------------------------------------------------
# Registry — all 9 claims, ordered by query then claim number
# ---------------------------------------------------------------------------

CLAIM_REGISTRY: list[ClaimDefinition] = [
    CLAIM_Q1_01,
    CLAIM_Q1_02,
    CLAIM_Q1_03,
    CLAIM_Q2_01,
    CLAIM_Q2_02,
    CLAIM_Q2_03,
    CLAIM_Q3_01,
    CLAIM_Q3_02,
    CLAIM_Q3_03,
]

# Lookup: query_id → ordered list of claims
CLAIMS_BY_QUERY: dict[str, list[ClaimDefinition]] = {
    "Q1": [CLAIM_Q1_01, CLAIM_Q1_02, CLAIM_Q1_03],
    "Q2": [CLAIM_Q2_01, CLAIM_Q2_02, CLAIM_Q2_03],
    "Q3": [CLAIM_Q3_01, CLAIM_Q3_02, CLAIM_Q3_03],
}
