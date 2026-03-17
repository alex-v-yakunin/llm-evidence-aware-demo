"""Tests for Phase 5 — Lineage Model.

Each test class maps to one or more success criteria:

  TestStageConstants      — STAGE_NAMES and JOB_IDS completeness
  TestRawIngestionEvents  — SC-L4 (every document has a raw_ingestion event)
  TestSCL1StageCoverage   — SC-L1 (all 8 mandatory stages populated)
  TestSCL2Q2Chain         — SC-L2 (CLAIM-Q2-02 chain walkable)
  TestSCL3Q3SemanticStage — SC-L3 (CLAIM-Q3-01 chain includes semantic_interpretation)
  TestSCL5PathLength      — SC-L5 (Q2 answer-to-source ≥ 5 distinct events)
  TestSCL6StableIds       — SC-L6 (lineage IDs cross-reference chunk/prov/relation records)
  TestRecordInvariants    — event_id format, uniqueness, non-empty IDs
  TestStorageRoundTrip    — write_lineage / read_lineage round-trip
"""

from __future__ import annotations

import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).parent.parent.parent / "backend"))

from ingestion.chunker import chunk_all, load_all_documents
from ingestion.entity_extractor import extract_all_entities
from ingestion.relation_extractor import extract_all_relations
from lineage.builder import build_all_lineage
from lineage.stages import (
    CLAIM_Q1_02,
    CLAIM_Q2_02,
    CLAIM_Q3_01,
    JOB_IDS,
    REQUIRED_STAGES_SC_L1,
    RETRIEVAL_OUTPUT_Q2,
    RETRIEVAL_OUTPUT_Q3,
    SEMANTIC_CONCEPT_Q3,
    SEMANTIC_INTERPRETATION,
    STAGE_NAMES,
)
from lineage.store import (
    events_for_object,
    events_for_stage,
    stage_names_present,
    upstream_lineage,
)
from models.lineage import LineageEvent


# ---------------------------------------------------------------------------
# Shared fixtures
# ---------------------------------------------------------------------------


@pytest.fixture(scope="module")
def pipeline_outputs():
    """Run the full pipeline once per test session."""
    docs = load_all_documents()
    chunks = chunk_all()
    entities = extract_all_entities(chunks)
    relations = extract_all_relations()
    return docs, chunks, entities, relations


@pytest.fixture(scope="module")
def all_lineage(pipeline_outputs):
    """Build the full lineage event list."""
    docs, chunks, entities, relations = pipeline_outputs
    return build_all_lineage(docs, chunks, entities, relations)


# ---------------------------------------------------------------------------
# Stage constants
# ---------------------------------------------------------------------------


class TestStageConstants:
    def test_stage_names_has_nine_entries(self):
        assert len(STAGE_NAMES) == 9

    def test_required_stages_sc_l1_has_eight_entries(self):
        assert len(REQUIRED_STAGES_SC_L1) == 8
        assert SEMANTIC_INTERPRETATION not in REQUIRED_STAGES_SC_L1

    def test_semantic_interpretation_in_stage_names(self):
        assert SEMANTIC_INTERPRETATION in STAGE_NAMES

    def test_job_ids_covers_all_doc_types(self):
        expected = {"adr", "system", "incident", "policy", "committee"}
        assert expected.issubset(set(JOB_IDS.keys()))

    def test_all_job_id_values_are_non_empty_strings(self):
        for doc_type, job_id in JOB_IDS.items():
            assert isinstance(job_id, str) and job_id, (
                f"JOB_IDS['{doc_type}'] is empty"
            )


# ---------------------------------------------------------------------------
# SC-L4 — every document has a raw_ingestion event
# ---------------------------------------------------------------------------


class TestRawIngestionEvents:
    def test_raw_ingestion_count_equals_doc_count(self, pipeline_outputs, all_lineage):
        docs, *_ = pipeline_outputs
        raw_events = events_for_stage("raw_ingestion", all_lineage)
        assert len(raw_events) == len(docs)

    def test_every_doc_id_has_raw_ingestion(self, pipeline_outputs, all_lineage):
        docs, *_ = pipeline_outputs
        raw_output_ids: set[str] = set()
        for e in events_for_stage("raw_ingestion", all_lineage):
            raw_output_ids.update(e.output_object_ids)

        # Build expected doc IDs from the loaded documents
        _ID_FIELD = {
            "adr": "adr_id",
            "system": "system_id",
            "incident": "incident_id",
            "policy": "policy_id",
            "committee": "event_id",
        }
        for doc_type, doc in docs:
            doc_id = doc.get(_ID_FIELD[doc_type], "")
            assert doc_id in raw_output_ids, (
                f"No raw_ingestion output for doc_id '{doc_id}'"
            )

    def test_raw_ingestion_inputs_reference_yaml_source(self, all_lineage):
        for e in events_for_stage("raw_ingestion", all_lineage):
            assert len(e.input_object_ids) == 1
            assert e.input_object_ids[0].endswith(".yaml"), (
                f"raw_ingestion input should be a .yaml filename, got: {e.input_object_ids[0]}"
            )

    def test_raw_ingestion_events_have_run_id(self, all_lineage):
        for e in events_for_stage("raw_ingestion", all_lineage):
            assert e.run_id == "run-001"


# ---------------------------------------------------------------------------
# SC-L1 — all 8 mandatory stages are populated
# ---------------------------------------------------------------------------


class TestSCL1StageCoverage:
    def test_all_required_stages_present(self, all_lineage):
        present = stage_names_present(all_lineage)
        for stage in REQUIRED_STAGES_SC_L1:
            assert stage in present, (
                f"Required stage '{stage}' is missing from lineage store (SC-L1)"
            )

    def test_each_required_stage_has_at_least_one_event(self, all_lineage):
        for stage in REQUIRED_STAGES_SC_L1:
            events = events_for_stage(stage, all_lineage)
            assert len(events) > 0, (
                f"Stage '{stage}' has zero events (SC-L1)"
            )

    def test_semantic_interpretation_stage_also_present(self, all_lineage):
        """SC-L3 prerequisite: semantic_interpretation must also be in the store."""
        present = stage_names_present(all_lineage)
        assert SEMANTIC_INTERPRETATION in present

    def test_chunking_count_equals_chunks(self, pipeline_outputs, all_lineage):
        _, chunks, *_ = pipeline_outputs
        chunk_events = events_for_stage("chunking", all_lineage)
        assert len(chunk_events) == len(chunks)

    def test_entity_extraction_count_equals_entities(self, pipeline_outputs, all_lineage):
        _, _, entities, _ = pipeline_outputs
        entity_events = events_for_stage("entity_extraction", all_lineage)
        assert len(entity_events) == len(entities)

    def test_relation_construction_count_equals_relations(self, pipeline_outputs, all_lineage):
        _, _, _, relations = pipeline_outputs
        rel_events = events_for_stage("relation_construction", all_lineage)
        assert len(rel_events) == len(relations)

    def test_vector_indexing_count_equals_chunks(self, pipeline_outputs, all_lineage):
        _, chunks, *_ = pipeline_outputs
        vi_events = events_for_stage("vector_indexing", all_lineage)
        assert len(vi_events) == len(chunks)

    def test_graph_loading_count_equals_relations(self, pipeline_outputs, all_lineage):
        _, _, _, relations = pipeline_outputs
        gl_events = events_for_stage("graph_loading", all_lineage)
        assert len(gl_events) == len(relations)

    def test_retrieval_execution_has_three_demo_events(self, all_lineage):
        """One demo event per query: Q1, Q2, Q3."""
        re_events = events_for_stage("retrieval_execution", all_lineage)
        assert len(re_events) == 3

    def test_evidence_selection_has_three_demo_events(self, all_lineage):
        es_events = events_for_stage("evidence_selection", all_lineage)
        assert len(es_events) == 3


# ---------------------------------------------------------------------------
# SC-L2 — CLAIM-Q2-02 chain is walkable: answer → INC-002 → COM-001 → ADR-007
# ---------------------------------------------------------------------------


class TestSCL2Q2Chain:
    def test_claim_q2_02_is_in_lineage_store(self, all_lineage):
        """CLAIM-Q2-02 must appear as an output_object_id in the lineage store."""
        evidence_events = events_for_stage("evidence_selection", all_lineage)
        output_ids: set[str] = set()
        for e in evidence_events:
            output_ids.update(e.output_object_ids)
        assert CLAIM_Q2_02 in output_ids, (
            f"'{CLAIM_Q2_02}' not found in any evidence_selection output_object_ids"
        )

    def test_upstream_lineage_q2_is_non_empty(self, all_lineage):
        chain = upstream_lineage(CLAIM_Q2_02, all_lineage)
        assert len(chain) > 0

    def test_upstream_lineage_q2_contains_evidence_selection(self, all_lineage):
        chain = upstream_lineage(CLAIM_Q2_02, all_lineage)
        stages = {e.stage_name for e in chain}
        assert "evidence_selection" in stages

    def test_upstream_lineage_q2_contains_retrieval_execution(self, all_lineage):
        chain = upstream_lineage(CLAIM_Q2_02, all_lineage)
        stages = {e.stage_name for e in chain}
        assert "retrieval_execution" in stages

    def test_upstream_lineage_q2_contains_raw_ingestion_for_inc_002(self, all_lineage):
        """The chain must reach INC-002's raw_ingestion event (SC-L2 path)."""
        chain = upstream_lineage(CLAIM_Q2_02, all_lineage)
        raw_events = [e for e in chain if e.stage_name == "raw_ingestion"]
        raw_outputs: set[str] = set()
        for e in raw_events:
            raw_outputs.update(e.output_object_ids)
        assert "INC-002" in raw_outputs, (
            "upstream_lineage(CLAIM-Q2-02) should reach INC-002 raw_ingestion (SC-L2)"
        )

    def test_upstream_lineage_q2_contains_raw_ingestion_for_com_001(self, all_lineage):
        chain = upstream_lineage(CLAIM_Q2_02, all_lineage)
        raw_events = [e for e in chain if e.stage_name == "raw_ingestion"]
        raw_outputs: set[str] = {oid for e in raw_events for oid in e.output_object_ids}
        assert "COM-001" in raw_outputs, (
            "upstream_lineage(CLAIM-Q2-02) should reach COM-001 raw_ingestion (SC-L2)"
        )

    def test_upstream_lineage_q2_contains_raw_ingestion_for_adr_007(self, all_lineage):
        chain = upstream_lineage(CLAIM_Q2_02, all_lineage)
        raw_events = [e for e in chain if e.stage_name == "raw_ingestion"]
        raw_outputs: set[str] = {oid for e in raw_events for oid in e.output_object_ids}
        assert "ADR-007" in raw_outputs, (
            "upstream_lineage(CLAIM-Q2-02) should reach ADR-007 raw_ingestion (SC-L2)"
        )

    def test_retrieval_output_q2_in_lineage(self, all_lineage):
        """ADR-007:decision must appear as a lineage object."""
        events = events_for_object(RETRIEVAL_OUTPUT_Q2, all_lineage)
        assert len(events) > 0, (
            f"No lineage events found for '{RETRIEVAL_OUTPUT_Q2}'"
        )


# ---------------------------------------------------------------------------
# SC-L3 — CLAIM-Q3-01 chain includes semantic_interpretation stage
# ---------------------------------------------------------------------------


class TestSCL3Q3SemanticStage:
    def test_claim_q3_01_is_in_lineage_store(self, all_lineage):
        evidence_events = events_for_stage("evidence_selection", all_lineage)
        output_ids: set[str] = {oid for e in evidence_events for oid in e.output_object_ids}
        assert CLAIM_Q3_01 in output_ids

    def test_upstream_lineage_q3_reaches_semantic_interpretation(self, all_lineage):
        chain = upstream_lineage(CLAIM_Q3_01, all_lineage)
        stages = {e.stage_name for e in chain}
        assert SEMANTIC_INTERPRETATION in stages, (
            "upstream_lineage(CLAIM-Q3-01) must include a semantic_interpretation "
            "stage event (SC-L3)"
        )

    def test_semantic_interpretation_event_resolves_paying_active_subscribers(
        self, all_lineage
    ):
        sem_events = events_for_stage(SEMANTIC_INTERPRETATION, all_lineage)
        assert len(sem_events) == 1
        event = sem_events[0]
        assert SEMANTIC_CONCEPT_Q3 in event.output_object_ids, (
            "semantic_interpretation event should produce 'semantic:paying_active_subscribers'"
        )

    def test_semantic_interpretation_links_to_retrieval_execution(self, all_lineage):
        """The semantic concept output must be an input to the Q3 retrieval event."""
        re_events = events_for_stage("retrieval_execution", all_lineage)
        q3_retrieval = next(
            (e for e in re_events if "Q3" in e.event_id), None
        )
        assert q3_retrieval is not None
        assert SEMANTIC_CONCEPT_Q3 in q3_retrieval.input_object_ids, (
            "Q3 retrieval_execution should consume the semantic concept as input"
        )

    def test_retrieval_output_q3_in_lineage(self, all_lineage):
        events = events_for_object(RETRIEVAL_OUTPUT_Q3, all_lineage)
        assert len(events) > 0


# ---------------------------------------------------------------------------
# SC-L5 — Q2 answer-to-source path spans ≥ 5 distinct lineage events
# ---------------------------------------------------------------------------


class TestSCL5PathLength:
    def test_q2_upstream_chain_has_at_least_five_events(self, all_lineage):
        chain = upstream_lineage(CLAIM_Q2_02, all_lineage)
        assert len(chain) >= 5, (
            f"Expected ≥5 events in Q2 lineage chain, got {len(chain)} (SC-L5)"
        )

    def test_q2_chain_covers_at_least_three_distinct_stages(self, all_lineage):
        chain = upstream_lineage(CLAIM_Q2_02, all_lineage)
        stages = {e.stage_name for e in chain}
        assert len(stages) >= 3, (
            f"Expected ≥3 distinct stages in Q2 chain, got {stages}"
        )

    def test_q1_claim_is_reachable(self, all_lineage):
        """CLAIM-Q1-02 must also be wired in the lineage store."""
        evidence_events = events_for_stage("evidence_selection", all_lineage)
        output_ids: set[str] = {oid for e in evidence_events for oid in e.output_object_ids}
        assert CLAIM_Q1_02 in output_ids


# ---------------------------------------------------------------------------
# SC-L6 — stable IDs cross-reference other processed data files
# ---------------------------------------------------------------------------


class TestSCL6StableIds:
    def test_chunking_outputs_match_chunk_ids(self, pipeline_outputs, all_lineage):
        """Chunking event output_object_ids must match actual chunk_ids."""
        _, chunks, *_ = pipeline_outputs
        chunk_ids = {c.chunk_id for c in chunks}
        chunk_events = events_for_stage("chunking", all_lineage)
        for event in chunk_events:
            for oid in event.output_object_ids:
                assert oid in chunk_ids, (
                    f"chunking event output '{oid}' not in chunks.json"
                )

    def test_chunking_inputs_match_doc_ids(self, pipeline_outputs, all_lineage):
        """Chunking event input_object_ids must match known doc IDs."""
        docs, *_ = pipeline_outputs
        _ID_FIELD = {
            "adr": "adr_id",
            "system": "system_id",
            "incident": "incident_id",
            "policy": "policy_id",
            "committee": "event_id",
        }
        doc_ids = {doc.get(_ID_FIELD[dt], "") for dt, doc in docs}
        chunk_events = events_for_stage("chunking", all_lineage)
        for event in chunk_events:
            for iid in event.input_object_ids:
                assert iid in doc_ids, (
                    f"chunking event input '{iid}' not a known doc_id"
                )

    def test_entity_extraction_inputs_match_chunk_ids(self, pipeline_outputs, all_lineage):
        _, chunks, *_ = pipeline_outputs
        chunk_ids = {c.chunk_id for c in chunks}
        for event in events_for_stage("entity_extraction", all_lineage):
            for iid in event.input_object_ids:
                assert iid in chunk_ids, (
                    f"entity_extraction input '{iid}' not in chunks.json"
                )

    def test_entity_extraction_outputs_match_entity_ids(self, pipeline_outputs, all_lineage):
        _, _, entities, _ = pipeline_outputs
        entity_ids = {e.entity_id for e in entities}
        for event in events_for_stage("entity_extraction", all_lineage):
            for oid in event.output_object_ids:
                assert oid in entity_ids, (
                    f"entity_extraction output '{oid}' not in entities.json"
                )

    def test_relation_construction_outputs_match_relation_ids(
        self, pipeline_outputs, all_lineage
    ):
        _, _, _, relations = pipeline_outputs
        relation_ids = {r.relation_id for r in relations}
        for event in events_for_stage("relation_construction", all_lineage):
            for oid in event.output_object_ids:
                assert oid in relation_ids, (
                    f"relation_construction output '{oid}' not in relations.json"
                )

    def test_vector_indexing_inputs_match_chunk_ids(self, pipeline_outputs, all_lineage):
        _, chunks, *_ = pipeline_outputs
        chunk_ids = {c.chunk_id for c in chunks}
        for event in events_for_stage("vector_indexing", all_lineage):
            for iid in event.input_object_ids:
                assert iid in chunk_ids

    def test_graph_loading_inputs_match_relation_ids(self, pipeline_outputs, all_lineage):
        _, _, _, relations = pipeline_outputs
        relation_ids = {r.relation_id for r in relations}
        for event in events_for_stage("graph_loading", all_lineage):
            for iid in event.input_object_ids:
                assert iid in relation_ids


# ---------------------------------------------------------------------------
# Record invariants
# ---------------------------------------------------------------------------


class TestRecordInvariants:
    def test_event_ids_are_unique(self, all_lineage):
        ids = [e.event_id for e in all_lineage]
        assert len(ids) == len(set(ids)), "Duplicate event_id values found"

    def test_event_id_format(self, all_lineage):
        for e in all_lineage:
            assert e.event_id.startswith(f"lineage:{e.stage_name}:"), (
                f"event_id '{e.event_id}' does not start with 'lineage:{e.stage_name}:'"
            )

    def test_all_stage_names_are_valid(self, all_lineage):
        valid = set(STAGE_NAMES)
        for e in all_lineage:
            assert e.stage_name in valid, (
                f"Unknown stage_name '{e.stage_name}' in event '{e.event_id}'"
            )

    def test_created_at_is_non_empty_string(self, all_lineage):
        for e in all_lineage:
            assert isinstance(e.created_at, str) and e.created_at

    def test_output_object_ids_non_empty(self, all_lineage):
        for e in all_lineage:
            assert len(e.output_object_ids) > 0, (
                f"Event '{e.event_id}' has no output_object_ids"
            )

    def test_automated_events_have_run_id(self, all_lineage):
        automated_stages = {
            "raw_ingestion",
            "chunking",
            "entity_extraction",
            "relation_construction",
            "vector_indexing",
            "graph_loading",
        }
        for e in all_lineage:
            if e.stage_name in automated_stages:
                assert e.run_id is not None, (
                    f"Automated event '{e.event_id}' should have a run_id"
                )

    def test_demo_anchor_events_have_no_run_id(self, all_lineage):
        demo_stages = {"retrieval_execution", "evidence_selection", "semantic_interpretation"}
        for e in all_lineage:
            if e.stage_name in demo_stages:
                assert e.run_id is None, (
                    f"Demo anchor event '{e.event_id}' should have run_id=None"
                )


# ---------------------------------------------------------------------------
# Store utility tests
# ---------------------------------------------------------------------------


class TestStoreUtilities:
    def test_events_for_stage_filters_correctly(self, all_lineage):
        result = events_for_stage("raw_ingestion", all_lineage)
        assert all(e.stage_name == "raw_ingestion" for e in result)

    def test_events_for_object_finds_both_input_and_output(self, all_lineage):
        """ADR-007 should appear in both raw_ingestion output and retrieval_execution input."""
        events = events_for_object("ADR-007", all_lineage)
        stages = {e.stage_name for e in events}
        assert "raw_ingestion" in stages
        assert "retrieval_execution" in stages

    def test_stage_names_present_returns_set(self, all_lineage):
        result = stage_names_present(all_lineage)
        assert isinstance(result, set)
        assert len(result) == len(STAGE_NAMES)

    def test_upstream_lineage_returns_no_duplicates(self, all_lineage):
        chain = upstream_lineage(CLAIM_Q2_02, all_lineage)
        ids = [e.event_id for e in chain]
        assert len(ids) == len(set(ids)), "upstream_lineage returned duplicate events"


# ---------------------------------------------------------------------------
# Storage round-trip
# ---------------------------------------------------------------------------


class TestStorageRoundTrip:
    def test_lineage_round_trip(self, tmp_path, all_lineage, monkeypatch):
        """write_lineage then read_lineage returns equivalent events."""
        import storage.paths as sp
        from storage.reader import read_lineage
        from storage.writer import write_lineage

        tmp_file = tmp_path / "lineage.json"
        monkeypatch.setattr(sp, "LINEAGE_PATH", tmp_file)
        monkeypatch.setattr(sp, "DATA_PROCESSED_DIR", tmp_path)

        import storage.writer as sw
        import storage.reader as sr
        monkeypatch.setattr(sw, "LINEAGE_PATH", tmp_file)
        monkeypatch.setattr(sr, "LINEAGE_PATH", tmp_file)

        write_lineage(all_lineage)
        assert tmp_file.exists()

        loaded = read_lineage()
        assert len(loaded) == len(all_lineage)

        # Spot-check CLAIM-Q2-02 evidence_selection event survives round-trip
        q2_ev = next(
            (e for e in loaded if CLAIM_Q2_02 in e.output_object_ids),
            None,
        )
        assert q2_ev is not None
        assert q2_ev.stage_name == "evidence_selection"

    def test_upstream_lineage_works_after_round_trip(self, tmp_path, all_lineage, monkeypatch):
        """Chain reconstruction works on events deserialized from disk."""
        import storage.paths as sp
        from storage.reader import read_lineage
        from storage.writer import write_lineage

        tmp_file = tmp_path / "lineage_rt.json"
        monkeypatch.setattr(sp, "LINEAGE_PATH", tmp_file)
        monkeypatch.setattr(sp, "DATA_PROCESSED_DIR", tmp_path)

        import storage.writer as sw
        import storage.reader as sr
        monkeypatch.setattr(sw, "LINEAGE_PATH", tmp_file)
        monkeypatch.setattr(sr, "LINEAGE_PATH", tmp_file)

        write_lineage(all_lineage)
        loaded = read_lineage()

        chain = upstream_lineage(CLAIM_Q2_02, loaded)
        assert len(chain) >= 5

        stages = {e.stage_name for e in chain}
        assert "evidence_selection" in stages
        assert "retrieval_execution" in stages
        assert "raw_ingestion" in stages
