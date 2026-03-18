"""Hybrid retrieval orchestrator — chains vector search, semantic enrichment,
graph expansion, and reranking into a single pipeline.

Two modes are supported:

  hybrid:
    Vector search → deduplicate doc IDs → graph expansion (max_hops=1)
    → rerank. No semantic interpretation applied; no documents are excluded.
    This mode is intentionally "raw" to demonstrate the value of semantic
    filtering by contrast.

  hybrid_with_semantic_model:
    Vector search → semantic interpretation of query → exclude flagged docs
    from vector pool → graph expansion from remaining seeds → exclude flagged
    docs from graph pool → rerank.

The critical design difference between Phase 8 (graph-only) and Phase 9
(hybrid) is the origin of graph anchors. In Phase 8, anchors are keyword-based
(e.g. "jwt" → ADR-001). Here, anchors are the top-5 unique doc_ids from the
vector search — entirely query-driven and evidence-grounded.

Phase 12: An optional ``recorder`` (TraceRecorder) can be passed in; when
present, each sub-step (vector_search, semantic_interpretation, graph_expansion,
reranking) records a sequential span for the execution trace panel.
"""

from __future__ import annotations

from typing import TYPE_CHECKING

from graph.traverser import graph_search
from hybrid.reranker import hybrid_rerank
from models.semantic import SemanticInterpretation
from semantic.interpreter import interpret
from vector.searcher import vector_search

if TYPE_CHECKING:
    from trace.recorder import TraceRecorder


def run_hybrid(
    query: str,
    *,
    use_semantic_model: bool = False,
    top_k: int = 5,
    vector_top_k: int = 10,
    graph_max_hops: int = 1,
    recorder: TraceRecorder | None = None,
) -> dict:
    """Run the full hybrid pipeline and return a structured result dict.

    Args:
        query:              Raw query string from the user.
        use_semantic_model: When True, runs semantic interpretation and
                            filters out documents whose doc_id appears in
                            ``interpretation.excluded_doc_ids``.
        top_k:              Number of items to return in ``selected_context``.
        vector_top_k:       Number of top chunk hits from vector search. Default 10.
        graph_max_hops:     BFS depth for graph expansion. Default 1 (immediate
                            neighbours only — keeps expansion tight and focused).
        recorder:           Optional TraceRecorder (Phase 12). When provided, each
                            sub-step records a sequential span.

    Returns:
        A dict with keys:
          ``semantic_interpretation`` — SemanticInterpretation | None
          ``retrieved_candidates``   — union of all vector + graph candidates (list[dict])
          ``selected_context``       — top-k reranked items (list[dict])
          ``excluded_relevant_items``— items removed by semantic filter or low rank (list[dict])

    Pipeline steps:
      1. ``vector_search(query, top_k=vector_top_k)`` → chunk-level hits
      2. [semantic only] ``interpret(query)`` → SemanticInterpretation
      3. [semantic only] filter vector hits: separate excluded from included
      4. Deduplicate included vector hits to unique doc_ids → top-5 graph seeds
      5. ``graph_search(seed_doc_ids, max_hops=graph_max_hops)`` → graph nodes
      6. [semantic only] filter graph nodes: remove excluded
      7. Union vector hits + graph nodes → candidate pool
      8. ``hybrid_rerank(vector_hits, graph_nodes, top_k, excluded_doc_ids)``
      9. Return structured result
    """
    # Step 1: Vector search
    if recorder:
        with recorder.span(
            "vector_search",
            {"query": query[:120], "top_k": vector_top_k},
        ) as sv:
            vector_hits: list[dict] = vector_search(query, top_k=vector_top_k)
            top = vector_hits[0] if vector_hits else {}
            sv.set_outputs(
                {
                    "hits_count": len(vector_hits),
                    "top_hit": top.get("doc_id") or top.get("chunk_id", "—"),
                    "top_score": round(top.get("score", 0.0), 4) if vector_hits else None,
                }
            )
    else:
        vector_hits = vector_search(query, top_k=vector_top_k)

    # Step 2 & 3: Optional semantic interpretation + exclusion
    semantic_interpretation: SemanticInterpretation | None = None
    excluded_doc_ids: list[str] = []

    if use_semantic_model:
        if recorder:
            with recorder.span(
                "semantic_interpretation",
                {"query": query[:120]},
                notes="Alias resolution and concept-mismatch exclusion",
            ) as ss:
                semantic_interpretation = interpret(query)
                excluded_doc_ids = semantic_interpretation.excluded_doc_ids
                ss.set_outputs(
                    {
                        "canonical_concepts": semantic_interpretation.canonical_concepts,
                        "resolved_aliases_count": len(
                            semantic_interpretation.resolved_aliases
                        ),
                        "warnings_count": len(semantic_interpretation.semantic_warnings),
                        "excluded_doc_ids": excluded_doc_ids,
                    }
                )
        else:
            semantic_interpretation = interpret(query)
            excluded_doc_ids = semantic_interpretation.excluded_doc_ids

    excluded_set = set(excluded_doc_ids)

    # Step 4: Deduplicate vector hits to get unique doc_ids in ranked order
    # Exclude semantically flagged docs from graph seeds so they don't pollute expansion
    seen_doc_ids: list[str] = []
    seen_set: set[str] = set()
    for hit in vector_hits:
        doc_id = hit["doc_id"]
        if doc_id not in seen_set and doc_id not in excluded_set:
            seen_set.add(doc_id)
            seen_doc_ids.append(doc_id)

    graph_seed_ids = seen_doc_ids[:5]

    # Step 5: Graph expansion from top-5 unique vector doc_ids
    graph_nodes: list[dict] = []
    if recorder:
        with recorder.span(
            "graph_expansion",
            {
                "seed_doc_ids": graph_seed_ids,
                "max_hops": graph_max_hops,
            },
        ) as sg:
            if graph_seed_ids:
                graph_nodes = graph_search(graph_seed_ids, max_hops=graph_max_hops)
            sg.set_outputs(
                {
                    "nodes_count": len(graph_nodes),
                    "doc_ids": list({n["doc_id"] for n in graph_nodes if "doc_id" in n}),
                }
            )
    elif graph_seed_ids:
        graph_nodes = graph_search(graph_seed_ids, max_hops=graph_max_hops)

    # Step 6: [semantic only] Remove excluded doc_ids from graph nodes
    if excluded_set:
        graph_nodes = [n for n in graph_nodes if n["doc_id"] not in excluded_set]

    # Step 7: Build candidate pool metadata for the response
    # The reranker handles the actual merging/scoring; we just need to report
    # the pool size for the frontend.
    vector_doc_ids = {h["doc_id"] for h in vector_hits}
    graph_doc_ids = {n["doc_id"] for n in graph_nodes}
    all_candidate_doc_ids = vector_doc_ids | graph_doc_ids
    retrieved_candidates = _build_candidate_summary(
        vector_hits, graph_nodes, all_candidate_doc_ids
    )

    # Step 8: Rerank
    if recorder:
        with recorder.span(
            "reranking",
            {
                "candidates_count": len(all_candidate_doc_ids),
                "top_k": top_k,
                "doc_type_weighted": True,
            },
        ) as sr:
            selected_context, excluded_relevant_items = hybrid_rerank(
                vector_hits=vector_hits,
                graph_nodes=graph_nodes,
                top_k=top_k,
                excluded_doc_ids=excluded_doc_ids,
            )
            sr.set_outputs(
                {
                    "selected_count": len(selected_context),
                    "excluded_count": len(excluded_relevant_items),
                    "selected_doc_ids": [c.get("doc_id", "") for c in selected_context],
                }
            )
    else:
        selected_context, excluded_relevant_items = hybrid_rerank(
            vector_hits=vector_hits,
            graph_nodes=graph_nodes,
            top_k=top_k,
            excluded_doc_ids=excluded_doc_ids,
        )

    return {
        "semantic_interpretation": semantic_interpretation,
        "retrieved_candidates": retrieved_candidates,
        "selected_context": selected_context,
        "excluded_relevant_items": excluded_relevant_items,
    }


def _build_candidate_summary(
    vector_hits: list[dict],
    graph_nodes: list[dict],
    all_doc_ids: set[str],
) -> list[dict]:
    """Return a lightweight per-doc summary for the retrieved_candidates field.

    This is display metadata only (not used in scoring). The frontend uses this
    to show how many candidates came from each source.
    """
    vector_doc_ids = {h["doc_id"] for h in vector_hits}
    graph_doc_ids = {n["doc_id"] for n in graph_nodes}

    # Build best vector score per doc
    best_v_score: dict[str, float] = {}
    for hit in vector_hits:
        doc_id = hit["doc_id"]
        score = hit.get("score", 0.0)
        if doc_id not in best_v_score or score > best_v_score[doc_id]:
            best_v_score[doc_id] = score

    # Build graph hop_distance per doc
    graph_info: dict[str, dict] = {n["doc_id"]: n for n in graph_nodes}

    summary: list[dict] = []
    for doc_id in sorted(all_doc_ids):
        in_vector = doc_id in vector_doc_ids
        in_graph = doc_id in graph_doc_ids
        entry: dict = {
            "doc_id": doc_id,
            "in_vector": in_vector,
            "in_graph": in_graph,
        }
        if in_vector:
            entry["vector_score"] = round(best_v_score.get(doc_id, 0.0), 4)
        if in_graph:
            entry["hop_distance"] = graph_info[doc_id].get("hop_distance", None)
            entry["doc_type"] = graph_info[doc_id].get("doc_type", "unknown")
        summary.append(entry)

    return summary
