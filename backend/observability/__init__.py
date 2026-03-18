"""Observability package — Phoenix / OpenTelemetry integration (Phase 13).

Public API::

    from observability import setup_phoenix_tracing, get_tracer, is_tracing_enabled

    # Called once at app startup:
    setup_phoenix_tracing()   # reads PHOENIX_COLLECTOR_ENDPOINT from env

    # Called anywhere in the pipeline:
    tracer = get_tracer()
    with tracer.start_as_current_span("my_step") as span:
        span.set_attribute("key", "value")
        ...

All imports are lazy so that this package is safe to import even when
``opentelemetry`` is not installed in the current Python environment.
"""

from __future__ import annotations


def setup_phoenix_tracing(endpoint: str | None = None) -> bool:
    from observability.setup import setup_phoenix_tracing as _setup

    return _setup(endpoint=endpoint)


def get_tracer() -> object:
    from observability.tracer import get_tracer as _get_tracer

    return _get_tracer()


def is_tracing_enabled() -> bool:
    from observability.setup import is_tracing_enabled as _is_enabled

    return _is_enabled()


__all__ = ["setup_phoenix_tracing", "get_tracer", "is_tracing_enabled"]
