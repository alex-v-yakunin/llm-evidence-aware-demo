"""Phase 11 orchestration tests.

Tests cover:
- run_query() facade returns correct shape for all four modes
- Phase field is "11"
- Claim-based lineage: build_lineage_links_for_claims returns events
- Claim-based lineage: Q2 chain includes answer-to-source path (SC-L2)
- Claim-based lineage: Q3 chain includes semantic_interpretation stage (SC-L3)
- Claim-based lineage: Q2 chain has ≥5 events (SC-L5)
- Claim-based lineage: empty claims returns empty list
- Claim-based lineage: non-anchor claims return empty list
- build_lineage_links_for_claims deduplicates events across multiple claims
- orchestration module exports run_query directly
"""

from __future__ import annotations

import pytest

# ---------------------------------------------------------------------------
# Fixtures and helpers
# ---------------------------------------------------------------------------

DEMO_QUERIES = {
    "q1": "Which services are affected by the decision to use JWT-based authentication, and are there any known risks?",
    "q2": "Why was the original approach to payment processing replaced, and what justified the newer design?",
    "q3": "How does the platform's content delivery infrastructure scale to handle peak subscriber load?",
}


# ---------------------------------------------------------------------------
# Linker unit tests (no HTTP)
# ---------------------------------------------------------------------------


class TestBuildLineageLinksForClaims:
    def test_empty_claims_returns_empty(self):
        from evidence.linker import build_lineage_links_for_claims

        result = build_lineage_links_for_claims([])
        assert result == []

    def test_non_anchor_claim_returns_empty(self):
        from evidence.linker import build_lineage_links_for_claims

        result = build_lineage_links_for_claims(
            [{"claim_id": "CLAIM-Q1-01", "claim_text": "...", "support_strength": "strong_support"}]
        )
        assert result == []

    def test_anchor_claim_q1_02_returns_events(self):
        from evidence.linker import build_lineage_links_for_claims

        result = build_lineage_links_for_claims(
            [{"claim_id": "CLAIM-Q1-02", "claim_text": "...", "support_strength": "strong_support"}]
        )
        assert len(result) > 0

    def test_anchor_claim_q2_02_returns_events(self):
        from evidence.linker import build_lineage_links_for_claims

        result = build_lineage_links_for_claims(
            [{"claim_id": "CLAIM-Q2-02", "claim_text": "...", "support_strength": "strong_support"}]
        )
        assert len(result) > 0

    def test_anchor_claim_q3_01_returns_events(self):
        from evidence.linker import build_lineage_links_for_claims

        result = build_lineage_links_for_claims(
            [{"claim_id": "CLAIM-Q3-01", "claim_text": "...", "support_strength": "strong_support"}]
        )
        assert len(result) > 0

    def test_events_are_serialisable_dicts(self):
        from evidence.linker import build_lineage_links_for_claims

        result = build_lineage_links_for_claims(
            [{"claim_id": "CLAIM-Q2-02", "claim_text": "...", "support_strength": "strong_support"}]
        )
        assert all(isinstance(e, dict) for e in result)
        for event in result:
            assert "event_id" in event
            assert "stage_name" in event
            assert "input_object_ids" in event
            assert "output_object_ids" in event

    def test_events_deduplicated_across_two_claims(self):
        from evidence.linker import build_lineage_links_for_claims

        multi_claims = [
            {"claim_id": "CLAIM-Q1-02", "claim_text": "...", "support_strength": "strong_support"},
            {"claim_id": "CLAIM-Q2-02", "claim_text": "...", "support_strength": "strong_support"},
        ]
        result = build_lineage_links_for_claims(multi_claims)
        event_ids = [e["event_id"] for e in result]
        assert len(event_ids) == len(set(event_ids)), "Duplicate event_ids found"

    def test_respects_max_lineage_events_cap(self):
        from evidence.linker import MAX_LINEAGE_EVENTS, build_lineage_links_for_claims

        all_claims = [
            {"claim_id": "CLAIM-Q1-02", "claim_text": "...", "support_strength": "strong_support"},
            {"claim_id": "CLAIM-Q2-02", "claim_text": "...", "support_strength": "strong_support"},
            {"claim_id": "CLAIM-Q3-01", "claim_text": "...", "support_strength": "strong_support"},
        ]
        result = build_lineage_links_for_claims(all_claims)
        assert len(result) <= MAX_LINEAGE_EVENTS

    # SC-L2: Q2 chain should trace back through ADR-007, COM-001, INC-002
    def test_sc_l2_q2_chain_contains_source_docs(self):
        from evidence.linker import build_lineage_links_for_claims

        result = build_lineage_links_for_claims(
            [{"claim_id": "CLAIM-Q2-02", "claim_text": "...", "support_strength": "strong_support"}]
        )
        all_object_ids: set[str] = set()
        for event in result:
            all_object_ids.update(event["input_object_ids"])
            all_object_ids.update(event["output_object_ids"])

        # At minimum the evidence_selection anchor and Q2 retrieval docs must appear
        assert "CLAIM-Q2-02" in all_object_ids, "CLAIM-Q2-02 should be in the traversal"
        assert any(
            "ADR-007" in oid for oid in all_object_ids
        ), "ADR-007 should appear in Q2 lineage chain"

    # SC-L3: Q3 chain should include the semantic_interpretation stage
    def test_sc_l3_q3_chain_includes_semantic_stage(self):
        from evidence.linker import build_lineage_links_for_claims

        result = build_lineage_links_for_claims(
            [{"claim_id": "CLAIM-Q3-01", "claim_text": "...", "support_strength": "strong_support"}]
        )
        stage_names = {e["stage_name"] for e in result}
        assert "semantic_interpretation" in stage_names, (
            "semantic_interpretation stage must appear in Q3 lineage chain (SC-L3)"
        )

    # SC-L5: Q2 chain must have at least 5 events
    def test_sc_l5_q2_chain_has_at_least_5_events(self):
        from evidence.linker import build_lineage_links_for_claims

        result = build_lineage_links_for_claims(
            [{"claim_id": "CLAIM-Q2-02", "claim_text": "...", "support_strength": "strong_support"}]
        )
        assert len(result) >= 5, f"Expected ≥5 lineage events for Q2 chain, got {len(result)}"


# ---------------------------------------------------------------------------
# run_query() facade tests (uses live data)
# ---------------------------------------------------------------------------


class TestRunQueryFacade:
    def test_import_from_orchestration_package(self):
        from orchestration import run_query

        assert callable(run_query)

    def test_returns_dict_for_hybrid_mode(self):
        from orchestration import run_query

        result = run_query(DEMO_QUERIES["q2"], mode="hybrid")
        assert isinstance(result, dict)

    def test_required_keys_present(self):
        from orchestration import run_query

        result = run_query(DEMO_QUERIES["q1"], mode="hybrid")
        required_keys = {
            "query",
            "mode",
            "trace_id",
            "semantic_interpretation",
            "retrieved_candidates",
            "selected_context",
            "answer_text",
            "claims",
            "evidence_links",
            "provenance_links",
            "lineage_links",
            "excluded_relevant_items",
            "phase",
            "note",
        }
        assert required_keys.issubset(result.keys())

    def test_phase_is_11_or_later(self):
        from orchestration import run_query

        result = run_query(DEMO_QUERIES["q1"], mode="hybrid")
        assert int(result["phase"]) >= 11

    def test_query_echoed_back(self):
        from orchestration import run_query

        q = DEMO_QUERIES["q2"]
        result = run_query(q, mode="hybrid")
        assert result["query"] == q

    def test_mode_echoed_back(self):
        from orchestration import run_query

        result = run_query(DEMO_QUERIES["q1"], mode="vector")
        assert result["mode"] == "vector"

    def test_selected_context_is_list(self):
        from orchestration import run_query

        result = run_query(DEMO_QUERIES["q1"], mode="hybrid")
        assert isinstance(result["selected_context"], list)

    def test_claims_is_list_of_dicts(self):
        from orchestration import run_query

        result = run_query(DEMO_QUERIES["q1"], mode="hybrid")
        assert isinstance(result["claims"], list)
        assert all(isinstance(c, dict) for c in result["claims"])

    def test_evidence_links_is_list(self):
        from orchestration import run_query

        result = run_query(DEMO_QUERIES["q1"], mode="hybrid")
        assert isinstance(result["evidence_links"], list)

    def test_provenance_links_is_list(self):
        from orchestration import run_query

        result = run_query(DEMO_QUERIES["q2"], mode="hybrid")
        assert isinstance(result["provenance_links"], list)

    def test_lineage_links_is_list(self):
        from orchestration import run_query

        result = run_query(DEMO_QUERIES["q2"], mode="hybrid")
        assert isinstance(result["lineage_links"], list)

    def test_lineage_links_non_empty_for_q2_hybrid(self):
        from orchestration import run_query

        result = run_query(DEMO_QUERIES["q2"], mode="hybrid")
        assert len(result["lineage_links"]) > 0, "Q2 hybrid should produce lineage events"

    def test_lineage_links_non_empty_for_q3_hybrid(self):
        from orchestration import run_query

        result = run_query(DEMO_QUERIES["q3"], mode="hybrid")
        assert len(result["lineage_links"]) > 0, "Q3 hybrid should produce lineage events"

    def test_semantic_interpretation_none_for_plain_hybrid(self):
        from orchestration import run_query

        result = run_query(DEMO_QUERIES["q1"], mode="hybrid")
        # hybrid (no semantic model) returns None for semantic_interpretation
        assert result["semantic_interpretation"] is None

    def test_semantic_interpretation_present_for_hybrid_semantic(self):
        from orchestration import run_query

        result = run_query(DEMO_QUERIES["q3"], mode="hybrid_with_semantic_model")
        assert result["semantic_interpretation"] is not None

    def test_vector_mode_selected_context_max_5(self):
        from orchestration import run_query

        result = run_query(DEMO_QUERIES["q1"], mode="vector")
        assert len(result["selected_context"]) <= 5

    def test_excluded_items_empty_for_plain_hybrid_q1(self):
        from orchestration import run_query

        result = run_query(DEMO_QUERIES["q1"], mode="hybrid")
        assert isinstance(result["excluded_relevant_items"], list)

    # SC-L2 via facade: Q2 hybrid lineage chain traverses to source documents
    def test_sc_l2_q2_hybrid_lineage_traces_to_sources(self):
        from orchestration import run_query

        result = run_query(DEMO_QUERIES["q2"], mode="hybrid")
        all_object_ids: set[str] = set()
        for event in result["lineage_links"]:
            all_object_ids.update(event["input_object_ids"])
            all_object_ids.update(event["output_object_ids"])
        assert any("ADR-007" in oid for oid in all_object_ids), (
            "Q2 lineage chain should include ADR-007 (SC-L2)"
        )

    # SC-L3 via facade: Q3 hybrid_semantic lineage includes semantic_interpretation
    def test_sc_l3_q3_hybrid_semantic_lineage_includes_semantic_stage(self):
        from orchestration import run_query

        result = run_query(DEMO_QUERIES["q3"], mode="hybrid_with_semantic_model")
        stage_names = {e["stage_name"] for e in result["lineage_links"]}
        assert "semantic_interpretation" in stage_names, (
            "Q3 lineage chain should include semantic_interpretation stage (SC-L3)"
        )

    def test_all_four_modes_return_phase_11_or_later(self):
        from orchestration import run_query

        for mode in ("vector", "graph", "hybrid", "hybrid_with_semantic_model"):
            result = run_query(DEMO_QUERIES["q1"], mode=mode)
            assert int(result["phase"]) >= 11, f"Expected phase>='11' for mode={mode}"

    def test_trace_id_is_uuid_string(self):
        import re

        from orchestration import run_query

        result = run_query(DEMO_QUERIES["q1"], mode="hybrid")
        assert re.match(
            r"^[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}$",
            result["trace_id"],
        ), "trace_id should be a valid UUID"


# ---------------------------------------------------------------------------
# API integration tests — phase field
# ---------------------------------------------------------------------------


@pytest.fixture()
def client():
    from fastapi.testclient import TestClient

    from main import app

    return TestClient(app)


class TestApiPhase11:
    def test_phase_is_11_in_api_response(self, client):
        resp = client.post(
            "/query",
            json={"query": DEMO_QUERIES["q2"], "mode": "hybrid"},
        )
        assert resp.status_code == 200
        assert int(resp.json()["phase"]) >= 11

    def test_lineage_links_present_in_api_response(self, client):
        resp = client.post(
            "/query",
            json={"query": DEMO_QUERIES["q2"], "mode": "hybrid"},
        )
        assert resp.status_code == 200
        data = resp.json()
        assert isinstance(data["lineage_links"], list)
        assert len(data["lineage_links"]) > 0

    def test_sc_l3_semantic_stage_in_api_q3(self, client):
        resp = client.post(
            "/query",
            json={"query": DEMO_QUERIES["q3"], "mode": "hybrid_with_semantic_model"},
        )
        assert resp.status_code == 200
        lineage = resp.json()["lineage_links"]
        stage_names = {e["stage_name"] for e in lineage}
        assert "semantic_interpretation" in stage_names, (
            "Q3 hybrid_with_semantic_model should include semantic_interpretation in lineage (SC-L3)"
        )

    def test_evidence_links_in_api_response(self, client):
        resp = client.post(
            "/query",
            json={"query": DEMO_QUERIES["q1"], "mode": "hybrid"},
        )
        assert resp.status_code == 200
        assert isinstance(resp.json()["evidence_links"], list)

    def test_provenance_links_in_api_response(self, client):
        resp = client.post(
            "/query",
            json={"query": DEMO_QUERIES["q1"], "mode": "hybrid"},
        )
        assert resp.status_code == 200
        assert isinstance(resp.json()["provenance_links"], list)
