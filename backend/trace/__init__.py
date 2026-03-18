"""Trace package — Phase 12 execution trace model.

Exports ``TraceSpan`` (the per-step data model) and ``TraceRecorder``
(the context-manager accumulator used to instrument the query pipeline).
"""

from trace.models import TraceSpan
from trace.recorder import TraceRecorder

__all__ = ["TraceSpan", "TraceRecorder"]
