"""Tests for Phase 14 — Corpus Visualization.

Covers:
  - UMAP builder output schema and data integrity
  - GET /corpus/umap endpoint
  - GET /corpus/graph endpoint
"""

from __future__ import annotations

import json
import math
import os
import shutil
import tempfile
from pathlib import Path
from unittest import mock

import pytest
from fastapi.testclient import TestClient

os.environ.setdefault("HF_HUB_OFFLINE", "1")

from main import app  # noqa: E402

client = TestClient(app)

# ── UMAP_COORDS_PATH location (built by make run-visualization) ───────────────
_REPO_ROOT = Path(__file__).resolve().parents[2]
_UMAP_COORDS = _REPO_ROOT / "data" / "visual" / "umap_coords.json"

EXPECTED_DOC_IDS = {
    "ADR-001", "ADR-002", "ADR-003", "ADR-004", "ADR-005", "ADR-006",
    "ADR-007", "ADR-008", "ADR-009", "ADR-010", "ADR-011", "ADR-012",
    "SYS-001", "SYS-002", "SYS-003", "SYS-004", "SYS-005", "SYS-006",
    "SYS-007", "SYS-008", "SYS-009",
    "INC-001", "INC-002", "INC-003", "INC-004", "INC-005",
    "POL-001", "POL-002", "POL-003", "POL-004",
    "COM-001", "COM-002", "COM-003",
}

EXPECTED_QUERY_IDS = {"Q1", "Q2", "Q3"}
REQUIRED_POINT_FIELDS = {"doc_id", "x", "y", "label", "source_color_group", "demo_role", "doc_type"}
REQUIRED_QUERY_FIELDS = {"query_id", "label", "x", "y"}


# ═══════════════════════════════════════════════════════════════════════════════
# Helpers
# ═══════════════════════════════════════════════════════════════════════════════

def _load_umap_coords() -> dict:
    """Load the pre-built umap_coords.json (skip test if not built)."""
    if not _UMAP_COORDS.exists():
        pytest.skip("umap_coords.json not built — run `make run-visualization`")
    return json.loads(_UMAP_COORDS.read_text())


# ═══════════════════════════════════════════════════════════════════════════════
# UMAP builder output — schema tests
# ═══════════════════════════════════════════════════════════════════════════════

class TestUmapBuilderOutput:
    """Validate the structure and content of the pre-built umap_coords.json."""

    def test_output_has_points_key(self):
        data = _load_umap_coords()
        assert "points" in data

    def test_output_has_query_projections_key(self):
        data = _load_umap_coords()
        assert "query_projections" in data

    def test_points_count_is_33(self):
        data = _load_umap_coords()
        assert len(data["points"]) == 33

    def test_query_projections_count_is_3(self):
        data = _load_umap_coords()
        assert len(data["query_projections"]) == 3

    def test_all_expected_doc_ids_present(self):
        data = _load_umap_coords()
        actual = {p["doc_id"] for p in data["points"]}
        assert actual == EXPECTED_DOC_IDS

    def test_all_query_ids_present(self):
        data = _load_umap_coords()
        actual = {q["query_id"] for q in data["query_projections"]}
        assert actual == EXPECTED_QUERY_IDS

    def test_point_has_required_fields(self):
        data = _load_umap_coords()
        for pt in data["points"]:
            missing = REQUIRED_POINT_FIELDS - pt.keys()
            assert not missing, f"{pt['doc_id']} missing fields: {missing}"

    def test_query_projection_has_required_fields(self):
        data = _load_umap_coords()
        for qp in data["query_projections"]:
            missing = REQUIRED_QUERY_FIELDS - qp.keys()
            assert not missing, f"{qp['query_id']} missing fields: {missing}"

    def test_x_values_are_finite_floats(self):
        data = _load_umap_coords()
        for pt in data["points"]:
            assert isinstance(pt["x"], float), f"{pt['doc_id']}.x is not a float"
            assert math.isfinite(pt["x"]), f"{pt['doc_id']}.x is not finite"

    def test_y_values_are_finite_floats(self):
        data = _load_umap_coords()
        for pt in data["points"]:
            assert isinstance(pt["y"], float), f"{pt['doc_id']}.y is not a float"
            assert math.isfinite(pt["y"]), f"{pt['doc_id']}.y is not finite"

    def test_query_x_values_are_finite_floats(self):
        data = _load_umap_coords()
        for qp in data["query_projections"]:
            assert math.isfinite(qp["x"]), f"{qp['query_id']}.x is not finite"

    def test_query_y_values_are_finite_floats(self):
        data = _load_umap_coords()
        for qp in data["query_projections"]:
            assert math.isfinite(qp["y"]), f"{qp['query_id']}.y is not finite"

    def test_source_color_group_values_are_known(self):
        data = _load_umap_coords()
        known = {"adr", "system", "incident", "policy", "committee"}
        for pt in data["points"]:
            assert pt["source_color_group"] in known, (
                f"{pt['doc_id']} has unknown group '{pt['source_color_group']}'"
            )

    def test_doc_type_derived_correctly(self):
        data = _load_umap_coords()
        prefix_to_type = {
            "ADR": "adr", "SYS": "system", "INC": "incident",
            "POL": "policy", "COM": "committee",
        }
        for pt in data["points"]:
            prefix = pt["doc_id"].split("-")[0].upper()
            expected = prefix_to_type.get(prefix, "unknown")
            assert pt["doc_type"] == expected, (
                f"{pt['doc_id']}: expected doc_type '{expected}', got '{pt['doc_type']}'"
            )

    def test_labels_are_non_empty_strings(self):
        data = _load_umap_coords()
        for pt in data["points"]:
            assert isinstance(pt["label"], str) and pt["label"].strip(), (
                f"{pt['doc_id']} has empty label"
            )


# ═══════════════════════════════════════════════════════════════════════════════
# GET /corpus/umap endpoint
# ═══════════════════════════════════════════════════════════════════════════════

class TestGetCorpusUmap:

    def test_returns_200_when_file_exists(self):
        if not _UMAP_COORDS.exists():
            pytest.skip("umap_coords.json not built")
        resp = client.get("/corpus/umap")
        assert resp.status_code == 200

    def test_returns_503_when_file_missing(self):
        with tempfile.TemporaryDirectory() as tmpdir:
            fake_path = Path(tmpdir) / "umap_coords.json"
            with mock.patch("api.corpus.UMAP_COORDS_PATH", fake_path):
                resp = client.get("/corpus/umap")
        assert resp.status_code == 503

    def test_503_body_has_status_not_built(self):
        with tempfile.TemporaryDirectory() as tmpdir:
            fake_path = Path(tmpdir) / "umap_coords.json"
            with mock.patch("api.corpus.UMAP_COORDS_PATH", fake_path):
                resp = client.get("/corpus/umap")
        assert resp.json()["status"] == "not_built"

    def test_200_response_has_points(self):
        if not _UMAP_COORDS.exists():
            pytest.skip("umap_coords.json not built")
        data = client.get("/corpus/umap").json()
        assert "points" in data

    def test_200_response_has_query_projections(self):
        if not _UMAP_COORDS.exists():
            pytest.skip("umap_coords.json not built")
        data = client.get("/corpus/umap").json()
        assert "query_projections" in data

    def test_points_count_matches_builder(self):
        if not _UMAP_COORDS.exists():
            pytest.skip("umap_coords.json not built")
        data = client.get("/corpus/umap").json()
        assert len(data["points"]) == 33

    def test_query_projections_count_matches_builder(self):
        if not _UMAP_COORDS.exists():
            pytest.skip("umap_coords.json not built")
        data = client.get("/corpus/umap").json()
        assert len(data["query_projections"]) == 3


# ═══════════════════════════════════════════════════════════════════════════════
# GET /corpus/graph endpoint
# ═══════════════════════════════════════════════════════════════════════════════

class TestGetCorpusGraph:

    def test_returns_200(self):
        resp = client.get("/corpus/graph")
        assert resp.status_code == 200

    def test_response_has_nodes_key(self):
        data = client.get("/corpus/graph").json()
        assert "nodes" in data

    def test_response_has_edges_key(self):
        data = client.get("/corpus/graph").json()
        assert "edges" in data

    def test_nodes_count_is_at_least_33(self):
        """Graph includes the 33 canonical doc_ids plus any extra IDs from relations."""
        data = client.get("/corpus/graph").json()
        assert len(data["nodes"]) >= 33

    def test_edges_count_is_98(self):
        data = client.get("/corpus/graph").json()
        assert len(data["edges"]) == 98

    def test_node_has_required_fields(self):
        data = client.get("/corpus/graph").json()
        required = {"id", "label", "source_color_group"}
        for node in data["nodes"]:
            missing = required - node.keys()
            assert not missing, f"Node {node.get('id')} missing fields: {missing}"

    def test_edge_has_required_fields(self):
        data = client.get("/corpus/graph").json()
        required = {"id", "source", "target", "relation_type"}
        for edge in data["edges"]:
            missing = required - edge.keys()
            assert not missing, f"Edge {edge.get('id')} missing fields: {missing}"

    def test_all_expected_doc_ids_are_nodes(self):
        data = client.get("/corpus/graph").json()
        node_ids = {n["id"] for n in data["nodes"]}
        assert EXPECTED_DOC_IDS.issubset(node_ids)

    def test_edge_source_ids_are_valid_node_ids(self):
        data = client.get("/corpus/graph").json()
        node_ids = {n["id"] for n in data["nodes"]}
        for edge in data["edges"]:
            assert edge["source"] in node_ids, (
                f"Edge source '{edge['source']}' not a known node"
            )

    def test_edge_target_ids_are_valid_node_ids(self):
        data = client.get("/corpus/graph").json()
        node_ids = {n["id"] for n in data["nodes"]}
        for edge in data["edges"]:
            assert edge["target"] in node_ids, (
                f"Edge target '{edge['target']}' not a known node"
            )

    def test_node_source_color_group_values_are_known(self):
        data = client.get("/corpus/graph").json()
        known = {"adr", "system", "incident", "policy", "committee", "unknown"}
        for node in data["nodes"]:
            assert node["source_color_group"] in known, (
                f"Node {node['id']} has unknown group '{node['source_color_group']}'"
            )
