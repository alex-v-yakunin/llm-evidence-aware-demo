"""Semantic filter — excludes domain-mismatched chunks from retrieval context.

The filter is the enforcement mechanism for SC-S6: when the semantic
interpreter resolves 'active subscribers' to paying_active_subscribers,
any chunks whose source document is in `interpretation.excluded_doc_ids`
are moved out of the retrieval context entirely.

In practice this means ADR-005 chunks are excluded for Q3 in
hybrid_with_semantic_model mode, while they remain in the context for
vector and hybrid modes (no semantic interpretation applied).
"""

from __future__ import annotations

from models.chunk import Chunk
from models.semantic import SemanticInterpretation


def apply_semantic_filter(
    chunks: list[Chunk],
    interpretation: SemanticInterpretation,
) -> tuple[list[Chunk], list[Chunk]]:
    """Split chunks into (included, excluded) based on semantic interpretation.

    Args:
        chunks: The candidate chunk list produced by retrieval (any ordering).
        interpretation: The SemanticInterpretation for the current query.

    Returns:
        A tuple ``(included_chunks, excluded_chunks)`` where:
          - ``included_chunks`` contains all chunks whose ``doc_id`` is NOT in
            ``interpretation.excluded_doc_ids``.
          - ``excluded_chunks`` contains all chunks whose ``doc_id`` IS in
            ``interpretation.excluded_doc_ids``.

        The relative ordering within each list is preserved.

    SC-S6 contract:
        When ``paying_active_subscribers`` fires (Q3 in semantic mode),
        ``interpretation.excluded_doc_ids`` contains "ADR-005".
        Therefore no ADR-005 chunks appear in the returned ``included_chunks``.
    """
    if not interpretation.excluded_doc_ids:
        return list(chunks), []

    excluded_set = set(interpretation.excluded_doc_ids)
    included: list[Chunk] = []
    excluded: list[Chunk] = []

    for chunk in chunks:
        if chunk.doc_id in excluded_set:
            excluded.append(chunk)
        else:
            included.append(chunk)

    return included, excluded


def excluded_doc_ids_for_query(query: str) -> list[str]:
    """Convenience wrapper: interpret a query and return its excluded_doc_ids.

    Useful in tests and the orchestration layer to check which documents
    the semantic model would exclude without needing the full interpretation.
    """
    from semantic.interpreter import interpret

    return interpret(query).excluded_doc_ids
