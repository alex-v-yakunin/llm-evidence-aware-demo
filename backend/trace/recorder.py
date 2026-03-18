"""TraceRecorder — accumulates TraceSpan objects during a single query execution.

Usage pattern in the query pipeline::

    recorder = TraceRecorder()

    with recorder.span("vector_search", {"query": q, "top_k": 10}) as s:
        hits = vector_search(q, top_k=10)
        s.set_outputs({"hits_count": len(hits)})

    with recorder.span("evidence_selection", {"claims_count": 3}) as s:
        ev = select_evidence(q, mode, context)
        s.set_outputs({
            "strong": sum(1 for c in ev["claims"] if c["support_strength"] == "strong_support"),
            "unsupported": sum(1 for c in ev["claims"] if c["support_strength"] == "unsupported"),
        })

    spans_list = recorder.build()   # list[dict], safe to serialise

The context manager sets ``duration_ms`` automatically using
``time.perf_counter()``. All other output fields must be set explicitly via
``s.set_outputs()``.

``TraceRecorder`` instances are not thread-safe — one per request.
"""

from __future__ import annotations

import time
from collections.abc import Generator
from contextlib import contextmanager
from trace.models import TraceSpan


class _SpanBuilder:
    """Mutable handle yielded inside a ``recorder.span(...)`` block.

    The caller should call ``set_outputs(dict)`` before the ``with`` block
    exits. If ``set_outputs`` is never called, ``outputs`` defaults to ``{}``.
    """

    def __init__(self, span_name: str, inputs: dict, notes: str | None) -> None:
        self.span_name = span_name
        self.inputs = inputs
        self.notes = notes
        self._outputs: dict = {}
        self._start: float = 0.0

    def set_outputs(self, outputs: dict) -> None:
        """Store step output metadata. Safe to call multiple times (last call wins)."""
        self._outputs = outputs

    def _start_timer(self) -> None:
        self._start = time.perf_counter()

    def _build(self) -> TraceSpan:
        duration_ms = (time.perf_counter() - self._start) * 1000.0
        return TraceSpan(
            span_id=f"span:{self.span_name}",
            span_name=self.span_name,
            duration_ms=round(duration_ms, 3),
            inputs=self.inputs,
            outputs=self._outputs,
            notes=self.notes,
        )


class TraceRecorder:
    """Accumulates TraceSpan objects during a single query pipeline execution.

    Create one instance per request, instrument each pipeline step with
    ``recorder.span(...)``, then call ``recorder.build()`` to retrieve
    the ordered list of serialisable span dicts.
    """

    def __init__(self) -> None:
        self._spans: list[TraceSpan] = []

    @contextmanager
    def span(
        self,
        span_name: str,
        inputs: dict,
        notes: str | None = None,
    ) -> Generator[_SpanBuilder, None, None]:
        """Context manager that times the enclosed block and records a span.

        Args:
            span_name: Stable step name (e.g. ``"vector_search"``).
            inputs:    Key input metadata for this step.
            notes:     Optional human-readable annotation.

        Yields:
            A ``_SpanBuilder`` whose ``set_outputs()`` method the caller
            should call before the block exits.
        """
        builder = _SpanBuilder(span_name, inputs, notes)
        builder._start_timer()
        try:
            yield builder
        finally:
            self._spans.append(builder._build())

    def build(self) -> list[dict]:
        """Return the accumulated spans as a list of serialisable dicts.

        Returns spans in the order they were completed (pipeline execution
        order). Safe to call multiple times; does not clear the accumulator.
        """
        return [span.model_dump() for span in self._spans]

    def clear(self) -> None:
        """Reset the accumulator. Useful in tests."""
        self._spans.clear()
