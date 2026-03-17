"""Query endpoint — Phase 8: real graph retrieval for mode=='graph'.

Phase progression:
  Phase 6: SemanticInterpretation is live for hybrid_with_semantic_model mode.
  Phase 7: Vector retrieval is live for mode=='vector'.
  Phase 8: Graph traversal is live for mode=='graph'.
  Phase 11: Full orchestration (hybrid fusion + reranking) will be wired.
"""

import uuid
from typing import Literal

from fastapi import APIRouter
from pydantic import BaseModel, Field

from models.semantic import SemanticInterpretation
from semantic.interpreter import interpret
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
    phase: str = "8"
    note: str = (
        "Phase 8: vector and graph retrieval are live. "
        "Hybrid fusion and full orchestration wired in Phase 11."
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

    Phase 8:
      - mode=='vector': real vector search (top-10 candidates, top-5 context).
        Falls back gracefully if the index has not been built yet.
      - mode=='graph': real BFS graph traversal (max_hops=2, unranked, all
        traversal nodes returned). No scoring — the noise is the demo point.
      - mode=='hybrid_with_semantic_model': real semantic interpretation;
        retrieval still stubbed pending Phase 11.
      - mode=='hybrid': fully stubbed pending Phase 11.
    """
    trace_id = str(uuid.uuid4())

    semantic_interpretation: SemanticInterpretation | None = None
    retrieved_candidates: list[dict] = []
    selected_context: list[dict] = []

    if request.mode == "vector":
        hits = _vector_candidates(request.query, top_k=10)
        retrieved_candidates = hits
        selected_context = hits[:5]

    elif request.mode == "graph":
        hits = _graph_candidates(request.query, max_hops=2)
        retrieved_candidates = hits
        selected_context = hits  # graph mode: all nodes, no reranking — demo noise

    elif request.mode == "hybrid_with_semantic_model":
        semantic_interpretation = interpret(request.query)
        retrieved_candidates = [
            {"id": "stub-chunk-001", "text": "[stub] Retrieved candidate 1", "score": 0.91},
            {"id": "stub-chunk-002", "text": "[stub] Retrieved candidate 2", "score": 0.87},
        ]
        selected_context = [
            {"id": "stub-chunk-001", "text": "[stub] Selected context item 1"},
        ]

    else:
        # mode == "hybrid" — stubbed until Phase 11
        retrieved_candidates = [
            {"id": "stub-chunk-001", "text": "[stub] Retrieved candidate 1", "score": 0.91},
            {"id": "stub-chunk-002", "text": "[stub] Retrieved candidate 2", "score": 0.87},
        ]
        selected_context = [
            {"id": "stub-chunk-001", "text": "[stub] Selected context item 1"},
        ]

    return QueryResponse(
        query=request.query,
        mode=request.mode,
        trace_id=trace_id,
        semantic_interpretation=semantic_interpretation,
        retrieved_candidates=retrieved_candidates,
        selected_context=selected_context,
        answer_text=(
            "[Phase 8 stub] No answer generated yet. "
            "Orchestration will be implemented in Phase 11."
        ),
        claims=[
            ClaimStub(
                claim_id="stub-claim-001",
                claim_text="[stub] Example claim derived from the query.",
                support_strength="unsupported",
                evidence_ids=[],
            )
        ],
        evidence_links=[],
        provenance_links=[],
        lineage_links=[],
        excluded_relevant_items=[
            {
                "id": "stub-missed-001",
                "reason": "[stub] Would be missed by vector-only retrieval",
            }
        ],
    )
