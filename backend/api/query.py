"""Query endpoint — Phase 7: real vector retrieval for mode=='vector'.

Phase progression:
  Phase 6: SemanticInterpretation is live for hybrid_with_semantic_model mode.
  Phase 7: retrieved_candidates and selected_context are populated with real
           vector search results for mode=='vector'.
  Phase 11: Full orchestration (graph, hybrid) will be wired.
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
    phase: str = "7"
    note: str = (
        "Phase 7: vector retrieval is live for mode=='vector'. "
        "Graph and hybrid orchestration wired in Phase 11."
    )


def _vector_candidates(query: str, top_k: int = 10) -> list[dict]:
    """Run vector search and return hits, or an empty list if index is missing."""
    if not VECTOR_INDEX_PATH.exists():
        return []
    from vector.searcher import vector_search

    return vector_search(query, top_k=top_k)


@router.post("/query", response_model=QueryResponse)
def run_query(request: QueryRequest) -> QueryResponse:
    """Run a query through the evidence-aware retrieval pipeline.

    Phase 7:
      - mode=='vector': returns real retrieved_candidates from the vector index
        (top-10) and selected_context (top-5). Falls back to empty list if the
        index has not been built yet.
      - mode=='hybrid_with_semantic_model': semantic_interpretation is real
        (from Phase 6); retrieval is still stubbed.
      - All other modes: stubs pending Phase 11.
    """
    trace_id = str(uuid.uuid4())

    semantic_interpretation: SemanticInterpretation | None = None
    retrieved_candidates: list[dict] = []
    selected_context: list[dict] = []

    if request.mode == "vector":
        hits = _vector_candidates(request.query, top_k=10)
        retrieved_candidates = hits
        selected_context = hits[:5]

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
            "[Phase 7 stub] No answer generated yet. "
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
