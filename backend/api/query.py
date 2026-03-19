"""Query endpoint — Phase 13: Phoenix / OTel spans wired alongside in-app trace.

Phase progression:
  Phase 6: SemanticInterpretation is live for hybrid_with_semantic_model mode.
  Phase 7: Vector retrieval is live for mode=='vector'.
  Phase 8: Graph traversal is live for mode=='graph'.
  Phase 9: Hybrid fusion (vector + graph expansion + doc-type reranking) wired.
  Phase 10: Claims, answer text, evidence links, provenance/lineage all wired.
  Phase 11: lineage_links upgraded to claim-based upstream_lineage() traversal.
  Phase 12: trace_spans added — per-step execution trace for every mode.
  Phase 13: OTel spans emitted to Phoenix alongside Phase 12 TraceRecorder spans.
"""

import re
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
    trace_spans: list[dict]
    phase: str = "13"
    note: str = (
        "Phase 13: Phoenix / OTel spans emitted alongside in-app execution trace."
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
    """Resolve graph anchors: explicit doc ids in the query text, else keyword heuristics."""
    raw_ids = re.findall(
        r"\b(ADR-\d+|INC-\d+|SYS-\d+|POL-\d+|COM-\d+)\b",
        query,
        re.IGNORECASE,
    )
    if raw_ids:
        seen: set[str] = set()
        explicit: list[str] = []
        for rid in raw_ids:
            prefix, num = rid.upper().split("-", 1)
            norm = f"{prefix}-{num}"
            if norm not in seen:
                seen.add(norm)
                explicit.append(norm)
        return explicit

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

    Phase 13: every request emits OTel spans to Phoenix (best-effort, no-op
    when Phoenix is not running) in addition to the Phase 12 ``trace_spans``
    included in the response.

    OTel span hierarchy per mode:
      vector:                   query → vector_search, evidence_selection
      graph:                    query → graph_expansion, evidence_selection
      hybrid:                   query → hybrid_retrieval, evidence_selection
      hybrid_with_semantic_model: query → hybrid_retrieval, evidence_selection

    Phase 12 TraceRecorder spans (in-app display) are unchanged.
    """
    from evidence.linker import (
        build_lineage_links,
        build_lineage_links_for_claims,
        build_provenance_links,
    )
    from evidence.selector import select_evidence
    from observability.tracer import get_tracer
    from trace.recorder import TraceRecorder

    trace_id = str(uuid.uuid4())
    recorder = TraceRecorder()
    tracer = get_tracer()

    semantic_interpretation: SemanticInterpretation | None = None
    retrieved_candidates: list[dict] = []
    selected_context: list[dict] = []
    excluded_relevant_items: list[dict] = []

    with tracer.start_as_current_span(
        "query",
        attributes={
            "query": request.query[:200],
            "mode": request.mode,
            "query_id": _identify_query_id(request.query),
            "trace_id": trace_id,
        },
    ) as root_span:
        if request.mode == "vector":
            with recorder.span(
                "vector_search",
                {"query": request.query[:120], "top_k": 10},
            ) as s:
                with tracer.start_as_current_span(
                    "vector_search", attributes={"top_k": 10}
                ):
                    hits = _vector_candidates(request.query, top_k=10)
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

        elif request.mode == "graph":
            anchors = _resolve_anchors(request.query)
            with recorder.span(
                "graph_expansion",
                {"anchor_ids": anchors, "max_hops": 2},
            ) as s:
                with tracer.start_as_current_span(
                    "graph_expansion",
                    attributes={"anchor_ids": str(anchors), "max_hops": 2},
                ):
                    hits = _graph_candidates(request.query, max_hops=2)
                s.set_outputs(
                    {
                        "nodes_count": len(hits),
                        "doc_ids": list({h.get("doc_id", "") for h in hits if "doc_id" in h}),
                    }
                )
            retrieved_candidates = hits
            selected_context = hits

        elif request.mode == "hybrid_with_semantic_model":
            from hybrid.orchestrator import run_hybrid

            with tracer.start_as_current_span(
                "hybrid_retrieval", attributes={"use_semantic_model": True}
            ):
                result = run_hybrid(
                    request.query,
                    use_semantic_model=True,
                    recorder=recorder,
                )
            semantic_interpretation = result["semantic_interpretation"]
            retrieved_candidates = result["retrieved_candidates"]
            selected_context = result["selected_context"]
            excluded_relevant_items = result["excluded_relevant_items"]

        else:
            # mode == "hybrid"
            from hybrid.orchestrator import run_hybrid

            with tracer.start_as_current_span(
                "hybrid_retrieval", attributes={"use_semantic_model": False}
            ):
                result = run_hybrid(
                    request.query,
                    use_semantic_model=False,
                    recorder=recorder,
                )
            semantic_interpretation = result["semantic_interpretation"]
            retrieved_candidates = result["retrieved_candidates"]
            selected_context = result["selected_context"]
            excluded_relevant_items = result["excluded_relevant_items"]

        # Evidence model (Phase 10) — deterministic, registry-driven
        context_doc_ids = [c.get("doc_id", "") for c in selected_context if "doc_id" in c]
        with recorder.span(
            "evidence_selection",
            {
                "query_id": _identify_query_id(request.query),
                "mode": request.mode,
                "context_docs": context_doc_ids,
            },
        ) as s:
            with tracer.start_as_current_span(
                "evidence_selection",
                attributes={
                    "mode": request.mode,
                    "context_doc_count": len(context_doc_ids),
                },
            ):
                ev = select_evidence(request.query, request.mode, selected_context)
            claims = ev["claims"]
            support_counts = _count_support(claims)
            s.set_outputs(
                {
                    "claims_count": len(claims),
                    "strong_support": support_counts["strong_support"],
                    "partial_support": support_counts["partial_support"],
                    "unsupported": support_counts["unsupported"],
                }
            )

        root_span.set_attribute("claims_count", len(claims))
        root_span.set_attribute("strong_support", support_counts["strong_support"])
        root_span.set_attribute("unsupported", support_counts["unsupported"])

    prov_doc_ids = [c["doc_id"] for c in selected_context if "doc_id" in c]

    claim_lineage = build_lineage_links_for_claims(claims)
    lineage_links = (
        claim_lineage if claim_lineage else build_lineage_links(prov_doc_ids)
    )

    return QueryResponse(
        query=request.query,
        mode=request.mode,
        trace_id=trace_id,
        semantic_interpretation=semantic_interpretation,
        retrieved_candidates=retrieved_candidates,
        selected_context=selected_context,
        answer_text=ev["answer_text"],
        claims=[ClaimStub(**c) for c in claims],
        evidence_links=ev["evidence_links"],
        provenance_links=build_provenance_links(prov_doc_ids),
        lineage_links=lineage_links,
        excluded_relevant_items=excluded_relevant_items,
        trace_spans=recorder.build(),
    )


# ---------------------------------------------------------------------------
# Internal helpers
# ---------------------------------------------------------------------------


def _identify_query_id(query: str) -> str:
    """Map a raw query string to Q1/Q2/Q3 for trace span inputs."""
    q = query.lower()
    if "jwt" in q or "authentication" in q:
        return "Q1"
    if "payment" in q or "replaced" in q or "supersed" in q:
        return "Q2"
    if "cdn" in q or "subscriber" in q or "content delivery" in q:
        return "Q3"
    return "unknown"


def _count_support(claims: list[dict]) -> dict:
    counts: dict[str, int] = {
        "strong_support": 0,
        "partial_support": 0,
        "weak_support": 0,
        "unsupported": 0,
    }
    for c in claims:
        strength = c.get("support_strength", "unsupported")
        counts[strength] = counts.get(strength, 0) + 1
    return counts
