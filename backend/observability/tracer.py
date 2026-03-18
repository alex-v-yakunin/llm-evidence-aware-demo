"""OTel tracer accessor.

Returns a real ``opentelemetry.trace.Tracer`` when the SDK is available, or a
thin no-op shim otherwise.  Either way, ``get_tracer()`` and the object it
returns are safe to call — no exception will ever propagate from this module.

This means the backend (and its tests) work correctly whether or not
``opentelemetry`` is installed in the active Python environment.
"""

from __future__ import annotations

from collections.abc import Generator
from contextlib import contextmanager

_TRACER_NAME = "llm-evidence-demo"


# ---------------------------------------------------------------------------
# Minimal no-op shim — used when opentelemetry SDK is not importable
# ---------------------------------------------------------------------------


class _NoOpSpan:
    """Span shim that silently discards all calls."""

    def set_attribute(self, key: str, value: object) -> None:  # noqa: ARG002
        pass

    def set_status(self, *args: object, **kwargs: object) -> None:
        pass

    def record_exception(self, *args: object, **kwargs: object) -> None:
        pass


class _NoOpTracer:
    """Tracer shim — returns a ``_NoOpSpan`` from ``start_as_current_span``."""

    @contextmanager
    def start_as_current_span(
        self,
        name: str,  # noqa: ARG002
        *,
        attributes: dict | None = None,  # noqa: ARG002
        **kwargs: object,  # noqa: ARG002
    ) -> Generator[_NoOpSpan, None, None]:
        yield _NoOpSpan()


# ---------------------------------------------------------------------------
# Public API
# ---------------------------------------------------------------------------


def get_tracer() -> object:
    """Return the active OTel tracer, or a no-op shim if OTel is unavailable.

    The returned object always supports:

        with tracer.start_as_current_span("name", attributes={...}) as span:
            span.set_attribute("key", value)
    """
    try:
        from opentelemetry import trace

        return trace.get_tracer(_TRACER_NAME)
    except ImportError:
        return _NoOpTracer()
