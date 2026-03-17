"""
Query endpoint — Phase 0 stub.

Accepts a query and retrieval mode, returns a structured placeholder payload
that matches the full response schema defined in Phase 11.
Real orchestration will be wired in Phase 11.
"""

import uuid
from typing import Literal

from fastapi import APIRouter
from pydantic import BaseModel, Field

router = APIRouter(tags=["query"])

RetrievalMode = Literal["vector", "graph", "hybrid", "hybrid_with_semantic_model"]


class QueryRequest(BaseModel):
    query: str = Field(..., description="Raw user query string")
    mode: RetrievalMode = Field(
        default="hybrid_with_semantic_model",
        description="Retrieval mode to use",
    )


class SemanticInterpretationStub(BaseModel):
    raw_query: str
    canonical_concepts: list[str]
    resolved_aliases: dict[str, str]
    semantic_warnings: list[str]
    interpretation_notes: str


class ClaimStub(BaseModel):
    claim_id: str
    claim_text: str
    support_strength: Literal["strong_support", "partial_support", "weak_support", "unsupported"]
    evidence_ids: list[str]


class QueryResponse(BaseModel):
    query: str
    mode: RetrievalMode
    trace_id: str
    semantic_interpretation: SemanticInterpretationStub | None
    retrieved_candidates: list[dict]
    selected_context: list[dict]
    answer_text: str
    claims: list[ClaimStub]
    evidence_links: list[dict]
    provenance_links: list[dict]
    lineage_links: list[dict]
    excluded_relevant_items: list[dict]
    phase: str = "0"
    note: str = "Phase 0 stub — orchestration not yet wired."


@router.post("/query", response_model=QueryResponse)
def run_query(request: QueryRequest) -> QueryResponse:
    """
    Run a query through the evidence-aware retrieval pipeline.

    Phase 0: Returns a structured stub payload so the frontend can render
    all panels without waiting for full backend implementation.
    """
    trace_id = str(uuid.uuid4())

    semantic_interpretation = None
    if request.mode == "hybrid_with_semantic_model":
        semantic_interpretation = SemanticInterpretationStub(
            raw_query=request.query,
            canonical_concepts=["[stub] canonical concept A", "[stub] canonical concept B"],
            resolved_aliases={"[stub alias]": "[stub canonical term]"},
            semantic_warnings=["[stub] Ambiguous term detected — resolution pending Phase 6"],
            interpretation_notes="Phase 0 stub — semantic model not yet implemented.",
        )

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
            "[Phase 0 stub] No answer generated yet. "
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
