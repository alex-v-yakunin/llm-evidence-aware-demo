"""Orchestration package — Phase 11 query-to-answer facade.

The ``runner`` module exposes a single ``run_query(query, mode)`` function
that encapsulates the full Phase 7–11 pipeline without requiring the caller to
know about individual subsystem modules. This is the integration point used by
tests, demo scripts, and future Phase 12+ stages.
"""

from orchestration.runner import run_query

__all__ = ["run_query"]
