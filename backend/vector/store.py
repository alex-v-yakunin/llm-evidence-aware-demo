"""Vector index store — lazy-loaded index cache used by the searcher.

The store is a module-level singleton: the first call to ``load_index()``
reads ``vector_index.npz`` and ``chunks.json`` from disk, builds lookup
structures, and caches everything in ``_INDEX``. Subsequent calls return
the cached value without any I/O.

The cache is intentionally global so the FastAPI process (which may handle
many requests) only pays the disk-read cost once per process lifetime.
"""

from __future__ import annotations

import numpy as np

from models.chunk import Chunk
from storage.paths import VECTOR_INDEX_PATH
from storage.reader import read_chunks

# Module-level cache: populated on first call to load_index()
_INDEX: dict | None = None


def load_index() -> dict:
    """Load and cache the vector index + chunk metadata.

    Returns a dict with:
      - ``embeddings``: float32 ndarray shape (N, D), L2-normalised
      - ``chunk_ids``:  list[str] of length N (parallel to embeddings rows)
      - ``chunk_map``:  dict[chunk_id → Chunk] for O(1) metadata lookup

    Raises FileNotFoundError if ``vector_index.npz`` is not found — run
    ``make run-vector-index`` to build the index first.
    """
    global _INDEX
    if _INDEX is not None:
        return _INDEX

    if not VECTOR_INDEX_PATH.exists():
        raise FileNotFoundError(
            f"vector_index.npz not found at {VECTOR_INDEX_PATH}. "
            "Run 'make run-vector-index' to build the index."
        )

    data = np.load(VECTOR_INDEX_PATH, allow_pickle=True)
    embeddings: np.ndarray = data["embeddings"].astype(np.float32)
    chunk_ids: list[str] = data["chunk_ids"].tolist()

    chunks = read_chunks()
    chunk_map: dict[str, Chunk] = {c.chunk_id: c for c in chunks}

    _INDEX = {
        "embeddings": embeddings,
        "chunk_ids": chunk_ids,
        "chunk_map": chunk_map,
    }
    return _INDEX


def get_chunk_by_id(chunk_id: str) -> Chunk | None:
    """Return the Chunk for a given chunk_id, or None if not found."""
    index = load_index()
    return index["chunk_map"].get(chunk_id)


def reset_index_cache() -> None:
    """Clear the in-memory index cache.

    Used in tests to force a fresh load after writing a new index.
    """
    global _INDEX
    _INDEX = None
