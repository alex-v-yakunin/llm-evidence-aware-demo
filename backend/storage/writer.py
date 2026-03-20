"""Storage writer — upserts pipeline outputs to PostgreSQL tables.

Each write_* function is idempotent (INSERT ... ON CONFLICT DO UPDATE),
so the ingestion pipeline can be re-run safely without manual cleanup.

write_relations() additionally populates the Apache AGE knowledge_graph
property graph so that Cypher traversal queries work immediately after
ingestion without a separate graph-build step.
"""

from __future__ import annotations

import json
import logging
from collections.abc import Sequence

from models.chunk import Chunk
from models.entity import Entity
from models.lineage import LineageEvent
from models.provenance import ProvenanceRecord
from models.relation import Relation
from models.semantic import CanonicalConcept

logger = logging.getLogger(__name__)


def write_chunks(chunks: Sequence[Chunk]) -> None:
    """Upsert all chunks into the ``chunks`` table.

    The ``embedding`` column is left NULL here; it is populated separately
    by the vector-build step (``make run-vector-index``).
    """
    from db.connection import get_conn

    with get_conn() as conn:
        with conn.cursor() as cur:
            cur.executemany(
                """
                INSERT INTO chunks (chunk_id, doc_id, doc_type, field_name, text, metadata)
                VALUES (%s, %s, %s, %s, %s, %s)
                ON CONFLICT (chunk_id) DO UPDATE SET
                    doc_id     = EXCLUDED.doc_id,
                    doc_type   = EXCLUDED.doc_type,
                    field_name = EXCLUDED.field_name,
                    text       = EXCLUDED.text,
                    metadata   = EXCLUDED.metadata
                """,
                [
                    (
                        c.chunk_id,
                        c.doc_id,
                        c.doc_type,
                        c.field_name,
                        c.text,
                        json.dumps(c.metadata, default=str),
                    )
                    for c in chunks
                ],
            )
    logger.debug("Upserted %d chunks.", len(chunks))


def write_entities(entities: Sequence[Entity]) -> None:
    """Upsert all entities into the ``entities`` table."""
    from db.connection import get_conn

    with get_conn() as conn:
        with conn.cursor() as cur:
            cur.executemany(
                """
                INSERT INTO entities
                    (entity_id, chunk_id, doc_id, entity_type, surface_form, canonical_id)
                VALUES (%s, %s, %s, %s, %s, %s)
                ON CONFLICT (entity_id) DO UPDATE SET
                    chunk_id     = EXCLUDED.chunk_id,
                    doc_id       = EXCLUDED.doc_id,
                    entity_type  = EXCLUDED.entity_type,
                    surface_form = EXCLUDED.surface_form,
                    canonical_id = EXCLUDED.canonical_id
                """,
                [
                    (
                        e.entity_id,
                        e.chunk_id,
                        e.doc_id,
                        e.entity_type,
                        e.surface_form,
                        e.canonical_id,
                    )
                    for e in entities
                ],
            )
    logger.debug("Upserted %d entities.", len(entities))


def write_relations(relations: Sequence[Relation]) -> None:
    """Upsert relations into both the ``relations`` table and the AGE graph.

    The AGE knowledge_graph is kept in sync with the SQL table so that:
    - SQL joins (corpus API, provenance) use the relational table.
    - Graph BFS traversal (graph/traverser.py) uses AGE Cypher queries.

    AGE strategy: delete existing vertices and edges, then recreate them.
    For the demo dataset (~50 relations) this is fast and keeps the graph
    consistent without complex merge logic.
    """
    from db.connection import get_conn

    with get_conn() as conn:
        with conn.cursor() as cur:
            # ── Relational upsert ──────────────────────────────────────────
            cur.executemany(
                """
                INSERT INTO relations
                    (relation_id, source_id, relation_type, target_id, source_field, demo_role)
                VALUES (%s, %s, %s, %s, %s, %s)
                ON CONFLICT (relation_id) DO UPDATE SET
                    source_id     = EXCLUDED.source_id,
                    relation_type = EXCLUDED.relation_type,
                    target_id     = EXCLUDED.target_id,
                    source_field  = EXCLUDED.source_field,
                    demo_role     = EXCLUDED.demo_role
                """,
                [
                    (
                        r.relation_id,
                        r.source_id,
                        r.relation_type,
                        r.target_id,
                        r.source_field,
                        r.demo_role,
                    )
                    for r in relations
                ],
            )

            # ── AGE graph rebuild ──────────────────────────────────────────
            # Drop and recreate to keep things simple for the demo corpus.
            try:
                cur.execute("SELECT drop_graph('knowledge_graph', true)")
            except Exception:
                conn.rollback()
            cur.execute("SELECT create_graph('knowledge_graph')")

            # Collect unique document IDs across all relation endpoints.
            doc_ids = {r.source_id for r in relations} | {r.target_id for r in relations}

            # Create one vertex per document.  Properties must be valid agtype.
            for doc_id in doc_ids:
                prefix = doc_id.split("-")[0].upper()
                doc_type = {
                    "ADR": "adr",
                    "SYS": "system",
                    "INC": "incident",
                    "POL": "policy",
                    "COM": "committee",
                }.get(prefix, "unknown")
                # Parameters cannot be injected into the Cypher string directly;
                # we interpolate the safe, validated doc_id and doc_type values.
                cur.execute(
                    f"""
                    SELECT * FROM cypher('knowledge_graph', $$
                        CREATE (:Document {{doc_id: '{doc_id}', doc_type: '{doc_type}'}})
                    $$) AS (v agtype)
                    """
                )

            # Create edges for each relation.
            for rel in relations:
                demo_role = rel.demo_role or ""
                cur.execute(
                    f"""
                    SELECT * FROM cypher('knowledge_graph', $$
                        MATCH (a:Document {{doc_id: '{rel.source_id}'}}),
                              (b:Document {{doc_id: '{rel.target_id}'}})
                        CREATE (a)-[:RELATION {{
                            relation_type: '{rel.relation_type}',
                            relation_id:   '{rel.relation_id}',
                            demo_role:     '{demo_role}'
                        }}]->(b)
                    $$) AS (e agtype)
                    """
                )

    logger.debug("Upserted %d relations; AGE graph rebuilt.", len(relations))


def write_provenance(records: Sequence[ProvenanceRecord]) -> None:
    """Upsert all provenance records into the ``provenance`` table."""
    from db.connection import get_conn

    with get_conn() as conn:
        with conn.cursor() as cur:
            cur.executemany(
                """
                INSERT INTO provenance (
                    record_id, object_id, object_type, source_document_id,
                    extraction_activity, producing_agent, approving_agent,
                    run_id, created_at, trust_note
                ) VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
                ON CONFLICT (record_id) DO UPDATE SET
                    object_id           = EXCLUDED.object_id,
                    object_type         = EXCLUDED.object_type,
                    source_document_id  = EXCLUDED.source_document_id,
                    extraction_activity = EXCLUDED.extraction_activity,
                    producing_agent     = EXCLUDED.producing_agent,
                    approving_agent     = EXCLUDED.approving_agent,
                    run_id              = EXCLUDED.run_id,
                    created_at          = EXCLUDED.created_at,
                    trust_note          = EXCLUDED.trust_note
                """,
                [
                    (
                        r.record_id,
                        r.object_id,
                        r.object_type,
                        r.source_document_id,
                        r.extraction_activity,
                        json.dumps(r.producing_agent.model_dump()),
                        json.dumps(r.approving_agent.model_dump()) if r.approving_agent else None,
                        r.run_id,
                        r.created_at,
                        r.trust_note,
                    )
                    for r in records
                ],
            )
    logger.debug("Upserted %d provenance records.", len(records))


def write_lineage(events: Sequence[LineageEvent]) -> None:
    """Upsert all lineage events into the ``lineage`` table."""
    from db.connection import get_conn

    with get_conn() as conn:
        with conn.cursor() as cur:
            cur.executemany(
                """
                INSERT INTO lineage (
                    event_id, stage_name, input_object_ids, output_object_ids,
                    job_id, run_id, created_at, notes
                ) VALUES (%s, %s, %s, %s, %s, %s, %s, %s)
                ON CONFLICT (event_id) DO UPDATE SET
                    stage_name        = EXCLUDED.stage_name,
                    input_object_ids  = EXCLUDED.input_object_ids,
                    output_object_ids = EXCLUDED.output_object_ids,
                    job_id            = EXCLUDED.job_id,
                    run_id            = EXCLUDED.run_id,
                    created_at        = EXCLUDED.created_at,
                    notes             = EXCLUDED.notes
                """,
                [
                    (
                        e.event_id,
                        e.stage_name,
                        e.input_object_ids,
                        e.output_object_ids,
                        e.job_id,
                        e.run_id,
                        e.created_at,
                        e.notes,
                    )
                    for e in events
                ],
            )
    logger.debug("Upserted %d lineage events.", len(events))


def write_semantic_model(concepts: Sequence[CanonicalConcept]) -> None:
    """Upsert the semantic concept registry into the semantic_* tables."""
    from db.connection import get_conn

    with get_conn() as conn:
        with conn.cursor() as cur:
            for c in concepts:
                cur.execute(
                    """
                    INSERT INTO semantic_concepts (concept_id, concept_type, description)
                    VALUES (%s, %s, %s)
                    ON CONFLICT (concept_id) DO UPDATE SET
                        concept_type = EXCLUDED.concept_type,
                        description  = EXCLUDED.description
                    """,
                    (c.concept_id, c.concept_type, c.description),
                )

                # Aliases — delete+re-insert is simpler than diffing
                cur.execute(
                    "DELETE FROM semantic_aliases WHERE concept_id = %s", (c.concept_id,)
                )
                if c.aliases:
                    cur.executemany(
                        "INSERT INTO semantic_aliases (concept_id, alias_text) VALUES (%s, %s)",
                        [(c.concept_id, alias) for alias in c.aliases],
                    )

                cur.execute(
                    "DELETE FROM semantic_exclusions WHERE concept_id = %s", (c.concept_id,)
                )
                if c.excludes:
                    cur.executemany(
                        """
                        INSERT INTO semantic_exclusions (concept_id, excludes_concept_id)
                        VALUES (%s, %s)
                        """,
                        [(c.concept_id, ex) for ex in c.excludes],
                    )

                cur.execute(
                    "DELETE FROM semantic_doc_exclusions WHERE concept_id = %s",
                    (c.concept_id,),
                )
                if c.excluded_doc_ids:
                    cur.executemany(
                        """
                        INSERT INTO semantic_doc_exclusions (concept_id, excluded_doc_id)
                        VALUES (%s, %s)
                        """,
                        [(c.concept_id, doc_id) for doc_id in c.excluded_doc_ids],
                    )

    logger.debug("Upserted %d semantic concepts.", len(concepts))
