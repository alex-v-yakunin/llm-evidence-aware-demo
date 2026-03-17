"""Vector searcher — embeds a query and returns the top-k most similar chunks.

Retrieval algorithm:
  1. Embed the query string using the same model used at index-build time.
  2. Compute dot products between the L2-normalised query vector and all
     L2-normalised chunk embeddings (dot product == cosine similarity).
  3. Sort by descending score and return the top-k results.

The result format is a list of dicts matching the ``retrieved_candidates``
schema in ``api/query.py``:
  {"chunk_id", "doc_id", "doc_type", "text", "score", "rank"}

The model is loaded once per process and cached alongside the index.
"""

from __future__ import annotations

import os

import numpy as np

from vector.store import load_index

DEFAULT_MODEL = "all-MiniLM-L6-v2"

# Module-level model cache — populated on first call to vector_search()
_MODEL = None


def _get_model():
    """Return the cached SentenceTransformer model, loading it if needed.

    Sets ``HF_HUB_OFFLINE=1`` before loading so sentence-transformers reads
    from the local HuggingFace cache without attempting a network request.
    Once ``make run-vector-index`` has been run once, the model is cached and
    no further network access is needed for search.
    """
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
          - ``chunk_id``:  stable chunk identifier (e.g. "ADR-001:context")
          - ``doc_id``:    source document ID (e.g. "ADR-001")
          - ``doc_type``:  document type ("adr", "system", "incident", ...)
          - ``field_name``: source field name within the document
          - ``text``:      full prose text of the chunk
          - ``score``:     cosine similarity score in [-1, 1], rounded to 4dp
          - ``rank``:      1-indexed rank position

    Raises:
        FileNotFoundError: if the vector index has not been built yet.
    """
    model = _get_model()
    index = load_index()

    embeddings: np.ndarray = index["embeddings"]
    chunk_ids: list[str] = index["chunk_ids"]
    chunk_map = index["chunk_map"]

    query_vec: np.ndarray = model.encode(
        [query],
        normalize_embeddings=True,
        show_progress_bar=False,
    )[0].astype(np.float32)

    with np.errstate(over="ignore", invalid="ignore", divide="ignore"):
        scores: np.ndarray = embeddings @ query_vec
    scores = np.nan_to_num(scores, nan=0.0, posinf=1.0, neginf=-1.0)

    k = min(top_k, len(chunk_ids))
    top_indices = np.argsort(scores)[::-1][:k]

    results: list[dict] = []
    for rank, idx in enumerate(top_indices, start=1):
        cid = chunk_ids[idx]
        chunk = chunk_map.get(cid)
        if chunk is None:
            continue
        results.append(
            {
                "chunk_id": chunk.chunk_id,
                "doc_id": chunk.doc_id,
                "doc_type": chunk.doc_type,
                "field_name": chunk.field_name,
                "text": chunk.text,
                "score": round(float(scores[idx]), 4),
                "rank": rank,
            }
        )

    return results


def reset_model_cache() -> None:
    """Clear the in-memory model cache.

    Used in tests to force a fresh load with a different model name.
    """
    global _MODEL
    _MODEL = None
