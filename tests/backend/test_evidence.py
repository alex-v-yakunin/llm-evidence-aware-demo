"""Tests for Phase 10 — Evidence Model.

Test structure:
  1. Unit tests: evidence/claims.py — registry completeness, field invariants
  2. Unit tests: evidence/selector.py — _identify_query, _compute_support,
     select_evidence with synthetic context
  3. Integration tests (real data): SC-E1 through SC-E6 via run_hybrid
  4. API integration tests: all four modes return real claims (not stubs)

Integration tests require the full pipeline:
  make run-ingestion && make run-vector-index
"""

from __future__ import annotations

import pytest

from storage.paths import CHUNKS_PATH, RELATIONS_PATH, VECTOR_INDEX_PATH

_INDEX_PRESENT = VECTOR_INDEX_PATH.exists()
_DATA_PRESENT = RELATIONS_PATH.exists() and CHUNKS_PATH.exists()
_FULL_PIPELINE_PRESENT = _INDEX_PRESENT and _DATA_PRESENT

# ---------------------------------------------------------------------------
# Canonical demo queries
# ---------------------------------------------------------------------------

Q1 = "Which services are affected by the decision to use JWT-based authentication, and are there any known risks?"
Q2 = "Why was the original approach to payment processing replaced, and what justified the newer design?"
Q3 = "How does the CDN autoscale for peak subscriber load and what is the capacity planning metric?"


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------


def _doc_ids(items: list[dict]) -> list[str]:
    return [i["doc_id"] for i in items]


def _make_context(doc_entries: list[tuple[str, str]]) -> list[dict]:
    """Build a minimal selected_context from (doc_id, doc_type) pairs."""
    result = []
    for doc_id, doc_type in doc_entries:
        result.append(
            {
                "doc_id": doc_id,
                "doc_type": doc_type,
                "final_score": 0.5,
                "source": "vector",
                "chunks": [{"text": f"[text for {doc_id}]", "field_name": "context"}],
                "relations": [],
            }
        )
    return result


def _make_context_with_relations(
    doc_id: str,
    doc_type: str,
    relations: list[dict],
) -> list[dict]:
    return [
        {
            "doc_id": doc_id,
            "doc_type": doc_type,
            "final_score": 0.7,
            "source": "graph_recovery",
            "chunks": [{"text": f"[text for {doc_id}]", "field_name": "context"}],
            "relations": relations,
        }
    ]


# ---------------------------------------------------------------------------
# 1. Unit tests — claims.py registry
# ---------------------------------------------------------------------------


class TestClaimRegistry:
    def test_claim_registry_importable(self):
        from evidence.claims import CLAIM_REGISTRY  # noqa: F401

    def test_claim_registry_has_9_entries(self):
        from evidence.claims import CLAIM_REGISTRY

        assert len(CLAIM_REGISTRY) == 9

    def test_claims_by_query_has_three_queries(self):
        from evidence.claims import CLAIMS_BY_QUERY

        assert set(CLAIMS_BY_QUERY.keys()) == {"Q1", "Q2", "Q3"}

    def test_each_query_has_3_claims(self):
        from evidence.claims import CLAIMS_BY_QUERY

        for qid, claims in CLAIMS_BY_QUERY.items():
            assert len(claims) == 3, f"Query {qid} has {len(claims)} claims, expected 3"

    def test_all_claim_ids_are_unique(self):
        from evidence.claims import CLAIM_REGISTRY

        ids = [c.claim_id for c in CLAIM_REGISTRY]
        assert len(ids) == len(set(ids))

    def test_claim_ids_follow_naming_convention(self):
        from evidence.claims import CLAIM_REGISTRY

        for c in CLAIM_REGISTRY:
            assert c.claim_id.startswith("CLAIM-Q"), f"Bad claim_id: {c.claim_id}"

    def test_query_ids_are_valid(self):
        from evidence.claims import CLAIM_REGISTRY

        for c in CLAIM_REGISTRY:
            assert c.query_id in ("Q1", "Q2", "Q3"), f"Bad query_id: {c.query_id}"

    def test_claim_texts_are_non_empty(self):
        from evidence.claims import CLAIM_REGISTRY

        for c in CLAIM_REGISTRY:
            assert len(c.claim_text) > 20, f"Claim text too short: {c.claim_id}"

    def test_q1_claims_in_q1_bucket(self):
        from evidence.claims import CLAIMS_BY_QUERY

        ids = [c.claim_id for c in CLAIMS_BY_QUERY["Q1"]]
        assert "CLAIM-Q1-01" in ids
        assert "CLAIM-Q1-02" in ids
        assert "CLAIM-Q1-03" in ids

    def test_q2_claims_in_q2_bucket(self):
        from evidence.claims import CLAIMS_BY_QUERY

        ids = [c.claim_id for c in CLAIMS_BY_QUERY["Q2"]]
        assert "CLAIM-Q2-01" in ids
        assert "CLAIM-Q2-02" in ids
        assert "CLAIM-Q2-03" in ids

    def test_q3_claims_in_q3_bucket(self):
        from evidence.claims import CLAIMS_BY_QUERY

        ids = [c.claim_id for c in CLAIMS_BY_QUERY["Q3"]]
        assert "CLAIM-Q3-01" in ids
        assert "CLAIM-Q3-02" in ids
        assert "CLAIM-Q3-03" in ids

    def test_claim_q1_02_requires_inc001(self):
        from evidence.claims import CLAIMS_BY_QUERY

        c = next(x for x in CLAIMS_BY_QUERY["Q1"] if x.claim_id == "CLAIM-Q1-02")
        assert "INC-001" in c.strong_doc_ids

    def test_claim_q2_01_requires_adr003(self):
        from evidence.claims import CLAIMS_BY_QUERY

        c = next(x for x in CLAIMS_BY_QUERY["Q2"] if x.claim_id == "CLAIM-Q2-01")
        assert "ADR-003" in c.strong_doc_ids

    def test_claim_q3_01_has_adr005_contaminant(self):
        from evidence.claims import CLAIMS_BY_QUERY

        c = next(x for x in CLAIMS_BY_QUERY["Q3"] if x.claim_id == "CLAIM-Q3-01")
        assert "ADR-005" in c.contaminant_doc_ids
        assert "ADR-011" in c.strong_doc_ids

    def test_claim_q2_01_has_unsupported_reason(self):
        from evidence.claims import CLAIMS_BY_QUERY

        c = next(x for x in CLAIMS_BY_QUERY["Q2"] if x.claim_id == "CLAIM-Q2-01")
        assert len(c.unsupported_reason) > 10

    def test_claim_q2_02_has_partial_doc_ids(self):
        """Q2-02 partial support requires at least INC-002 alone."""
        from evidence.claims import CLAIMS_BY_QUERY

        c = next(x for x in CLAIMS_BY_QUERY["Q2"] if x.claim_id == "CLAIM-Q2-02")
        assert "INC-002" in c.partial_doc_ids

    def test_q2_claims_have_relation_evidence_types(self):
        """Q2 claims should specify relation evidence types for SC-E6."""
        from evidence.claims import CLAIMS_BY_QUERY

        q2 = CLAIMS_BY_QUERY["Q2"]
        has_relation_type = any(len(c.relation_evidence_types) > 0 for c in q2)
        assert has_relation_type, "At least one Q2 claim must have relation_evidence_types"


# ---------------------------------------------------------------------------
# 2. Unit tests — selector._identify_query
# ---------------------------------------------------------------------------


class TestIdentifyQuery:
    def _identify(self, q: str) -> str:
        from evidence.selector import _identify_query

        return _identify_query(q)

    def test_q1_jwt_identified(self):
        assert self._identify(Q1) == "Q1"

    def test_q2_payment_replaced_identified(self):
        assert self._identify(Q2) == "Q2"

    def test_q3_cdn_subscriber_identified(self):
        assert self._identify(Q3) == "Q3"

    def test_jwt_lowercase_maps_to_q1(self):
        assert self._identify("what are the jwt authentication risks?") == "Q1"

    def test_payment_replaced_maps_to_q2(self):
        assert self._identify("why was the payment approach replaced?") == "Q2"

    def test_cdn_maps_to_q3(self):
        assert self._identify("how does the cdn autoscale?") == "Q3"

    def test_subscriber_maps_to_q3(self):
        assert self._identify("subscriber load management for peak") == "Q3"

    def test_unknown_query_returns_unknown(self):
        assert self._identify("what is the weather today?") == "unknown"

    def test_autoscal_maps_to_q3(self):
        assert self._identify("explain the autoscaling policy") == "Q3"


# ---------------------------------------------------------------------------
# 3. Unit tests — selector._compute_support
# ---------------------------------------------------------------------------


class TestComputeSupport:
    def _support(self, claim_id: str, doc_ids: set[str]) -> str:
        from evidence.claims import CLAIM_REGISTRY
        from evidence.selector import _compute_support

        claim = next(c for c in CLAIM_REGISTRY if c.claim_id == claim_id)
        return _compute_support(claim, doc_ids)

    # --- CLAIM-Q1-02 (INC-001 required) ---

    def test_q1_02_strong_when_inc001_present(self):
        assert self._support("CLAIM-Q1-02", {"INC-001", "ADR-001"}) == "strong_support"

    def test_q1_02_unsupported_when_inc001_absent(self):
        assert self._support("CLAIM-Q1-02", {"ADR-001", "SYS-001"}) == "unsupported"

    # --- CLAIM-Q2-01 (ADR-003 required) ---

    def test_q2_01_strong_when_adr003_present(self):
        assert self._support("CLAIM-Q2-01", {"ADR-003", "ADR-007"}) == "strong_support"

    def test_q2_01_unsupported_when_adr003_absent(self):
        assert self._support("CLAIM-Q2-01", {"ADR-007", "INC-002"}) == "unsupported"

    # --- CLAIM-Q2-02 (both INC-002 + COM-001 for strong; INC-002 alone for partial) ---

    def test_q2_02_strong_when_both_present(self):
        assert (
            self._support("CLAIM-Q2-02", {"INC-002", "COM-001", "ADR-007"})
            == "strong_support"
        )

    def test_q2_02_partial_when_inc002_only(self):
        assert self._support("CLAIM-Q2-02", {"INC-002", "ADR-007"}) == "partial_support"

    def test_q2_02_unsupported_when_neither_present(self):
        assert self._support("CLAIM-Q2-02", {"ADR-007", "SYS-005"}) == "unsupported"

    # --- CLAIM-Q3-01 (ADR-011 required; ADR-005 is a contaminant) ---

    def test_q3_01_strong_when_adr011_only(self):
        assert self._support("CLAIM-Q3-01", {"ADR-011", "SYS-007"}) == "strong_support"

    def test_q3_01_partial_when_adr011_and_adr005_present(self):
        """Contaminant present → demotes to partial_support even though strong doc present."""
        assert (
            self._support("CLAIM-Q3-01", {"ADR-011", "ADR-005"}) == "partial_support"
        )

    def test_q3_01_unsupported_when_adr011_absent(self):
        assert self._support("CLAIM-Q3-01", {"ADR-005", "SYS-002"}) == "unsupported"

    # --- CLAIM-Q2-03 (ADR-007 always retrieved) ---

    def test_q2_03_strong_when_adr007_present(self):
        assert self._support("CLAIM-Q2-03", {"ADR-007"}) == "strong_support"

    def test_q2_03_unsupported_when_adr007_absent(self):
        assert self._support("CLAIM-Q2-03", set()) == "unsupported"


# ---------------------------------------------------------------------------
# 4. Unit tests — select_evidence with synthetic context
# ---------------------------------------------------------------------------


class TestSelectEvidenceSynthetic:
    """Tests for select_evidence() using manually constructed context."""

    def test_returns_expected_keys(self):
        from evidence.selector import select_evidence

        result = select_evidence(Q1, "vector", [])
        assert "claims" in result
        assert "evidence_links" in result
        assert "answer_text" in result

    def test_q1_returns_3_claims(self):
        from evidence.selector import select_evidence

        result = select_evidence(Q1, "vector", [])
        assert len(result["claims"]) == 3

    def test_q2_returns_3_claims(self):
        from evidence.selector import select_evidence

        result = select_evidence(Q2, "vector", [])
        assert len(result["claims"]) == 3

    def test_q3_returns_3_claims(self):
        from evidence.selector import select_evidence

        result = select_evidence(Q3, "vector", [])
        assert len(result["claims"]) == 3

    def test_unknown_query_returns_empty_claims(self):
        from evidence.selector import select_evidence

        result = select_evidence("what is the weather?", "vector", [])
        assert result["claims"] == []

    def test_unknown_query_with_context_returns_open_claim(self, monkeypatch):
        """Non-canonical query + retrieval context → OPEN-01; LLM off → excerpt fallback."""
        monkeypatch.setenv("OPEN_QUERY_LLM_ENABLED", "false")
        from evidence.selector import select_evidence

        ctx = [
            {
                "doc_id": "ADR-001",
                "doc_type": "adr",
                "chunks": [{"text": "JWT-based authentication for internal services."}],
            }
        ]
        result = select_evidence("What is ADR-001 about?", "hybrid", ctx)
        assert len(result["claims"]) == 1
        assert result["claims"][0]["claim_id"] == "OPEN-01"
        assert result["claims"][0]["support_strength"] == "partial_support"
        assert any("ADR-001" in (e.get("doc_id") or "") for e in result["evidence_links"])
        assert "Open query" in result["answer_text"] or "open query" in result["answer_text"].lower()
        assert "JWT" in result["answer_text"] or "jwt" in result["answer_text"].lower()

    def test_all_claims_have_support_strength(self):
        from evidence.selector import select_evidence

        result = select_evidence(Q1, "vector", [])
        valid = {"strong_support", "partial_support", "weak_support", "unsupported"}
        for claim in result["claims"]:
            assert claim["support_strength"] in valid

    def test_claim_ids_match_registry(self):
        from evidence.selector import select_evidence

        result = select_evidence(Q1, "vector", [])
        ids = [c["claim_id"] for c in result["claims"]]
        assert "CLAIM-Q1-01" in ids
        assert "CLAIM-Q1-02" in ids
        assert "CLAIM-Q1-03" in ids

    def test_q1_02_unsupported_with_empty_context(self):
        from evidence.selector import select_evidence

        result = select_evidence(Q1, "vector", [])
        claim = next(c for c in result["claims"] if c["claim_id"] == "CLAIM-Q1-02")
        assert claim["support_strength"] == "unsupported"

    def test_q1_02_strong_when_inc001_in_context(self):
        from evidence.selector import select_evidence

        ctx = _make_context([("INC-001", "incident"), ("ADR-001", "adr")])
        result = select_evidence(Q1, "hybrid", ctx)
        claim = next(c for c in result["claims"] if c["claim_id"] == "CLAIM-Q1-02")
        assert claim["support_strength"] == "strong_support"

    def test_q2_01_unsupported_without_adr003(self):
        from evidence.selector import select_evidence

        ctx = _make_context([("ADR-007", "adr"), ("INC-002", "incident")])
        result = select_evidence(Q2, "vector", ctx)
        claim = next(c for c in result["claims"] if c["claim_id"] == "CLAIM-Q2-01")
        assert claim["support_strength"] == "unsupported"

    def test_q2_01_strong_with_adr003(self):
        from evidence.selector import select_evidence

        ctx = _make_context([("ADR-007", "adr"), ("ADR-003", "adr")])
        result = select_evidence(Q2, "hybrid", ctx)
        claim = next(c for c in result["claims"] if c["claim_id"] == "CLAIM-Q2-01")
        assert claim["support_strength"] == "strong_support"

    def test_q3_01_partial_with_adr011_and_adr005(self):
        from evidence.selector import select_evidence

        ctx = _make_context([("ADR-011", "adr"), ("ADR-005", "adr")])
        result = select_evidence(Q3, "hybrid", ctx)
        claim = next(c for c in result["claims"] if c["claim_id"] == "CLAIM-Q3-01")
        assert claim["support_strength"] == "partial_support"

    def test_q3_01_strong_with_adr011_only(self):
        from evidence.selector import select_evidence

        ctx = _make_context([("ADR-011", "adr"), ("SYS-007", "system")])
        result = select_evidence(Q3, "hybrid_with_semantic_model", ctx)
        claim = next(c for c in result["claims"] if c["claim_id"] == "CLAIM-Q3-01")
        assert claim["support_strength"] == "strong_support"

    def test_evidence_ids_populated_for_supported_claims(self):
        from evidence.selector import select_evidence

        ctx = _make_context([("INC-001", "incident"), ("ADR-001", "adr")])
        result = select_evidence(Q1, "hybrid", ctx)
        claim = next(c for c in result["claims"] if c["claim_id"] == "CLAIM-Q1-02")
        assert len(claim["evidence_ids"]) > 0

    def test_evidence_ids_empty_for_unsupported_claims(self):
        from evidence.selector import select_evidence

        ctx = _make_context([("ADR-001", "adr")])  # no INC-001
        result = select_evidence(Q1, "vector", ctx)
        claim = next(c for c in result["claims"] if c["claim_id"] == "CLAIM-Q1-02")
        assert claim["evidence_ids"] == []

    def test_evidence_links_contain_missing_entry_for_unsupported(self):
        from evidence.selector import select_evidence

        ctx = _make_context([("ADR-007", "adr")])  # no ADR-003
        result = select_evidence(Q2, "vector", ctx)
        missing_links = [
            e for e in result["evidence_links"]
            if e["evidence_type"] == "missing" and e["claim_id"] == "CLAIM-Q2-01"
        ]
        assert len(missing_links) == 1
        assert "reason" in missing_links[0]
        assert len(missing_links[0]["reason"]) > 10

    def test_evidence_links_contain_chunk_entries_for_supported(self):
        from evidence.selector import select_evidence

        ctx = _make_context([("ADR-003", "adr"), ("ADR-007", "adr")])
        result = select_evidence(Q2, "hybrid", ctx)
        chunk_links = [
            e for e in result["evidence_links"]
            if e["evidence_type"] == "chunk"
        ]
        assert len(chunk_links) > 0

    def test_relation_evidence_emitted_for_relation_evidence_types(self):
        """SC-E6: relation evidence attached when context item has matching relations."""
        from evidence.selector import select_evidence

        ctx = _make_context_with_relations(
            "ADR-007", "adr",
            [
                {
                    "relation_type": "supersedes",
                    "source_id": "ADR-007",
                    "target_id": "ADR-003",
                    "demo_role": "critical_supersession",
                }
            ],
        ) + _make_context([("ADR-003", "adr")])
        result = select_evidence(Q2, "hybrid", ctx)
        rel_links = [
            e for e in result["evidence_links"]
            if e["evidence_type"] == "relation"
        ]
        assert len(rel_links) > 0
        assert rel_links[0]["relation_type"] == "supersedes"

    def test_answer_text_is_non_empty_string(self):
        from evidence.selector import select_evidence

        result = select_evidence(Q1, "vector", [])
        assert isinstance(result["answer_text"], str)
        assert len(result["answer_text"]) > 20

    def test_answer_text_varies_by_context(self):
        """Full context should produce a different (more complete) answer than empty."""
        from evidence.selector import select_evidence

        empty_result = select_evidence(Q1, "vector", [])
        full_ctx = _make_context([("INC-001", "incident"), ("ADR-001", "adr"), ("POL-001", "policy")])
        full_result = select_evidence(Q1, "hybrid", full_ctx)
        assert empty_result["answer_text"] != full_result["answer_text"]

    def test_answer_text_full_q1_mentions_inc001(self):
        """Full Q1 answer should reference the invalidation cascade incident."""
        from evidence.selector import select_evidence

        ctx = _make_context([("INC-001", "incident"), ("ADR-001", "adr"), ("POL-001", "policy")])
        result = select_evidence(Q1, "hybrid", ctx)
        assert "INC-001" in result["answer_text"] or "invalidation" in result["answer_text"].lower()

    def test_answer_text_full_q2_mentions_adr003(self):
        """Full Q2 answer should describe the original approach."""
        from evidence.selector import select_evidence

        ctx = _make_context([
            ("ADR-003", "adr"), ("ADR-007", "adr"),
            ("INC-002", "incident"), ("COM-001", "committee"),
        ])
        result = select_evidence(Q2, "hybrid", ctx)
        assert "synchronous" in result["answer_text"].lower() or "ADR-003" in result["answer_text"]


# ---------------------------------------------------------------------------
# 5. Integration tests — SC-E1 through SC-E6 against real pipeline
# ---------------------------------------------------------------------------


@pytest.mark.skipif(
    not _FULL_PIPELINE_PRESENT,
    reason="Full pipeline not built. Run 'make run-ingestion && make run-vector-index' first.",
)
class TestSCEvidenceCriteria:
    """Integration tests verifying SC-E1 through SC-E6 against real data."""

    @pytest.fixture(autouse=True)
    def reset_caches(self):
        from graph.store import reset_graph_cache
        from vector.searcher import reset_model_cache
        from vector.store import reset_index_cache

        from evidence.linker import reset_linker_caches

        reset_index_cache()
        reset_model_cache()
        reset_graph_cache()
        reset_linker_caches()
        yield
        reset_index_cache()
        reset_model_cache()
        reset_graph_cache()
        reset_linker_caches()

    def _run(self, query: str, mode: str) -> dict:
        from hybrid.orchestrator import run_hybrid

        from evidence.selector import select_evidence

        if mode in ("hybrid", "hybrid_with_semantic_model"):
            result = run_hybrid(query, use_semantic_model=(mode == "hybrid_with_semantic_model"))
            selected_context = result["selected_context"]
        elif mode == "vector":
            from vector.searcher import vector_search
            hits = vector_search(query, top_k=10)
            selected_context = hits[:5]
        else:
            selected_context = []

        return select_evidence(query, mode, selected_context)

    # --- SC-E1 ---

    def test_sc_e1_q1_has_3_claims_vector(self):
        result = self._run(Q1, "vector")
        assert len(result["claims"]) == 3, f"SC-E1 Q1 vector: {len(result['claims'])} claims"

    def test_sc_e1_q2_has_3_claims_hybrid(self):
        result = self._run(Q2, "hybrid")
        assert len(result["claims"]) == 3

    def test_sc_e1_q3_has_3_claims_semantic(self):
        result = self._run(Q3, "hybrid_with_semantic_model")
        assert len(result["claims"]) == 3

    # --- SC-E2 ---

    def test_sc_e2_all_claims_have_valid_support_strength(self):
        valid = {"strong_support", "partial_support", "weak_support", "unsupported"}
        for query, mode in [(Q1, "vector"), (Q2, "hybrid"), (Q3, "hybrid_with_semantic_model")]:
            result = self._run(query, mode)
            for claim in result["claims"]:
                assert claim["support_strength"] in valid, (
                    f"SC-E2 invalid support_strength '{claim['support_strength']}' "
                    f"for {claim['claim_id']} in {mode}"
                )

    # --- SC-E3 ---

    def test_sc_e3_claim_q1_02_differs_across_modes(self):
        """SC-E3: CLAIM-Q1-02 must differ between vector and hybrid.

        INC-001 is the confirmed missing-relevant document for Q1 in vector mode
        (SC-V1 holds with all-MiniLM-L6-v2). ADR-003 reaches vector top-5 for Q2
        with this model (the embedding is semantically powerful), so Q1 / INC-001 is
        the reliable cross-mode difference.
        """
        vec = self._run(Q1, "vector")
        hyb = self._run(Q1, "hybrid")

        q1_02_vec = next(c for c in vec["claims"] if c["claim_id"] == "CLAIM-Q1-02")
        q1_02_hyb = next(c for c in hyb["claims"] if c["claim_id"] == "CLAIM-Q1-02")

        assert q1_02_vec["support_strength"] != q1_02_hyb["support_strength"], (
            f"SC-E3 FAIL: CLAIM-Q1-02 has same strength in both modes: "
            f"{q1_02_vec['support_strength']}"
        )

    # --- SC-E4 ---

    def test_sc_e4_q1_02_unsupported_in_vector(self):
        """SC-E4: CLAIM-Q1-02 is unsupported in vector mode (INC-001 not retrieved).

        INC-001 uses 'revocation registry', 'stateless token', 'invalidation cascade'
        — vocabulary that is semantically distant from 'JWT risks' in vector space.
        SC-V1 guarantees INC-001 is not in the vector top-10 for Q1.
        """
        result = self._run(Q1, "vector")
        claim = next(c for c in result["claims"] if c["claim_id"] == "CLAIM-Q1-02")
        assert claim["support_strength"] == "unsupported", (
            f"SC-E4 FAIL: CLAIM-Q1-02 is {claim['support_strength']} in vector mode "
            f"(INC-001 should not be in vector top-5 for Q1)"
        )

    def test_sc_e4_q1_02_strong_support_in_hybrid(self):
        """SC-E4 (hybrid side): CLAIM-Q1-02 is strong_support in hybrid mode."""
        result = self._run(Q1, "hybrid")
        claim = next(c for c in result["claims"] if c["claim_id"] == "CLAIM-Q1-02")
        assert claim["support_strength"] == "strong_support", (
            f"SC-E4 FAIL: CLAIM-Q1-02 is {claim['support_strength']} in hybrid mode "
            f"(INC-001 should be graph-recovered)"
        )

    # --- SC-E5 ---

    def test_sc_e5_supported_claims_have_evidence_ids(self):
        """SC-E5: Every supported claim has at least one evidence_id."""
        for query, mode in [(Q1, "hybrid"), (Q2, "hybrid"), (Q3, "hybrid_with_semantic_model")]:
            result = self._run(query, mode)
            for claim in result["claims"]:
                if claim["support_strength"] != "unsupported":
                    assert len(claim["evidence_ids"]) > 0, (
                        f"SC-E5 FAIL: {claim['claim_id']} is {claim['support_strength']} "
                        f"but has no evidence_ids in {mode} mode"
                    )

    def test_sc_e5_unsupported_claims_have_missing_evidence_link(self):
        """SC-E5: Unsupported claims get a 'missing' evidence link with a reason.

        Uses CLAIM-Q1-02 (INC-001 missing from vector Q1) — the confirmed unsupported
        case with the all-MiniLM-L6-v2 model.
        """
        result = self._run(Q1, "vector")
        q1_02 = next(c for c in result["claims"] if c["claim_id"] == "CLAIM-Q1-02")
        assert q1_02["support_strength"] == "unsupported"

        missing = [
            e for e in result["evidence_links"]
            if e["evidence_type"] == "missing" and e["claim_id"] == "CLAIM-Q1-02"
        ]
        assert len(missing) == 1, "SC-E5: Missing claim should have exactly one 'missing' link"
        assert len(missing[0].get("reason", "")) > 10

    # --- SC-E6 ---

    def test_sc_e6_q2_hybrid_has_chunk_evidence(self):
        """SC-E6: Q2 hybrid should have chunk evidence items."""
        result = self._run(Q2, "hybrid")
        chunk_links = [e for e in result["evidence_links"] if e["evidence_type"] == "chunk"]
        assert len(chunk_links) > 0, "SC-E6 FAIL: No chunk evidence in Q2 hybrid"

    def test_sc_e6_q2_hybrid_has_relation_evidence(self):
        """SC-E6: Q2 hybrid should have at least one relation evidence item (supersedes edge)."""
        result = self._run(Q2, "hybrid")
        rel_links = [e for e in result["evidence_links"] if e["evidence_type"] == "relation"]
        assert len(rel_links) > 0, (
            "SC-E6 FAIL: No relation evidence in Q2 hybrid. "
            "Expected ADR-007 → supersedes → ADR-003 edge."
        )

    def test_sc_e6_relation_evidence_has_required_fields(self):
        result = self._run(Q2, "hybrid")
        rel_links = [e for e in result["evidence_links"] if e["evidence_type"] == "relation"]
        for rel in rel_links:
            assert "relation_type" in rel
            assert "source_id" in rel
            assert "target_id" in rel

    # --- Additional integration checks ---

    def test_q1_vector_q1_02_unsupported(self):
        """CLAIM-Q1-02 requires INC-001 which is not in vector top-5."""
        result = self._run(Q1, "vector")
        claim = next(c for c in result["claims"] if c["claim_id"] == "CLAIM-Q1-02")
        assert claim["support_strength"] == "unsupported"

    def test_q1_hybrid_q1_02_strong(self):
        """CLAIM-Q1-02 should be strong in hybrid (INC-001 graph-recovered)."""
        result = self._run(Q1, "hybrid")
        claim = next(c for c in result["claims"] if c["claim_id"] == "CLAIM-Q1-02")
        assert claim["support_strength"] == "strong_support"

    def test_q3_hybrid_q3_01_not_unsupported(self):
        """CLAIM-Q3-01 should be supported (strong or partial) in plain hybrid.

        ADR-011 is graph-recovered for Q3 in hybrid mode, so CLAIM-Q3-01 is at minimum
        partial_support. ADR-005 scores low (~0.35) for Q3 in vector space and does not
        reach the top-5 selected_context, so contamination does not fire in practice.
        The contamination scenario is demonstrated in unit tests and in the
        hybrid_with_semantic_model comparison (ADR-005 excluded by semantic filter).
        """
        result = self._run(Q3, "hybrid")
        claim = next(c for c in result["claims"] if c["claim_id"] == "CLAIM-Q3-01")
        assert claim["support_strength"] in ("strong_support", "partial_support"), (
            f"Q3 hybrid CLAIM-Q3-01 expected supported, got: {claim['support_strength']}"
        )

    def test_q3_hybrid_semantic_q3_01_strong(self):
        """CLAIM-Q3-01 should be strong in hybrid+semantic (ADR-005 excluded)."""
        result = self._run(Q3, "hybrid_with_semantic_model")
        claim = next(c for c in result["claims"] if c["claim_id"] == "CLAIM-Q3-01")
        assert claim["support_strength"] == "strong_support", (
            f"Q3 semantic CLAIM-Q3-01 expected strong_support, got: {claim['support_strength']}"
        )

    def test_answer_text_is_non_empty_for_all_modes(self):
        for query, mode in [
            (Q1, "vector"), (Q1, "hybrid"),
            (Q2, "vector"), (Q2, "hybrid"),
            (Q3, "hybrid_with_semantic_model"),
        ]:
            result = self._run(query, mode)
            assert len(result["answer_text"]) > 30, (
                f"answer_text too short for {mode}: {result['answer_text']!r}"
            )


# ---------------------------------------------------------------------------
# 6. Integration tests — linker.py
# ---------------------------------------------------------------------------


@pytest.mark.skipif(
    not _DATA_PRESENT,
    reason="Ingestion data not built. Run 'make run-ingestion' first.",
)
class TestLinkerIntegration:
    @pytest.fixture(autouse=True)
    def reset_caches(self):
        from evidence.linker import reset_linker_caches
        reset_linker_caches()
        yield
        reset_linker_caches()

    def test_build_provenance_links_returns_list(self):
        from evidence.linker import build_provenance_links
        result = build_provenance_links(["ADR-001"])
        assert isinstance(result, list)

    def test_build_provenance_links_for_adr001(self):
        from evidence.linker import build_provenance_links
        result = build_provenance_links(["ADR-001"])
        assert len(result) > 0
        ids = [r["object_id"] for r in result]
        assert "ADR-001" in ids

    def test_build_provenance_links_includes_trust_note_for_adr003(self):
        """ADR-003's approving authority (Finance Committee) is dissolved — trust note present."""
        from evidence.linker import build_provenance_links
        result = build_provenance_links(["ADR-003"])
        adr003 = next((r for r in result if r["object_id"] == "ADR-003"), None)
        assert adr003 is not None
        assert adr003["trust_note"] is not None, (
            "ADR-003 provenance should have a trust_note (dissolved Finance Committee)"
        )

    def test_build_provenance_links_returns_empty_for_empty_input(self):
        from evidence.linker import build_provenance_links
        assert build_provenance_links([]) == []

    def test_build_provenance_links_record_has_required_fields(self):
        from evidence.linker import build_provenance_links
        result = build_provenance_links(["ADR-001"])
        assert len(result) > 0
        rec = result[0]
        for field in ("record_id", "object_id", "producing_agent", "created_at"):
            assert field in rec

    def test_build_lineage_links_returns_list(self):
        from evidence.linker import build_lineage_links
        result = build_lineage_links(["ADR-001"])
        assert isinstance(result, list)

    def test_build_lineage_links_returns_empty_for_empty_input(self):
        from evidence.linker import build_lineage_links
        assert build_lineage_links([]) == []

    def test_build_lineage_links_event_has_required_fields(self):
        from evidence.linker import build_lineage_links
        result = build_lineage_links(["ADR-001"])
        if result:
            ev = result[0]
            for field in ("event_id", "stage_name", "input_object_ids", "output_object_ids"):
                assert field in ev

    def test_build_lineage_links_count_capped(self):
        from evidence import linker
        from evidence.linker import build_lineage_links

        result = build_lineage_links(["ADR-001", "ADR-003", "ADR-007", "INC-001", "INC-002"])
        assert len(result) <= linker.MAX_LINEAGE_EVENTS


# ---------------------------------------------------------------------------
# 7. API integration tests — all modes return real evidence (not stubs)
# ---------------------------------------------------------------------------


@pytest.mark.skipif(
    not _FULL_PIPELINE_PRESENT,
    reason="Full pipeline not built. Run 'make run-ingestion && make run-vector-index' first.",
)
class TestQueryAPIEvidenceModel:
    @pytest.fixture
    def client(self):
        from fastapi.testclient import TestClient
        from graph.store import reset_graph_cache
        from main import app
        from vector.searcher import reset_model_cache
        from vector.store import reset_index_cache

        from evidence.linker import reset_linker_caches

        reset_index_cache()
        reset_model_cache()
        reset_graph_cache()
        reset_linker_caches()
        yield TestClient(app)
        reset_index_cache()
        reset_model_cache()
        reset_graph_cache()
        reset_linker_caches()

    def test_phase_is_10(self, client):
        resp = client.post("/query", json={"query": Q1, "mode": "hybrid"})
        assert int(resp.json()["phase"]) >= 10

    def test_hybrid_q1_has_3_claims(self, client):
        resp = client.post("/query", json={"query": Q1, "mode": "hybrid"})
        body = resp.json()
        assert len(body["claims"]) == 3

    def test_hybrid_claims_are_not_stubs(self, client):
        resp = client.post("/query", json={"query": Q1, "mode": "hybrid"})
        body = resp.json()
        for claim in body["claims"]:
            assert "[stub]" not in claim["claim_id"]
            assert claim["claim_id"].startswith("CLAIM-Q")

    def test_hybrid_claims_have_support_strength(self, client):
        resp = client.post("/query", json={"query": Q1, "mode": "hybrid"})
        valid = {"strong_support", "partial_support", "weak_support", "unsupported"}
        for claim in resp.json()["claims"]:
            assert claim["support_strength"] in valid

    def test_vector_q1_claim_q1_02_unsupported(self, client):
        """API-level SC-E4: CLAIM-Q1-02 unsupported in vector mode (INC-001 not retrieved)."""
        resp = client.post("/query", json={"query": Q1, "mode": "vector"})
        claims = resp.json()["claims"]
        q1_02 = next((c for c in claims if c["claim_id"] == "CLAIM-Q1-02"), None)
        assert q1_02 is not None
        assert q1_02["support_strength"] == "unsupported"

    def test_hybrid_q1_claim_q1_02_strong(self, client):
        """API-level SC-E4: CLAIM-Q1-02 strong_support in hybrid mode (INC-001 graph-recovered)."""
        resp = client.post("/query", json={"query": Q1, "mode": "hybrid"})
        claims = resp.json()["claims"]
        q1_02 = next((c for c in claims if c["claim_id"] == "CLAIM-Q1-02"), None)
        assert q1_02 is not None
        assert q1_02["support_strength"] == "strong_support"

    def test_hybrid_q2_has_evidence_links(self, client):
        resp = client.post("/query", json={"query": Q2, "mode": "hybrid"})
        body = resp.json()
        assert len(body["evidence_links"]) > 0

    def test_hybrid_q2_has_relation_evidence_link(self, client):
        """SC-E6 via API: relation evidence present for Q2 hybrid."""
        resp = client.post("/query", json={"query": Q2, "mode": "hybrid"})
        ev_links = resp.json()["evidence_links"]
        rel_links = [e for e in ev_links if e["evidence_type"] == "relation"]
        assert len(rel_links) > 0, "SC-E6: No relation evidence in Q2 hybrid API response"

    def test_answer_text_is_not_stub(self, client):
        resp = client.post("/query", json={"query": Q1, "mode": "hybrid"})
        answer = resp.json()["answer_text"]
        assert "[Phase" not in answer, f"answer_text is still a stub: {answer!r}"
        assert len(answer) > 30

    def test_provenance_links_present_for_hybrid(self, client):
        resp = client.post("/query", json={"query": Q1, "mode": "hybrid"})
        body = resp.json()
        assert isinstance(body["provenance_links"], list)
        assert len(body["provenance_links"]) > 0

    def test_lineage_links_present_for_hybrid(self, client):
        resp = client.post("/query", json={"query": Q1, "mode": "hybrid"})
        body = resp.json()
        assert isinstance(body["lineage_links"], list)
        assert len(body["lineage_links"]) > 0

    def test_semantic_mode_q3_claim_q3_01_strong(self, client):
        """API-level: Q3 in semantic mode gives strong_support for CLAIM-Q3-01."""
        resp = client.post(
            "/query", json={"query": Q3, "mode": "hybrid_with_semantic_model"}
        )
        claims = resp.json()["claims"]
        q3_01 = next((c for c in claims if c["claim_id"] == "CLAIM-Q3-01"), None)
        assert q3_01 is not None
        assert q3_01["support_strength"] == "strong_support"

    def test_vector_mode_returns_real_claims(self, client):
        resp = client.post("/query", json={"query": Q1, "mode": "vector"})
        assert resp.status_code == 200
        body = resp.json()
        assert len(body["claims"]) == 3
        for c in body["claims"]:
            assert c["claim_id"].startswith("CLAIM-Q")

    def test_graph_mode_returns_claims(self, client):
        resp = client.post("/query", json={"query": Q1, "mode": "graph"})
        assert resp.status_code == 200
        body = resp.json()
        assert isinstance(body["claims"], list)
