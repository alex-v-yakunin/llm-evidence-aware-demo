"""Trace data models — Phase 12.

A ``TraceSpan`` captures everything observable about a single pipeline step:
its name, wall-clock duration, the key metadata it consumed as inputs, and
the summary counts/IDs it produced as outputs.

The ``inputs`` and ``outputs`` dicts are intentionally loose (plain dicts of
JSON-safe scalars) so each pipeline step can report whatever is most useful
without a separate Pydantic model per step. The ``span_name`` is the stable
machine-readable identifier; ``notes`` is an optional human-readable
annotation.
"""

from __future__ import annotations

from pydantic import BaseModel


class TraceSpan(BaseModel):
    """A single pipeline step captured during query execution.

    Attributes:
        span_id:     Stable identifier, e.g. ``"span:vector_search"``.
        span_name:   Human-readable step label, e.g. ``"vector_search"``.
        duration_ms: Wall-clock time for this step in milliseconds.
        inputs:      Key input metadata (query text, top_k, anchor_ids, …).
        outputs:     Step result summary (hits_count, nodes_count, …).
        notes:       Optional annotation surfaced in the trace panel.
    """

    span_id: str
    span_name: str
    duration_ms: float
    inputs: dict
    outputs: dict
    notes: str | None = None
