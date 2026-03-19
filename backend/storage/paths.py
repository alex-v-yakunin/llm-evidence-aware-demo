"""Centralised path constants for the demo pipeline.

All pipeline code resolves storage paths through this module so that
directory locations are changed in one place and propagate everywhere.
"""

from __future__ import annotations

from pathlib import Path

# Root of the repository (two levels up from backend/storage/)
_REPO_ROOT = Path(__file__).resolve().parent.parent.parent

# Raw authored dataset (YAML source documents)
DATASET_RAW_DIR: Path = _REPO_ROOT / "dataset" / "raw"

# Authored edge list
EDGES_PATH: Path = _REPO_ROOT / "dataset" / "generated" / "edges.json"

# Dataset labels
DOCUMENT_LABELS_PATH: Path = _REPO_ROOT / "dataset" / "labels" / "document_labels.json"
VISUALIZATION_LABELS_PATH: Path = (
    _REPO_ROOT / "dataset" / "labels" / "visualization_labels.json"
)

# Pipeline output directory (populated by ingestion, consumed by later phases)
DATA_PROCESSED_DIR: Path = _REPO_ROOT / "data" / "processed"

# Processed output files
CHUNKS_PATH: Path = DATA_PROCESSED_DIR / "chunks.json"
ENTITIES_PATH: Path = DATA_PROCESSED_DIR / "entities.json"
RELATIONS_PATH: Path = DATA_PROCESSED_DIR / "relations.json"
PROVENANCE_PATH: Path = DATA_PROCESSED_DIR / "provenance.json"
LINEAGE_PATH: Path = DATA_PROCESSED_DIR / "lineage.json"
SEMANTIC_MODEL_PATH: Path = DATA_PROCESSED_DIR / "semantic_model.json"
VECTOR_INDEX_PATH: Path = DATA_PROCESSED_DIR / "vector_index.npz"

# Visual output directory (used by Phase 14 corpus visualisation)
DATA_VISUAL_DIR: Path = _REPO_ROOT / "data" / "visual"

# Phase 14 — pre-computed UMAP projection for corpus scatter plot
UMAP_COORDS_PATH: Path = DATA_VISUAL_DIR / "umap_coords.json"

# Phase 16 — pre-computed graph layout positions (node_id → x, y)
GRAPH_LAYOUT_PATH: Path = DATA_VISUAL_DIR / "graph_layout.json"

# Phase 16 — golden snapshot directory (preserved across `make reset`)
DATA_SNAPSHOTS_DIR: Path = _REPO_ROOT / "data" / "snapshots"
GOLDEN_DIR: Path = DATA_SNAPSHOTS_DIR / "golden"
QUERY_RESPONSES_DIR: Path = DATA_SNAPSHOTS_DIR / "query_responses"
SNAPSHOT_MANIFEST_PATH: Path = DATA_SNAPSHOTS_DIR / "snapshot_manifest.json"


def ensure_processed_dir() -> None:
    """Create ``data/processed/`` if it does not already exist."""
    DATA_PROCESSED_DIR.mkdir(parents=True, exist_ok=True)
