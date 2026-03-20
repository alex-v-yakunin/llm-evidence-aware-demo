"""Vector store — thin SQL helpers replacing the former .npz cache.

The module-level singleton pattern is no longer needed because pgvector
serves queries directly from PostgreSQL without any in-process cache.

``get_chunk_by_id()`` is retained as a convenience wrapper used by tests
and the hybrid orchestrator.

``reset_index_cache()`` is a no-op stub kept for backward compatibility
with test code that calls it.
"""

from __future__ import annotations

from models.chunk import Chunk


def get_chunk_by_id(chunk_id: str) -> Chunk | None:
    """Return the Chunk for a given chunk_id, or None if not found."""
    from db.connection import get_conn
    import json

    with get_conn() as conn:
        row = conn.execute(
            "SELECT chunk_id, doc_id, doc_type, field_name, text, metadata "
            "FROM chunks WHERE chunk_id = %s",
            (chunk_id,),
        ).fetchone()

    if row is None:
        return None

    return Chunk(
        chunk_id=row[0],
        doc_id=row[1],
        doc_type=row[2],
        field_name=row[3],
        text=row[4],
        metadata=row[5] if isinstance(row[5], dict) else json.loads(row[5]),
    )


def reset_index_cache() -> None:
    """No-op stub for backward compatibility with tests."""
