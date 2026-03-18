"""Orchestration runner — clean Phase 7–11 query-to-answer facade.

``run_query(query, mode)`` drives the full pipeline:

  1. Semantic interpretation (if mode includes semantic model)
  2. Retrieval  (vector / graph / hybrid)
  3. Evidence selection & answer assembly (Phase 10 registry)
  4. Provenance links for selected context documents
  5. Claim-based upstream lineage traversal (Phase 11, SC-L2/L3)

The function returns a plain ``dict`` matching the ``QueryResponse`` schema so
that tests, demo scripts, and the API endpoint can all consume it without
importing FastAPI models.
"""

from __future__ import annotations

import uuid
from typing import Literal

RetrievalMode = Literal["vector", "graph", "hybrid", "hybrid_with_semantic_model"]


def run_query(
    query: str,
    mode: RetrievalMode = "hybrid_with_semantic_model",
) -> dict:
    """Execute the full query-to-answer pipeline and return a response dict.

    Args:
        query: Raw natural-language query string.
        mode:  Retrieval mode. One of:
               ``"vector"`` — pure vector similarity search.
               ``"graph"`` — BFS graph traversal from keyword anchors.
               ``"hybrid"`` — vector + graph expansion + doc-type reranking.
               ``"hybrid_with_semantic_model"`` — hybrid with semantic
               interpretation and concept-mismatch exclusion.

    Returns:
        Dict with keys matching ``QueryResponse``:
        ``query``, ``mode``, ``trace_id``, ``semantic_interpretation``,
        ``retrieved_candidates``, ``selected_context``, ``answer_text``,
        ``claims``, ``evidence_links``, ``provenance_links``,
        ``lineage_links``, ``excluded_relevant_items``, ``phase``, ``note``.
    """
    from api.query import _graph_candidates, _vector_candidates
    from evidence.linker import build_lineage_links_for_claims, build_provenance_links
    from evidence.selector import select_evidence
    from models.semantic import SemanticInterpretation

    trace_id = str(uuid.uuid4())

    semantic_interpretation: SemanticInterpretation | None = None
    retrieved_candidates: list[dict] = []
    selected_context: list[dict] = []
    excluded_relevant_items: list[dict] = []

    if mode == "vector":
        hits = _vector_candidates(query, top_k=10)
        retrieved_candidates = hits
        selected_context = hits[:5]

    elif mode == "graph":
        hits = _graph_candidates(query, max_hops=2)
        retrieved_candidates = hits
        selected_context = hits

    elif mode == "hybrid_with_semantic_model":
        from hybrid.orchestrator import run_hybrid

        result = run_hybrid(query, use_semantic_model=True)
        semantic_interpretation = result["semantic_interpretation"]
        retrieved_candidates = result["retrieved_candidates"]
        selected_context = result["selected_context"]
        excluded_relevant_items = result["excluded_relevant_items"]

    else:
        from hybrid.orchestrator import run_hybrid

        result = run_hybrid(query, use_semantic_model=False)
        semantic_interpretation = result["semantic_interpretation"]
        retrieved_candidates = result["retrieved_candidates"]
        selected_context = result["selected_context"]
        excluded_relevant_items = result["excluded_relevant_items"]

    ev = select_evidence(query, mode, selected_context)
    prov_doc_ids = [c["doc_id"] for c in selected_context if "doc_id" in c]

    return {
        "query": query,
        "mode": mode,
        "trace_id": trace_id,
        "semantic_interpretation": (
            semantic_interpretation.model_dump() if semantic_interpretation else None
        ),
        "retrieved_candidates": retrieved_candidates,
        "selected_context": selected_context,
        "answer_text": ev["answer_text"],
        "claims": ev["claims"],
        "evidence_links": ev["evidence_links"],
        "provenance_links": build_provenance_links(prov_doc_ids),
        "lineage_links": build_lineage_links_for_claims(ev["claims"]),
        "excluded_relevant_items": excluded_relevant_items,
        "phase": "11",
        "note": (
            "Phase 11: claim-based lineage — upstream_lineage() traversal per "
            "anchor claim gives full answer-to-source chain (SC-L2, SC-L3)."
        ),
    }
