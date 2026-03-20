"""Graph store — SQL helpers replacing the former NetworkX in-memory cache.

The knowledge graph now lives in Apache AGE (accessed via Cypher through
``ag_catalog.cypher()``). Chunk lookups use the ``chunks`` SQL table.

The former module-level ``_GRAPH`` singleton and ``load_graph()`` are no
longer needed because the graph is always in PostgreSQL.  The public
interface (``get_chunks_for_doc``, ``get_doc_type``, ``reset_graph_cache``)
is preserved so callers are unaffected.
"""

from __future__ import annotations

import json
import logging

from models.chunk import Chunk

logger = logging.getLogger(__name__)

# doc_id prefix → doc_type mapping used as a fallback when a node has no
# chunks (should not happen in practice for the demo corpus).
_DOC_TYPE_MAP: dict[str, str] = {
    "ADR": "adr",
    "SYS": "system",
    "INC": "incident",
    "POL": "policy",
    "COM": "committee",
}


def get_doc_type(doc_id: str, chunk_map: dict | None = None) -> str:
    """Return the doc_type for a document.

    Checks ``chunk_map`` first (if provided) for speed, then falls back to
    a database lookup, then to prefix inference.
    """
    if chunk_map:
        chunks = chunk_map.get(doc_id)
        if chunks:
            return chunks[0].doc_type

    from db.connection import get_conn

    with get_conn() as conn:
        row = conn.execute(
            "SELECT doc_type FROM chunks WHERE doc_id = %s LIMIT 1",
            (doc_id,),
        ).fetchone()

    if row:
        return row[0]

    prefix = doc_id.split("-")[0].upper()
    return _DOC_TYPE_MAP.get(prefix, "unknown")


def get_chunks_for_doc(doc_id: str) -> list[Chunk]:
    """Return all chunks for a given doc_id from the ``chunks`` table."""
    from db.connection import get_conn

    with get_conn() as conn:
        rows = conn.execute(
            "SELECT chunk_id, doc_id, doc_type, field_name, text, metadata "
            "FROM chunks WHERE doc_id = %s",
            (doc_id,),
        ).fetchall()

    return [
        Chunk(
            chunk_id=r[0],
            doc_id=r[1],
            doc_type=r[2],
            field_name=r[3],
            text=r[4],
            metadata=r[4] if isinstance(r[5], dict) else json.loads(r[5]),
        )
        for r in rows
    ]


def reset_graph_cache() -> None:
    """No-op stub — kept for backward compatibility with tests."""
