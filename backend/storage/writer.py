"""Storage writer — serialises pipeline outputs to JSON files in data/processed/."""

from __future__ import annotations

import datetime
import json
from collections.abc import Sequence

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
    ensure_processed_dir,
)


class _ISOEncoder(json.JSONEncoder):
    """JSON encoder that converts date/datetime objects to ISO 8601 strings."""

    def default(self, obj):
        if isinstance(obj, (datetime.date, datetime.datetime)):
            return obj.isoformat()
        return super().default(obj)


def _write_json(path, data: list[dict]) -> None:
    ensure_processed_dir()
    with path.open("w", encoding="utf-8") as f:
        json.dump(data, f, indent=2, ensure_ascii=False, cls=_ISOEncoder)


def write_chunks(chunks: Sequence[Chunk]) -> None:
    """Write all chunks to ``data/processed/chunks.json``."""
    _write_json(CHUNKS_PATH, [c.model_dump() for c in chunks])


def write_entities(entities: Sequence[Entity]) -> None:
    """Write all entities to ``data/processed/entities.json``."""
    _write_json(ENTITIES_PATH, [e.model_dump() for e in entities])


def write_relations(relations: Sequence[Relation]) -> None:
    """Write all relations to ``data/processed/relations.json``."""
    _write_json(RELATIONS_PATH, [r.model_dump() for r in relations])


def write_provenance(records: Sequence[ProvenanceRecord]) -> None:
    """Write all provenance records to ``data/processed/provenance.json``."""
    _write_json(PROVENANCE_PATH, [r.model_dump() for r in records])


def write_lineage(events: Sequence[LineageEvent]) -> None:
    """Write all lineage events to ``data/processed/lineage.json``."""
    _write_json(LINEAGE_PATH, [e.model_dump() for e in events])


def write_semantic_model(concepts: Sequence[CanonicalConcept]) -> None:
    """Write the semantic concept registry to ``data/processed/semantic_model.json``."""
    _write_json(SEMANTIC_MODEL_PATH, [c.model_dump() for c in concepts])
