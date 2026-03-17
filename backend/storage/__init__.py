"""Storage layer — path constants, JSON writer, and JSON reader."""

from storage.paths import (
    CHUNKS_PATH,
    DATA_PROCESSED_DIR,
    DATASET_RAW_DIR,
    DOCUMENT_LABELS_PATH,
    EDGES_PATH,
    ENTITIES_PATH,
    LINEAGE_PATH,
    PROVENANCE_PATH,
    RELATIONS_PATH,
    VISUALIZATION_LABELS_PATH,
    ensure_processed_dir,
)
from storage.reader import (
    read_chunks,
    read_entities,
    read_lineage,
    read_provenance,
    read_relations,
)
from storage.writer import (
    write_chunks,
    write_entities,
    write_lineage,
    write_provenance,
    write_relations,
)

__all__ = [
    "CHUNKS_PATH",
    "DATA_PROCESSED_DIR",
    "DATASET_RAW_DIR",
    "DOCUMENT_LABELS_PATH",
    "EDGES_PATH",
    "ENTITIES_PATH",
    "LINEAGE_PATH",
    "PROVENANCE_PATH",
    "RELATIONS_PATH",
    "VISUALIZATION_LABELS_PATH",
    "ensure_processed_dir",
    "read_chunks",
    "read_entities",
    "read_lineage",
    "read_provenance",
    "read_relations",
    "write_chunks",
    "write_entities",
    "write_lineage",
    "write_provenance",
    "write_relations",
]
