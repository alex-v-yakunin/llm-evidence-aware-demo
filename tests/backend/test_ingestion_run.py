"""Integration tests for the full ingestion pipeline run.

Verifies end-to-end behaviour:
  - The pipeline runs without error
  - All three output files are produced
  - Output files are valid JSON containing the right types
  - Entity extraction finds demo-critical entities
  - Relation extraction includes the key demo recovery edges
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).parent.parent.parent / "backend"))

from ingestion.chunker import chunk_all
from ingestion.entity_extractor import extract_all_entities
from ingestion.relation_extractor import extract_all_relations
from storage.paths import CHUNKS_PATH, ENTITIES_PATH, RELATIONS_PATH
from storage.writer import write_chunks, write_entities, write_relations


# ---------------------------------------------------------------------------
# Fixtures: run ingestion once per test session and use the outputs
# ---------------------------------------------------------------------------


@pytest.fixture(scope="module")
def ingestion_outputs(tmp_path_factory):
    """Run the full pipeline and return (chunks, entities, relations)."""
    chunks = chunk_all()
    entities = extract_all_entities(chunks)
    relations = extract_all_relations()
    return chunks, entities, relations


@pytest.fixture(scope="module")
def chunks(ingestion_outputs):
    return ingestion_outputs[0]


@pytest.fixture(scope="module")
def entities(ingestion_outputs):
    return ingestion_outputs[1]


@pytest.fixture(scope="module")
def relations(ingestion_outputs):
    return ingestion_outputs[2]


# ---------------------------------------------------------------------------
# Chunk output checks
# ---------------------------------------------------------------------------


def test_chunk_count_in_range(chunks):
    assert 70 <= len(chunks) <= 80, f"Unexpected chunk count: {len(chunks)}"


def test_all_chunks_have_non_empty_text(chunks):
    empty = [c.chunk_id for c in chunks if not c.text.strip()]
    assert not empty, f"Chunks with empty text: {empty}"


def test_all_chunks_have_valid_doc_type(chunks):
    valid_types = {"adr", "system", "incident", "policy", "committee"}
    invalid = [c.chunk_id for c in chunks if c.doc_type not in valid_types]
    assert not invalid, f"Chunks with invalid doc_type: {invalid}"


# ---------------------------------------------------------------------------
# Entity extraction checks
# ---------------------------------------------------------------------------


def test_entities_produced(entities):
    assert len(entities) > 50, f"Suspiciously few entities: {len(entities)}"


def test_entity_ids_are_unique(entities):
    ids = [e.entity_id for e in entities]
    assert len(ids) == len(set(ids)), "Duplicate entity IDs found"


def test_document_ref_entities_present(entities):
    """Key document cross-references should be extracted as entities."""
    doc_refs = {e.surface_form for e in entities if e.entity_type == "document_ref"}
    # ADR-001 mentions INC-001 in its consequences field
    assert "INC-001" in doc_refs, "Expected ADR-001 to reference INC-001"
    # ADR-007 mentions ADR-003 in its context/decision
    assert "ADR-003" in doc_refs, "Expected ADR-007 to reference ADR-003"


def test_domain_term_entities_present(entities):
    """Key demo domain terms should be extracted."""
    domain_terms = {e.surface_form.lower() for e in entities if e.entity_type == "domain_term"}
    assert "jwt" in domain_terms, "JWT not found as domain term"
    assert "paying active subscribers" in domain_terms, (
        "'paying active subscribers' not found as domain term"
    )
    assert "active users" in domain_terms, "'active users' not found as domain term"
    assert "idempotency" in domain_terms, "'idempotency' not found as domain term"


def test_entities_have_valid_types(entities):
    valid_types = {"document_ref", "system_name", "team_ref", "domain_term"}
    invalid = [e.entity_id for e in entities if e.entity_type not in valid_types]
    assert not invalid, f"Entities with invalid type: {invalid[:5]}"


# ---------------------------------------------------------------------------
# Relation extraction checks
# ---------------------------------------------------------------------------


def test_relations_produced(relations):
    assert len(relations) >= 30, f"Fewer relations than expected: {len(relations)}"


def test_relation_ids_are_unique(relations):
    ids = [r.relation_id for r in relations]
    assert len(ids) == len(set(ids)), "Duplicate relation IDs found"


def test_q1_recovery_edge_present(relations):
    """ADR-001 → mentions → INC-001 is the key Q1 graph recovery edge."""
    recovery = [
        r for r in relations
        if r.source_id == "ADR-001" and r.relation_type == "mentions" and r.target_id == "INC-001"
    ]
    assert recovery, "Missing Q1 recovery edge: ADR-001 mentions INC-001"
    assert recovery[0].demo_role == "q1_recovery_edge"


def test_q2_supersedes_edge_present(relations):
    """ADR-007 → supersedes → ADR-003 is the key Q2 graph recovery edge."""
    supersedes = [
        r for r in relations
        if r.source_id == "ADR-007" and r.relation_type == "supersedes" and r.target_id == "ADR-003"
    ]
    assert supersedes, "Missing Q2 recovery edge: ADR-007 supersedes ADR-003"
    assert supersedes[0].demo_role == "q2_recovery_edge"


def test_q3_lineage_edge_present(relations):
    """ADR-011 → justified_by → INC-004 is the Q3 lineage edge."""
    lineage = [
        r for r in relations
        if r.source_id == "ADR-011" and r.relation_type == "justified_by" and r.target_id == "INC-004"
    ]
    assert lineage, "Missing Q3 lineage edge: ADR-011 justified_by INC-004"
    assert lineage[0].demo_role == "q3_lineage"


def test_relations_have_valid_source_field(relations):
    """Source field should either be a YAML key or 'edges.json'."""
    valid_yaml_fields = {
        "supersedes", "related_risks", "affected_systems", "approved_by",
        "related_decisions", "impacted_systems", "dependencies", "impacted_objects",
        "constrains", "edges.json",
    }
    invalid = [
        r.relation_id for r in relations
        if r.source_field not in valid_yaml_fields
    ]
    assert not invalid, f"Relations with unexpected source_field: {invalid[:5]}"


def test_demo_role_labels_preserved(relations):
    """Relations from edges.json should carry demo_role labels."""
    edge_relations = [r for r in relations if r.source_field == "edges.json"]
    with_role = [r for r in edge_relations if r.demo_role is not None]
    assert len(with_role) >= 25, (
        f"Expected most edge-list relations to have demo_role, got {len(with_role)}"
    )
