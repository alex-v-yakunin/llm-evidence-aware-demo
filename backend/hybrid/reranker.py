"""Hybrid reranker — merges vector and graph candidates into a ranked final context.

## Scoring rationale

The reranker must satisfy several demo-critical ordering requirements:

SC-H1/H2: INC-001 must appear in the top-5 hybrid context for Q1, even though
  it has NO vector score (SC-V1 holds). It is recovered via graph expansion from
  ADR-001 (a vector seed). To rank it ahead of low-quality vector hits like
  committee notes (COM-002), we weight scores by document type.

SC-H5: ADR-011 must rank above ADR-005 in hybrid Q3 (without semantic model).
  ADR-011 is vector rank 1 for Q3 (score ~0.81); ADR-005 is rank 14 (~0.35).
  This ordering is preserved naturally once type-weighting is applied.

## Score formula

For vector-hit documents:
    final_score = v_score * DOC_TYPE_WEIGHTS[doc_type]

For graph-only recovered documents (not in vector results):
    final_score = max(v_score of adjacent vector seeds) * DOC_TYPE_WEIGHTS[doc_type]

The adjacency information comes from each graph node's ``relations`` list, which
already contains all incident edges from the ``graph_search`` output.

## Type weights

doc_type  weight  rationale
adr       1.0     Primary decision records — highest information density for queries
incident  0.9     Incident notes — high evidence value (SC-G5, SC-H1)
system    0.7     System cards — structural context, moderate evidence value
committee 0.4     Committee notes — approval artifacts, low direct answer relevance
policy    0.3     Policy documents — general constraints, lowest direct relevance
unknown   0.5     Fallback for nodes not in the corpus chunk map
"""

from __future__ import annotations

# Document type quality weights — higher = more likely to contain answer evidence
DOC_TYPE_WEIGHTS: dict[str, float] = {
    "adr": 1.0,
    "incident": 0.9,
    "system": 0.7,
    "committee": 0.4,
    "policy": 0.3,
    "unknown": 0.5,
}


def hybrid_rerank(
    vector_hits: list[dict],
    graph_nodes: list[dict],
    top_k: int = 5,
    excluded_doc_ids: list[str] | None = None,
) -> tuple[list[dict], list[dict]]:
    """Merge vector and graph candidates and return the top-k reranked items.

    Args:
        vector_hits:      Chunk-level results from ``vector_search()``. Each dict has
                          at minimum: ``doc_id``, ``doc_type``, ``score``, ``chunk_id``,
                          ``field_name``, ``text``.
        graph_nodes:      Document-level results from ``graph_search()``. Each dict has
                          at minimum: ``doc_id``, ``doc_type``, ``hop_distance``,
                          ``relations`` (list of incident edge dicts).
        top_k:            Maximum number of items in the selected context. Default 5.
        excluded_doc_ids: Doc IDs to exclude from the candidate pool entirely
                          (set by the semantic filter for hybrid_with_semantic_model).
                          Excluded items are reported in ``excluded_relevant_items``
                          with ``reason == "semantic_exclusion"``.

    Returns:
        A tuple ``(selected_context, excluded_relevant_items)``:
          - ``selected_context``:        list of up to ``top_k`` scored item dicts,
                                         sorted by descending ``final_score``. Each
                                         item has: ``doc_id``, ``doc_type``,
                                         ``final_score``, ``score_breakdown``,
                                         ``source`` ("vector" | "graph_recovery"),
                                         ``chunks``, ``relations``.
          - ``excluded_relevant_items``: items in the candidate pool that were NOT
                                         selected, each tagged with a ``reason``:
                                         "semantic_exclusion" or "low_rerank_score".
    """
    excluded_set = set(excluded_doc_ids or [])

    # --- Build doc-level vector score lookup ---
    # Keep only the best-scoring chunk per doc_id
    vector_doc_scores: dict[str, float] = {}
    vector_doc_types: dict[str, str] = {}
    vector_doc_chunks: dict[str, list[dict]] = {}

    for hit in vector_hits:
        doc_id = hit["doc_id"]
        score = hit.get("score", 0.0)
        if doc_id not in vector_doc_scores or score > vector_doc_scores[doc_id]:
            vector_doc_scores[doc_id] = score
            vector_doc_types[doc_id] = hit.get("doc_type", "unknown")
        # Accumulate all chunks for this doc_id
        chunk_entry = {
            "chunk_id": hit.get("chunk_id", ""),
            "field_name": hit.get("field_name", ""),
            "text": hit.get("text", ""),
            "metadata": hit.get("metadata", {}),
        }
        vector_doc_chunks.setdefault(doc_id, []).append(chunk_entry)

    # --- Build graph node lookup ---
    graph_node_map: dict[str, dict] = {n["doc_id"]: n for n in graph_nodes}

    # --- Collect all candidate doc_ids ---
    all_doc_ids: set[str] = set(vector_doc_scores) | set(graph_node_map)

    # --- Score and tag every candidate ---
    candidates: list[dict] = []
    semantically_excluded: list[dict] = []

    for doc_id in all_doc_ids:
        doc_type = (
            vector_doc_types.get(doc_id)
            or _doc_type_from_graph(doc_id, graph_node_map)
            or "unknown"
        )
        type_weight = DOC_TYPE_WEIGHTS.get(doc_type, 0.5)

        # Retrieve all chunk texts for this doc
        chunks = _gather_chunks(doc_id, vector_doc_chunks, graph_node_map)
        relations = graph_node_map.get(doc_id, {}).get("relations", [])

        if doc_id in excluded_set:
            # Report semantic exclusion regardless of scores
            semantically_excluded.append(
                {
                    "doc_id": doc_id,
                    "doc_type": doc_type,
                    "final_score": 0.0,
                    "score_breakdown": {"reason": "semantic_exclusion"},
                    "source": "semantic_exclusion",
                    "reason": "semantic_exclusion",
                    "chunks": chunks,
                    "relations": relations,
                }
            )
            continue

        in_vector = doc_id in vector_doc_scores
        in_graph = doc_id in graph_node_map

        if in_vector:
            v_score = vector_doc_scores[doc_id]
            final_score = v_score * type_weight
            source = "vector"
            score_breakdown = {
                "v_score": round(v_score, 4),
                "type_weight": type_weight,
                "final_score": round(final_score, 4),
            }
        else:
            # Graph-only recovery: score = best adjacent seed × type weight
            adj_score = _best_adjacent_vector_score(doc_id, graph_node_map, vector_doc_scores)
            final_score = adj_score * type_weight
            source = "graph_recovery"
            score_breakdown = {
                "adj_seed_score": round(adj_score, 4),
                "type_weight": type_weight,
                "final_score": round(final_score, 4),
            }

        hop_distance = graph_node_map.get(doc_id, {}).get("hop_distance", None)

        candidates.append(
            {
                "doc_id": doc_id,
                "doc_type": doc_type,
                "final_score": round(final_score, 4),
                "score_breakdown": score_breakdown,
                "source": source,
                "hop_distance": hop_distance,
                "in_vector": in_vector,
                "in_graph": in_graph,
                "chunks": chunks,
                "relations": relations,
            }
        )

    # --- Sort by final_score descending ---
    candidates.sort(key=lambda c: c["final_score"], reverse=True)

    selected_context = candidates[:top_k]
    dropped_candidates = candidates[top_k:]

    # Tag dropped candidates
    low_rank_excluded = [
        {**c, "reason": "low_rerank_score"}
        for c in dropped_candidates
    ]

    excluded_relevant_items = semantically_excluded + low_rank_excluded
    return selected_context, excluded_relevant_items


def _doc_type_from_graph(doc_id: str, graph_node_map: dict[str, dict]) -> str | None:
    """Return doc_type from the graph node if available."""
    node = graph_node_map.get(doc_id)
    if node:
        return node.get("doc_type")
    return None


def _gather_chunks(
    doc_id: str,
    vector_doc_chunks: dict[str, list[dict]],
    graph_node_map: dict[str, dict],
) -> list[dict]:
    """Return all chunk dicts for a doc_id, preferring vector chunks (have text)."""
    if doc_id in vector_doc_chunks:
        return vector_doc_chunks[doc_id]
    node = graph_node_map.get(doc_id)
    if node:
        return node.get("chunks", [])
    return []


def _best_adjacent_vector_score(
    doc_id: str,
    graph_node_map: dict[str, dict],
    vector_doc_scores: dict[str, float],
) -> float:
    """Return the highest vector score among this node's graph neighbours.

    Walks the ``relations`` list of the graph node to find all directly adjacent
    doc_ids, then looks up each in ``vector_doc_scores``.

    Returns 0.0 if no adjacent node has a vector score.
    """
    node = graph_node_map.get(doc_id)
    if not node:
        return 0.0

    best = 0.0
    for rel in node.get("relations", []):
        for field in ("source_id", "target_id"):
            adj = rel.get(field, "")
            if adj and adj != doc_id:
                score = vector_doc_scores.get(adj, 0.0)
                if score > best:
                    best = score
    return best
