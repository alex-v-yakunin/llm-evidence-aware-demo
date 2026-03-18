"""Phase 12 trace model tests.

Tests cover:
- TraceSpan model validation
- TraceRecorder: span context manager records spans in execution order
- TraceRecorder: duration_ms is non-negative
- TraceRecorder: set_outputs populates outputs
- TraceRecorder: build() returns serialisable dicts
- TraceRecorder: clear() resets the accumulator
- TraceRecorder: multiple spans recorded sequentially in correct order
- API integration: trace_spans present for all four modes
- API integration: phase is '12'
- API integration: vector mode has exactly vector_search + evidence_selection
- API integration: graph mode has exactly graph_expansion + evidence_selection
- API integration: hybrid mode has vector_search, graph_expansion, reranking, evidence_selection
- API integration: hybrid_with_semantic_model has semantic_interpretation in spans
- API integration: evidence_selection span always last
- API integration: all spans have required fields
- API integration: span duration_ms is non-negative
- orchestration.run_query returns trace_spans
- orchestration.run_query trace_spans are non-empty for hybrid
"""

from __future__ import annotations

import time

import pytest

# ---------------------------------------------------------------------------
# TraceSpan model tests
# ---------------------------------------------------------------------------


class TestTraceSpanModel:
    def test_valid_span_constructs(self):
        from trace.models import TraceSpan

        span = TraceSpan(
            span_id="span:vector_search",
            span_name="vector_search",
            duration_ms=12.5,
            inputs={"query": "jwt risks", "top_k": 10},
            outputs={"hits_count": 10},
        )
        assert span.span_id == "span:vector_search"
        assert span.span_name == "vector_search"
        assert span.duration_ms == 12.5
        assert span.notes is None

    def test_span_with_notes(self):
        from trace.models import TraceSpan

        span = TraceSpan(
            span_id="span:graph_expansion",
            span_name="graph_expansion",
            duration_ms=5.2,
            inputs={"anchor_ids": ["ADR-001"]},
            outputs={"nodes_count": 7},
            notes="Semantic-filtered seeds",
        )
        assert span.notes == "Semantic-filtered seeds"

    def test_span_serialises_to_dict(self):
        from trace.models import TraceSpan

        span = TraceSpan(
            span_id="span:evidence_selection",
            span_name="evidence_selection",
            duration_ms=1.0,
            inputs={"mode": "hybrid"},
            outputs={"claims_count": 3},
        )
        d = span.model_dump()
        assert isinstance(d, dict)
        assert d["span_name"] == "evidence_selection"
        assert d["duration_ms"] == 1.0

    def test_inputs_and_outputs_accept_nested_values(self):
        from trace.models import TraceSpan

        span = TraceSpan(
            span_id="span:test",
            span_name="test",
            duration_ms=0.5,
            inputs={"ids": ["A", "B", "C"]},
            outputs={"doc_ids": ["ADR-001", "INC-001"]},
        )
        assert span.inputs["ids"] == ["A", "B", "C"]


# ---------------------------------------------------------------------------
# TraceRecorder tests
# ---------------------------------------------------------------------------


class TestTraceRecorder:
    def test_single_span_recorded(self):
        from trace.recorder import TraceRecorder

        recorder = TraceRecorder()
        with recorder.span("vector_search", {"top_k": 10}) as s:
            s.set_outputs({"hits_count": 5})
        spans = recorder.build()
        assert len(spans) == 1
        assert spans[0]["span_name"] == "vector_search"

    def test_duration_is_non_negative(self):
        from trace.recorder import TraceRecorder

        recorder = TraceRecorder()
        with recorder.span("test_step", {}) as s:
            s.set_outputs({})
        spans = recorder.build()
        assert spans[0]["duration_ms"] >= 0.0

    def test_duration_increases_with_work(self):
        from trace.recorder import TraceRecorder

        recorder = TraceRecorder()
        with recorder.span("slow_step", {}) as s:
            time.sleep(0.01)
            s.set_outputs({})
        spans = recorder.build()
        assert spans[0]["duration_ms"] >= 5.0

    def test_outputs_default_to_empty_dict(self):
        from trace.recorder import TraceRecorder

        recorder = TraceRecorder()
        with recorder.span("no_outputs", {}):
            pass
        spans = recorder.build()
        assert spans[0]["outputs"] == {}

    def test_set_outputs_stored(self):
        from trace.recorder import TraceRecorder

        recorder = TraceRecorder()
        with recorder.span("evidence_selection", {"mode": "hybrid"}) as s:
            s.set_outputs({"claims_count": 3, "unsupported": 1})
        spans = recorder.build()
        assert spans[0]["outputs"]["claims_count"] == 3
        assert spans[0]["outputs"]["unsupported"] == 1

    def test_multiple_spans_sequential_order(self):
        from trace.recorder import TraceRecorder

        recorder = TraceRecorder()
        with recorder.span("step_a", {}):
            pass
        with recorder.span("step_b", {}):
            pass
        with recorder.span("step_c", {}):
            pass
        spans = recorder.build()
        assert [s["span_name"] for s in spans] == ["step_a", "step_b", "step_c"]

    def test_build_returns_list_of_dicts(self):
        from trace.recorder import TraceRecorder

        recorder = TraceRecorder()
        with recorder.span("step", {"k": 1}) as s:
            s.set_outputs({"v": 2})
        spans = recorder.build()
        assert isinstance(spans, list)
        assert all(isinstance(s, dict) for s in spans)

    def test_build_is_idempotent(self):
        from trace.recorder import TraceRecorder

        recorder = TraceRecorder()
        with recorder.span("step", {}):
            pass
        first = recorder.build()
        second = recorder.build()
        assert first == second

    def test_clear_resets_accumulator(self):
        from trace.recorder import TraceRecorder

        recorder = TraceRecorder()
        with recorder.span("step_a", {}):
            pass
        recorder.clear()
        assert recorder.build() == []

    def test_span_id_format(self):
        from trace.recorder import TraceRecorder

        recorder = TraceRecorder()
        with recorder.span("vector_search", {}):
            pass
        spans = recorder.build()
        assert spans[0]["span_id"] == "span:vector_search"

    def test_inputs_stored_unchanged(self):
        from trace.recorder import TraceRecorder

        inputs = {"query": "jwt risks", "top_k": 10, "anchor_ids": ["ADR-001"]}
        recorder = TraceRecorder()
        with recorder.span("test", inputs):
            pass
        spans = recorder.build()
        assert spans[0]["inputs"] == inputs

    def test_notes_propagated(self):
        from trace.recorder import TraceRecorder

        recorder = TraceRecorder()
        with recorder.span("graph_expansion", {}, notes="Semantic-filtered seeds"):
            pass
        spans = recorder.build()
        assert spans[0]["notes"] == "Semantic-filtered seeds"

    def test_span_raises_if_exception_in_block(self):
        """The span is still recorded even if the block raises."""
        from trace.recorder import TraceRecorder

        recorder = TraceRecorder()
        with pytest.raises(ValueError):
            with recorder.span("failing_step", {}) as s:
                s.set_outputs({"partial": True})
                raise ValueError("test error")
        spans = recorder.build()
        assert len(spans) == 1
        assert spans[0]["span_name"] == "failing_step"


# ---------------------------------------------------------------------------
# API integration tests
# ---------------------------------------------------------------------------

DEMO_QUERIES = {
    "q1": "Which services are affected by the decision to use JWT-based authentication, and are there any known risks?",
    "q2": "Why was the original approach to payment processing replaced, and what justified the newer design?",
    "q3": "How does the platform's content delivery infrastructure scale to handle peak subscriber load?",
}


@pytest.fixture()
def client():
    from fastapi.testclient import TestClient

    from main import app

    return TestClient(app)


class TestApiPhase12:
    def test_phase_is_12(self, client):
        resp = client.post("/query", json={"query": DEMO_QUERIES["q1"], "mode": "hybrid"})
        assert resp.status_code == 200
        assert int(resp.json()["phase"]) >= 12

    def test_trace_spans_field_present(self, client):
        resp = client.post("/query", json={"query": DEMO_QUERIES["q1"], "mode": "hybrid"})
        assert "trace_spans" in resp.json()

    def test_trace_spans_is_list(self, client):
        resp = client.post("/query", json={"query": DEMO_QUERIES["q1"], "mode": "hybrid"})
        assert isinstance(resp.json()["trace_spans"], list)

    def test_vector_mode_has_vector_search_span(self, client):
        resp = client.post("/query", json={"query": DEMO_QUERIES["q1"], "mode": "vector"})
        spans = resp.json()["trace_spans"]
        span_names = [s["span_name"] for s in spans]
        assert "vector_search" in span_names

    def test_vector_mode_has_evidence_selection_span(self, client):
        resp = client.post("/query", json={"query": DEMO_QUERIES["q1"], "mode": "vector"})
        spans = resp.json()["trace_spans"]
        span_names = [s["span_name"] for s in spans]
        assert "evidence_selection" in span_names

    def test_vector_mode_span_count(self, client):
        resp = client.post("/query", json={"query": DEMO_QUERIES["q1"], "mode": "vector"})
        spans = resp.json()["trace_spans"]
        assert len(spans) == 2

    def test_graph_mode_has_graph_expansion_span(self, client):
        resp = client.post("/query", json={"query": DEMO_QUERIES["q1"], "mode": "graph"})
        spans = resp.json()["trace_spans"]
        span_names = [s["span_name"] for s in spans]
        assert "graph_expansion" in span_names

    def test_graph_mode_has_evidence_selection_span(self, client):
        resp = client.post("/query", json={"query": DEMO_QUERIES["q1"], "mode": "graph"})
        spans = resp.json()["trace_spans"]
        span_names = [s["span_name"] for s in spans]
        assert "evidence_selection" in span_names

    def test_graph_mode_span_count(self, client):
        resp = client.post("/query", json={"query": DEMO_QUERIES["q1"], "mode": "graph"})
        spans = resp.json()["trace_spans"]
        assert len(spans) == 2

    def test_hybrid_mode_has_vector_graph_reranking_evidence_spans(self, client):
        resp = client.post("/query", json={"query": DEMO_QUERIES["q1"], "mode": "hybrid"})
        spans = resp.json()["trace_spans"]
        span_names = [s["span_name"] for s in spans]
        assert "vector_search" in span_names
        assert "graph_expansion" in span_names
        assert "reranking" in span_names
        assert "evidence_selection" in span_names

    def test_hybrid_mode_span_count(self, client):
        resp = client.post("/query", json={"query": DEMO_QUERIES["q1"], "mode": "hybrid"})
        spans = resp.json()["trace_spans"]
        assert len(spans) == 4

    def test_hybrid_semantic_has_semantic_interpretation_span(self, client):
        resp = client.post(
            "/query",
            json={"query": DEMO_QUERIES["q3"], "mode": "hybrid_with_semantic_model"},
        )
        spans = resp.json()["trace_spans"]
        span_names = [s["span_name"] for s in spans]
        assert "semantic_interpretation" in span_names

    def test_hybrid_semantic_span_count(self, client):
        resp = client.post(
            "/query",
            json={"query": DEMO_QUERIES["q3"], "mode": "hybrid_with_semantic_model"},
        )
        spans = resp.json()["trace_spans"]
        assert len(spans) == 5

    def test_evidence_selection_is_last_span(self, client):
        for mode in ("vector", "graph", "hybrid", "hybrid_with_semantic_model"):
            resp = client.post(
                "/query", json={"query": DEMO_QUERIES["q1"], "mode": mode}
            )
            spans = resp.json()["trace_spans"]
            assert spans[-1]["span_name"] == "evidence_selection", (
                f"Expected evidence_selection last for mode={mode}"
            )

    def test_all_spans_have_required_fields(self, client):
        resp = client.post("/query", json={"query": DEMO_QUERIES["q2"], "mode": "hybrid"})
        for span in resp.json()["trace_spans"]:
            assert "span_id" in span
            assert "span_name" in span
            assert "duration_ms" in span
            assert "inputs" in span
            assert "outputs" in span

    def test_all_span_durations_non_negative(self, client):
        resp = client.post("/query", json={"query": DEMO_QUERIES["q1"], "mode": "hybrid"})
        for span in resp.json()["trace_spans"]:
            assert span["duration_ms"] >= 0.0, (
                f"Span {span['span_name']} has negative duration: {span['duration_ms']}"
            )

    def test_span_ids_are_prefixed(self, client):
        resp = client.post("/query", json={"query": DEMO_QUERIES["q1"], "mode": "vector"})
        for span in resp.json()["trace_spans"]:
            assert span["span_id"].startswith("span:"), (
                f"Expected 'span:' prefix, got: {span['span_id']}"
            )

    def test_vector_search_span_outputs_hits_count(self, client):
        resp = client.post("/query", json={"query": DEMO_QUERIES["q1"], "mode": "vector"})
        spans = resp.json()["trace_spans"]
        vs_span = next(s for s in spans if s["span_name"] == "vector_search")
        assert "hits_count" in vs_span["outputs"]
        assert isinstance(vs_span["outputs"]["hits_count"], int)

    def test_evidence_selection_span_outputs_claims_count(self, client):
        resp = client.post("/query", json={"query": DEMO_QUERIES["q2"], "mode": "hybrid"})
        spans = resp.json()["trace_spans"]
        ev_span = next(s for s in spans if s["span_name"] == "evidence_selection")
        assert "claims_count" in ev_span["outputs"]
        assert ev_span["outputs"]["claims_count"] > 0

    def test_hybrid_plain_has_no_semantic_interpretation_span(self, client):
        resp = client.post("/query", json={"query": DEMO_QUERIES["q3"], "mode": "hybrid"})
        spans = resp.json()["trace_spans"]
        span_names = [s["span_name"] for s in spans]
        assert "semantic_interpretation" not in span_names


# ---------------------------------------------------------------------------
# Orchestration facade trace tests
# ---------------------------------------------------------------------------


class TestOrchestrationFacadeTrace:
    def test_run_query_returns_trace_spans(self):
        from orchestration import run_query

        result = run_query(DEMO_QUERIES["q1"], mode="hybrid")
        assert "trace_spans" in result
        assert isinstance(result["trace_spans"], list)
        assert len(result["trace_spans"]) > 0

    def test_run_query_hybrid_has_four_spans(self):
        from orchestration import run_query

        result = run_query(DEMO_QUERIES["q1"], mode="hybrid")
        assert len(result["trace_spans"]) == 4

    def test_run_query_vector_has_two_spans(self):
        from orchestration import run_query

        result = run_query(DEMO_QUERIES["q1"], mode="vector")
        assert len(result["trace_spans"]) == 2

    def test_run_query_semantic_has_five_spans(self):
        from orchestration import run_query

        result = run_query(DEMO_QUERIES["q3"], mode="hybrid_with_semantic_model")
        assert len(result["trace_spans"]) == 5

    def test_run_query_phase_is_12(self):
        from orchestration import run_query

        result = run_query(DEMO_QUERIES["q1"], mode="hybrid")
        assert result["phase"] == "12"
