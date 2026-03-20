"""Evidence selector — computes claim support and builds evidence bundles.

Entry point: ``select_evidence(query, mode, selected_context) → dict``

The selector is the Phase 10 equivalent of the semantic interpreter: fully
deterministic, registry-driven, and designed to produce visible differences
across retrieval modes for the demo.

## Support computation

Support strength is derived entirely from which documents appear in the
``selected_context`` list returned by the Phase 9 retrieval pipeline:

  strong_support   — ALL strong_doc_ids present AND no contaminants present
  partial_support  — strong_doc_ids partially present, OR contaminants present
                     alongside all strong docs, OR partial_doc_ids present
  unsupported      — none of the claim's evidence docs are in context

The contaminant mechanism is used for CLAIM-Q3-01: ADR-011 in context is
correct evidence, but if ADR-005 is also present (its "active users" metric
conflicts with "paying active subscribers"), the claim is demoted to
partial_support because the context is misleading rather than authoritative.

## Evidence links

``evidence_links`` is a flat list of evidence items that can be joined on
``claim_id`` by the frontend Evidence panel:

  chunk evidence   — text excerpt from a selected_context chunk
  relation evidence — graph edge from selected_context item's ``relations`` list
                     (satisfies SC-E6: at least one query uses relation evidence)

## Answer text

Static, template-based answer text per (query_id, support_profile). This
keeps the demo deterministic and avoids LLM calls. The text is intended to
show realistic variation across modes — particularly the "cannot answer"
phrasing for modes that miss key documents.
"""

from __future__ import annotations

from evidence.claims import CLAIMS_BY_QUERY, ClaimDefinition

# ---------------------------------------------------------------------------
# Query identification
# ---------------------------------------------------------------------------

# Canonical demo query texts — used as exact-match first pass
_Q1_TEXT = "which services are affected by the decision to use jwt-based authentication"
_Q2_TEXT = "why was the original approach to payment processing replaced"
_Q3_TEXT = "how does the platform"


def _identify_query(query: str) -> str:
    """Map a raw query to a query ID ("Q1" | "Q2" | "Q3" | "unknown").

    Uses substring matching on lowercased query text, mirroring the anchor
    resolution logic in ``api.query._resolve_anchors``. Returns "unknown" for
    queries that do not match any of the three demo queries — the selector
    gracefully returns an empty claims list in that case.
    """
    q = query.lower().strip()

    # Q1 signals: JWT / authentication / auth service
    if "jwt" in q or ("authentication" in q and "payment" not in q):
        return "Q1"

    # Q2 signals: payment + replaced/original/why/supersed
    if "payment" in q and any(
        kw in q
        for kw in ("replaced", "original", "why", "supersed", "justified", "approach")
    ):
        return "Q2"

    # Q3 signals: CDN / subscriber / content delivery / autoscal
    if any(
        kw in q
        for kw in ("cdn", "content delivery", "subscriber", "autoscal", "peak load", "scale")
    ):
        return "Q3"

    return "unknown"


# ---------------------------------------------------------------------------
# Support computation
# ---------------------------------------------------------------------------


def _compute_support(
    claim: ClaimDefinition,
    selected_doc_ids: set[str],
) -> str:
    """Return the support_strength string for a single claim.

    Args:
        claim:            The ClaimDefinition to evaluate.
        selected_doc_ids: Set of doc_ids present in selected_context.

    Returns:
        One of: "strong_support" | "partial_support" | "unsupported"
    """
    strong_ids = set(claim.strong_doc_ids)
    partial_ids = set(claim.partial_doc_ids)
    contaminant_ids = set(claim.contaminant_doc_ids)

    all_strong_present = bool(strong_ids) and strong_ids.issubset(selected_doc_ids)
    any_relevant_present = bool(
        (strong_ids | partial_ids) & selected_doc_ids
    )
    contaminated = bool(contaminant_ids & selected_doc_ids)

    if all_strong_present and not contaminated:
        return "strong_support"
    elif all_strong_present and contaminated:
        # Correct evidence present but context also contains misleading documents
        return "partial_support"
    elif any_relevant_present:
        return "partial_support"
    else:
        return "unsupported"


# ---------------------------------------------------------------------------
# Evidence link builder
# ---------------------------------------------------------------------------


def _build_evidence_links(
    claim: ClaimDefinition,
    support_strength: str,
    selected_context: list[dict],
) -> tuple[list[str], list[dict]]:
    """Build evidence_ids and evidence_links for a single claim.

    Returns:
        (evidence_ids, evidence_links) where:
          - evidence_ids: list of "ev:{claim_id}:{doc_id}" strings (for ClaimStub)
          - evidence_links: list of detail dicts (chunk + relation items)
    """
    evidence_ids: list[str] = []
    evidence_links: list[dict] = []

    relevant_doc_ids = set(claim.strong_doc_ids) | set(claim.partial_doc_ids)

    if support_strength == "unsupported":
        # Still emit a link so the frontend can show the "why missing" reason
        evidence_links.append(
            {
                "evidence_id": f"ev:{claim.claim_id}:missing",
                "claim_id": claim.claim_id,
                "evidence_type": "missing",
                "reason": claim.unsupported_reason,
            }
        )
        return evidence_ids, evidence_links

    # Chunk evidence — one entry per selected_context item whose doc_id matches
    seen_docs: set[str] = set()
    for item in selected_context:
        doc_id = item.get("doc_id", "")
        if doc_id not in relevant_doc_ids:
            continue

        ev_id = f"ev:{claim.claim_id}:{doc_id}"
        evidence_ids.append(ev_id)
        seen_docs.add(doc_id)

        # Prefer the text field from chunk items; fall back to a truncated excerpt
        chunks = item.get("chunks", [])
        text_excerpt = ""
        if chunks:
            raw = chunks[0].get("text", "")
            text_excerpt = raw[:300] + "…" if len(raw) > 300 else raw
        elif "text" in item:
            raw = item.get("text", "")
            text_excerpt = raw[:300] + "…" if len(raw) > 300 else raw

        chunk_entry: dict = {
            "evidence_id": ev_id,
            "claim_id": claim.claim_id,
            "doc_id": doc_id,
            "doc_type": item.get("doc_type", "unknown"),
            "evidence_type": "chunk",
            "text_excerpt": text_excerpt,
            "source": item.get("source", ""),
            "final_score": item.get("final_score"),
        }
        # Add chunk_id when available (vector-mode items carry it at top level)
        if "chunk_id" in item:
            chunk_entry["chunk_id"] = item["chunk_id"]
        evidence_links.append(chunk_entry)

    # Relation evidence (SC-E6) — scan ALL context items for edges whose type is in
    # relation_evidence_types AND whose source or target is a relevant doc.
    # This captures edges stored on adjacent items (e.g. ADR-007 → supersedes → ADR-003)
    # even when the adjacent item is not itself a primary evidence doc.
    if claim.relation_evidence_types:
        seen_relation_ids: set[str] = set()
        for item in selected_context:
            item_doc_id = item.get("doc_id", "")
            for rel in item.get("relations", []):
                if rel.get("relation_type") not in claim.relation_evidence_types:
                    continue
                source = rel.get("source_id", "")
                target = rel.get("target_id", "")
                # Only include if source or target touches a relevant evidence doc
                if source not in relevant_doc_ids and target not in relevant_doc_ids:
                    continue
                rel_ev_id = (
                    f"ev:{claim.claim_id}:rel:{source}:"
                    f"{rel.get('relation_type','')}:{target}"
                )
                if rel_ev_id in seen_relation_ids:
                    continue
                seen_relation_ids.add(rel_ev_id)
                evidence_links.append(
                    {
                        "evidence_id": rel_ev_id,
                        "claim_id": claim.claim_id,
                        "doc_id": item_doc_id,
                        "evidence_type": "relation",
                        "relation_type": rel.get("relation_type", ""),
                        "source_id": source,
                        "target_id": target,
                        "demo_role": rel.get("demo_role"),
                    }
                )

    return evidence_ids, evidence_links


# ---------------------------------------------------------------------------
# Answer text assembly
# ---------------------------------------------------------------------------

# Static answer templates keyed by (query_id, support_profile_key).
# support_profile_key is a short summary of which key claims are supported,
# e.g. "q1:full" | "q1:no-inc001" | "q2:full" | "q2:no-adr003" | etc.
_ANSWER_TEMPLATES: dict[str, str] = {
    # --- Q1 ---
    "Q1:full": (
        "The AuthService, Mobile API Gateway, and Web API Gateway are directly affected "
        "by the JWT authentication decision (ADR-001). A known operational risk is that "
        "JWT tokens cannot be individually invalidated before expiry — this was exposed "
        "by the JWT Token Invalidation Cascade incident (INC-001). The platform security "
        "policy (POL-001) requires all JWT tokens to expire within 24 hours."
    ),
    "Q1:no-inc001": (
        "The AuthService, Mobile API Gateway, and Web API Gateway are directly affected "
        "by the JWT authentication decision (ADR-001). "
        "The platform security policy (POL-001) requires JWT tokens to expire within "
        "24 hours. Note: the token invalidation risk cannot be assessed in this retrieval "
        "mode — INC-001 (JWT Token Invalidation Cascade) was not retrieved."
    ),
    "Q1:minimal": (
        "ADR-001 records the decision to use JWT-based authentication. "
        "Full risk assessment is unavailable in this retrieval mode — key supporting "
        "documents (INC-001, POL-001) were not retrieved."
    ),
    # --- Q2 ---
    "Q2:full": (
        "The original payment approach (ADR-003) used synchronous direct API calls to the "
        "payment provider with no circuit breaker or retry mechanism. Repeated failures — "
        "duplicate charges and timeouts documented in INC-002 — triggered an emergency "
        "architecture review (COM-001) that produced the current async design (ADR-007). "
        "The newer system routes payments through a message queue with idempotency keys, "
        "eliminating duplicate charge risk."
    ),
    "Q2:no-adr003": (
        "The current payment design (ADR-007) uses an async message queue with idempotency "
        "keys. The decision was motivated by payment failures (INC-002). "
        "Note: the original synchronous approach cannot be described in this retrieval mode "
        "— ADR-003 (Synchronous Payment API Integration) was not retrieved."
    ),
    "Q2:partial": (
        "The current payment design (ADR-007) uses an async message queue with idempotency "
        "keys, motivated by payment failures documented in INC-002. "
        "The full context of the architecture decision is partially available."
    ),
    "Q2:minimal": (
        "ADR-007 describes the current async payment processing design. "
        "Full explanation of the original approach and the replacement rationale is "
        "unavailable in this retrieval mode."
    ),
    # --- Q3 ---
    "Q3:full": (
        "The CDN autoscales based on paying active subscriber concurrency — not on total "
        "registered user counts or monthly active user metrics (ADR-011). Peak load is "
        "defined as 3× the 30-day rolling average of paying subscriber concurrency, "
        "calibrated against the CDN Capacity Exhaustion incident (INC-004). The SLA "
        "(POL-003) requires 99.9% streaming uptime during peak windows."
    ),
    "Q3:contaminated": (
        "The CDN autoscaling policy is described in ADR-011. However, ADR-005 (user "
        "account management) is also present in the retrieved context, which uses "
        "'active users' metrics that differ from the 'paying active subscriber' metric "
        "used for CDN capacity. Interpret this answer with caution: use "
        "hybrid_with_semantic_model mode for an unambiguous response."
    ),
    "Q3:no-adr011": (
        "The retrieved context does not contain ADR-011 (CDN Autoscaling Based on Paying "
        "Subscriber Concurrency). The answer may be inaccurate — the scaling metric used "
        "by the CDN infrastructure cannot be confirmed from the current context."
    ),
    "Q3:minimal": (
        "CDN scaling information is not available in the current retrieval context. "
        "Try hybrid_with_semantic_model mode for accurate subscriber metric resolution."
    ),
}


def _select_answer_template(
    query_id: str,
    claims: list[dict],
) -> str:
    """Choose the appropriate answer template based on the support profile."""
    by_id = {c["claim_id"]: c["support_strength"] for c in claims}

    if query_id == "Q1":
        q1_02 = by_id.get("CLAIM-Q1-02", "unsupported")
        q1_01 = by_id.get("CLAIM-Q1-01", "unsupported")
        if q1_02 == "strong_support":
            return _ANSWER_TEMPLATES["Q1:full"]
        elif q1_01 in ("strong_support", "partial_support"):
            return _ANSWER_TEMPLATES["Q1:no-inc001"]
        else:
            return _ANSWER_TEMPLATES["Q1:minimal"]

    if query_id == "Q2":
        q2_01 = by_id.get("CLAIM-Q2-01", "unsupported")
        q2_02 = by_id.get("CLAIM-Q2-02", "unsupported")
        if q2_01 == "strong_support":
            return _ANSWER_TEMPLATES["Q2:full"]
        elif q2_01 == "unsupported" and q2_02 in ("strong_support", "partial_support"):
            return _ANSWER_TEMPLATES["Q2:no-adr003"]
        elif q2_02 == "partial_support":
            return _ANSWER_TEMPLATES["Q2:partial"]
        else:
            return _ANSWER_TEMPLATES["Q2:minimal"]

    if query_id == "Q3":
        q3_01 = by_id.get("CLAIM-Q3-01", "unsupported")
        q3_02 = by_id.get("CLAIM-Q3-02", "unsupported")
        if q3_01 == "strong_support" and q3_02 in ("strong_support", "partial_support"):
            return _ANSWER_TEMPLATES["Q3:full"]
        elif q3_01 == "partial_support":
            return _ANSWER_TEMPLATES["Q3:contaminated"]
        elif q3_02 in ("strong_support", "partial_support"):
            return _ANSWER_TEMPLATES["Q3:no-adr011"]
        else:
            return _ANSWER_TEMPLATES["Q3:minimal"]

    return (
        f"[No structured answer available for this query in mode. "
        f"Query identified as: {query_id}]"
    )


# ---------------------------------------------------------------------------
# Main entry point
# ---------------------------------------------------------------------------


def select_evidence(
    query: str,
    mode: str,  # noqa: ARG001 — kept for future mode-specific overrides
    selected_context: list[dict],
) -> dict:
    """Compute claims and evidence bundle for a query + retrieval context.

    Args:
        query:            Raw query string from the user.
        mode:             Retrieval mode (currently used only for context).
        selected_context: Top-k items from the Phase 9 retrieval pipeline.
                          Items may be chunk-level dicts (vector mode) or
                          doc-level dicts (hybrid mode) — both are handled.

    Returns:
        A dict with:
          "claims"         — list of ClaimStub-compatible dicts (9 fields each)
          "evidence_links" — flat list of chunk + relation evidence items
          "answer_text"    — assembled answer string

    SC-E criteria satisfied:
        SC-E1: always 3 claims for recognised queries; unknown + empty context → 0;
               unknown + non-empty context → 1 open-query claim (OPEN-01)
        SC-E2: every claim has a support_strength enum value
        SC-E3/E4: support varies by what is in selected_context, which varies by mode
        SC-E5: every claim has evidence_ids (or unsupported reason)
        SC-E6: relation evidence added for claims with relation_evidence_types
    """
    query_id = _identify_query(query)

    if query_id == "unknown":
        if not selected_context:
            return {
                "claims": [],
                "evidence_links": [],
                "answer_text": (
                    "[Open query] No documents were retrieved. "
                    "Try Hybrid mode, rephrase, or use a demo preset (Q1–Q3) for the full claim bundle."
                ),
            }
        from llm.open_query import (
            build_open_query_claim_and_evidence,
            fallback_answer_without_llm,
            generate_answer_from_context_llm,
        )

        claim, evidence_links = build_open_query_claim_and_evidence(selected_context)
        llm_answer = generate_answer_from_context_llm(query, selected_context)
        answer_text = llm_answer or fallback_answer_without_llm(query, selected_context)
        return {
            "claims": [claim],
            "evidence_links": evidence_links,
            "answer_text": answer_text,
        }

    selected_doc_ids = {item.get("doc_id", "") for item in selected_context}
    claim_defs = CLAIMS_BY_QUERY[query_id]

    all_claims: list[dict] = []
    all_evidence_links: list[dict] = []

    for claim_def in claim_defs:
        support = _compute_support(claim_def, selected_doc_ids)
        ev_ids, ev_links = _build_evidence_links(claim_def, support, selected_context)

        all_claims.append(
            {
                "claim_id": claim_def.claim_id,
                "claim_text": claim_def.claim_text,
                "support_strength": support,
                "evidence_ids": ev_ids,
            }
        )
        all_evidence_links.extend(ev_links)

    template_text = _select_answer_template(query_id, all_claims)

    from llm.open_query import generate_answer_from_context_llm

    llm_answer = generate_answer_from_context_llm(query, selected_context)
    answer_text = llm_answer or template_text

    return {
        "claims": all_claims,
        "evidence_links": all_evidence_links,
        "answer_text": answer_text,
    }
