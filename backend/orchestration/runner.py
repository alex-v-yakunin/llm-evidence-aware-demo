"""Orchestration runner — clean Phase 7–13 query-to-answer facade.

``run_query(query, mode)`` drives the full pipeline:

  1. Semantic interpretation (if mode includes semantic model)
  2. Retrieval  (vector / graph / hybrid), with per-step trace spans
  3. Evidence selection & answer assembly (Phase 10 registry)
  4. Provenance links for selected context documents
  5. Claim-based upstream lineage traversal (Phase 11, SC-L2/L3)
  6. Execution trace spans (Phase 12)
  7. Phoenix / OTel spans emitted at the API layer (Phase 13)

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
        Dict with keys matching ``QueryResponse`` (Phase 13):
        ``query``, ``mode``, ``trace_id``, ``semantic_interpretation``,
        ``retrieved_candidates``, ``selected_context``, ``answer_text``,
        ``claims``, ``evidence_links``, ``provenance_links``,
        ``lineage_links``, ``excluded_relevant_items``, ``trace_spans``,
        ``phase``, ``note``.
    """
    from api.query import _graph_candidates, _resolve_anchors, _vector_candidates
    from evidence.linker import (
        build_lineage_links,
        build_lineage_links_for_claims,
        build_provenance_links,
    )
    from evidence.selector import select_evidence
    from models.semantic import SemanticInterpretation
    from trace.recorder import TraceRecorder

    trace_id = str(uuid.uuid4())
    recorder = TraceRecorder()

    semantic_interpretation: SemanticInterpretation | None = None
    retrieved_candidates: list[dict] = []
    selected_context: list[dict] = []
    excluded_relevant_items: list[dict] = []

    if mode == "vector":
        with recorder.span(
            "vector_search",
            {"query": query[:120], "top_k": 10},
        ) as s:
            hits = _vector_candidates(query, top_k=10)
            top = hits[0] if hits else {}
            s.set_outputs(
                {
                    "hits_count": len(hits),
                    "top_hit": top.get("doc_id") or top.get("chunk_id", "—"),
                    "top_score": round(top.get("score", 0.0), 4) if hits else None,
                }
            )
        retrieved_candidates = hits
        selected_context = hits[:5]

    elif mode == "graph":
        anchors = _resolve_anchors(query)
        with recorder.span(
            "graph_expansion",
            {"anchor_ids": anchors, "max_hops": 2},
        ) as s:
            hits = _graph_candidates(query, max_hops=2)
            s.set_outputs(
                {
                    "nodes_count": len(hits),
                    "doc_ids": list({h.get("doc_id", "") for h in hits if "doc_id" in h}),
                }
            )
        retrieved_candidates = hits
        selected_context = hits

    elif mode == "hybrid_with_semantic_model":
        from hybrid.orchestrator import run_hybrid

        result = run_hybrid(query, use_semantic_model=True, recorder=recorder)
        semantic_interpretation = result["semantic_interpretation"]
        retrieved_candidates = result["retrieved_candidates"]
        selected_context = result["selected_context"]
        excluded_relevant_items = result["excluded_relevant_items"]

    else:
        from hybrid.orchestrator import run_hybrid

        result = run_hybrid(query, use_semantic_model=False, recorder=recorder)
        semantic_interpretation = result["semantic_interpretation"]
        retrieved_candidates = result["retrieved_candidates"]
        selected_context = result["selected_context"]
        excluded_relevant_items = result["excluded_relevant_items"]

    with recorder.span(
        "evidence_selection",
        {
            "mode": mode,
            "context_docs": [c.get("doc_id", "") for c in selected_context if "doc_id" in c],
        },
    ) as s:
        ev = select_evidence(query, mode, selected_context)
        claims = ev["claims"]
        support_counts: dict[str, int] = {"strong_support": 0, "partial_support": 0, "weak_support": 0, "unsupported": 0}
        for c in claims:
            strength = c.get("support_strength", "unsupported")
            support_counts[strength] = support_counts.get(strength, 0) + 1
        s.set_outputs(
            {
                "claims_count": len(claims),
                "strong_support": support_counts["strong_support"],
                "partial_support": support_counts["partial_support"],
                "unsupported": support_counts["unsupported"],
            }
        )

    prov_doc_ids = [c["doc_id"] for c in selected_context if "doc_id" in c]

    claim_lineage = build_lineage_links_for_claims(claims)
    lineage_links = (
        claim_lineage if claim_lineage else build_lineage_links(prov_doc_ids)
    )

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
        "claims": claims,
        "evidence_links": ev["evidence_links"],
        "provenance_links": build_provenance_links(prov_doc_ids),
        "lineage_links": lineage_links,
        "excluded_relevant_items": excluded_relevant_items,
        "trace_spans": recorder.build(),
        "phase": "13",
        "note": (
            "Phase 13: Phoenix / OTel spans emitted alongside in-app execution trace."
        ),
    }
