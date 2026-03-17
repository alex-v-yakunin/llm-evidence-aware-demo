"""Storage reader — deserialises pipeline outputs from data/processed/.

Used by Phase 7 (vector index), Phase 8 (graph store), and later phases
that need the processed corpus without re-running ingestion.
"""

from __future__ import annotations

import json

from models.chunk import Chunk
from models.entity import Entity
from models.lineage import LineageEvent
from models.provenance import ProvenanceRecord
from models.relation import Relation
from models.semantic import CanonicalConcept
from storage.paths import (
    CHUNKS_PATH,
    ENTITIES_PATH,
    LINEAGE_PATH,
    PROVENANCE_PATH,
    RELATIONS_PATH,
    SEMANTIC_MODEL_PATH,
)


def read_chunks() -> list[Chunk]:
    """Load all chunks from ``data/processed/chunks.json``."""
    if not CHUNKS_PATH.exists():
        raise FileNotFoundError(
            f"chunks.json not found at {CHUNKS_PATH}. Run 'make run-ingestion' first."
        )
    with CHUNKS_PATH.open(encoding="utf-8") as f:
        return [Chunk(**item) for item in json.load(f)]


def read_entities() -> list[Entity]:
    """Load all entities from ``data/processed/entities.json``."""
    if not ENTITIES_PATH.exists():
        raise FileNotFoundError(
            f"entities.json not found at {ENTITIES_PATH}. Run 'make run-ingestion' first."
        )
    with ENTITIES_PATH.open(encoding="utf-8") as f:
        return [Entity(**item) for item in json.load(f)]


def read_relations() -> list[Relation]:
    """Load all relations from ``data/processed/relations.json``."""
    if not RELATIONS_PATH.exists():
        raise FileNotFoundError(
            f"relations.json not found at {RELATIONS_PATH}. Run 'make run-ingestion' first."
        )
    with RELATIONS_PATH.open(encoding="utf-8") as f:
        return [Relation(**item) for item in json.load(f)]


def read_provenance() -> list[ProvenanceRecord]:
    """Load all provenance records from ``data/processed/provenance.json``."""
    if not PROVENANCE_PATH.exists():
        raise FileNotFoundError(
            f"provenance.json not found at {PROVENANCE_PATH}. Run 'make run-ingestion' first."
        )
    with PROVENANCE_PATH.open(encoding="utf-8") as f:
        return [ProvenanceRecord(**item) for item in json.load(f)]


def read_lineage() -> list[LineageEvent]:
    """Load all lineage events from ``data/processed/lineage.json``."""
    if not LINEAGE_PATH.exists():
        raise FileNotFoundError(
            f"lineage.json not found at {LINEAGE_PATH}. Run 'make run-ingestion' first."
        )
    with LINEAGE_PATH.open(encoding="utf-8") as f:
        return [LineageEvent(**item) for item in json.load(f)]


def read_semantic_model() -> list[CanonicalConcept]:
    """Load the semantic concept registry from ``data/processed/semantic_model.json``."""
    if not SEMANTIC_MODEL_PATH.exists():
        raise FileNotFoundError(
            f"semantic_model.json not found at {SEMANTIC_MODEL_PATH}. "
            "Run 'make run-ingestion' first."
        )
    with SEMANTIC_MODEL_PATH.open(encoding="utf-8") as f:
        return [CanonicalConcept(**item) for item in json.load(f)]
