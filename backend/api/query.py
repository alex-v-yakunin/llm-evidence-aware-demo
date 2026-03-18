"""Query endpoint — Phase 11: claim-based lineage upgrade.

Phase progression:
  Phase 6: SemanticInterpretation is live for hybrid_with_semantic_model mode.
  Phase 7: Vector retrieval is live for mode=='vector'.
  Phase 8: Graph traversal is live for mode=='graph'.
  Phase 9: Hybrid fusion (vector + graph expansion + doc-type reranking) wired.
  Phase 10: Claims, answer text, evidence links, provenance/lineage all wired.
  Phase 11: lineage_links upgraded to claim-based upstream_lineage() traversal.
"""

import uuid
from typing import Literal

from fastapi import APIRouter
from pydantic import BaseModel, Field

from models.semantic import SemanticInterpretation
from storage.paths import VECTOR_INDEX_PATH

router = APIRouter(tags=["query"])

RetrievalMode = Literal["vector", "graph", "hybrid", "hybrid_with_semantic_model"]


class QueryRequest(BaseModel):
    query: str = Field(..., description="Raw user query string")
    mode: RetrievalMode = Field(
        default="hybrid_with_semantic_model",
        description="Retrieval mode to use",
    )


class ClaimStub(BaseModel):
    claim_id: str
    claim_text: str
    support_strength: Literal["strong_support", "partial_support", "weak_support", "unsupported"]
    evidence_ids: list[str]


class QueryResponse(BaseModel):
    query: str
    mode: RetrievalMode
    trace_id: str
    semantic_interpretation: SemanticInterpretation | None
    retrieved_candidates: list[dict]
    selected_context: list[dict]
    answer_text: str
    claims: list[ClaimStub]
    evidence_links: list[dict]
    provenance_links: list[dict]
    lineage_links: list[dict]
    excluded_relevant_items: list[dict]
    phase: str = "11"
    note: str = (
        "Phase 11: claim-based lineage — upstream_lineage() traversal per anchor "
        "claim gives full answer-to-source chain (SC-L2, SC-L3)."
    )


# ---------------------------------------------------------------------------
# Vector retrieval helper (Phase 7)
# ---------------------------------------------------------------------------


def _vector_candidates(query: str, top_k: int = 10) -> list[dict]:
    """Run vector search and return hits, or an empty list if index is missing."""
    if not VECTOR_INDEX_PATH.exists():
        return []
    from vector.searcher import vector_search

    return vector_search(query, top_k=top_k)


# ---------------------------------------------------------------------------
# Graph retrieval helpers (Phase 8)
# ---------------------------------------------------------------------------


def _resolve_anchors(query: str) -> list[str]:
    """Keyword-based anchor resolution for demo queries.

    Deterministically maps query text to graph anchor doc IDs. This is
    intentionally simple — Phase 11 (hybrid orchestration) will replace this
    with vector-seeded anchors.

    Q1 anchors to ADR-001 (JWT auth decision)
    Q2 anchors to ADR-007 (current payment processing decision)
    Q3 anchors to SYS-007 (CDNService)
    """
    q = query.lower()
    anchors: list[str] = []

    if "jwt" in q or "authentication" in q or "auth service" in q:
        anchors.append("ADR-001")

    if "payment" in q or "replaced" in q or "supersed" in q:
        anchors.append("ADR-007")

    if "cdn" in q or "subscriber" in q or "autoscal" in q or "content delivery" in q:
        anchors.append("ADR-011")

    return anchors or ["ADR-001"]


def _graph_candidates(query: str, max_hops: int = 2) -> list[dict]:
    """Run graph traversal from resolved anchors and return all reached nodes."""
    from graph.traverser import graph_search

    anchors = _resolve_anchors(query)
    return graph_search(anchors, max_hops=max_hops)


# ---------------------------------------------------------------------------
# Query endpoint
# ---------------------------------------------------------------------------


@router.post("/query", response_model=QueryResponse)
def run_query(request: QueryRequest) -> QueryResponse:
    """Run a query through the evidence-aware retrieval pipeline.

    Phase 9:
      - mode=='vector': real vector search (top-10 candidates, top-5 context).
        Falls back gracefully if the index has not been built yet.
      - mode=='graph': real BFS graph traversal (max_hops=2, unranked, all
        traversal nodes returned). No scoring — the noise is the demo point.
      - mode=='hybrid': real hybrid pipeline (vector + graph expansion +
        doc-type-weighted reranking, no semantic filtering).
      - mode=='hybrid_with_semantic_model': full pipeline with semantic
        interpretation, exclusion of mismatched docs, graph expansion from
        remaining seeds, and reranking.
    """
    trace_id = str(uuid.uuid4())

    semantic_interpretation: SemanticInterpretation | None = None
    retrieved_candidates: list[dict] = []
    selected_context: list[dict] = []
    excluded_relevant_items: list[dict] = []

    if request.mode == "vector":
        hits = _vector_candidates(request.query, top_k=10)
        retrieved_candidates = hits
        selected_context = hits[:5]

    elif request.mode == "graph":
        hits = _graph_candidates(request.query, max_hops=2)
        retrieved_candidates = hits
        selected_context = hits  # graph mode: all nodes, no reranking — demo noise

    elif request.mode == "hybrid_with_semantic_model":
        from hybrid.orchestrator import run_hybrid

        result = run_hybrid(request.query, use_semantic_model=True)
        semantic_interpretation = result["semantic_interpretation"]
        retrieved_candidates = result["retrieved_candidates"]
        selected_context = result["selected_context"]
        excluded_relevant_items = result["excluded_relevant_items"]

    else:
        # mode == "hybrid"
        from hybrid.orchestrator import run_hybrid

        result = run_hybrid(request.query, use_semantic_model=False)
        semantic_interpretation = result["semantic_interpretation"]
        retrieved_candidates = result["retrieved_candidates"]
        selected_context = result["selected_context"]
        excluded_relevant_items = result["excluded_relevant_items"]

    # Evidence model (Phase 10) — deterministic, registry-driven
    from evidence.linker import build_lineage_links_for_claims, build_provenance_links
    from evidence.selector import select_evidence

    ev = select_evidence(request.query, request.mode, selected_context)
    prov_doc_ids = [c["doc_id"] for c in selected_context if "doc_id" in c]

    return QueryResponse(
        query=request.query,
        mode=request.mode,
        trace_id=trace_id,
        semantic_interpretation=semantic_interpretation,
        retrieved_candidates=retrieved_candidates,
        selected_context=selected_context,
        answer_text=ev["answer_text"],
        claims=[ClaimStub(**c) for c in ev["claims"]],
        evidence_links=ev["evidence_links"],
        provenance_links=build_provenance_links(prov_doc_ids),
        lineage_links=build_lineage_links_for_claims(ev["claims"]),
        excluded_relevant_items=excluded_relevant_items,
    )
