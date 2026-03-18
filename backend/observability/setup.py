"""Phoenix / OpenTelemetry tracing setup.

Call ``setup_phoenix_tracing()`` once at application startup (e.g. from the
FastAPI lifespan). If ``PHOENIX_COLLECTOR_ENDPOINT`` is not set or Phoenix is
unreachable, the call is a no-op and the backend continues to function
normally — tracing is optional and gracefully degraded.

Usage::

    from observability.setup import setup_phoenix_tracing

    setup_phoenix_tracing()                          # reads env var automatically
    setup_phoenix_tracing("http://localhost:6006/v1/traces")  # explicit endpoint
"""

from __future__ import annotations

import logging
import os

logger = logging.getLogger(__name__)

_TRACING_ENABLED: bool = False


def setup_phoenix_tracing(endpoint: str | None = None) -> bool:
    """Configure the global OTel TracerProvider to export spans to Phoenix.

    Args:
        endpoint: OTLP HTTP endpoint URL.  Defaults to
                  ``PHOENIX_COLLECTOR_ENDPOINT`` env var.  Pass an empty
                  string or ``None`` to disable tracing.

    Returns:
        ``True`` if the TracerProvider was successfully configured,
        ``False`` if tracing was skipped (no endpoint) or setup failed.
    """
    global _TRACING_ENABLED

    resolved = endpoint if endpoint is not None else os.getenv("PHOENIX_COLLECTOR_ENDPOINT", "")
    if not resolved:
        logger.info("Phoenix tracing disabled: PHOENIX_COLLECTOR_ENDPOINT not set.")
        return False

    try:
        from opentelemetry import trace
        from opentelemetry.exporter.otlp.proto.http.trace_exporter import OTLPSpanExporter
        from opentelemetry.sdk.resources import Resource
        from opentelemetry.sdk.trace import TracerProvider
        from opentelemetry.sdk.trace.export import BatchSpanProcessor

        resource = Resource.create({"service.name": "llm-evidence-demo"})
        provider = TracerProvider(resource=resource)
        exporter = OTLPSpanExporter(
            endpoint=resolved,
            timeout=5,  # short timeout so demo startup is never blocked
        )
        provider.add_span_processor(BatchSpanProcessor(exporter))
        trace.set_tracer_provider(provider)
        _TRACING_ENABLED = True
        logger.info("Phoenix tracing enabled → %s", resolved)
        return True

    except Exception as exc:  # noqa: BLE001
        logger.warning(
            "Phoenix tracing setup failed (continuing without tracing): %s", exc
        )
        return False


def is_tracing_enabled() -> bool:
    """Return ``True`` if Phoenix tracing was successfully configured."""
    return _TRACING_ENABLED
