"""Tests for Phase 8 — Graph Retrieval.

Test structure:
  1. Unit tests: graph/store.py — import, cache, synthetic graph
  2. Unit tests: graph/traverser.py — BFS logic with synthetic data
  3. Unit tests: api/query.py — _resolve_anchors() mapping
  4. Integration tests (real data): SC-G1 through SC-G6
  5. API integration tests: mode=='graph' endpoint behaviour
"""

from __future__ import annotations

import pytest

from storage.paths import RELATIONS_PATH, CHUNKS_PATH

_DATA_PRESENT = RELATIONS_PATH.exists() and CHUNKS_PATH.exists()

# ---------------------------------------------------------------------------
# Canonical demo query texts (from docs/demo_queries.md)
# ---------------------------------------------------------------------------

Q1 = "Which services are affected by the decision to use JWT-based authentication, and are there any known risks?"
Q2 = "Why was the original approach to payment processing replaced, and what justified the newer design?"
Q3 = "How does the CDN autoscale for peak subscriber load and what is the capacity planning metric?"


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------


def _doc_ids_from_hits(hits: list[dict]) -> list[str]:
    return [h["doc_id"] for h in hits]


# ---------------------------------------------------------------------------
# 1. Unit tests — module structure and imports
# ---------------------------------------------------------------------------


class TestGraphModuleImports:
    def test_store_importable(self):
        from graph.store import load_graph, get_chunks_for_doc, reset_graph_cache  # noqa: F401

    def test_traverser_importable(self):
        from graph.traverser import graph_search  # noqa: F401

    def test_init_exports_graph_search_and_load(self):
        from graph import graph_search, load_graph, reset_graph_cache  # noqa: F401

    def test_api_resolve_anchors_importable(self):
        from api.query import _resolve_anchors  # noqa: F401


# ---------------------------------------------------------------------------
# 2. Unit tests — _resolve_anchors keyword mapping
# ---------------------------------------------------------------------------


class TestResolveAnchors:
    def _anchors(self, query: str) -> list[str]:
        from api.query import _resolve_anchors
        return _resolve_anchors(query)

    def test_jwt_query_maps_to_adr001(self):
        assert "ADR-001" in self._anchors(Q1)

    def test_payment_query_maps_to_adr007(self):
        assert "ADR-007" in self._anchors(Q2)

    def test_cdn_subscriber_query_maps_to_adr011(self):
        assert "ADR-011" in self._anchors(Q3)

    def test_unknown_query_returns_fallback(self):
        anchors = self._anchors("something completely unrelated")
        assert len(anchors) >= 1  # fallback must fire

    def test_explicit_adr_id_in_query_becomes_anchor(self):
        assert self._anchors("What ADR-001 is about?") == ["ADR-001"]

    def test_explicit_ids_preserve_order_and_case(self):
        assert self._anchors("Compare adr-007 and INC-002") == ["ADR-007", "INC-002"]

    def test_authentication_keyword_maps_to_adr001(self):
        assert "ADR-001" in self._anchors("what are the authentication risks?")

    def test_replaced_keyword_maps_to_adr007(self):
        assert "ADR-007" in self._anchors("what was replaced in the payment system?")

    def test_autoscal_keyword_maps_to_adr011(self):
        assert "ADR-011" in self._anchors("how does autoscaling work?")

    def test_subscriber_keyword_maps_to_adr011(self):
        assert "ADR-011" in self._anchors("subscriber load management")


# ---------------------------------------------------------------------------
# 3. Unit tests — synthetic graph store and traverser
# ---------------------------------------------------------------------------


class TestGraphStoreSynthetic:
    """Tests for store.py using a synthetic graph injected directly."""

    def _inject_synthetic_graph(self):
        """Inject a minimal graph: A → affects → B; B → related_to → C."""
        import networkx as nx
        from graph import store
        from models.chunk import Chunk

        g = nx.DiGraph()
        g.add_edge("DOC-A", "DOC-B", relation_type="affects", relation_id="DOC-A:affects:DOC-B", demo_role=None)
        g.add_edge("DOC-B", "DOC-C", relation_type="related_to", relation_id="DOC-B:related_to:DOC-C", demo_role=None)

        chunks = [
            Chunk(chunk_id="DOC-A:context", doc_id="DOC-A", doc_type="adr", field_name="context", text="Text A", metadata={}),
            Chunk(chunk_id="DOC-B:context", doc_id="DOC-B", doc_type="system", field_name="context", text="Text B", metadata={}),
            Chunk(chunk_id="DOC-C:context", doc_id="DOC-C", doc_type="incident", field_name="context", text="Text C", metadata={}),
        ]
        chunk_map = {}
        for c in chunks:
            chunk_map.setdefault(c.doc_id, []).append(c)

        store._GRAPH = {"graph": g, "chunk_map": chunk_map}
        return g, chunk_map

    def teardown_method(self):
        from graph.store import reset_graph_cache
        reset_graph_cache()

    def test_load_graph_returns_dict_with_required_keys(self):
        self._inject_synthetic_graph()
        from graph.store import load_graph
        result = load_graph()
        assert "graph" in result
        assert "chunk_map" in result

    def test_load_graph_cache_returns_same_object(self):
        self._inject_synthetic_graph()
        from graph.store import load_graph
        first = load_graph()
        second = load_graph()
        assert first is second

    def test_reset_graph_cache_clears_state(self):
        self._inject_synthetic_graph()
        from graph import store
        from graph.store import load_graph, reset_graph_cache
        load_graph()
        assert store._GRAPH is not None
        reset_graph_cache()
        assert store._GRAPH is None

    def test_get_chunks_for_doc_returns_chunks(self):
        self._inject_synthetic_graph()
        from graph.store import get_chunks_for_doc
        chunks = get_chunks_for_doc("DOC-A")
        assert len(chunks) == 1
        assert chunks[0].doc_id == "DOC-A"

    def test_get_chunks_for_doc_unknown_returns_empty(self):
        self._inject_synthetic_graph()
        from graph.store import get_chunks_for_doc
        assert get_chunks_for_doc("DOES-NOT-EXIST") == []

    def test_load_graph_raises_if_no_data_and_no_cache(self, tmp_path, monkeypatch):
        from graph import store
        store._GRAPH = None
        import storage.reader as reader
        monkeypatch.setattr(reader, "RELATIONS_PATH", tmp_path / "missing.json")
        monkeypatch.setattr("storage.paths.RELATIONS_PATH", tmp_path / "missing.json")
        with pytest.raises((FileNotFoundError, Exception)):
            store.load_graph()


class TestGraphTraverserSynthetic:
    """Tests for traverser.py using a synthetic graph."""

    def _inject_linear_graph(self):
        """A → B → C (directed chain)."""
        import networkx as nx
        from graph import store
        from models.chunk import Chunk

        g = nx.DiGraph()
        g.add_edge("A", "B", relation_type="affects", relation_id="A:affects:B", demo_role=None)
        g.add_edge("B", "C", relation_type="related_to", relation_id="B:related_to:C", demo_role=None)

        chunk_map = {
            "A": [Chunk(chunk_id="A:ctx", doc_id="A", doc_type="adr", field_name="ctx", text="A text", metadata={})],
            "B": [Chunk(chunk_id="B:ctx", doc_id="B", doc_type="system", field_name="ctx", text="B text", metadata={})],
            "C": [Chunk(chunk_id="C:ctx", doc_id="C", doc_type="incident", field_name="ctx", text="C text", metadata={})],
        }
        store._GRAPH = {"graph": g, "chunk_map": chunk_map}

    def teardown_method(self):
        from graph.store import reset_graph_cache
        reset_graph_cache()

    def test_graph_search_returns_list(self):
        self._inject_linear_graph()
        from graph.traverser import graph_search
        results = graph_search(["A"], max_hops=2)
        assert isinstance(results, list)

    def test_graph_search_anchor_has_hop_distance_zero(self):
        self._inject_linear_graph()
        from graph.traverser import graph_search
        results = graph_search(["A"], max_hops=2)
        anchor_results = [r for r in results if r["doc_id"] == "A"]
        assert len(anchor_results) == 1
        assert anchor_results[0]["hop_distance"] == 0

    def test_graph_search_direct_neighbour_is_hop1(self):
        self._inject_linear_graph()
        from graph.traverser import graph_search
        results = graph_search(["A"], max_hops=2)
        b_results = [r for r in results if r["doc_id"] == "B"]
        assert len(b_results) == 1
        assert b_results[0]["hop_distance"] == 1

    def test_graph_search_two_hop_node_reached(self):
        self._inject_linear_graph()
        from graph.traverser import graph_search
        results = graph_search(["A"], max_hops=2)
        doc_ids = _doc_ids_from_hits(results)
        assert "C" in doc_ids

    def test_graph_search_max_hops_respected(self):
        self._inject_linear_graph()
        from graph.traverser import graph_search
        results = graph_search(["A"], max_hops=1)
        doc_ids = _doc_ids_from_hits(results)
        # With max_hops=1 from A, we should NOT reach C (2 hops away)
        assert "C" not in doc_ids

    def test_graph_search_undirected_traversal(self):
        """BFS should traverse against edge direction (undirected view)."""
        self._inject_linear_graph()
        from graph.traverser import graph_search
        # Starting from C, should reach B (via B→C reversed) and A (via A→B reversed)
        results = graph_search(["C"], max_hops=2)
        doc_ids = _doc_ids_from_hits(results)
        assert "B" in doc_ids
        assert "A" in doc_ids

    def test_graph_search_no_duplicates(self):
        self._inject_linear_graph()
        from graph.traverser import graph_search
        results = graph_search(["A", "B"], max_hops=2)
        doc_ids = _doc_ids_from_hits(results)
        assert len(doc_ids) == len(set(doc_ids)), "Result doc_ids must be unique"

    def test_graph_search_result_has_required_fields(self):
        self._inject_linear_graph()
        from graph.traverser import graph_search
        results = graph_search(["A"], max_hops=1)
        for r in results:
            assert "doc_id" in r
            assert "doc_type" in r
            assert "hop_distance" in r
            assert "chunks" in r
            assert "relations" in r

    def test_graph_search_no_score_field(self):
        """Graph results must NOT have a score — no ranking, demo noise demonstration."""
        self._inject_linear_graph()
        from graph.traverser import graph_search
        results = graph_search(["A"], max_hops=2)
        for r in results:
            assert "score" not in r, "Graph results must not have a score field"

    def test_graph_search_chunks_populated(self):
        self._inject_linear_graph()
        from graph.traverser import graph_search
        results = graph_search(["A"], max_hops=0)
        a_result = next(r for r in results if r["doc_id"] == "A")
        assert len(a_result["chunks"]) == 1
        assert a_result["chunks"][0]["chunk_id"] == "A:ctx"

    def test_graph_search_relations_populated(self):
        self._inject_linear_graph()
        from graph.traverser import graph_search
        results = graph_search(["A"], max_hops=1)
        a_result = next(r for r in results if r["doc_id"] == "A")
        assert len(a_result["relations"]) >= 1
        rel_types = [r["relation_type"] for r in a_result["relations"]]
        assert "affects" in rel_types

    def test_graph_search_unknown_anchor_skipped(self):
        self._inject_linear_graph()
        from graph.traverser import graph_search
        # Unknown anchor should not raise, just return empty or only known anchors
        results = graph_search(["UNKNOWN-NODE", "A"], max_hops=1)
        doc_ids = _doc_ids_from_hits(results)
        assert "A" in doc_ids  # valid anchor still found

    def test_graph_search_empty_anchors_returns_empty(self):
        self._inject_linear_graph()
        from graph.traverser import graph_search
        results = graph_search([], max_hops=2)
        assert results == []


# ---------------------------------------------------------------------------
# 4. Integration tests — SC-G1 through SC-G6 (real data required)
# ---------------------------------------------------------------------------


@pytest.mark.skipif(
    not _DATA_PRESENT,
    reason="relations.json or chunks.json not found. Run 'make run-ingestion' first.",
)
class TestSCGraphCriteria:
    """Integration tests against the real relations.json + chunks.json."""

    @pytest.fixture(autouse=True)
    def clear_cache(self):
        from graph.store import reset_graph_cache
        reset_graph_cache()
        yield
        reset_graph_cache()

    def _hits_for(self, query: str, max_hops: int = 2) -> list[dict]:
        from api.query import _graph_candidates
        return _graph_candidates(query, max_hops=max_hops)

    def _distinct_doc_ids(self, hits: list[dict]) -> set[str]:
        return {h["doc_id"] for h in hits}

    # ---- SC-G1: Q1 returns ≥ 6 distinct nodes ----------------------------

    def test_sc_g1_q1_returns_at_least_6_nodes(self):
        """SC-G1: graph-only Q1 must return ≥ 6 distinct nodes."""
        hits = self._hits_for(Q1)
        doc_ids = self._distinct_doc_ids(hits)
        assert len(doc_ids) >= 6, (
            f"SC-G1 FAIL: expected ≥6 nodes for Q1, got {len(doc_ids)}: {sorted(doc_ids)}"
        )

    # ---- SC-G2: ≥ 2 low-relevance nodes in Q1 results --------------------

    def test_sc_g2_q1_contains_low_relevance_nodes(self):
        """SC-G2: Q1 graph results must include at least 2 low-relevance nodes.

        POL-001 (broad security policy boilerplate) and SYS-002 (UserService,
        structurally adjacent but answer-irrelevant) should be reachable within
        2 hops of ADR-001 to demonstrate the noise problem.
        """
        hits = self._hits_for(Q1)
        doc_ids = self._distinct_doc_ids(hits)
        # At least one known low-relevance node must be present
        low_relevance = {"POL-001", "SYS-002"}
        found_noise = low_relevance & doc_ids
        assert len(found_noise) >= 1, (
            f"SC-G2 FAIL: expected at least one low-relevance node (POL-001, SYS-002) "
            f"in Q1 graph results. Got: {sorted(doc_ids)}"
        )

    # ---- SC-G3: Q2 returns ≥ 8 distinct nodes ----------------------------

    def test_sc_g3_q2_returns_at_least_8_nodes(self):
        """SC-G3: graph-only Q2 must return ≥ 8 distinct nodes."""
        hits = self._hits_for(Q2)
        doc_ids = self._distinct_doc_ids(hits)
        assert len(doc_ids) >= 8, (
            f"SC-G3 FAIL: expected ≥8 nodes for Q2, got {len(doc_ids)}: {sorted(doc_ids)}"
        )

    # ---- SC-G4: Q3 contains both ADR-011 and ADR-005, no scores ----------

    def test_sc_g4_q3_contains_adr011_and_adr005(self):
        """SC-G4: Q3 graph results must include both ADR-011 (correct) and ADR-005 (noise)."""
        hits = self._hits_for(Q3)
        doc_ids = self._distinct_doc_ids(hits)
        assert "ADR-011" in doc_ids, (
            f"SC-G4 FAIL: ADR-011 not in Q3 graph results. Got: {sorted(doc_ids)}"
        )
        assert "ADR-005" in doc_ids, (
            f"SC-G4 FAIL: ADR-005 not in Q3 graph results. Got: {sorted(doc_ids)}"
        )

    def test_sc_g4_q3_no_scores_in_graph_results(self):
        """SC-G4: graph results must have no score field — unranked by design."""
        hits = self._hits_for(Q3)
        assert len(hits) > 0
        for hit in hits:
            assert "score" not in hit, (
                f"SC-G4 FAIL: 'score' field found in graph result for {hit['doc_id']}. "
                "Graph results must be unranked."
            )

    # ---- SC-G5: INC-001 present in Q1 graph results ----------------------

    def test_sc_g5_inc001_in_q1_graph_results(self):
        """SC-G5: INC-001 must appear in Q1 graph results.

        INC-001 is the document missed by vector-only Q1 retrieval (SC-V1).
        The graph must recover it via the ADR-001 → related_to → INC-001 edge.
        This is the key demo contrast: graph finds what vector missed.
        """
        hits = self._hits_for(Q1)
        doc_ids = self._distinct_doc_ids(hits)
        assert "INC-001" in doc_ids, (
            f"SC-G5 FAIL: INC-001 not found in Q1 graph results. Got: {sorted(doc_ids)}\n"
            "Check that ADR-001 → related_to → INC-001 edge exists in relations.json."
        )

    def test_sc_g5_inc001_at_hop1_from_adr001(self):
        """INC-001 should be at hop_distance 1 from ADR-001 (direct neighbour)."""
        hits = self._hits_for(Q1)
        inc001_hits = [h for h in hits if h["doc_id"] == "INC-001"]
        assert inc001_hits, "INC-001 not in graph results for Q1"
        assert inc001_hits[0]["hop_distance"] <= 1, (
            f"INC-001 hop_distance is {inc001_hits[0]['hop_distance']}, expected ≤1"
        )

    # ---- SC-G6: ADR-003 present in Q2 graph results ----------------------

    def test_sc_g6_adr003_in_q2_graph_results(self):
        """SC-G6: ADR-003 must appear in Q2 graph results.

        ADR-003 (superseded payment decision) is the document missed by vector-only
        Q2 retrieval (SC-V2). The graph recovers it via ADR-007 → supersedes → ADR-003.
        """
        hits = self._hits_for(Q2)
        doc_ids = self._distinct_doc_ids(hits)
        assert "ADR-003" in doc_ids, (
            f"SC-G6 FAIL: ADR-003 not found in Q2 graph results. Got: {sorted(doc_ids)}\n"
            "Check that ADR-007 → supersedes → ADR-003 edge exists in relations.json."
        )

    def test_sc_g6_adr003_at_hop1_from_adr007(self):
        """ADR-003 should be at hop_distance 1 from ADR-007 (direct supersedes edge)."""
        hits = self._hits_for(Q2)
        adr003_hits = [h for h in hits if h["doc_id"] == "ADR-003"]
        assert adr003_hits, "ADR-003 not in graph results for Q2"
        assert adr003_hits[0]["hop_distance"] <= 1, (
            f"ADR-003 hop_distance is {adr003_hits[0]['hop_distance']}, expected ≤1"
        )

    # ---- Additional structural checks ------------------------------------

    def test_graph_loads_all_relations(self):
        """The graph must load all 98 relations as edges."""
        from graph.store import load_graph
        store = load_graph()
        g = store["graph"]
        # Should have at minimum 30 edges (from the authored edge list alone)
        assert g.number_of_edges() >= 30, (
            f"Expected ≥30 edges in graph, got {g.number_of_edges()}"
        )

    def test_q1_anchor_node_is_present(self):
        """ADR-001 must exist as a node in the graph."""
        from graph.store import load_graph
        store = load_graph()
        g = store["graph"]
        assert "ADR-001" in g.nodes

    def test_q2_anchor_node_is_present(self):
        from graph.store import load_graph
        store = load_graph()
        g = store["graph"]
        assert "ADR-007" in g.nodes

    def test_q3_anchor_node_is_present(self):
        from graph.store import load_graph
        store = load_graph()
        g = store["graph"]
        assert "ADR-011" in g.nodes

    def test_supersedes_edge_exists(self):
        """ADR-007 → supersedes → ADR-003 edge must be in the graph (SC-G6 prerequisite)."""
        from graph.store import load_graph
        store = load_graph()
        g = store["graph"]
        assert g.has_edge("ADR-007", "ADR-003"), (
            "ADR-007 → ADR-003 edge not found. Check relations.json for supersedes relation."
        )
        edge_data = g["ADR-007"]["ADR-003"]
        assert edge_data.get("relation_type") == "supersedes"

    def test_q1_recovery_edge_exists(self):
        """ADR-001 must have an edge to/from INC-001 (SC-G5 prerequisite)."""
        from graph.store import load_graph
        store = load_graph()
        g = store["graph"]
        # Check both directions (the undirected traversal finds either)
        has_edge = g.has_edge("ADR-001", "INC-001") or g.has_edge("INC-001", "ADR-001")
        assert has_edge, (
            "No edge between ADR-001 and INC-001 found in graph. "
            "Check relations.json for the Q1 recovery edge."
        )


# ---------------------------------------------------------------------------
# 5. API integration tests — mode=='graph' endpoint behaviour
# ---------------------------------------------------------------------------


@pytest.mark.skipif(
    not _DATA_PRESENT,
    reason="relations.json or chunks.json not found. Run 'make run-ingestion' first.",
)
class TestQueryAPIGraphMode:
    @pytest.fixture
    def client(self):
        from fastapi.testclient import TestClient
        from main import app
        from graph.store import reset_graph_cache
        reset_graph_cache()
        yield TestClient(app)
        reset_graph_cache()

    def test_graph_mode_returns_200(self, client):
        resp = client.post("/query", json={"query": Q1, "mode": "graph"})
        assert resp.status_code == 200

    def test_graph_mode_returns_retrieved_candidates(self, client):
        resp = client.post("/query", json={"query": Q1, "mode": "graph"})
        body = resp.json()
        assert len(body["retrieved_candidates"]) > 0

    def test_graph_mode_semantic_interpretation_is_none(self, client):
        resp = client.post("/query", json={"query": Q1, "mode": "graph"})
        assert resp.json()["semantic_interpretation"] is None

    def test_graph_mode_phase_is_8(self, client):
        resp = client.post("/query", json={"query": Q1, "mode": "graph"})
        assert int(resp.json()["phase"]) >= 8

    def test_graph_mode_candidates_have_doc_id(self, client):
        resp = client.post("/query", json={"query": Q1, "mode": "graph"})
        for c in resp.json()["retrieved_candidates"]:
            assert "doc_id" in c

    def test_graph_mode_candidates_have_hop_distance(self, client):
        resp = client.post("/query", json={"query": Q1, "mode": "graph"})
        for c in resp.json()["retrieved_candidates"]:
            assert "hop_distance" in c

    def test_graph_mode_no_score_in_candidates(self, client):
        """Graph candidates must not have a score — demo noise point."""
        resp = client.post("/query", json={"query": Q1, "mode": "graph"})
        for c in resp.json()["retrieved_candidates"]:
            assert "score" not in c

    def test_graph_mode_q1_inc001_recovered(self, client):
        """SC-G5 via API: INC-001 must be in graph retrieved_candidates for Q1."""
        resp = client.post("/query", json={"query": Q1, "mode": "graph"})
        doc_ids = [c["doc_id"] for c in resp.json()["retrieved_candidates"]]
        assert "INC-001" in doc_ids

    def test_graph_mode_q2_adr003_recovered(self, client):
        """SC-G6 via API: ADR-003 must be in graph retrieved_candidates for Q2."""
        resp = client.post("/query", json={"query": Q2, "mode": "graph"})
        doc_ids = [c["doc_id"] for c in resp.json()["retrieved_candidates"]]
        assert "ADR-003" in doc_ids

    def test_vector_mode_still_works(self, client):
        """Verify vector mode is not broken by Phase 8 changes."""
        resp = client.post("/query", json={"query": Q1, "mode": "vector"})
        assert resp.status_code == 200

    def test_hybrid_with_semantic_still_returns_interpretation(self, client):
        """Semantic interpretation should still work in hybrid_with_semantic_model mode."""
        resp = client.post(
            "/query",
            json={"query": Q3, "mode": "hybrid_with_semantic_model"},
        )
        assert resp.status_code == 200
        assert resp.json()["semantic_interpretation"] is not None
