"""Tests for Phase 6 — Semantic Model.

Covers:
  - CanonicalConcept and SemanticInterpretation model invariants
  - Concept registry completeness and structure
  - SC-S1: "replaced" maps to supersedes_relation
  - SC-S2: supersedes_relation warning is emitted
  - SC-S3: "active subscribers" maps to paying_active_subscribers
  - SC-S4: paying_active_subscribers warning is emitted
  - SC-S5: interpret() returns SemanticInterpretation for all query forms
  - SC-S6: ADR-005 excluded when paying_active_subscribers fires
  - apply_semantic_filter correctness
  - Storage round-trip (write/read)
  - API: real SemanticInterpretation returned for hybrid_with_semantic_model mode
"""

from __future__ import annotations

import json
import tempfile
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

# ---------------------------------------------------------------------------
# Imports under test
# ---------------------------------------------------------------------------
from models.semantic import CanonicalConcept, SemanticInterpretation
from semantic.concepts import (
    ALL_CONCEPTS,
    CONCEPT_REGISTRY,
    WARNING_RULES,
    get_all_concepts,
    get_concept,
)
from semantic.filter import apply_semantic_filter
from semantic.interpreter import interpret


# ===========================================================================
# Concept registry structure tests
# ===========================================================================


class TestConceptRegistry:
    def test_all_concepts_non_empty(self):
        assert len(ALL_CONCEPTS) >= 10, "Expected at least 10 canonical concepts"

    def test_all_concept_ids_unique(self):
        ids = [c.concept_id for c in ALL_CONCEPTS]
        assert len(ids) == len(set(ids)), "Duplicate concept_id found in registry"

    def test_concept_registry_dict_matches_list(self):
        for concept in ALL_CONCEPTS:
            assert concept.concept_id in CONCEPT_REGISTRY
            assert CONCEPT_REGISTRY[concept.concept_id] is concept

    def test_required_demo_concepts_present(self):
        """All concepts required by demo queries must be registered."""
        required = {
            "StatelessAuthToken",
            "AuthenticationMechanism",
            "OperationalRisk",
            "SupersededDecision",
            "supersedes_relation",
            "ActiveDecision",
            "PaymentProcessing",
            "CDNService",
            "paying_active_subscribers",
            "PeakConcurrencyEvent",
            "AutoscalingPolicy",
        }
        registered = set(CONCEPT_REGISTRY.keys())
        missing = required - registered
        assert not missing, f"Missing required concepts: {missing}"

    def test_all_concepts_have_aliases(self):
        for c in ALL_CONCEPTS:
            assert c.aliases, f"Concept {c.concept_id!r} has no aliases"

    def test_all_aliases_lowercase(self):
        for c in ALL_CONCEPTS:
            for alias in c.aliases:
                assert alias == alias.lower(), (
                    f"Alias {alias!r} in concept {c.concept_id!r} is not lowercase"
                )

    def test_valid_concept_types(self):
        valid = {"metric", "relation_type", "component", "risk", "process"}
        for c in ALL_CONCEPTS:
            assert c.concept_type in valid, (
                f"Concept {c.concept_id!r} has invalid type {c.concept_type!r}"
            )

    def test_paying_active_subscribers_excludes_adr_005(self):
        """SC-S6 prerequisite: the concept must declare ADR-005 as excluded."""
        concept = get_concept("paying_active_subscribers")
        assert "ADR-005" in concept.excluded_doc_ids

    def test_get_concept_raises_on_unknown(self):
        with pytest.raises(KeyError):
            get_concept("nonexistent_concept_xyz")

    def test_warning_rules_keys_are_concept_ids(self):
        for concept_id in WARNING_RULES:
            assert concept_id in CONCEPT_REGISTRY, (
                f"WARNING_RULES key {concept_id!r} not in CONCEPT_REGISTRY"
            )

    def test_supersedes_relation_has_warning(self):
        """SC-S2 prerequisite: warning rule must exist."""
        assert "supersedes_relation" in WARNING_RULES
        assert "deprecated" in WARNING_RULES["supersedes_relation"].lower()

    def test_paying_active_subscribers_has_warning(self):
        """SC-S4 prerequisite: warning rule must exist."""
        assert "paying_active_subscribers" in WARNING_RULES
        assert "adr-005" in WARNING_RULES["paying_active_subscribers"].lower()

    def test_get_all_concepts_returns_full_list(self):
        concepts = get_all_concepts()
        assert concepts is ALL_CONCEPTS or concepts == ALL_CONCEPTS


# ===========================================================================
# Interpreter tests — SC-S1, SC-S2, SC-S3, SC-S4, SC-S5
# ===========================================================================


class TestInterpreterSC_S1:
    """SC-S1: 'replaced' in query must resolve to supersedes_relation."""

    def test_replaced_maps_to_supersedes_relation(self):
        result = interpret("What replaced the original payment approach?")
        assert "replaced" in result.resolved_aliases
        assert result.resolved_aliases["replaced"] == "supersedes_relation"

    def test_supersedes_relation_in_canonical_concepts(self):
        result = interpret("What replaced the original payment approach?")
        ids = [c.concept_id for c in result.canonical_concepts]
        assert "supersedes_relation" in ids

    def test_deprecated_also_maps_to_supersedes_relation(self):
        result = interpret("Which decisions were deprecated?")
        assert "deprecated" in result.resolved_aliases
        assert result.resolved_aliases["deprecated"] == "supersedes_relation"

    def test_superseded_also_maps_to_supersedes_relation(self):
        result = interpret("What was superseded by the new design?")
        assert "superseded" in result.resolved_aliases
        assert result.resolved_aliases["superseded"] == "supersedes_relation"


class TestInterpreterSC_S2:
    """SC-S2: supersedes_relation warning must be emitted when concept fires."""

    def test_warning_emitted_for_replaced(self):
        result = interpret("What replaced the original approach?")
        assert result.semantic_warnings, "Expected at least one warning"
        warning_text = " ".join(result.semantic_warnings).lower()
        assert "supersedes_relation" in warning_text or "deprecated" in warning_text

    def test_warning_contains_deprecated_and_superseded(self):
        result = interpret("What replaced the original payment approach?")
        combined = " ".join(result.semantic_warnings)
        assert "deprecated" in combined.lower() or "superseded" in combined.lower()


class TestInterpreterSC_S3:
    """SC-S3: 'active subscribers' must resolve to paying_active_subscribers."""

    def test_active_subscribers_maps_to_paying_active_subscribers(self):
        result = interpret("How does the CDN scale for active subscribers?")
        assert "active subscribers" in result.resolved_aliases
        assert result.resolved_aliases["active subscribers"] == "paying_active_subscribers"

    def test_paying_active_subscribers_in_canonical_concepts(self):
        result = interpret("How does the CDN scale for active subscribers?")
        ids = [c.concept_id for c in result.canonical_concepts]
        assert "paying_active_subscribers" in ids

    def test_paying_subscribers_also_maps(self):
        result = interpret("CDN capacity for paying subscribers")
        assert "paying subscribers" in result.resolved_aliases
        assert result.resolved_aliases["paying subscribers"] == "paying_active_subscribers"

    def test_subscriber_load_also_maps(self):
        result = interpret("How does the CDN handle subscriber load?")
        assert "subscriber load" in result.resolved_aliases
        assert result.resolved_aliases["subscriber load"] == "paying_active_subscribers"


class TestInterpreterSC_S4:
    """SC-S4: paying_active_subscribers warning must be emitted."""

    def test_warning_emitted_for_active_subscribers(self):
        result = interpret("How does the CDN scale for active subscribers?")
        assert result.semantic_warnings
        combined = " ".join(result.semantic_warnings).lower()
        assert "paying_active_subscribers" in combined or "adr-005" in combined

    def test_warning_mentions_registered_users_exclusion(self):
        result = interpret("CDN autoscaling for active subscribers")
        combined = " ".join(result.semantic_warnings).lower()
        assert "registered_users" in combined or "monthly_active_users" in combined or "adr-005" in combined


class TestInterpreterSC_S5:
    """SC-S5: interpret() returns SemanticInterpretation for all query forms."""

    def test_returns_semantic_interpretation_instance(self):
        result = interpret("What are the risks of JWT tokens?")
        assert isinstance(result, SemanticInterpretation)

    def test_raw_query_preserved(self):
        query = "What are the known risks of JWT authentication?"
        result = interpret(query)
        assert result.raw_query == query

    def test_empty_query_returns_empty_interpretation(self):
        result = interpret("")
        assert isinstance(result, SemanticInterpretation)
        assert result.canonical_concepts == []
        assert result.resolved_aliases == {}
        assert result.semantic_warnings == []
        assert result.excluded_doc_ids == []
        assert result.interpretation_notes is None

    def test_unmatched_query_returns_empty_interpretation(self):
        result = interpret("completely unrelated query xyz abc 12345")
        assert result.canonical_concepts == []

    def test_q1_jwt_query_matches(self):
        result = interpret("What are the known risks of JWT tokens in the auth system?")
        ids = [c.concept_id for c in result.canonical_concepts]
        assert "StatelessAuthToken" in ids

    def test_q2_payment_query_matches(self):
        result = interpret("What replaced the original payment processing approach and why was it justified?")
        ids = [c.concept_id for c in result.canonical_concepts]
        assert "supersedes_relation" in ids
        assert "PaymentProcessing" in ids

    def test_q3_cdn_query_matches(self):
        result = interpret("How does the CDN autoscale for active subscribers at peak load?")
        ids = [c.concept_id for c in result.canonical_concepts]
        assert "CDNService" in ids
        assert "paying_active_subscribers" in ids

    def test_no_duplicate_concept_ids_in_result(self):
        result = interpret("What replaced the original payment approach?")
        ids = [c.concept_id for c in result.canonical_concepts]
        assert len(ids) == len(set(ids))

    def test_no_duplicate_aliases_in_resolved(self):
        result = interpret("What replaced the original payment approach?")
        keys = list(result.resolved_aliases.keys())
        assert len(keys) == len(set(keys))

    def test_excluded_doc_ids_list_type(self):
        result = interpret("CDN for active subscribers")
        assert isinstance(result.excluded_doc_ids, list)

    def test_interpretation_notes_non_empty_when_matched(self):
        result = interpret("CDN autoscaling for active subscribers")
        assert result.interpretation_notes is not None
        assert len(result.interpretation_notes) > 0


class TestInterpreterSC_S6:
    """SC-S6: ADR-005 must appear in excluded_doc_ids when paying_active_subscribers fires."""

    def test_adr_005_in_excluded_doc_ids(self):
        result = interpret("How does the CDN scale for active subscribers?")
        assert "ADR-005" in result.excluded_doc_ids

    def test_adr_005_excluded_for_subscriber_load(self):
        result = interpret("CDN handling subscriber load at peak")
        assert "ADR-005" in result.excluded_doc_ids

    def test_adr_005_not_excluded_for_unrelated_query(self):
        result = interpret("What are the risks of JWT tokens?")
        assert "ADR-005" not in result.excluded_doc_ids

    def test_adr_005_not_excluded_for_q2_query(self):
        result = interpret("What replaced the original payment approach?")
        assert "ADR-005" not in result.excluded_doc_ids

    def test_excluded_doc_ids_sorted(self):
        result = interpret("CDN autoscaling for active subscribers at peak load")
        # Should be sorted (deterministic ordering)
        assert result.excluded_doc_ids == sorted(result.excluded_doc_ids)


# ===========================================================================
# apply_semantic_filter tests
# ===========================================================================


class TestApplySemanticFilter:
    """Tests for the semantic chunk filter function."""

    def _make_chunk(self, doc_id: str, field: str = "context") -> object:
        """Build a minimal Chunk-like object for testing."""
        from models.chunk import Chunk

        return Chunk(
            chunk_id=f"{doc_id}:{field}",
            doc_id=doc_id,
            doc_type="adr",
            field_name=field,
            text=f"Sample text from {doc_id}",
            metadata={},
        )

    def test_no_exclusions_returns_all_included(self):
        chunks = [self._make_chunk("ADR-001"), self._make_chunk("ADR-002")]
        interpretation = interpret("What are the risks of JWT tokens?")
        assert "ADR-005" not in interpretation.excluded_doc_ids
        included, excluded = apply_semantic_filter(chunks, interpretation)
        assert len(included) == 2
        assert len(excluded) == 0

    def test_adr_005_excluded_for_q3_query(self):
        chunks = [
            self._make_chunk("ADR-005"),
            self._make_chunk("ADR-011"),
            self._make_chunk("SYS-007"),
        ]
        interpretation = interpret("How does the CDN scale for active subscribers?")
        included, excluded = apply_semantic_filter(chunks, interpretation)
        included_ids = [c.doc_id for c in included]
        excluded_ids = [c.doc_id for c in excluded]
        assert "ADR-005" not in included_ids
        assert "ADR-005" in excluded_ids
        assert "ADR-011" in included_ids
        assert "SYS-007" in included_ids

    def test_empty_chunk_list_returns_empty(self):
        interpretation = interpret("CDN autoscaling for active subscribers")
        included, excluded = apply_semantic_filter([], interpretation)
        assert included == []
        assert excluded == []

    def test_all_chunks_excluded_when_all_match(self):
        chunks = [self._make_chunk("ADR-005"), self._make_chunk("ADR-005", "status")]
        interpretation = interpret("CDN for active subscribers")
        included, excluded = apply_semantic_filter(chunks, interpretation)
        assert len(included) == 0
        assert len(excluded) == 2

    def test_order_preserved_in_included(self):
        chunks = [
            self._make_chunk("ADR-001"),
            self._make_chunk("ADR-003"),
            self._make_chunk("ADR-011"),
        ]
        interpretation = interpret("CDN for active subscribers")
        included, _ = apply_semantic_filter(chunks, interpretation)
        assert [c.doc_id for c in included] == ["ADR-001", "ADR-003", "ADR-011"]

    def test_order_preserved_in_excluded(self):
        chunks = [
            self._make_chunk("ADR-005", "context"),
            self._make_chunk("ADR-005", "decision"),
            self._make_chunk("ADR-005", "rationale"),
        ]
        interpretation = interpret("CDN for active subscribers")
        _, excluded = apply_semantic_filter(chunks, interpretation)
        assert [c.field_name for c in excluded] == ["context", "decision", "rationale"]

    def test_empty_excluded_doc_ids_passthrough(self):
        chunks = [self._make_chunk("ADR-001"), self._make_chunk("ADR-002")]
        interpretation = SemanticInterpretation(
            raw_query="unmatched query",
            canonical_concepts=[],
            resolved_aliases={},
            semantic_warnings=[],
            excluded_doc_ids=[],
        )
        included, excluded = apply_semantic_filter(chunks, interpretation)
        assert len(included) == 2
        assert len(excluded) == 0

    def test_multiple_excluded_docs(self):
        interpretation = SemanticInterpretation(
            raw_query="test",
            canonical_concepts=[],
            resolved_aliases={},
            semantic_warnings=[],
            excluded_doc_ids=["ADR-005", "ADR-007"],
        )
        from models.chunk import Chunk

        chunks = [
            Chunk(chunk_id="ADR-005:ctx", doc_id="ADR-005", doc_type="adr", field_name="context", text="x", metadata={}),
            Chunk(chunk_id="ADR-007:ctx", doc_id="ADR-007", doc_type="adr", field_name="context", text="x", metadata={}),
            Chunk(chunk_id="ADR-011:ctx", doc_id="ADR-011", doc_type="adr", field_name="context", text="x", metadata={}),
        ]
        included, excluded = apply_semantic_filter(chunks, interpretation)
        assert [c.doc_id for c in included] == ["ADR-011"]
        assert {c.doc_id for c in excluded} == {"ADR-005", "ADR-007"}


# ===========================================================================
# Storage round-trip
# ===========================================================================


class TestSemanticStorageRoundTrip:
    def test_write_and_read_semantic_model(self, tmp_path):
        """write_semantic_model / read_semantic_model must be lossless."""
        import json

        from models.semantic import CanonicalConcept
        from storage.writer import _write_json  # noqa: PLC2701

        target = tmp_path / "semantic_model.json"
        concepts = get_all_concepts()

        # Write manually without touching the real SEMANTIC_MODEL_PATH
        _write_json(target, [c.model_dump() for c in concepts])

        # Read back
        with target.open(encoding="utf-8") as f:
            loaded = [CanonicalConcept(**item) for item in json.load(f)]

        assert len(loaded) == len(concepts)
        for original, restored in zip(concepts, loaded):
            assert restored.concept_id == original.concept_id
            assert restored.aliases == original.aliases
            assert restored.excluded_doc_ids == original.excluded_doc_ids
            assert restored.concept_type == original.concept_type

    def test_serialized_paying_active_subscribers_has_adr_005(self, tmp_path):
        from storage.writer import _write_json  # noqa: PLC2701

        target = tmp_path / "semantic_model.json"
        concepts = get_all_concepts()
        _write_json(target, [c.model_dump() for c in concepts])

        with target.open(encoding="utf-8") as f:
            data = json.load(f)

        pas = next(c for c in data if c["concept_id"] == "paying_active_subscribers")
        assert "ADR-005" in pas["excluded_doc_ids"]


# ===========================================================================
# API integration — SemanticInterpretation in QueryResponse
# ===========================================================================


class TestQueryAPISemanticInterpretation:
    @pytest.fixture
    def client(self):
        from main import app

        return TestClient(app)

    def test_hybrid_with_semantic_model_returns_real_interpretation(self, client):
        resp = client.post(
            "/query",
            json={
                "query": "How does the CDN autoscale for active subscribers?",
                "mode": "hybrid_with_semantic_model",
            },
        )
        assert resp.status_code == 200
        body = resp.json()
        si = body.get("semantic_interpretation")
        assert si is not None, "Expected semantic_interpretation to be populated"
        assert si["raw_query"] == "How does the CDN autoscale for active subscribers?"

    def test_hybrid_with_semantic_model_resolves_active_subscribers(self, client):
        resp = client.post(
            "/query",
            json={
                "query": "CDN autoscaling for active subscribers",
                "mode": "hybrid_with_semantic_model",
            },
        )
        body = resp.json()
        si = body["semantic_interpretation"]
        assert "active subscribers" in si["resolved_aliases"]
        assert si["resolved_aliases"]["active subscribers"] == "paying_active_subscribers"

    def test_hybrid_with_semantic_model_excludes_adr_005(self, client):
        resp = client.post(
            "/query",
            json={
                "query": "How does the CDN scale for active subscribers?",
                "mode": "hybrid_with_semantic_model",
            },
        )
        body = resp.json()
        si = body["semantic_interpretation"]
        assert "ADR-005" in si["excluded_doc_ids"]

    def test_vector_mode_returns_no_interpretation(self, client):
        resp = client.post(
            "/query",
            json={
                "query": "How does the CDN scale for active subscribers?",
                "mode": "vector",
            },
        )
        assert resp.status_code == 200
        body = resp.json()
        assert body["semantic_interpretation"] is None

    def test_graph_mode_returns_no_interpretation(self, client):
        resp = client.post(
            "/query",
            json={"query": "CDN scaling", "mode": "graph"},
        )
        assert resp.status_code == 200
        assert resp.json()["semantic_interpretation"] is None

    def test_hybrid_mode_returns_no_interpretation(self, client):
        resp = client.post(
            "/query",
            json={"query": "CDN scaling", "mode": "hybrid"},
        )
        assert resp.status_code == 200
        assert resp.json()["semantic_interpretation"] is None

    def test_phase_field_is_current(self, client):
        resp = client.post(
            "/query",
            json={"query": "JWT risks", "mode": "hybrid_with_semantic_model"},
        )
        # Phase is bumped as orchestration layers are added; assert >= 6
        assert int(resp.json()["phase"]) >= 6

    def test_sc_s1_via_api_replaced_maps_supersedes_relation(self, client):
        """SC-S1 end-to-end via API."""
        resp = client.post(
            "/query",
            json={
                "query": "What replaced the original payment approach?",
                "mode": "hybrid_with_semantic_model",
            },
        )
        si = resp.json()["semantic_interpretation"]
        assert si["resolved_aliases"].get("replaced") == "supersedes_relation"

    def test_sc_s2_via_api_warning_emitted(self, client):
        """SC-S2 end-to-end via API."""
        resp = client.post(
            "/query",
            json={
                "query": "What replaced the original payment approach?",
                "mode": "hybrid_with_semantic_model",
            },
        )
        si = resp.json()["semantic_interpretation"]
        combined = " ".join(si["semantic_warnings"]).lower()
        assert "deprecated" in combined or "superseded" in combined

    def test_sc_s3_via_api_active_subscribers_resolved(self, client):
        """SC-S3 end-to-end via API."""
        resp = client.post(
            "/query",
            json={
                "query": "How does the CDN scale for active subscribers?",
                "mode": "hybrid_with_semantic_model",
            },
        )
        si = resp.json()["semantic_interpretation"]
        assert si["resolved_aliases"].get("active subscribers") == "paying_active_subscribers"

    def test_sc_s4_via_api_warning_contains_adr_005(self, client):
        """SC-S4 end-to-end via API."""
        resp = client.post(
            "/query",
            json={
                "query": "CDN autoscaling for active subscribers",
                "mode": "hybrid_with_semantic_model",
            },
        )
        si = resp.json()["semantic_interpretation"]
        combined = " ".join(si["semantic_warnings"]).lower()
        assert "adr-005" in combined or "registered_users" in combined

    def test_sc_s5_via_api_interpretation_returned(self, client):
        """SC-S5 end-to-end via API."""
        resp = client.post(
            "/query",
            json={
                "query": "What are the known risks of JWT tokens?",
                "mode": "hybrid_with_semantic_model",
            },
        )
        assert resp.json()["semantic_interpretation"] is not None

    def test_sc_s6_via_api_adr_005_excluded(self, client):
        """SC-S6 end-to-end via API."""
        resp = client.post(
            "/query",
            json={
                "query": "How does the CDN scale for active subscribers?",
                "mode": "hybrid_with_semantic_model",
            },
        )
        si = resp.json()["semantic_interpretation"]
        assert "ADR-005" in si["excluded_doc_ids"]
