"""Evidence linker — builds provenance and lineage links for a query response.

Both functions lazy-load their data files once per process (module-level cache)
and return serialisable dicts suitable for the ``QueryResponse`` JSON fields.

## Provenance links

``build_provenance_links(doc_ids)`` returns the **document-level** provenance
records for the documents that appeared in the selected_context. These records
show who authored and approved each document, and — critically for the demo —
surface trust notes such as the dissolved Finance Committee note on ADR-003.

## Lineage links (two variants)

``build_lineage_links(context_doc_ids)`` (Phase 10 implementation) returns
events that touch the selected context documents directly — useful as a
broad context view.

``build_lineage_links_for_claims(claims)`` (Phase 11 — preferred) uses
``upstream_lineage(claim_id)`` BFS traversal per demo anchor claim to
reconstruct the full answer-to-source chain. This is what SC-L2 (Q2 chain),
SC-L3 (semantic_interpretation stage), and SC-L5 (≥5 events) require.

Both are capped at MAX_LINEAGE_EVENTS to keep the response payload compact.
"""

from __future__ import annotations

MAX_LINEAGE_EVENTS = 20  # cap per response to keep the payload manageable

# ---------------------------------------------------------------------------
# Module-level caches
# ---------------------------------------------------------------------------

_PROVENANCE_CACHE: list | None = None
_LINEAGE_CACHE: list | None = None


def _load_provenance() -> list:
    global _PROVENANCE_CACHE
    if _PROVENANCE_CACHE is None:
        from storage.reader import read_provenance

        _PROVENANCE_CACHE = read_provenance()
    return _PROVENANCE_CACHE


def _load_lineage() -> list:
    global _LINEAGE_CACHE
    if _LINEAGE_CACHE is None:
        from storage.reader import read_lineage

        _LINEAGE_CACHE = read_lineage()
    return _LINEAGE_CACHE


def reset_linker_caches() -> None:
    """Clear both caches — called in tests and after re-running ingestion."""
    global _PROVENANCE_CACHE, _LINEAGE_CACHE
    _PROVENANCE_CACHE = None
    _LINEAGE_CACHE = None


# ---------------------------------------------------------------------------
# Provenance link builder
# ---------------------------------------------------------------------------


def build_provenance_links(doc_ids: list[str]) -> list[dict]:
    """Return serialisable provenance records for the given document IDs.

    Only document-level records (``object_type == "document"``) are returned,
    because chunk/entity/relation provenance would make the response very large.
    For the demo, document provenance is the interesting layer (trust notes,
    approving agents, authorship).

    Args:
        doc_ids: List of document IDs from the selected_context.

    Returns:
        List of dicts with keys: object_id, record_id, object_type,
        source_document_id, extraction_activity, producing_agent,
        approving_agent, created_at, trust_note.
        (run_id is omitted — it is None for document records.)
    """
    if not doc_ids:
        return []

    try:
        records = _load_provenance()
    except FileNotFoundError:
        return []

    target_ids = set(doc_ids)
    result: list[dict] = []

    for record in records:
        if record.object_type != "document":
            continue
        if record.object_id not in target_ids:
            continue

        entry: dict = {
            "record_id": record.record_id,
            "object_id": record.object_id,
            "object_type": record.object_type,
            "source_document_id": record.source_document_id,
            "extraction_activity": record.extraction_activity,
            "producing_agent": record.producing_agent.model_dump(),
            "approving_agent": (
                record.approving_agent.model_dump()
                if record.approving_agent
                else None
            ),
            "created_at": record.created_at,
            "trust_note": record.trust_note,
        }
        result.append(entry)

    return result


# ---------------------------------------------------------------------------
# Lineage link builder
# ---------------------------------------------------------------------------


def build_lineage_links(context_doc_ids: list[str]) -> list[dict]:
    """Return a compact upstream lineage view for the context documents.

    Finds all lineage events where any of ``context_doc_ids`` appears in
    ``input_object_ids`` or ``output_object_ids``, up to MAX_LINEAGE_EVENTS.

    This provides the frontend with enough data to render a "raw ingestion →
    pipeline stage → retrieval" chain for each document in the context.

    Args:
        context_doc_ids: List of document IDs from the selected_context.

    Returns:
        List of dicts with keys: event_id, stage_name, input_object_ids,
        output_object_ids, job_id, created_at, notes.
    """
    if not context_doc_ids:
        return []

    try:
        events = _load_lineage()
    except FileNotFoundError:
        return []

    target_ids = set(context_doc_ids)
    seen_event_ids: set[str] = set()
    result: list[dict] = []

    for event in events:
        if len(result) >= MAX_LINEAGE_EVENTS:
            break

        # Include this event if any context doc_id is referenced
        touched_ids = set(event.input_object_ids) | set(event.output_object_ids)
        if not target_ids & touched_ids:
            continue

        if event.event_id in seen_event_ids:
            continue
        seen_event_ids.add(event.event_id)

        result.append(
            {
                "event_id": event.event_id,
                "stage_name": event.stage_name,
                "input_object_ids": event.input_object_ids,
                "output_object_ids": event.output_object_ids,
                "job_id": event.job_id,
                "created_at": event.created_at,
                "notes": event.notes,
            }
        )

    return result


# ---------------------------------------------------------------------------
# Claim-based lineage link builder (Phase 11 upgrade — SC-L2, SC-L3, SC-L5)
# ---------------------------------------------------------------------------

# The three demo anchor claim IDs that have explicit lineage event chains in
# lineage.json (built by lineage.builder in Phase 5).
_ANCHOR_CLAIM_IDS = {"CLAIM-Q1-02", "CLAIM-Q2-02", "CLAIM-Q3-01"}


def build_lineage_links_for_claims(claims: list[dict]) -> list[dict]:
    """Return upstream lineage events per demo anchor claim.

    For each claim whose ``claim_id`` is one of the three demo anchors
    (CLAIM-Q1-02, CLAIM-Q2-02, CLAIM-Q3-01), calls
    ``lineage.store.upstream_lineage(claim_id, all_events)`` to perform a BFS
    backward traversal from the ``evidence_selection`` anchor event through the
    full ingestion/retrieval chain. Events are deduplicated across claims.

    The claim-based traversal is required for:
    - SC-L2: Q2 chain (answer → INC-002 → COM-001 → ADR-007)
    - SC-L3: Q3 chain reaches the semantic_interpretation stage event
    - SC-L5: ≥5 distinct lineage events in Q2 chain

    Falls back to an empty list if no anchor claims are found or if lineage.json
    is not yet built.

    Args:
        claims: List of claim dicts from ``select_evidence()`` — each has a
                ``claim_id`` key.

    Returns:
        List of serialisable lineage event dicts, capped at MAX_LINEAGE_EVENTS.
    """
    if not claims:
        return []

    try:
        all_events = _load_lineage()
    except FileNotFoundError:
        return []

    # Find which anchor claims are present in this response
    anchor_ids = [
        c["claim_id"] for c in claims if c.get("claim_id") in _ANCHOR_CLAIM_IDS
    ]
    if not anchor_ids:
        # No anchor claims — fall back to empty (caller can use build_lineage_links)
        return []

    from lineage.store import upstream_lineage

    seen_event_ids: set[str] = set()
    result_events: list[dict] = []

    for claim_id in anchor_ids:
        if len(result_events) >= MAX_LINEAGE_EVENTS:
            break
        chain = upstream_lineage(claim_id, all_events)
        for event in chain:
            if len(result_events) >= MAX_LINEAGE_EVENTS:
                break
            if event.event_id in seen_event_ids:
                continue
            seen_event_ids.add(event.event_id)
            result_events.append(
                {
                    "event_id": event.event_id,
                    "stage_name": event.stage_name,
                    "input_object_ids": event.input_object_ids,
                    "output_object_ids": event.output_object_ids,
                    "job_id": event.job_id,
                    "created_at": event.created_at,
                    "notes": event.notes,
                }
            )

    return result_events
