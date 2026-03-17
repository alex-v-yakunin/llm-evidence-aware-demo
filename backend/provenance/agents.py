"""Agent registry for the provenance model.

Defines all known agents, trust notes for dissolved/inactive authorities,
the committee-ID-to-agent mapping, and a per-document author mapping.

The trust note for ``finance-committee`` is the demo-critical piece:
ADR-003 was approved by COM-FIN before it was dissolved, which means any
claim supported by ADR-003 inherits this uncertainty.
"""

from __future__ import annotations

from models.provenance import AgentRef

# ---------------------------------------------------------------------------
# Agent catalogue
# ---------------------------------------------------------------------------

AGENTS: dict[str, AgentRef] = {
    # Automated pipeline agents
    "ingestion-pipeline-v1": AgentRef(
        agent_id="ingestion-pipeline-v1",
        agent_type="automated",
        description="Phase 3 ingestion pipeline — run-001",
    ),
    # Human authors
    "adr-author-plat": AgentRef(
        agent_id="adr-author-plat",
        agent_type="human",
        description="Platform Engineering team — ADR author",
    ),
    "adr-author-pay": AgentRef(
        agent_id="adr-author-pay",
        agent_type="human",
        description="Payments team — ADR author",
    ),
    "adr-author-stream": AgentRef(
        agent_id="adr-author-stream",
        agent_type="human",
        description="Streaming team — ADR author",
    ),
    "adr-author-data": AgentRef(
        agent_id="adr-author-data",
        agent_type="human",
        description="Data team — ADR author",
    ),
    "adr-author-sec": AgentRef(
        agent_id="adr-author-sec",
        agent_type="human",
        description="Security team — ADR author",
    ),
    "incident-response-team": AgentRef(
        agent_id="incident-response-team",
        agent_type="human",
        description="On-call incident response team",
    ),
    "policy-author-plat": AgentRef(
        agent_id="policy-author-plat",
        agent_type="human",
        description="Platform Engineering — policy author",
    ),
    "policy-author-sec": AgentRef(
        agent_id="policy-author-sec",
        agent_type="human",
        description="Security team — policy author",
    ),
    "policy-author-stream": AgentRef(
        agent_id="policy-author-stream",
        agent_type="human",
        description="Streaming team — policy author",
    ),
    "policy-author-pay": AgentRef(
        agent_id="policy-author-pay",
        agent_type="human",
        description="Payments team — policy author",
    ),
    # Committees
    "security-committee": AgentRef(
        agent_id="security-committee",
        agent_type="committee",
        description="COM-SEC — Security Committee (active)",
    ),
    "finance-committee": AgentRef(
        agent_id="finance-committee",
        agent_type="committee",
        description="COM-FIN — Finance Committee (dissolved 2023-06-01)",
    ),
    "architecture-review-board": AgentRef(
        agent_id="architecture-review-board",
        agent_type="committee",
        description="COM-ARCH — Architecture Review Board (active)",
    ),
}

# ---------------------------------------------------------------------------
# Trust notes for agents whose authority is no longer current
# ---------------------------------------------------------------------------

# Keyed by agent_id. A non-null trust note appears on every ProvenanceRecord
# where this agent is the approving_agent.
TRUST_NOTES: dict[str, str] = {
    "finance-committee": (
        "Approving authority (Finance Committee / COM-FIN) was dissolved on 2023-06-01. "
        "This decision predates the dissolution. Historical decision authority unclear."
    ),
}

# ---------------------------------------------------------------------------
# Committee YAML value → agent_id mapping
# ---------------------------------------------------------------------------

# The `approved_by` field in ADR YAML files uses committee event IDs.
# This map resolves them to agent registry IDs.
APPROVED_BY_MAP: dict[str, str] = {
    "COM-FIN": "finance-committee",
    "COM-SEC": "security-committee",
    "COM-ARCH": "architecture-review-board",
    # COM-001 acted as the approval body for ADR-007 (emergency review)
    "COM-001": "architecture-review-board",
    # COM-002 and COM-003 are meeting notes, not approval bodies
    "COM-002": "security-committee",
    "COM-003": "architecture-review-board",
}

# ---------------------------------------------------------------------------
# Per-document author mapping
# ---------------------------------------------------------------------------

# Maps every document ID to the agent_id of its human/automated producer.
# Sources:
#   ADR owner inferred from system ownership and team names in world model
#   System cards: from owner field (TEAM-XXX → agent_id)
#   Incidents: incident-response-team
#   Policies: team-specific policy author
#   Committee notes: self-produced by the committee

DOC_AUTHOR_MAP: dict[str, str] = {
    # ADRs
    "ADR-001": "adr-author-plat",    # JWT auth — Platform Engineering
    "ADR-002": "adr-author-plat",    # API versioning — Platform Engineering
    "ADR-003": "adr-author-pay",     # Sync payment — Payments team (demo-critical)
    "ADR-004": "adr-author-data",    # Data retention — Data team
    "ADR-005": "adr-author-data",    # Active user tracking — Data team
    "ADR-006": "adr-author-plat",    # Notifications — Platform Engineering
    "ADR-007": "adr-author-pay",     # Async payment — Payments team
    "ADR-008": "adr-author-data",    # Recommendations — Data team
    "ADR-009": "adr-author-sec",     # Gateway hardening — Security team
    "ADR-010": "adr-author-plat",    # DB sharding — Platform Engineering
    "ADR-011": "adr-author-stream",  # CDN autoscaling — Streaming team
    "ADR-012": "adr-author-data",    # Search index — Data team
    # System cards — authors match service owner team
    "SYS-001": "adr-author-plat",    # AuthService — Platform Engineering
    "SYS-002": "adr-author-data",    # UserService — Data team
    "SYS-003": "adr-author-plat",    # Mobile Gateway — Platform Engineering
    "SYS-004": "adr-author-plat",    # Web Gateway — Platform Engineering
    "SYS-005": "adr-author-pay",     # PaymentService — Payments team
    "SYS-006": "adr-author-pay",     # LedgerService — Payments team
    "SYS-007": "adr-author-stream",  # CDNService — Streaming team
    "SYS-008": "adr-author-plat",    # NotificationService — Platform Engineering
    "SYS-009": "adr-author-stream",  # StreamingOrchestrator — Streaming team
    # Incidents
    "INC-001": "incident-response-team",
    "INC-002": "incident-response-team",
    "INC-003": "incident-response-team",
    "INC-004": "incident-response-team",
    "INC-005": "incident-response-team",
    # Policies
    "POL-001": "policy-author-sec",    # Security standards — Security team
    "POL-002": "policy-author-plat",   # Data privacy — Platform Engineering
    "POL-003": "policy-author-stream", # Streaming SLA — Streaming team
    "POL-004": "policy-author-pay",    # PCI-DSS — Payments team
    # Committee notes — self-produced by the committee or secretariat
    "COM-001": "architecture-review-board",
    "COM-002": "security-committee",
    "COM-003": "architecture-review-board",
}


def get_agent(agent_id: str) -> AgentRef:
    """Return an AgentRef from the registry.

    Raises ``KeyError`` if the agent_id is not registered.
    """
    return AGENTS[agent_id]


def get_trust_note(agent_id: str) -> str | None:
    """Return the trust note for an agent, or None if the agent is fully active."""
    return TRUST_NOTES.get(agent_id)
