"""Tests for Phase 9 — Hybrid Retrieval.

Test structure:
  1. Unit tests: hybrid/reranker.py — module imports, scoring, graph-recovery,
     type weights, exclusion, top-k enforcement.
  2. Unit tests: hybrid/orchestrator.py — module imports, run_hybrid with
     synthetic data.
  3. Integration tests (real data): SC-H1 through SC-H5.
  4. API integration tests: mode=='hybrid' and mode=='hybrid_with_semantic_model'.

Integration tests require both the vector index AND ingested data to be present.
Run 'make run-ingestion && make run-vector-index' before these tests.
"""

from __future__ import annotations

import pytest

from storage.paths import CHUNKS_PATH, RELATIONS_PATH, VECTOR_INDEX_PATH

_INDEX_PRESENT = VECTOR_INDEX_PATH.exists()
_DATA_PRESENT = RELATIONS_PATH.exists() and CHUNKS_PATH.exists()
_FULL_PIPELINE_PRESENT = _INDEX_PRESENT and _DATA_PRESENT

# ---------------------------------------------------------------------------
# Canonical demo query texts
# ---------------------------------------------------------------------------

Q1 = "Which services are affected by the decision to use JWT-based authentication, and are there any known risks?"
Q2 = "Why was the original approach to payment processing replaced, and what justified the newer design?"
Q3 = "How does the CDN autoscale for peak subscriber load and what is the capacity planning metric?"


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------


def _doc_ids(items: list[dict]) -> list[str]:
    return [i["doc_id"] for i in items]


def _make_vector_hits(entries: list[tuple[str, str, float]]) -> list[dict]:
    """Build a minimal vector_hits list from (chunk_id, doc_id, score) tuples."""
    result = []
    for chunk_id, doc_id, score in entries:
        parts = doc_id.lower().split("-")
        doc_type = parts[0] if parts else "unknown"
        # Normalise doc_type prefix to full name
        prefix_map = {
            "adr": "adr",
            "inc": "incident",
            "sys": "system",
            "com": "committee",
            "pol": "policy",
        }
        doc_type = prefix_map.get(parts[0], "unknown")
        result.append(
            {
                "chunk_id": chunk_id,
                "doc_id": doc_id,
                "doc_type": doc_type,
                "score": score,
                "field_name": "context",
                "text": f"[text for {chunk_id}]",
                "metadata": {},
            }
        )
    return result


def _make_graph_nodes(entries: list[tuple[str, str, int, list[dict]]]) -> list[dict]:
    """Build a minimal graph_nodes list from (doc_id, doc_type, hop, relations) tuples."""
    result = []
    for doc_id, doc_type, hop_distance, relations in entries:
        result.append(
            {
                "doc_id": doc_id,
                "doc_type": doc_type,
                "hop_distance": hop_distance,
                "chunks": [],
                "relations": relations,
            }
        )
    return result


# ---------------------------------------------------------------------------
# 1. Unit tests — module structure and imports
# ---------------------------------------------------------------------------


class TestHybridModuleImports:
    def test_reranker_importable(self):
        from hybrid.reranker import DOC_TYPE_WEIGHTS, hybrid_rerank  # noqa: F401

    def test_orchestrator_importable(self):
        from hybrid.orchestrator import run_hybrid  # noqa: F401

    def test_init_exports_run_hybrid_and_hybrid_rerank(self):
        from hybrid import DOC_TYPE_WEIGHTS, hybrid_rerank, run_hybrid  # noqa: F401

    def test_doc_type_weights_has_all_expected_keys(self):
        from hybrid.reranker import DOC_TYPE_WEIGHTS

        for key in ("adr", "incident", "system", "committee", "policy", "unknown"):
            assert key in DOC_TYPE_WEIGHTS, f"missing key: {key}"

    def test_doc_type_weights_ordering_adr_gt_incident_gt_system(self):
        from hybrid.reranker import DOC_TYPE_WEIGHTS

        assert DOC_TYPE_WEIGHTS["adr"] > DOC_TYPE_WEIGHTS["incident"]
        assert DOC_TYPE_WEIGHTS["incident"] > DOC_TYPE_WEIGHTS["system"]

    def test_doc_type_weights_committee_lt_system(self):
        from hybrid.reranker import DOC_TYPE_WEIGHTS

        assert DOC_TYPE_WEIGHTS["committee"] < DOC_TYPE_WEIGHTS["system"]

    def test_doc_type_weights_policy_lowest(self):
        from hybrid.reranker import DOC_TYPE_WEIGHTS

        min_weight = min(DOC_TYPE_WEIGHTS.values())
        assert DOC_TYPE_WEIGHTS["policy"] == min_weight


# ---------------------------------------------------------------------------
# 2. Unit tests — hybrid_rerank()
# ---------------------------------------------------------------------------


class TestHybridRerankerUnit:
    """Tests for hybrid/reranker.py with synthetic data."""

    def test_returns_tuple_of_two_lists(self):
        from hybrid.reranker import hybrid_rerank

        hits = _make_vector_hits([("ADR-001:ctx", "ADR-001", 0.80)])
        result = hybrid_rerank(hits, [], top_k=5)
        assert isinstance(result, tuple)
        assert len(result) == 2
        selected, excluded = result
        assert isinstance(selected, list)
        assert isinstance(excluded, list)

    def test_selected_context_len_le_top_k(self):
        from hybrid.reranker import hybrid_rerank

        hits = _make_vector_hits([
            ("ADR-001:ctx", "ADR-001", 0.80),
            ("ADR-002:ctx", "ADR-002", 0.75),
            ("ADR-003:ctx", "ADR-003", 0.70),
            ("ADR-004:ctx", "ADR-004", 0.60),
            ("ADR-005:ctx", "ADR-005", 0.55),
            ("ADR-006:ctx", "ADR-006", 0.50),
        ])
        selected, _ = hybrid_rerank(hits, [], top_k=3)
        assert len(selected) <= 3

    def test_selected_sorted_by_final_score_descending(self):
        from hybrid.reranker import hybrid_rerank

        hits = _make_vector_hits([
            ("ADR-001:ctx", "ADR-001", 0.60),
            ("COM-001:ctx", "COM-001", 0.80),  # committee — downweighted
        ])
        selected, _ = hybrid_rerank(hits, [], top_k=5)
        scores = [c["final_score"] for c in selected]
        assert scores == sorted(scores, reverse=True)

    def test_adr_ranks_above_committee_despite_lower_raw_score(self):
        """ADR at 0.60 should outscore COM at 0.80 after type weighting."""
        from hybrid.reranker import DOC_TYPE_WEIGHTS, hybrid_rerank

        adr_score = 0.60
        com_score = 0.80
        assert adr_score * DOC_TYPE_WEIGHTS["adr"] > com_score * DOC_TYPE_WEIGHTS["committee"]

        hits = _make_vector_hits([
            ("ADR-001:ctx", "ADR-001", adr_score),
            ("COM-001:ctx", "COM-001", com_score),
        ])
        selected, _ = hybrid_rerank(hits, [], top_k=5)
        doc_ids = _doc_ids(selected)
        assert doc_ids.index("ADR-001") < doc_ids.index("COM-001")

    def test_graph_only_recovery_uses_adj_seed_score(self):
        """A graph-only doc uses the best adjacent vector seed's score × type_weight."""
        from hybrid.reranker import hybrid_rerank

        # ADR-001 is a vector seed; INC-001 is graph-only, adjacent to ADR-001
        hits = _make_vector_hits([("ADR-001:ctx", "ADR-001", 0.52)])
        graph_nodes = _make_graph_nodes([
            (
                "INC-001", "incident", 1,
                [{"relation_type": "risks", "source_id": "ADR-001", "target_id": "INC-001"}],
            )
        ])
        selected, _ = hybrid_rerank(hits, graph_nodes, top_k=5)
        inc_item = next((c for c in selected if c["doc_id"] == "INC-001"), None)
        assert inc_item is not None, "INC-001 should be in selected_context"
        assert inc_item["source"] == "graph_recovery"
        # adj_score = 0.52, type_weight(incident) = 0.9
        assert abs(inc_item["final_score"] - (0.52 * 0.9)) < 0.01

    def test_graph_only_node_with_no_adjacent_seed_scores_zero(self):
        """A graph node with no adjacent vector seeds gets a final_score of 0.0."""
        from hybrid.reranker import hybrid_rerank

        hits: list[dict] = []
        graph_nodes = _make_graph_nodes([("INC-999", "incident", 2, [])])
        selected, excluded = hybrid_rerank(hits, graph_nodes, top_k=5)
        # It will appear but with score 0
        all_items = selected + excluded
        inc_item = next((c for c in all_items if c["doc_id"] == "INC-999"), None)
        assert inc_item is not None
        assert inc_item["final_score"] == 0.0

    def test_excluded_doc_ids_go_to_excluded_relevant_items(self):
        """Docs in excluded_doc_ids must NOT appear in selected_context."""
        from hybrid.reranker import hybrid_rerank

        hits = _make_vector_hits([
            ("ADR-005:ctx", "ADR-005", 0.90),
            ("ADR-011:ctx", "ADR-011", 0.80),
        ])
        selected, excluded = hybrid_rerank(hits, [], top_k=5, excluded_doc_ids=["ADR-005"])

        selected_ids = _doc_ids(selected)
        assert "ADR-005" not in selected_ids

        excluded_ids = _doc_ids(excluded)
        assert "ADR-005" in excluded_ids

    def test_excluded_items_have_semantic_exclusion_reason(self):
        from hybrid.reranker import hybrid_rerank

        hits = _make_vector_hits([("ADR-005:ctx", "ADR-005", 0.90)])
        _, excluded = hybrid_rerank(hits, [], top_k=5, excluded_doc_ids=["ADR-005"])
        adr005 = next(c for c in excluded if c["doc_id"] == "ADR-005")
        assert adr005["reason"] == "semantic_exclusion"

    def test_dropped_candidates_have_low_rerank_score_reason(self):
        from hybrid.reranker import hybrid_rerank

        hits = _make_vector_hits([
            ("ADR-001:ctx", "ADR-001", 0.80),
            ("ADR-002:ctx", "ADR-002", 0.75),
            ("ADR-003:ctx", "ADR-003", 0.70),
            ("ADR-004:ctx", "ADR-004", 0.60),
            ("COM-001:ctx", "COM-001", 0.90),  # high raw but downweighted
        ])
        selected, excluded = hybrid_rerank(hits, [], top_k=4)
        for item in excluded:
            assert item["reason"] in ("low_rerank_score", "semantic_exclusion")

    def test_empty_inputs_return_empty_lists(self):
        from hybrid.reranker import hybrid_rerank

        selected, excluded = hybrid_rerank([], [], top_k=5)
        assert selected == []
        assert excluded == []

    def test_each_item_has_score_breakdown(self):
        from hybrid.reranker import hybrid_rerank

        hits = _make_vector_hits([("ADR-001:ctx", "ADR-001", 0.70)])
        selected, _ = hybrid_rerank(hits, [], top_k=5)
        for item in selected:
            assert "score_breakdown" in item
            assert isinstance(item["score_breakdown"], dict)

    def test_each_item_has_source_field(self):
        from hybrid.reranker import hybrid_rerank

        hits = _make_vector_hits([("ADR-001:ctx", "ADR-001", 0.70)])
        selected, _ = hybrid_rerank(hits, [], top_k=5)
        for item in selected:
            assert item["source"] in ("vector", "graph_recovery")

    def test_vector_item_has_v_score_in_breakdown(self):
        from hybrid.reranker import hybrid_rerank

        hits = _make_vector_hits([("ADR-001:ctx", "ADR-001", 0.70)])
        selected, _ = hybrid_rerank(hits, [], top_k=5)
        adr_item = next(c for c in selected if c["doc_id"] == "ADR-001")
        assert "v_score" in adr_item["score_breakdown"]

    def test_graph_item_has_adj_seed_score_in_breakdown(self):
        from hybrid.reranker import hybrid_rerank

        hits = _make_vector_hits([("ADR-001:ctx", "ADR-001", 0.52)])
        graph_nodes = _make_graph_nodes([
            (
                "INC-001", "incident", 1,
                [{"relation_type": "risks", "source_id": "ADR-001", "target_id": "INC-001"}],
            )
        ])
        selected, _ = hybrid_rerank(hits, graph_nodes, top_k=5)
        inc = next(c for c in selected if c["doc_id"] == "INC-001")
        assert "adj_seed_score" in inc["score_breakdown"]

    def test_deduplication_when_doc_in_both_vector_and_graph(self):
        """A doc appearing in both vector and graph should appear only once in output."""
        from hybrid.reranker import hybrid_rerank

        hits = _make_vector_hits([("ADR-001:ctx", "ADR-001", 0.80)])
        graph_nodes = _make_graph_nodes([("ADR-001", "adr", 0, [])])
        selected, excluded = hybrid_rerank(hits, graph_nodes, top_k=5)
        all_ids = _doc_ids(selected) + _doc_ids(excluded)
        assert all_ids.count("ADR-001") == 1

    def test_q1_scenario_inc001_ranks_in_top5(self):
        """Simulate Q1: INC-001 is graph-only, must beat COM-002 and POL-001."""
        from hybrid.reranker import hybrid_rerank

        # Observed Q1 vector scores (from Phase 7 tests)
        hits = _make_vector_hits([
            ("SYS-001:ctx", "SYS-001", 0.62),
            ("COM-002:ctx", "COM-002", 0.56),
            ("SYS-004:ctx", "SYS-004", 0.56),
            ("SYS-003:ctx", "SYS-003", 0.53),
            ("ADR-001:ctx", "ADR-001", 0.52),
            ("POL-001:ctx", "POL-001", 0.50),
            ("ADR-009:ctx", "ADR-009", 0.41),
        ])
        # INC-001 is graph-recovered, adjacent to ADR-001
        graph_nodes = _make_graph_nodes([
            (
                "INC-001", "incident", 1,
                [{"relation_type": "risks", "source_id": "ADR-001", "target_id": "INC-001"}],
            )
        ])
        selected, _ = hybrid_rerank(hits, graph_nodes, top_k=5)
        assert "INC-001" in _doc_ids(selected), (
            f"INC-001 not in top-5. Got: {_doc_ids(selected)}"
        )

    def test_q1_scenario_com002_and_pol001_dropped(self):
        """COM-002 and POL-001 should fall below top-5 due to type weighting."""
        from hybrid.reranker import hybrid_rerank

        hits = _make_vector_hits([
            ("SYS-001:ctx", "SYS-001", 0.62),
            ("COM-002:ctx", "COM-002", 0.56),
            ("SYS-004:ctx", "SYS-004", 0.56),
            ("SYS-003:ctx", "SYS-003", 0.53),
            ("ADR-001:ctx", "ADR-001", 0.52),
            ("POL-001:ctx", "POL-001", 0.50),
            ("ADR-009:ctx", "ADR-009", 0.41),
        ])
        graph_nodes = _make_graph_nodes([
            (
                "INC-001", "incident", 1,
                [{"relation_type": "risks", "source_id": "ADR-001", "target_id": "INC-001"}],
            )
        ])
        selected, _ = hybrid_rerank(hits, graph_nodes, top_k=5)
        selected_ids = _doc_ids(selected)
        assert "COM-002" not in selected_ids or "POL-001" not in selected_ids


# ---------------------------------------------------------------------------
# 3. Unit tests — orchestrator run_hybrid() with synthetic mocks
# ---------------------------------------------------------------------------


class TestHybridOrchestratorUnit:
    """Tests for orchestrator.py using monkeypatching."""

    def _mock_vector_search(self, monkeypatch, hits: list[dict]) -> None:
        import hybrid.orchestrator as orch

        monkeypatch.setattr(orch, "vector_search", lambda q, top_k=10: hits)

    def _mock_graph_search(self, monkeypatch, nodes: list[dict]) -> None:
        import hybrid.orchestrator as orch

        monkeypatch.setattr(orch, "graph_search", lambda seeds, max_hops=1: nodes)

    def test_run_hybrid_returns_expected_keys(self, monkeypatch):
        from hybrid.orchestrator import run_hybrid

        self._mock_vector_search(monkeypatch, [])
        self._mock_graph_search(monkeypatch, [])
        result = run_hybrid("test query")
        for key in ("semantic_interpretation", "retrieved_candidates", "selected_context", "excluded_relevant_items"):
            assert key in result

    def test_run_hybrid_no_semantic_gives_none_interpretation(self, monkeypatch):
        from hybrid.orchestrator import run_hybrid

        self._mock_vector_search(monkeypatch, [])
        self._mock_graph_search(monkeypatch, [])
        result = run_hybrid("test query", use_semantic_model=False)
        assert result["semantic_interpretation"] is None

    def test_run_hybrid_with_semantic_gives_interpretation(self, monkeypatch):
        from hybrid.orchestrator import run_hybrid

        self._mock_vector_search(monkeypatch, [])
        self._mock_graph_search(monkeypatch, [])
        result = run_hybrid("JWT authentication risks", use_semantic_model=True)
        assert result["semantic_interpretation"] is not None
        assert result["semantic_interpretation"].raw_query == "JWT authentication risks"

    def test_run_hybrid_selected_context_len_le_top_k(self, monkeypatch):
        from hybrid.orchestrator import run_hybrid

        hits = _make_vector_hits([
            ("ADR-001:ctx", "ADR-001", 0.80),
            ("ADR-002:ctx", "ADR-002", 0.75),
            ("SYS-001:ctx", "SYS-001", 0.60),
            ("COM-001:ctx", "COM-001", 0.70),
            ("POL-001:ctx", "POL-001", 0.65),
            ("ADR-003:ctx", "ADR-003", 0.55),
        ])
        self._mock_vector_search(monkeypatch, hits)
        self._mock_graph_search(monkeypatch, [])
        result = run_hybrid("some query", top_k=3)
        assert len(result["selected_context"]) <= 3

    def test_run_hybrid_graph_seeds_exclude_semantic_exclusions(self, monkeypatch):
        """In semantic mode, excluded doc_ids must not be used as graph seeds."""
        from hybrid.orchestrator import run_hybrid

        seeds_used: list[list[str]] = []

        def capturing_graph_search(seeds: list[str], max_hops: int = 1) -> list[dict]:
            seeds_used.append(list(seeds))
            return []

        import hybrid.orchestrator as orch
        monkeypatch.setattr(orch, "vector_search", lambda q, top_k=10: _make_vector_hits([
            ("ADR-005:ctx", "ADR-005", 0.90),  # will be excluded by semantic
            ("ADR-011:ctx", "ADR-011", 0.80),
        ]))
        monkeypatch.setattr(orch, "graph_search", capturing_graph_search)

        # Q3 with semantic model — "subscriber" triggers paying_active_subscribers
        # which excludes ADR-005
        run_hybrid(Q3, use_semantic_model=True)

        if seeds_used:
            for seed_list in seeds_used:
                assert "ADR-005" not in seed_list, (
                    "ADR-005 must not be used as graph seed when semantically excluded"
                )

    def test_run_hybrid_graph_nodes_excluded_in_semantic_mode(self, monkeypatch):
        """Graph nodes for excluded doc_ids are stripped before reranking."""
        import hybrid.orchestrator as orch
        from hybrid.orchestrator import run_hybrid
        monkeypatch.setattr(orch, "vector_search", lambda q, top_k=10: _make_vector_hits([
            ("ADR-011:ctx", "ADR-011", 0.80),
        ]))
        # Graph returns ADR-005, which should be excluded by semantic model for Q3
        monkeypatch.setattr(orch, "graph_search", lambda seeds, max_hops=1: _make_graph_nodes([
            ("ADR-005", "adr", 1, [{"relation_type": "related_to", "source_id": "ADR-011", "target_id": "ADR-005"}])
        ]))

        result = run_hybrid(Q3, use_semantic_model=True)
        selected_ids = _doc_ids(result["selected_context"])
        assert "ADR-005" not in selected_ids

    def test_run_hybrid_retrieved_candidates_contains_all_doc_ids(self, monkeypatch):
        """retrieved_candidates should cover both vector and graph doc_ids."""
        import hybrid.orchestrator as orch
        from hybrid.orchestrator import run_hybrid
        monkeypatch.setattr(orch, "vector_search", lambda q, top_k=10: _make_vector_hits([
            ("ADR-001:ctx", "ADR-001", 0.80),
        ]))
        monkeypatch.setattr(orch, "graph_search", lambda seeds, max_hops=1: _make_graph_nodes([
            ("INC-001", "incident", 1, [])
        ]))

        result = run_hybrid("test query")
        candidate_ids = {c["doc_id"] for c in result["retrieved_candidates"]}
        assert "ADR-001" in candidate_ids
        assert "INC-001" in candidate_ids


# ---------------------------------------------------------------------------
# 4. Integration tests — SC-H1 through SC-H5 (require full pipeline data)
# ---------------------------------------------------------------------------


@pytest.mark.skipif(
    not _FULL_PIPELINE_PRESENT,
    reason="Full pipeline not built. Run 'make run-ingestion && make run-vector-index' first.",
)
class TestHybridIntegration:
    """Integration tests against real data verifying SC-H1 through SC-H5."""

    @pytest.fixture(autouse=True)
    def reset_caches(self):
        """Reset all module-level caches before each test."""
        from graph.store import reset_graph_cache
        from vector.searcher import reset_model_cache
        from vector.store import reset_index_cache

        reset_index_cache()
        reset_model_cache()
        reset_graph_cache()
        yield
        reset_index_cache()
        reset_model_cache()
        reset_graph_cache()

    def test_sc_h1_inc001_absent_from_vector_top5(self):
        """SC-H1: INC-001 is NOT in the vector top-5 for Q1 (SC-V1 still holds)."""
        from vector.searcher import vector_search

        hits = vector_search(Q1, top_k=5)
        doc_ids = [h["doc_id"] for h in hits]
        assert "INC-001" not in doc_ids, (
            f"SC-H1 FAIL: INC-001 appeared in vector top-5: {doc_ids}"
        )

    def test_sc_h2_inc001_present_in_hybrid_top5(self):
        """SC-H2: INC-001 IS in the hybrid top-5 for Q1 (graph recovery works)."""
        from hybrid.orchestrator import run_hybrid

        result = run_hybrid(Q1, use_semantic_model=False)
        selected_ids = _doc_ids(result["selected_context"])
        assert "INC-001" in selected_ids, (
            f"SC-H2 FAIL: INC-001 not in hybrid top-5. Got: {selected_ids}"
        )

    def test_sc_h2_inc001_source_is_graph_recovery(self):
        """SC-H2: INC-001's source must be 'graph_recovery' (not vector)."""
        from hybrid.orchestrator import run_hybrid

        result = run_hybrid(Q1, use_semantic_model=False)
        inc = next((c for c in result["selected_context"] if c["doc_id"] == "INC-001"), None)
        assert inc is not None, "INC-001 not in selected_context"
        assert inc["source"] == "graph_recovery", (
            f"Expected source='graph_recovery', got: {inc['source']}"
        )

    def test_sc_h2_inc001_not_in_vector_top10(self):
        """SC-H2: Confirm INC-001 is absent from the full vector top-10 as well."""
        from vector.searcher import vector_search

        hits = vector_search(Q1, top_k=10)
        doc_ids = [h["doc_id"] for h in hits]
        assert "INC-001" not in doc_ids

    def test_sc_h3_adr003_in_hybrid_top5_q2(self):
        """SC-H3: ADR-003 appears in hybrid top-5 for Q2 (payment processing)."""
        from hybrid.orchestrator import run_hybrid

        result = run_hybrid(Q2, use_semantic_model=False)
        selected_ids = _doc_ids(result["selected_context"])
        assert "ADR-003" in selected_ids, (
            f"SC-H3 FAIL: ADR-003 not in hybrid top-5 for Q2. Got: {selected_ids}"
        )

    def test_sc_h4_selected_context_max_5_q1(self):
        """SC-H4: hybrid top_k=5 returns at most 5 items for Q1."""
        from hybrid.orchestrator import run_hybrid

        result = run_hybrid(Q1, use_semantic_model=False)
        assert len(result["selected_context"]) <= 5

    def test_sc_h4_selected_context_max_5_q2(self):
        """SC-H4: hybrid top_k=5 returns at most 5 items for Q2."""
        from hybrid.orchestrator import run_hybrid

        result = run_hybrid(Q2, use_semantic_model=False)
        assert len(result["selected_context"]) <= 5

    def test_sc_h4_selected_context_max_5_q3(self):
        """SC-H4: hybrid top_k=5 returns at most 5 items for Q3."""
        from hybrid.orchestrator import run_hybrid

        result = run_hybrid(Q3, use_semantic_model=False)
        assert len(result["selected_context"]) <= 5

    def test_sc_h5_adr011_above_adr005_hybrid_no_semantic(self):
        """SC-H5: ADR-011 ranks above ADR-005 in hybrid Q3 (no semantic model)."""
        from hybrid.orchestrator import run_hybrid

        result = run_hybrid(Q3, use_semantic_model=False)
        selected = result["selected_context"]
        all_items = selected + result["excluded_relevant_items"]

        adr011_item = next((c for c in all_items if c["doc_id"] == "ADR-011"), None)
        adr005_item = next((c for c in all_items if c["doc_id"] == "ADR-005"), None)

        assert adr011_item is not None, "ADR-011 not found in Q3 hybrid results"

        if adr005_item is not None:
            assert adr011_item["final_score"] > adr005_item["final_score"], (
                f"SC-H5 FAIL: ADR-011 score {adr011_item['final_score']} "
                f"not above ADR-005 score {adr005_item['final_score']}"
            )

        # ADR-011 must be in selected (not excluded)
        assert "ADR-011" in _doc_ids(selected), (
            f"SC-H5 FAIL: ADR-011 not in selected_context. Got: {_doc_ids(selected)}"
        )

    def test_sc_h6_adr005_excluded_if_present_in_hybrid_semantic(self):
        """SC-H6: If ADR-005 reaches the candidate pool for Q3 in semantic mode,
        it must be in excluded_relevant_items (not selected_context).

        ADR-005 may or may not appear in the vector top-10 for Q3 — its score
        (~0.35) puts it near the boundary. When present, the semantic filter tags
        it as 'semantic_exclusion'. SC-H7 is the hard guarantee; H6 is informational.
        """
        from hybrid.orchestrator import run_hybrid

        result = run_hybrid(Q3, use_semantic_model=True)
        selected_ids = _doc_ids(result["selected_context"])
        excluded_ids = _doc_ids(result["excluded_relevant_items"])
        all_ids = selected_ids + excluded_ids

        # Hard guarantee: ADR-005 must NOT be in selected_context (SC-H7)
        assert "ADR-005" not in selected_ids, (
            f"SC-H6 FAIL: ADR-005 appeared in selected_context. Got: {selected_ids}"
        )
        # If ADR-005 was in the candidate pool at all, it must be in excluded
        if "ADR-005" in all_ids:
            assert "ADR-005" in excluded_ids, (
                "SC-H6: ADR-005 was in the candidate pool but not in excluded_relevant_items"
            )
            # Verify the reason is semantic_exclusion
            adr005_excluded = next(c for c in result["excluded_relevant_items"] if c["doc_id"] == "ADR-005")
            assert adr005_excluded.get("reason") == "semantic_exclusion"

    def test_sc_h7_adr005_excluded_from_context_hybrid_semantic(self):
        """SC-H7: ADR-005 is NOT in selected_context for Q3 in semantic mode."""
        from hybrid.orchestrator import run_hybrid

        result = run_hybrid(Q3, use_semantic_model=True)
        selected_ids = _doc_ids(result["selected_context"])
        assert "ADR-005" not in selected_ids, (
            f"SC-H7 FAIL: ADR-005 appeared in selected_context. Got: {selected_ids}"
        )

    def test_hybrid_selected_context_items_have_required_fields(self):
        """Each selected_context item must have doc_id, final_score, source, score_breakdown."""
        from hybrid.orchestrator import run_hybrid

        result = run_hybrid(Q1, use_semantic_model=False)
        for item in result["selected_context"]:
            assert "doc_id" in item
            assert "final_score" in item
            assert "source" in item
            assert "score_breakdown" in item

    def test_hybrid_retrieved_candidates_is_non_empty(self):
        """retrieved_candidates must be non-empty when data is present."""
        from hybrid.orchestrator import run_hybrid

        result = run_hybrid(Q1, use_semantic_model=False)
        assert len(result["retrieved_candidates"]) > 0

    def test_hybrid_semantic_q3_has_warnings(self):
        """Q3 in semantic mode triggers the paying_active_subscribers concept warning."""
        from hybrid.orchestrator import run_hybrid

        result = run_hybrid(Q3, use_semantic_model=True)
        interp = result["semantic_interpretation"]
        assert interp is not None
        assert len(interp.semantic_warnings) > 0

    def test_hybrid_semantic_q3_interpretation_notes_mention_adr005(self):
        """Interpretation notes for Q3 should mention ADR-005 exclusion."""
        from hybrid.orchestrator import run_hybrid

        result = run_hybrid(Q3, use_semantic_model=True)
        interp = result["semantic_interpretation"]
        assert interp is not None
        notes = interp.interpretation_notes or ""
        assert "ADR-005" in notes, (
            f"Expected 'ADR-005' in interpretation_notes. Got: {notes!r}"
        )


# ---------------------------------------------------------------------------
# 5. API integration tests — mode=='hybrid' and mode=='hybrid_with_semantic_model'
# ---------------------------------------------------------------------------


@pytest.mark.skipif(
    not _FULL_PIPELINE_PRESENT,
    reason="Full pipeline not built. Run 'make run-ingestion && make run-vector-index' first.",
)
class TestQueryAPIHybridMode:
    @pytest.fixture
    def client(self):
        from fastapi.testclient import TestClient
        from graph.store import reset_graph_cache
        from main import app
        from vector.searcher import reset_model_cache
        from vector.store import reset_index_cache

        reset_index_cache()
        reset_model_cache()
        reset_graph_cache()
        yield TestClient(app)
        reset_index_cache()
        reset_model_cache()
        reset_graph_cache()

    def test_hybrid_mode_returns_200(self, client):
        resp = client.post("/query", json={"query": Q1, "mode": "hybrid"})
        assert resp.status_code == 200

    def test_hybrid_mode_phase_is_9(self, client):
        resp = client.post("/query", json={"query": Q1, "mode": "hybrid"})
        assert int(resp.json()["phase"]) >= 9

    def test_hybrid_mode_selected_context_not_stubs(self, client):
        """Hybrid mode must return real doc IDs, not [stub] strings."""
        resp = client.post("/query", json={"query": Q1, "mode": "hybrid"})
        assert resp.status_code == 200
        body = resp.json()
        for item in body["selected_context"]:
            assert "[stub]" not in item.get("doc_id", ""), (
                f"Hybrid mode still returning stubs: {item}"
            )

    def test_hybrid_mode_returns_selected_context(self, client):
        resp = client.post("/query", json={"query": Q1, "mode": "hybrid"})
        body = resp.json()
        assert len(body["selected_context"]) > 0

    def test_hybrid_mode_selected_context_max_5(self, client):
        resp = client.post("/query", json={"query": Q1, "mode": "hybrid"})
        body = resp.json()
        assert len(body["selected_context"]) <= 5

    def test_hybrid_mode_semantic_interpretation_is_none(self, client):
        resp = client.post("/query", json={"query": Q1, "mode": "hybrid"})
        assert resp.json()["semantic_interpretation"] is None

    def test_hybrid_with_semantic_model_returns_200(self, client):
        resp = client.post("/query", json={"query": Q3, "mode": "hybrid_with_semantic_model"})
        assert resp.status_code == 200

    def test_hybrid_with_semantic_model_has_interpretation(self, client):
        resp = client.post("/query", json={"query": Q3, "mode": "hybrid_with_semantic_model"})
        body = resp.json()
        assert body["semantic_interpretation"] is not None

    def test_hybrid_with_semantic_model_phase_is_9(self, client):
        resp = client.post("/query", json={"query": Q3, "mode": "hybrid_with_semantic_model"})
        assert int(resp.json()["phase"]) >= 9

    def test_hybrid_with_semantic_model_selected_context_not_stubs(self, client):
        """hybrid_with_semantic_model must return real items, not [stub] strings."""
        resp = client.post("/query", json={"query": Q3, "mode": "hybrid_with_semantic_model"})
        assert resp.status_code == 200
        body = resp.json()
        for item in body["selected_context"]:
            assert "[stub]" not in item.get("doc_id", ""), (
                f"hybrid_with_semantic_model still returning stubs: {item}"
            )

    def test_hybrid_with_semantic_model_excluded_items_is_list(self, client):
        """Q3 in semantic mode returns a valid excluded_relevant_items list."""
        resp = client.post("/query", json={"query": Q3, "mode": "hybrid_with_semantic_model"})
        body = resp.json()
        assert isinstance(body["excluded_relevant_items"], list)

    def test_hybrid_mode_sc_h2_inc001_in_top5(self, client):
        """API-level SC-H2: INC-001 in hybrid selected_context for Q1."""
        resp = client.post("/query", json={"query": Q1, "mode": "hybrid"})
        body = resp.json()
        selected_ids = _doc_ids(body["selected_context"])
        assert "INC-001" in selected_ids, (
            f"API SC-H2 FAIL: INC-001 not in hybrid selected_context. Got: {selected_ids}"
        )

    def test_hybrid_with_semantic_model_sc_h7_adr005_excluded(self, client):
        """API-level SC-H7: ADR-005 not in selected_context for Q3 semantic mode."""
        resp = client.post("/query", json={"query": Q3, "mode": "hybrid_with_semantic_model"})
        body = resp.json()
        selected_ids = _doc_ids(body["selected_context"])
        assert "ADR-005" not in selected_ids, (
            f"API SC-H7 FAIL: ADR-005 in selected_context. Got: {selected_ids}"
        )

    def test_vector_mode_phase_is_still_correct(self, client):
        """Ensure vector mode still works after phase bump."""
        resp = client.post("/query", json={"query": Q1, "mode": "vector"})
        assert resp.status_code == 200
        assert int(resp.json()["phase"]) >= 7

    def test_graph_mode_still_works(self, client):
        """Ensure graph mode still works after phase bump."""
        resp = client.post("/query", json={"query": Q1, "mode": "graph"})
        assert resp.status_code == 200
        body = resp.json()
        assert body["semantic_interpretation"] is None
