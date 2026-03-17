"""Vector package — index builder, store, and searcher.

The builder is imported lazily to avoid pulling in sentence-transformers and
rich at import time (those are only needed when building the index, not during
query serving).
"""

from vector.searcher import vector_search
from vector.store import get_chunk_by_id, load_index, reset_index_cache


def build_vector_index(chunks):  # type: ignore[no-untyped-def]
    """Lazy-import wrapper for vector.builder.build_vector_index."""
    from vector.builder import build_vector_index as _build

    return _build(chunks)


__all__ = [
    "build_vector_index",
    "get_chunk_by_id",
    "load_index",
    "reset_index_cache",
    "vector_search",
]
