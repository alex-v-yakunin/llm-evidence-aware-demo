"""Semantic concept registry — all canonical concepts, aliases, and warning rules.

The registry is the single authoritative source of:
  - Which raw query terms map to which canonical concept IDs
  - Which concepts trigger semantic warnings (amber badges)
  - Which documents should be excluded when a concept fires

The vocabulary is derived directly from the controlled vocabulary constraints
defined in docs/dataset_world_model.md and the demo query specifications in
docs/demo_queries.md.

Concepts are grouped by demo query for readability:
  Q1 — JWT / authentication risk
  Q2 — Superseded payment decision
  Q3 — CDN scaling / paying subscriber load
"""

from __future__ import annotations

from models.semantic import CanonicalConcept

# ---------------------------------------------------------------------------
# Q1 — JWT / authentication risk concepts
# ---------------------------------------------------------------------------

_Q1_CONCEPTS: list[CanonicalConcept] = [
    CanonicalConcept(
        concept_id="StatelessAuthToken",
        concept_type="component",
        description=(
            "A cryptographically signed token issued at login that encodes user identity "
            "without requiring server-side session storage. In this corpus: JWT, bearer token, "
            "stateless token, access token."
        ),
        aliases=["jwt", "bearer token", "stateless token", "access token"],
        excludes=[],
        excluded_doc_ids=[],
    ),
    CanonicalConcept(
        concept_id="AuthenticationMechanism",
        concept_type="process",
        description=(
            "The protocol or method by which a user's identity is verified before granting "
            "access to protected resources."
        ),
        aliases=["authentication", "auth mechanism", "auth"],
        excludes=[],
        excluded_doc_ids=[],
    ),
    CanonicalConcept(
        concept_id="OperationalRisk",
        concept_type="risk",
        description=(
            "A risk arising from the design or operation of a technical system component "
            "that may result in service degradation or security incidents."
        ),
        aliases=["risks", "risk", "known risks", "known risk", "operational risk"],
        excludes=[],
        excluded_doc_ids=[],
    ),
]

# ---------------------------------------------------------------------------
# Q2 — Superseded payment decision concepts
# ---------------------------------------------------------------------------

_Q2_CONCEPTS: list[CanonicalConcept] = [
    CanonicalConcept(
        concept_id="SupersededDecision",
        concept_type="relation_type",
        description=(
            "An architectural decision that has been formally replaced by a newer decision. "
            "In this corpus: 'prior approach', 'legacy design', 'original approach'. "
            "ADR-003 is the canonical example."
        ),
        aliases=["original approach", "prior approach", "legacy design", "original design"],
        excludes=["ActiveDecision"],
        excluded_doc_ids=[],
    ),
    CanonicalConcept(
        concept_id="supersedes_relation",
        concept_type="relation_type",
        description=(
            "The formal relationship between an active decision and the decision it replaced. "
            "In this corpus: 'replaced', 'deprecated', 'superseded'. "
            "ADR-007 supersedes ADR-003."
        ),
        # SC-S1: "replaced" must map to this concept
        aliases=["replaced", "deprecated", "superseded", "replacement", "superseding"],
        excludes=[],
        excluded_doc_ids=[],
    ),
    CanonicalConcept(
        concept_id="ActiveDecision",
        concept_type="process",
        description=(
            "An architectural decision that is currently in force and has not been superseded. "
            "In this corpus: 'newer design', 'current design', 'new design'."
        ),
        aliases=["newer design", "current design", "new design", "current approach"],
        excludes=["SupersededDecision"],
        excluded_doc_ids=[],
    ),
    CanonicalConcept(
        concept_id="PaymentProcessing",
        concept_type="process",
        description=(
            "The end-to-end flow by which a customer's payment is authorised, captured, "
            "and settled. Covers both synchronous and asynchronous designs."
        ),
        aliases=["payment processing", "payment", "payments", "payment approach"],
        excludes=[],
        excluded_doc_ids=[],
    ),
    CanonicalConcept(
        concept_id="JustificationEvidence",
        concept_type="process",
        description=(
            "The documented rationale or incident evidence that motivated an architectural "
            "decision. In this corpus: 'justified', 'what justified', 'justification'."
        ),
        aliases=["justified", "what justified", "justification", "justify"],
        excludes=[],
        excluded_doc_ids=[],
    ),
]

# ---------------------------------------------------------------------------
# Q3 — CDN scaling / paying subscriber load concepts
# ---------------------------------------------------------------------------

_Q3_CONCEPTS: list[CanonicalConcept] = [
    CanonicalConcept(
        concept_id="CDNService",
        concept_type="component",
        description=(
            "The Content Delivery Network layer responsible for streaming video content "
            "to end users. In this corpus: 'content delivery infrastructure', 'CDN', "
            "'content delivery network', 'CDN service'."
        ),
        aliases=[
            "content delivery infrastructure",
            "cdn",
            "content delivery network",
            "content delivery",
            "cdn service",
            "cdn layer",
        ],
        excludes=[],
        excluded_doc_ids=[],
    ),
    CanonicalConcept(
        concept_id="paying_active_subscribers",
        concept_type="metric",
        description=(
            "Users with an active paid subscription who have streamed content in the last "
            "30 days. This is the capacity-planning metric for the CDN autoscaling policy "
            "in ADR-011. EXCLUDES: registered_users, monthly_active_users (ADR-005)."
        ),
        # SC-S3: "active subscribers" must map to this concept
        aliases=[
            "active subscribers",
            "subscriber load",
            "paying subscriber",
            "paying subscribers",
            "paying users",
            "paying active",
            "subscriber concurrency",
            "peak subscriber",
            "subscriber tier",
        ],
        excludes=["registered_users", "monthly_active_users"],
        # SC-S6: ADR-005 must be excluded when this concept fires
        excluded_doc_ids=["ADR-005"],
    ),
    CanonicalConcept(
        concept_id="PeakConcurrencyEvent",
        concept_type="risk",
        description=(
            "A time period of abnormally high simultaneous user demand, such as a major "
            "live event or new content release. Triggers CDN autoscaling rules."
        ),
        aliases=[
            "peak load",
            "peak subscriber load",
            "peak concurrency",
            "peak demand",
            "peak traffic",
            "peak",
        ],
        excludes=[],
        excluded_doc_ids=[],
    ),
    CanonicalConcept(
        concept_id="AutoscalingPolicy",
        concept_type="process",
        description=(
            "A rule or mechanism that automatically adjusts infrastructure capacity in "
            "response to load metrics. CDN autoscaling is defined in ADR-011."
        ),
        aliases=["scale", "autoscaling", "autoscale", "scales", "scaling policy", "scaling"],
        excludes=[],
        excluded_doc_ids=[],
    ),
]

# ---------------------------------------------------------------------------
# Master registry
# ---------------------------------------------------------------------------

# Ordered list of all concepts across all three demo queries
ALL_CONCEPTS: list[CanonicalConcept] = _Q1_CONCEPTS + _Q2_CONCEPTS + _Q3_CONCEPTS

# Dict keyed by concept_id for O(1) lookup
CONCEPT_REGISTRY: dict[str, CanonicalConcept] = {c.concept_id: c for c in ALL_CONCEPTS}

# ---------------------------------------------------------------------------
# Warning rules
# ---------------------------------------------------------------------------

# Keyed by concept_id. A warning is added to semantic_warnings whenever the
# corresponding concept fires during query interpretation.
# SC-S2 requires supersedes_relation warning; SC-S4 requires paying_active_subscribers warning.
WARNING_RULES: dict[str, str] = {
    "supersedes_relation": (
        "Warning: 'deprecated' and 'superseded' are used interchangeably in this corpus. "
        "Canonical form: supersedes_relation."
    ),
    "paying_active_subscribers": (
        "Warning: 'active subscribers' resolved to paying_active_subscribers. "
        "This excludes registered_users and monthly_active_users. "
        "ADR-005 (active user tracking) has been down-weighted."
    ),
}

# ---------------------------------------------------------------------------
# Public helpers
# ---------------------------------------------------------------------------


def get_all_concepts() -> list[CanonicalConcept]:
    """Return the full ordered concept list for serialization."""
    return ALL_CONCEPTS


def get_concept(concept_id: str) -> CanonicalConcept:
    """Return a concept by ID. Raises KeyError if not found."""
    return CONCEPT_REGISTRY[concept_id]
