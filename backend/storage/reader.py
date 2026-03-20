"""Storage reader — deserialises pipeline outputs from PostgreSQL tables.

Each read_* function returns the same Pydantic model list as before so all
callers are unaffected.  The JSON file path is no longer consulted.
"""

from __future__ import annotations

import json
import logging

from models.chunk import Chunk
from models.entity import Entity
from models.lineage import LineageEvent
from models.provenance import AgentRef, ProvenanceRecord
from models.relation import Relation
from models.semantic import CanonicalConcept

logger = logging.getLogger(__name__)


def read_chunks() -> list[Chunk]:
    """Load all chunks from the ``chunks`` table."""
    from db.connection import get_conn

    with get_conn() as conn:
        rows = conn.execute(
            "SELECT chunk_id, doc_id, doc_type, field_name, text, metadata FROM chunks"
        ).fetchall()

    return [
        Chunk(
            chunk_id=r[0],
            doc_id=r[1],
            doc_type=r[2],
            field_name=r[3],
            text=r[4],
            metadata=r[5] if isinstance(r[5], dict) else json.loads(r[5]),
        )
        for r in rows
    ]


def read_entities() -> list[Entity]:
    """Load all entities from the ``entities`` table."""
    from db.connection import get_conn

    with get_conn() as conn:
        rows = conn.execute(
            "SELECT entity_id, chunk_id, doc_id, entity_type, surface_form, canonical_id "
            "FROM entities"
        ).fetchall()

    return [
        Entity(
            entity_id=r[0],
            chunk_id=r[1],
            doc_id=r[2],
            entity_type=r[3],
            surface_form=r[4],
            canonical_id=r[5],
        )
        for r in rows
    ]


def read_relations() -> list[Relation]:
    """Load all relations from the ``relations`` table."""
    from db.connection import get_conn

    with get_conn() as conn:
        rows = conn.execute(
            "SELECT relation_id, source_id, relation_type, target_id, source_field, demo_role "
            "FROM relations"
        ).fetchall()

    return [
        Relation(
            relation_id=r[0],
            source_id=r[1],
            relation_type=r[2],
            target_id=r[3],
            source_field=r[4],
            demo_role=r[5],
        )
        for r in rows
    ]


def read_provenance() -> list[ProvenanceRecord]:
    """Load all provenance records from the ``provenance`` table."""
    from db.connection import get_conn

    with get_conn() as conn:
        rows = conn.execute(
            """
            SELECT record_id, object_id, object_type, source_document_id,
                   extraction_activity, producing_agent, approving_agent,
                   run_id, created_at, trust_note
            FROM provenance
            """
        ).fetchall()

    records: list[ProvenanceRecord] = []
    for r in rows:
        producing_agent_data = r[5] if isinstance(r[5], dict) else json.loads(r[5])
        approving_agent_data = None
        if r[6] is not None:
            approving_agent_data = r[6] if isinstance(r[6], dict) else json.loads(r[6])

        records.append(
            ProvenanceRecord(
                record_id=r[0],
                object_id=r[1],
                object_type=r[2],
                source_document_id=r[3],
                extraction_activity=r[4],
                producing_agent=AgentRef(**producing_agent_data),
                approving_agent=AgentRef(**approving_agent_data) if approving_agent_data else None,
                run_id=r[7],
                created_at=r[8],
                trust_note=r[9],
            )
        )
    return records


def read_lineage() -> list[LineageEvent]:
    """Load all lineage events from the ``lineage`` table."""
    from db.connection import get_conn

    with get_conn() as conn:
        rows = conn.execute(
            """
            SELECT event_id, stage_name, input_object_ids, output_object_ids,
                   job_id, run_id, created_at, notes
            FROM lineage
            """
        ).fetchall()

    return [
        LineageEvent(
            event_id=r[0],
            stage_name=r[1],
            input_object_ids=list(r[2]) if r[2] else [],
            output_object_ids=list(r[3]) if r[3] else [],
            job_id=r[4],
            run_id=r[5],
            created_at=r[6],
            notes=r[7],
        )
        for r in rows
    ]


def read_semantic_model() -> list[CanonicalConcept]:
    """Load the semantic concept registry from the ``semantic_*`` tables."""
    from db.connection import get_conn

    with get_conn() as conn:
        concepts_rows = conn.execute(
            "SELECT concept_id, concept_type, description FROM semantic_concepts"
        ).fetchall()

        aliases_rows = conn.execute(
            "SELECT concept_id, alias_text FROM semantic_aliases"
        ).fetchall()

        exclusions_rows = conn.execute(
            "SELECT concept_id, excludes_concept_id FROM semantic_exclusions"
        ).fetchall()

        doc_exclusions_rows = conn.execute(
            "SELECT concept_id, excluded_doc_id FROM semantic_doc_exclusions"
        ).fetchall()

    # Build lookup dicts
    aliases: dict[str, list[str]] = {}
    for concept_id, alias in aliases_rows:
        aliases.setdefault(concept_id, []).append(alias)

    exclusions: dict[str, list[str]] = {}
    for concept_id, excludes in exclusions_rows:
        exclusions.setdefault(concept_id, []).append(excludes)

    doc_exclusions: dict[str, list[str]] = {}
    for concept_id, doc_id in doc_exclusions_rows:
        doc_exclusions.setdefault(concept_id, []).append(doc_id)

    return [
        CanonicalConcept(
            concept_id=r[0],
            concept_type=r[1],
            description=r[2],
            aliases=aliases.get(r[0], []),
            excludes=exclusions.get(r[0], []),
            excluded_doc_ids=doc_exclusions.get(r[0], []),
        )
        for r in concepts_rows
    ]
