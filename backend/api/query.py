"""Query endpoint — Phase 6: real SemanticInterpretation for hybrid_with_semantic_model mode.

Accepts a query and retrieval mode, returns a structured payload.
For ``hybrid_with_semantic_model`` mode the semantic interpretation is now
produced by the real deterministic interpreter (Phase 6). All other fields
remain Phase 0 stubs; full orchestration is wired in Phase 11.
"""

import uuid
from typing import Literal

from fastapi import APIRouter
from pydantic import BaseModel, Field

from models.semantic import SemanticInterpretation
from semantic.interpreter import interpret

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
    phase: str = "6"
    note: str = (
        "Phase 6: semantic interpretation is live for hybrid_with_semantic_model mode. "
        "Retrieval orchestration wired in Phase 11."
    )


@router.post("/query", response_model=QueryResponse)
def run_query(request: QueryRequest) -> QueryResponse:
    """Run a query through the evidence-aware retrieval pipeline.

    Phase 6: ``semantic_interpretation`` is produced by the real deterministic
    interpreter when mode is ``hybrid_with_semantic_model``. All other response
    fields remain stubs pending Phase 11.
    """
    trace_id = str(uuid.uuid4())

    semantic_interpretation: SemanticInterpretation | None = None
    if request.mode == "hybrid_with_semantic_model":
        semantic_interpretation = interpret(request.query)

    return QueryResponse(
        query=request.query,
        mode=request.mode,
        trace_id=trace_id,
        semantic_interpretation=semantic_interpretation,
        retrieved_candidates=[
            {"id": "stub-chunk-001", "text": "[stub] Retrieved candidate 1", "score": 0.91},
            {"id": "stub-chunk-002", "text": "[stub] Retrieved candidate 2", "score": 0.87},
        ],
        selected_context=[
            {"id": "stub-chunk-001", "text": "[stub] Selected context item 1"},
        ],
        answer_text=(
            "[Phase 6 stub] No answer generated yet. "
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
