"""Tests for Phase 4 — Provenance Model.

Verifies:
  1. Agent registry is complete and correctly typed
  2. Trust notes are registered only for dissolved/inactive authorities
  3. ADR-003 document provenance carries the demo-critical trust note
  4. generate_all_provenance produces records for all object types
  5. Full object coverage (≥ documents + chunks + entities + relations)
  6. record_id, object_id, object_type, source_document_id invariants
  7. Automated extraction records carry the correct run_id
  8. Human-authored records have run_id=None
  9. Relation provenance: edges.json-sourced relations use 'edge_list_authoring'
 10. write_provenance / read_provenance round-trip
"""

from __future__ import annotations

import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).parent.parent.parent / "backend"))

from ingestion.chunker import chunk_all, load_all_documents
from ingestion.entity_extractor import extract_all_entities
from ingestion.relation_extractor import extract_all_relations
from models.provenance import AgentRef, ProvenanceRecord
from provenance.agents import (
    AGENTS,
    APPROVED_BY_MAP,
    DOC_AUTHOR_MAP,
    TRUST_NOTES,
    get_agent,
    get_trust_note,
)
from provenance.generator import (
    generate_all_provenance,
    generate_chunk_provenance,
    generate_document_provenance,
    generate_entity_provenance,
    generate_relation_provenance,
)


# ---------------------------------------------------------------------------
# Shared fixtures
# ---------------------------------------------------------------------------


@pytest.fixture(scope="module")
def pipeline_outputs():
    """Run full pipeline once; return (docs, chunks, entities, relations)."""
    docs = load_all_documents()
    chunks = chunk_all()
    entities = extract_all_entities(chunks)
    relations = extract_all_relations()
    return docs, chunks, entities, relations


@pytest.fixture(scope="module")
def all_provenance(pipeline_outputs):
    """Generate all provenance records (the combined list)."""
    docs, chunks, entities, relations = pipeline_outputs
    return generate_all_provenance(docs, chunks, entities, relations, run_id="run-001")


# ---------------------------------------------------------------------------
# 1. Agent registry completeness
# ---------------------------------------------------------------------------


class TestAgentRegistry:
    def test_all_agents_have_valid_type(self):
        valid_types = {"automated", "human", "committee"}
        for agent_id, agent in AGENTS.items():
            assert agent.agent_type in valid_types, (
                f"Agent '{agent_id}' has invalid type '{agent.agent_type}'"
            )

    def test_pipeline_agent_is_automated(self):
        agent = get_agent("ingestion-pipeline-v1")
        assert agent.agent_type == "automated"

    def test_finance_committee_is_registered(self):
        agent = get_agent("finance-committee")
        assert agent.agent_type == "committee"
        assert "dissolved" in agent.description.lower()

    def test_get_agent_raises_for_unknown_id(self):
        with pytest.raises(KeyError):
            get_agent("nonexistent-agent")

    def test_doc_author_map_covers_all_doc_ids(self):
        """Every doc_id in DOC_AUTHOR_MAP must resolve to a registered agent."""
        for doc_id, agent_id in DOC_AUTHOR_MAP.items():
            assert agent_id in AGENTS, (
                f"DOC_AUTHOR_MAP['{doc_id}'] = '{agent_id}' not in AGENTS"
            )

    def test_approved_by_map_values_in_agents(self):
        for committee_id, agent_id in APPROVED_BY_MAP.items():
            assert agent_id in AGENTS, (
                f"APPROVED_BY_MAP['{committee_id}'] = '{agent_id}' not in AGENTS"
            )


# ---------------------------------------------------------------------------
# 2. Trust notes
# ---------------------------------------------------------------------------


class TestTrustNotes:
    def test_finance_committee_has_trust_note(self):
        note = get_trust_note("finance-committee")
        assert note is not None
        assert "dissolved" in note.lower()
        assert "2023-06-01" in note

    def test_security_committee_has_no_trust_note(self):
        assert get_trust_note("security-committee") is None

    def test_architecture_review_board_has_no_trust_note(self):
        assert get_trust_note("architecture-review-board") is None

    def test_pipeline_agent_has_no_trust_note(self):
        assert get_trust_note("ingestion-pipeline-v1") is None


# ---------------------------------------------------------------------------
# 3. ADR-003 demo-critical trust note
# ---------------------------------------------------------------------------


class TestADR003TrustNote:
    def test_adr_003_document_provenance_has_trust_note(self, pipeline_outputs):
        docs, *_ = pipeline_outputs
        doc_records = generate_document_provenance(docs)
        adr_003 = next(
            (r for r in doc_records if r.object_id == "ADR-003"), None
        )
        assert adr_003 is not None, "No provenance record found for ADR-003"
        assert adr_003.trust_note is not None, (
            "ADR-003 should carry a trust note (dissolved committee)"
        )
        assert "dissolved" in adr_003.trust_note.lower()
        assert "COM-FIN" in adr_003.trust_note or "Finance Committee" in adr_003.trust_note

    def test_adr_003_approving_agent_is_finance_committee(self, pipeline_outputs):
        docs, *_ = pipeline_outputs
        doc_records = generate_document_provenance(docs)
        adr_003 = next(r for r in doc_records if r.object_id == "ADR-003")
        assert adr_003.approving_agent is not None
        assert adr_003.approving_agent.agent_id == "finance-committee"

    def test_adr_003_producing_agent_is_payments_team(self, pipeline_outputs):
        docs, *_ = pipeline_outputs
        doc_records = generate_document_provenance(docs)
        adr_003 = next(r for r in doc_records if r.object_id == "ADR-003")
        assert adr_003.producing_agent.agent_id == "adr-author-pay"

    def test_only_one_record_has_trust_note_in_documents(self, pipeline_outputs):
        """Currently only ADR-003's approver is a dissolved committee."""
        docs, *_ = pipeline_outputs
        doc_records = generate_document_provenance(docs)
        trust_noted = [r for r in doc_records if r.trust_note is not None]
        assert len(trust_noted) == 1
        assert trust_noted[0].object_id == "ADR-003"


# ---------------------------------------------------------------------------
# 4. Full provenance coverage
# ---------------------------------------------------------------------------


class TestFullCoverage:
    def test_document_count_equals_loaded_docs(self, pipeline_outputs, all_provenance):
        docs, *_ = pipeline_outputs
        doc_records = [r for r in all_provenance if r.object_type == "document"]
        assert len(doc_records) == len(docs)

    def test_chunk_count_equals_chunks(self, pipeline_outputs, all_provenance):
        _, chunks, *_ = pipeline_outputs
        chunk_records = [r for r in all_provenance if r.object_type == "chunk"]
        assert len(chunk_records) == len(chunks)

    def test_entity_count_equals_entities(self, pipeline_outputs, all_provenance):
        _, _, entities, _ = pipeline_outputs
        entity_records = [r for r in all_provenance if r.object_type == "entity"]
        assert len(entity_records) == len(entities)

    def test_relation_count_equals_relations(self, pipeline_outputs, all_provenance):
        _, _, _, relations = pipeline_outputs
        relation_records = [r for r in all_provenance if r.object_type == "relation"]
        assert len(relation_records) == len(relations)

    def test_total_count_is_sum_of_all_objects(self, pipeline_outputs, all_provenance):
        docs, chunks, entities, relations = pipeline_outputs
        expected = len(docs) + len(chunks) + len(entities) + len(relations)
        assert len(all_provenance) == expected

    def test_all_33_documents_have_provenance(self, pipeline_outputs, all_provenance):
        docs, *_ = pipeline_outputs
        expected_doc_ids = {
            doc.get(next(k for k in doc if k.endswith("_id")))
            for _, doc in docs
        }
        prov_doc_ids = {
            r.object_id for r in all_provenance if r.object_type == "document"
        }
        # All expected doc IDs should be in provenance
        assert expected_doc_ids.issubset(prov_doc_ids)


# ---------------------------------------------------------------------------
# 5. ProvenanceRecord field invariants
# ---------------------------------------------------------------------------


class TestRecordInvariants:
    def test_record_ids_are_unique(self, all_provenance):
        ids = [r.record_id for r in all_provenance]
        assert len(ids) == len(set(ids)), "Duplicate record_id values found"

    def test_record_id_format(self, all_provenance):
        """record_id must follow 'prov:{object_type}:{object_id}'."""
        for r in all_provenance:
            expected_prefix = f"prov:{r.object_type}:"
            assert r.record_id.startswith(expected_prefix), (
                f"record_id '{r.record_id}' does not start with '{expected_prefix}'"
            )
            assert r.record_id == f"prov:{r.object_type}:{r.object_id}"

    def test_object_types_are_valid(self, all_provenance):
        valid = {"document", "chunk", "entity", "relation"}
        for r in all_provenance:
            assert r.object_type in valid

    def test_source_document_id_is_non_empty(self, all_provenance):
        for r in all_provenance:
            assert r.source_document_id, (
                f"Record '{r.record_id}' has empty source_document_id"
            )

    def test_producing_agent_fields_are_non_empty(self, all_provenance):
        for r in all_provenance:
            assert r.producing_agent.agent_id
            assert r.producing_agent.agent_type
            assert r.producing_agent.description

    def test_approving_agent_only_on_documents(self, all_provenance):
        """Only document records may have a non-null approving_agent."""
        for r in all_provenance:
            if r.object_type != "document":
                assert r.approving_agent is None, (
                    f"Non-document record '{r.record_id}' has an approving_agent"
                )

    def test_created_at_is_non_empty_string(self, all_provenance):
        for r in all_provenance:
            assert isinstance(r.created_at, str)
            assert r.created_at


# ---------------------------------------------------------------------------
# 6. Run ID rules
# ---------------------------------------------------------------------------


class TestRunId:
    def test_document_records_have_no_run_id(self, all_provenance):
        for r in all_provenance:
            if r.object_type == "document":
                assert r.run_id is None, (
                    f"Document record '{r.record_id}' should have run_id=None"
                )

    def test_chunk_records_carry_run_id(self, all_provenance):
        chunk_records = [r for r in all_provenance if r.object_type == "chunk"]
        assert all(r.run_id == "run-001" for r in chunk_records)

    def test_entity_records_carry_run_id(self, all_provenance):
        entity_records = [r for r in all_provenance if r.object_type == "entity"]
        assert all(r.run_id == "run-001" for r in entity_records)

    def test_relation_records_carry_run_id(self, all_provenance):
        relation_records = [r for r in all_provenance if r.object_type == "relation"]
        assert all(r.run_id == "run-001" for r in relation_records)


# ---------------------------------------------------------------------------
# 7. Relation extraction activity differentiation
# ---------------------------------------------------------------------------


class TestRelationActivity:
    def test_edges_json_relations_use_edge_list_authoring(self, pipeline_outputs):
        _, _, _, relations = pipeline_outputs
        relation_records = generate_relation_provenance(relations, run_id="run-001")
        edge_list_records = [
            r for r in relation_records if r.extraction_activity == "edge_list_authoring"
        ]
        # There should be at least one edges.json-sourced relation
        assert len(edge_list_records) > 0

    def test_yaml_relations_use_relation_extraction(self, pipeline_outputs):
        _, _, _, relations = pipeline_outputs
        relation_records = generate_relation_provenance(relations, run_id="run-001")
        yaml_records = [
            r for r in relation_records if r.extraction_activity == "relation_extraction"
        ]
        assert len(yaml_records) > 0

    def test_all_relation_activities_are_valid(self, all_provenance):
        valid_activities = {"relation_extraction", "edge_list_authoring"}
        for r in all_provenance:
            if r.object_type == "relation":
                assert r.extraction_activity in valid_activities


# ---------------------------------------------------------------------------
# 8. write / read round-trip
# ---------------------------------------------------------------------------


class TestStorageRoundTrip:
    def test_provenance_round_trip(self, tmp_path, all_provenance, monkeypatch):
        """write_provenance then read_provenance returns equivalent records."""
        import storage.paths as sp
        from storage.reader import read_provenance
        from storage.writer import write_provenance

        # Redirect PROVENANCE_PATH to a temp file
        tmp_file = tmp_path / "provenance.json"
        monkeypatch.setattr(sp, "PROVENANCE_PATH", tmp_file)
        monkeypatch.setattr(sp, "DATA_PROCESSED_DIR", tmp_path)

        import storage.writer as sw
        import storage.reader as sr
        monkeypatch.setattr(sw, "PROVENANCE_PATH", tmp_file)
        monkeypatch.setattr(sr, "PROVENANCE_PATH", tmp_file)

        write_provenance(all_provenance)
        assert tmp_file.exists()

        loaded = read_provenance()
        assert len(loaded) == len(all_provenance)

        # Spot-check ADR-003 trust note survives round-trip
        adr_003_loaded = next(
            (r for r in loaded if r.object_id == "ADR-003" and r.object_type == "document"),
            None,
        )
        assert adr_003_loaded is not None
        assert adr_003_loaded.trust_note is not None
        assert "dissolved" in adr_003_loaded.trust_note.lower()
