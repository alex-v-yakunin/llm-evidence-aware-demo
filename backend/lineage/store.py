"""Lineage store — query utilities for navigating the lineage event graph.

The primary entry point is ``upstream_lineage(object_id, events)`` which
reconstructs the answer-to-source path by walking backwards through the
event graph from a given object ID (typically a claim ID such as
"CLAIM-Q2-02").

All functions are pure — they operate on a list of ``LineageEvent`` objects
and return subsets or derived data without modifying state. The caller is
responsible for loading the events from ``lineage.json`` via ``read_lineage()``.
"""

from __future__ import annotations

from collections import deque

from models.lineage import LineageEvent


def upstream_lineage(
    object_id: str,
    events: list[LineageEvent],
) -> list[LineageEvent]:
    """Reconstruct the upstream lineage path for a given object ID.

    Performs a BFS backward through the lineage event graph:
    1. Build a reverse index: output_object_id → [events that produced it]
    2. Starting from ``object_id``, find all events that produced it
    3. For each such event, add its input_object_ids to the queue
    4. Continue until no new events are found

    Returns a deduplicated list of events in BFS order (closest to
    ``object_id`` first — i.e. evidence_selection before raw_ingestion).

    This is the function tested by SC-L2 and SC-L3.
    """
    # Build reverse index: output_id → list of events
    output_to_events: dict[str, list[LineageEvent]] = {}
    for event in events:
        for oid in event.output_object_ids:
            output_to_events.setdefault(oid, []).append(event)

    visited_event_ids: set[str] = set()
    result: list[LineageEvent] = []

    queue: deque[str] = deque([object_id])
    visited_objects: set[str] = {object_id}

    while queue:
        current_id = queue.popleft()
        for event in output_to_events.get(current_id, []):
            if event.event_id in visited_event_ids:
                continue
            visited_event_ids.add(event.event_id)
            result.append(event)
            for inp in event.input_object_ids:
                if inp not in visited_objects:
                    visited_objects.add(inp)
                    queue.append(inp)

    return result


def events_for_stage(
    stage_name: str,
    events: list[LineageEvent],
) -> list[LineageEvent]:
    """Return all events for a given pipeline stage.

    Used by SC-L1 checks to verify each stage is populated.
    """
    return [e for e in events if e.stage_name == stage_name]


def events_for_object(
    object_id: str,
    events: list[LineageEvent],
) -> list[LineageEvent]:
    """Return all events where object_id appears in input or output IDs.

    Useful for inspecting the full lineage context around a specific object.
    """
    return [
        e
        for e in events
        if object_id in e.input_object_ids or object_id in e.output_object_ids
    ]


def stage_names_present(events: list[LineageEvent]) -> set[str]:
    """Return the set of unique stage_name values present in the event list."""
    return {e.stage_name for e in events}
