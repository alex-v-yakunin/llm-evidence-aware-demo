"""Vector searcher — embeds a query and returns top-k chunks via pgvector.

Retrieval algorithm:
  1. Embed the query string using the same model as the index build.
  2. Issue a pgvector cosine-distance ANN query against chunks.embedding.
  3. Return top-k results as dicts matching the retrieved_candidates schema.

The SentenceTransformer model is cached in a module-level variable (same
pattern as before) so it is loaded only once per process.
"""

from __future__ import annotations

import logging
import os

import numpy as np

logger = logging.getLogger(__name__)

DEFAULT_MODEL = "all-MiniLM-L6-v2"

# Module-level model cache — populated on first call to vector_search()
_MODEL = None


def _get_model():
    global _MODEL
    if _MODEL is None:
        os.environ["HF_HUB_OFFLINE"] = "1"
        from sentence_transformers import SentenceTransformer

        model_name = os.environ.get("EMBEDDING_MODEL", DEFAULT_MODEL)
        _MODEL = SentenceTransformer(model_name)
    return _MODEL


def vector_search(
    query: str,
    top_k: int = 10,
) -> list[dict]:
    """Return the top-k chunks by cosine similarity to the query.

    Args:
        query: Raw query string.
        top_k: Number of results to return. Defaults to 10.

    Returns:
        List of result dicts, sorted by descending score:
          - ``chunk_id``:   stable chunk identifier
          - ``doc_id``:     source document ID
          - ``doc_type``:   document type
          - ``field_name``: source field within the document
          - ``text``:       full prose text of the chunk
          - ``score``:      cosine similarity in [-1, 1], rounded to 4 dp
          - ``rank``:       1-indexed rank position

    Raises:
        RuntimeError: if no embeddings exist in the database yet.
    """
    from pgvector.psycopg import register_vector

    from db.connection import get_conn

    model = _get_model()

    query_vec: np.ndarray = model.encode(
        [query],
        normalize_embeddings=True,
        show_progress_bar=False,
    )[0].astype(np.float32)

    with get_conn() as conn:
        register_vector(conn)
        rows = conn.execute(
            """
            SELECT
                chunk_id,
                doc_id,
                doc_type,
                field_name,
                text,
                1 - (embedding <=> %s::vector) AS score
            FROM chunks
            WHERE embedding IS NOT NULL
            ORDER BY embedding <=> %s::vector
            LIMIT %s
            """,
            (query_vec, query_vec, top_k),
        ).fetchall()

    results: list[dict] = []
    for rank, row in enumerate(rows, start=1):
        results.append(
            {
                "chunk_id": row[0],
                "doc_id": row[1],
                "doc_type": row[2],
                "field_name": row[3],
                "text": row[4],
                "score": round(float(row[5]), 4),
                "rank": rank,
            }
        )

    return results


def reset_model_cache() -> None:
    """Clear the in-memory model cache (used in tests)."""
    global _MODEL
    _MODEL = None
