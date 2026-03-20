"""Evidence linker — builds provenance and lineage links for a query response.

Provenance and lineage are now queried directly from PostgreSQL instead of
loading the full JSON files into memory.  The public API is unchanged.

Module-level caches are retained because the demo corpus is small and the
same records are queried repeatedly across requests — caching them avoids
repeated round trips to the database for each query.  Call
``reset_linker_caches()`` after re-running ingestion to force a fresh load.
"""

from __future__ import annotations

import logging

from models.lineage import LineageEvent
from models.provenance import AgentRef, ProvenanceRecord

logger = logging.getLogger(__name__)

MAX_LINEAGE_EVENTS = 20

# ---------------------------------------------------------------------------
# Module-level caches (populated lazily, cleared by reset_linker_caches)
# ---------------------------------------------------------------------------

_PROVENANCE_CACHE: list[ProvenanceRecord] | None = None
_LINEAGE_CACHE: list[LineageEvent] | None = None


def _load_provenance() -> list[ProvenanceRecord]:
    global _PROVENANCE_CACHE
    if _PROVENANCE_CACHE is None:
        import json
        from db.connection import get_conn

        with get_conn() as conn:
            rows = conn.execute(
                """
                SELECT record_id, object_id, object_type, source_document_id,
                       extraction_activity, producing_agent, approving_agent,
                       run_id, created_at, trust_note
                FROM provenance
                """
            ).fetchall()

        _PROVENANCE_CACHE = [
            ProvenanceRecord(
                record_id=r[0],
                object_id=r[1],
                object_type=r[2],
                source_document_id=r[3],
                extraction_activity=r[4],
                producing_agent=AgentRef(
                    **(r[5] if isinstance(r[5], dict) else json.loads(r[5]))
                ),
                approving_agent=(
                    AgentRef(**(r[6] if isinstance(r[6], dict) else json.loads(r[6])))
                    if r[6]
                    else None
                ),
                run_id=r[7],
                created_at=r[8],
                trust_note=r[9],
            )
            for r in rows
        ]
    return _PROVENANCE_CACHE


def _load_lineage() -> list[LineageEvent]:
    global _LINEAGE_CACHE
    if _LINEAGE_CACHE is None:
        from db.connection import get_conn

        with get_conn() as conn:
            rows = conn.execute(
                """
                SELECT event_id, stage_name, input_object_ids, output_object_ids,
                       job_id, run_id, created_at, notes
                FROM lineage
                """
            ).fetchall()

        _LINEAGE_CACHE = [
            LineageEvent(
                event_id=r[0],
                stage_name=r[1],
                input_object_ids=list(r[2]) if r[2] else [],
                output_object_ids=list(r[3]) if r[3] else [],
                job_id=r[4],
                run_id=r[5],
                created_at=r[6],
                notes=r[7],
            )
            for r in rows
        ]
    return _LINEAGE_CACHE


def reset_linker_caches() -> None:
    """Clear both caches — call after re-running ingestion."""
    global _PROVENANCE_CACHE, _LINEAGE_CACHE
    _PROVENANCE_CACHE = None
    _LINEAGE_CACHE = None


# ---------------------------------------------------------------------------
# Provenance link builder
# ---------------------------------------------------------------------------


def build_provenance_links(doc_ids: list[str]) -> list[dict]:
    """Return serialisable document-level provenance records for the given doc IDs."""
    if not doc_ids:
        return []

    try:
        records = _load_provenance()
    except Exception as exc:
        logger.warning("Could not load provenance: %s", exc)
        return []

    target_ids = set(doc_ids)
    result: list[dict] = []

    for record in records:
        if record.object_type != "document":
            continue
        if record.object_id not in target_ids:
            continue

        result.append(
            {
                "record_id": record.record_id,
                "object_id": record.object_id,
                "object_type": record.object_type,
                "source_document_id": record.source_document_id,
                "extraction_activity": record.extraction_activity,
                "producing_agent": record.producing_agent.model_dump(),
                "approving_agent": (
                    record.approving_agent.model_dump() if record.approving_agent else None
                ),
                "created_at": record.created_at,
                "trust_note": record.trust_note,
            }
        )

    return result


# ---------------------------------------------------------------------------
# Lineage link builders
# ---------------------------------------------------------------------------


def build_lineage_links(context_doc_ids: list[str]) -> list[dict]:
    """Return compact upstream lineage events for the context documents."""
    if not context_doc_ids:
        return []

    try:
        events = _load_lineage()
    except Exception as exc:
        logger.warning("Could not load lineage: %s", exc)
        return []

    target_ids = set(context_doc_ids)
    seen_event_ids: set[str] = set()
    result: list[dict] = []

    for event in events:
        if len(result) >= MAX_LINEAGE_EVENTS:
            break

        touched_ids = set(event.input_object_ids) | set(event.output_object_ids)
        if not (target_ids & touched_ids):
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


_ANCHOR_CLAIM_IDS = {"CLAIM-Q1-02", "CLAIM-Q2-02", "CLAIM-Q3-01"}


def build_lineage_links_for_claims(claims: list[dict]) -> list[dict]:
    """Return upstream lineage events per demo anchor claim via BFS traversal."""
    if not claims:
        return []

    try:
        all_events = _load_lineage()
    except Exception as exc:
        logger.warning("Could not load lineage: %s", exc)
        return []

    anchor_ids = [
        c["claim_id"] for c in claims if c.get("claim_id") in _ANCHOR_CLAIM_IDS
    ]
    if not anchor_ids:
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
