"""Storage layer — PostgreSQL writer, reader, and residual path constants.

Path constants are still exposed for modules that read visual/snapshot
artifacts from disk (UMAP coords, graph layout, dataset labels).
The processed JSON paths (chunks, entities, relations, etc.) are no longer
used at runtime but are kept for backward-compat with any external scripts.
"""

from storage.paths import (
    DATA_PROCESSED_DIR,
    DATA_VISUAL_DIR,
    DATASET_RAW_DIR,
    DOCUMENT_LABELS_PATH,
    EDGES_PATH,
    GRAPH_LAYOUT_PATH,
    UMAP_COORDS_PATH,
    VISUALIZATION_LABELS_PATH,
    ensure_processed_dir,
)
from storage.reader import (
    read_chunks,
    read_entities,
    read_lineage,
    read_provenance,
    read_relations,
    read_semantic_model,
)
from storage.writer import (
    write_chunks,
    write_entities,
    write_lineage,
    write_provenance,
    write_relations,
    write_semantic_model,
)

__all__ = [
    # Path constants still used for visual/dataset artifacts
    "DATA_PROCESSED_DIR",
    "DATA_VISUAL_DIR",
    "DATASET_RAW_DIR",
    "DOCUMENT_LABELS_PATH",
    "EDGES_PATH",
    "GRAPH_LAYOUT_PATH",
    "UMAP_COORDS_PATH",
    "VISUALIZATION_LABELS_PATH",
    "ensure_processed_dir",
    # Readers
    "read_chunks",
    "read_entities",
    "read_lineage",
    "read_provenance",
    "read_relations",
    "read_semantic_model",
    # Writers
    "write_chunks",
    "write_entities",
    "write_lineage",
    "write_provenance",
    "write_relations",
    "write_semantic_model",
]
