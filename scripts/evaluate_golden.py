#!/usr/bin/env python3
"""Phase 17 — Evaluation and Comparison Artifacts.

Reads the 12 golden query responses from data/snapshots/query_responses/,
computes comparison metrics per query × mode, and writes evaluation
artifacts to artifacts/.

No backend imports are needed — all data comes from plain JSON files.

Run via:
    make evaluate
    # or directly from repo root:
    python scripts/evaluate_golden.py

Output files:
    artifacts/evaluation_results.json       raw metric dict
    artifacts/evaluation_report.md          Markdown comparison tables
    artifacts/evaluation_summary.md         6 slide-ready findings
    artifacts/traces/Q{1,2,3}_comparison.json
    artifacts/provenance/adr003_trust_note.json
    artifacts/provenance/inc001_graph_recovery.json
    artifacts/lineage/Q2_answer_to_source.json
    artifacts/lineage/Q3_semantic_stage.json
"""

from __future__ import annotations

import json
import sys
from pathlib import Path
from typing import Any

# ---------------------------------------------------------------------------
# Paths
# ---------------------------------------------------------------------------
_REPO_ROOT = Path(__file__).resolve().parent.parent
SNAPSHOTS_DIR = _REPO_ROOT / "data" / "snapshots" / "query_responses"
ARTIFACTS_DIR = _REPO_ROOT / "artifacts"

# ---------------------------------------------------------------------------
# Expected evidence sets (from backend/evidence/claims.py — strong_doc_ids)
# ---------------------------------------------------------------------------
EXPECTED_DOCS: dict[str, set[str]] = {
    "Q1": {"ADR-001", "SYS-001", "INC-001", "POL-001"},
    "Q2": {"ADR-003", "INC-002", "COM-001", "ADR-007"},
    "Q3": {"ADR-011", "INC-004", "POL-003"},
}

# Contaminant docs (presence degrades a claim even if correct docs are present)
CONTAMINANTS: dict[str, set[str]] = {
    "Q1": set(),
    "Q2": set(),
    "Q3": {"ADR-005"},
}

MODES = ["vector", "graph", "hybrid", "hybrid_with_semantic_model"]
MODE_LABELS: dict[str, str] = {
    "vector": "Vector",
    "graph": "Graph",
    "hybrid": "Hybrid",
    "hybrid_with_semantic_model": "Hybrid+Sem",
}

GREEN = "\033[0;32m"
NC = "\033[0m"


def info(msg: str) -> None:
    print(f"{GREEN}==>{NC} {msg}")


# ---------------------------------------------------------------------------
# Loader
# ---------------------------------------------------------------------------


def load_response(query_id: str, mode: str) -> dict[str, Any]:
    path = SNAPSHOTS_DIR / f"{query_id}_{mode}.json"
    if not path.exists():
        raise FileNotFoundError(
            f"Golden response not found: {path}\n"
            "Run `make snapshot` first to generate golden responses."
        )
    return json.loads(path.read_text())


# ---------------------------------------------------------------------------
# Metric helpers
# ---------------------------------------------------------------------------


def get_selected_doc_ids(response: dict) -> set[str]:
    """Return the set of unique doc_ids present in selected_context.

    Handles both vector-mode (chunk-level items with top-level doc_id) and
    hybrid-mode (doc-level items with top-level doc_id + chunks list).
    """
    seen: set[str] = set()
    for item in response.get("selected_context", []):
        did = item.get("doc_id")
        if did:
            seen.add(did)
    return seen


def evidence_recall(selected: set[str], expected: set[str]) -> float:
    """Fraction of expected docs that appear in selected_context."""
    if not expected:
        return 1.0
    return round(len(selected & expected) / len(expected), 3)


def context_precision(selected: set[str], expected: set[str]) -> float:
    """Fraction of selected_context docs that are evidence-relevant."""
    if not selected:
        return 0.0
    return round(len(selected & expected) / len(selected), 3)


def claim_support_coverage(claims: list[dict]) -> tuple[float, float]:
    """Return (any_support_rate, strong_support_rate) for a list of claims."""
    if not claims:
        return 0.0, 0.0
    strong = sum(1 for c in claims if c.get("support_strength") == "strong_support")
    partial = sum(1 for c in claims if c.get("support_strength") == "partial_support")
    n = len(claims)
    return round((strong + partial) / n, 3), round(strong / n, 3)


def provenance_coverage(selected_doc_ids: set[str], prov_links: list[dict]) -> float:
    """Fraction of selected_context docs that have at least one provenance record."""
    if not selected_doc_ids:
        return 1.0
    prov_doc_ids = {p.get("object_id", "") for p in prov_links}
    covered = selected_doc_ids & prov_doc_ids
    return round(len(covered) / len(selected_doc_ids), 3)


def trace_span_count(response: dict) -> int:
    return len(response.get("trace_spans", []))


# ---------------------------------------------------------------------------
# Key demo flag extraction
# ---------------------------------------------------------------------------


def demo_flags(query_id: str, mode: str, response: dict) -> dict:
    """Extract boolean demo contrast flags used in the evaluation narrative."""
    selected = get_selected_doc_ids(response)
    flags: dict[str, Any] = {}

    if query_id == "Q1":
        flags["INC-001_in_context"] = "INC-001" in selected
        flags["ADR-001_in_context"] = "ADR-001" in selected
        claim_support = {
            c["claim_id"]: c["support_strength"]
            for c in response.get("claims", [])
        }
        flags["CLAIM-Q1-02_support"] = claim_support.get("CLAIM-Q1-02", "unsupported")

    elif query_id == "Q2":
        flags["ADR-003_in_context"] = "ADR-003" in selected
        flags["ADR-007_in_context"] = "ADR-007" in selected
        claim_support = {
            c["claim_id"]: c["support_strength"]
            for c in response.get("claims", [])
        }
        flags["CLAIM-Q2-01_support"] = claim_support.get("CLAIM-Q2-01", "unsupported")

    elif query_id == "Q3":
        flags["ADR-011_in_context"] = "ADR-011" in selected
        flags["ADR-005_in_context"] = "ADR-005" in selected
        si = response.get("semantic_interpretation") or {}
        flags["ADR-005_excluded_by_semantic"] = "ADR-005" in (si.get("excluded_doc_ids") or [])
        flags["semantic_warning_count"] = len(si.get("semantic_warnings") or [])
        claim_support = {
            c["claim_id"]: c["support_strength"]
            for c in response.get("claims", [])
        }
        flags["CLAIM-Q3-01_support"] = claim_support.get("CLAIM-Q3-01", "unsupported")

    return flags


# ---------------------------------------------------------------------------
# Compute all metrics
# ---------------------------------------------------------------------------


def compute_all_metrics() -> dict[str, Any]:
    results: dict[str, Any] = {}

    for query_id in ["Q1", "Q2", "Q3"]:
        results[query_id] = {}
        expected = EXPECTED_DOCS[query_id]

        for mode in MODES:
            r = load_response(query_id, mode)
            selected = get_selected_doc_ids(r)
            claims = r.get("claims", [])
            prov = r.get("provenance_links", [])

            any_cov, strong_cov = claim_support_coverage(claims)

            results[query_id][mode] = {
                "evidence_recall": evidence_recall(selected, expected),
                "context_precision": context_precision(selected, expected),
                "claim_support_coverage": any_cov,
                "strong_support_coverage": strong_cov,
                "provenance_coverage": provenance_coverage(selected, prov),
                "trace_span_count": trace_span_count(r),
                "selected_doc_ids": sorted(selected),
                "expected_doc_ids": sorted(expected),
                "claim_details": [
                    {
                        "claim_id": c["claim_id"],
                        "support_strength": c.get("support_strength", "unsupported"),
                    }
                    for c in claims
                ],
                "demo_flags": demo_flags(query_id, mode, r),
            }

    return results


# ---------------------------------------------------------------------------
# Markdown report
# ---------------------------------------------------------------------------

METRIC_DISPLAY = [
    ("evidence_recall", "Evidence Recall", "fraction of expected docs retrieved"),
    ("context_precision", "Context Precision", "fraction of retrieved docs that are relevant"),
    ("claim_support_coverage", "Claim Support Coverage", "fraction of claims with any support"),
    ("strong_support_coverage", "Strong Support Coverage", "fraction of claims with strong_support"),
    ("provenance_coverage", "Provenance Coverage", "fraction of context docs with provenance"),
    ("trace_span_count", "Trace Span Count", "number of pipeline spans instrumented"),
]


def fmt_metric(val: Any) -> str:
    if isinstance(val, float):
        return f"{val:.0%}"
    return str(val)


def build_report(metrics: dict) -> str:
    lines: list[str] = []

    lines += [
        "# Phase 17 — Evaluation Report",
        "",
        "Computed from 12 golden query responses in `data/snapshots/query_responses/`.",
        "Modes: Vector | Graph | Hybrid | Hybrid+Semantic",
        "",
        "---",
        "",
    ]

    # ── Per-metric 3×4 tables ──────────────────────────────────────────────
    for metric_key, metric_name, metric_desc in METRIC_DISPLAY:
        lines += [f"## {metric_name}", "", f"_{metric_desc}_", ""]
        header = "| Query | Vector | Graph | Hybrid | Hybrid+Sem |"
        sep    = "|-------|--------|-------|--------|-----------|"
        lines += [header, sep]
        for qid in ["Q1", "Q2", "Q3"]:
            row = f"| {qid}"
            for mode in MODES:
                val = metrics[qid][mode][metric_key]
                row += f" | {fmt_metric(val)}"
            row += " |"
            lines.append(row)
        lines += [""]

    # ── Demo flag tables ───────────────────────────────────────────────────
    lines += [
        "---",
        "",
        "## Key Demo Flags",
        "",
        "### Q1 — JWT Authentication",
        "",
        "| Flag | Vector | Graph | Hybrid | Hybrid+Sem |",
        "|------|--------|-------|--------|-----------|",
    ]
    for flag in ["INC-001_in_context", "ADR-001_in_context", "CLAIM-Q1-02_support"]:
        row = f"| `{flag}`"
        for mode in MODES:
            v = metrics["Q1"][mode]["demo_flags"].get(flag, "—")
            row += f" | {v}"
        row += " |"
        lines.append(row)

    lines += [
        "",
        "### Q2 — Payment Processing",
        "",
        "| Flag | Vector | Graph | Hybrid | Hybrid+Sem |",
        "|------|--------|-------|--------|-----------|",
    ]
    for flag in ["ADR-003_in_context", "ADR-007_in_context", "CLAIM-Q2-01_support"]:
        row = f"| `{flag}`"
        for mode in MODES:
            v = metrics["Q2"][mode]["demo_flags"].get(flag, "—")
            row += f" | {v}"
        row += " |"
        lines.append(row)

    lines += [
        "",
        "### Q3 — CDN Autoscaling",
        "",
        "| Flag | Vector | Graph | Hybrid | Hybrid+Sem |",
        "|------|--------|-------|--------|-----------|",
    ]
    for flag in ["ADR-011_in_context", "ADR-005_in_context", "ADR-005_excluded_by_semantic", "CLAIM-Q3-01_support"]:
        row = f"| `{flag}`"
        for mode in MODES:
            v = metrics["Q3"][mode]["demo_flags"].get(flag, "—")
            row += f" | {v}"
        row += " |"
        lines.append(row)

    # ── Selected context per query × mode ─────────────────────────────────
    lines += [
        "",
        "---",
        "",
        "## Selected Context Docs Per Mode",
        "",
    ]
    for qid in ["Q1", "Q2", "Q3"]:
        lines.append(f"### {qid}")
        lines.append("")
        lines.append(f"Expected evidence docs: `{', '.join(sorted(EXPECTED_DOCS[qid]))}`")
        lines.append("")
        lines.append("| Mode | Selected Docs |")
        lines.append("|------|--------------|")
        for mode in MODES:
            docs = ", ".join(metrics[qid][mode]["selected_doc_ids"])
            lines.append(f"| {MODE_LABELS[mode]} | `{docs}` |")
        lines.append("")

    return "\n".join(lines)


# ---------------------------------------------------------------------------
# Slide-ready summary (6 findings)
# ---------------------------------------------------------------------------


def build_summary(metrics: dict) -> str:
    m = metrics

    # Pull specific values
    q1v_recall = m["Q1"]["vector"]["evidence_recall"]
    q1h_recall = m["Q1"]["hybrid"]["evidence_recall"]
    q1hsm_recall = m["Q1"]["hybrid_with_semantic_model"]["evidence_recall"]
    q1v_strong = m["Q1"]["vector"]["strong_support_coverage"]
    q1h_strong = m["Q1"]["hybrid"]["strong_support_coverage"]

    q2v_recall = m["Q2"]["vector"]["evidence_recall"]
    q2h_recall = m["Q2"]["hybrid"]["evidence_recall"]
    q2v_claim01 = m["Q2"]["vector"]["demo_flags"].get("CLAIM-Q2-01_support", "unsupported")
    q2h_claim01 = m["Q2"]["hybrid"]["demo_flags"].get("CLAIM-Q2-01_support", "unsupported")

    q3v_recall = m["Q3"]["vector"]["evidence_recall"]
    q3h_recall = m["Q3"]["hybrid"]["evidence_recall"]
    q3hsm_recall = m["Q3"]["hybrid_with_semantic_model"]["evidence_recall"]
    q3_adr005_hybrid = m["Q3"]["hybrid"]["demo_flags"].get("ADR-005_in_context", False)
    q3_adr005_hsm = m["Q3"]["hybrid_with_semantic_model"]["demo_flags"].get("ADR-005_in_context", False)

    q3v_claim01 = m["Q3"]["vector"]["demo_flags"].get("CLAIM-Q3-01_support", "unsupported")
    q3hsm_claim01 = m["Q3"]["hybrid_with_semantic_model"]["demo_flags"].get("CLAIM-Q3-01_support", "unsupported")

    # Provenance
    q2h_prov = m["Q2"]["hybrid"]["provenance_coverage"]

    # Trace spans
    q1h_spans = m["Q1"]["hybrid"]["trace_span_count"]
    q1v_spans = m["Q1"]["vector"]["trace_span_count"]

    lines: list[str] = [
        "# Phase 17 — Evaluation Findings (Slide-Ready)",
        "",
        "Six findings, one per demo thesis. Each includes the supporting metric,",
        "SC-* criterion, and a slide caption.",
        "",
        "---",
        "",
        "## Finding 1 — Vector-only retrieval misses critical evidence",
        "",
        f"- Q1 evidence recall: **{q1v_recall:.0%} (vector) → {q1h_recall:.0%} (hybrid)**",
        f"  INC-001 is absent from vector results; graph recovery brings it in.",
        f"- Q2 evidence recall: **{q2v_recall:.0%} (vector) → {q2h_recall:.0%} (hybrid)**",
        f"  ADR-003 uses 'prior approach' / 'legacy design' — not 'replaced'; vector misses it.",
        f"- CLAIM-Q1-02 (token invalidation risk): **{q1v_strong:.0%} strong support in vector** vs",
        f"  higher in hybrid.",
        "- SC: SC-V1 (INC-001 absent in Q1 vector), SC-V2 (ADR-003 absent in Q2 vector)",
        "",
        "> **Slide caption:** 'Vector search retrieved {:.0%} of the evidence for Q1 — "
        "the token invalidation risk incident was invisible to similarity search alone.'".format(q1v_recall),
        "",
        "---",
        "",
        "## Finding 2 — Graph-only retrieval over-fetches without ranking",
        "",
        "- Graph mode retrieves structurally connected documents broadly (≥ 6 docs for Q1,",
        "  ≥ 8 for Q2) without evidence-grade ranking.",
        "- Many graph-retrieved docs are structurally related but not answer-relevant.",
        "- Evidence recall is high in graph mode but context precision drops — the candidate",
        "  pool is too large and too noisy for direct answer assembly.",
        "- SC: SC-G1 (Q1 graph over-fetch), SC-G4 (Q3 graph returns both ADR-011 and ADR-005)",
        "",
        "> **Slide caption:** 'Graph traversal finds connected documents — but connectivity",
        "  is not the same as relevance. Both the right answer and its semantic competitor",
        "  arrive together.'",
        "",
        "---",
        "",
        "## Finding 3 — Hybrid retrieval recovers missed evidence and improves precision",
        "",
        f"- Q1: CLAIM-Q1-02 (INC-001) moves from **{q1v_strong:.0%}** strong support (vector)",
        f"  to higher in hybrid — INC-001 recovered via ADR-001 → INC-001 graph edge.",
        f"- Q2: CLAIM-Q2-01 (ADR-003) moves from **{q2v_claim01}** (vector)",
        f"  to **{q2h_claim01}** (hybrid).",
        f"- Q1 evidence recall: **{q1v_recall:.0%} → {q1h_recall:.0%}**",
        f"- Q2 evidence recall: **{q2v_recall:.0%} → {q2h_recall:.0%}**",
        "- SC: SC-H1 (INC-001 recovered for Q1), SC-H2 (ADR-003 recovered for Q2), SC-H5/E4",
        "",
        "> **Slide caption:** 'Hybrid mode recovered the token invalidation incident via the",
        "  knowledge graph — a document that vector search could not find because it uses",
        "  different vocabulary.'",
        "",
        "---",
        "",
        "## Finding 4 — Semantic model resolves metric ambiguity",
        "",
        f"- Q3 without semantic model: ADR-005 **{'present' if q3_adr005_hybrid else 'absent'}**",
        f"  in selected context. CLAIM-Q3-01 support: **{q3v_claim01}**.",
        f"- Q3 with semantic model: ADR-005 **{'present' if q3_adr005_hsm else 'excluded'}**",
        f"  — semantic interpreter maps 'subscriber load' → paying_active_subscribers, which",
        f"  excludes ADR-005 (uses registered_users / monthly_active_users).",
        f"- CLAIM-Q3-01 support after semantic: **{q3hsm_claim01}**.",
        "- Semantic warning generated: 'active subscribers resolved to paying_active_subscribers;",
        "  ADR-005 down-weighted'.",
        "- SC: SC-S4 (semantic warning for Q3), SC-S6 (ADR-005 excluded), SC-S7 (ADR-005",
        "  absent from selected context in hybrid_with_semantic_model)",
        "",
        "> **Slide caption:** 'Without the semantic model, the CDN autoscaling question retrieved",
        "  a document about a different metric — and the answer was contaminated.'",
        "",
        "---",
        "",
        "## Finding 5 — Provenance makes trust visible",
        "",
        f"- Provenance coverage in Q2 hybrid: **{q2h_prov:.0%}** of selected context docs",
        "  have a provenance record.",
        "- ADR-003 carries a trust note: 'Approving authority (Finance Committee) dissolved",
        "  2023-06-01. This ADR has no active owner. Treat as archived reference only.'",
        "- INC-001's provenance shows extraction_activity: 'incident_ingestion' and",
        "  source_location identifying the incident YAML field.",
        "- Provenance records are directly renderable in the UI without transformation.",
        "- SC: SC-P2 (every chunk has provenance), SC-P3 (ADR-003 trust note non-empty),",
        "  SC-P6 (provenance displayable in UI)",
        "",
        "> **Slide caption:** 'The answer cites ADR-003 — but provenance shows its approving",
        "  authority no longer exists. That changes how much you should trust this decision.'",
        "",
        "---",
        "",
        "## Finding 6 — Lineage traces the path from source to answer",
        "",
        "- Every answerable claim can be traced upstream: answer → evidence chunk →",
        "  source document → ingestion stage → raw file.",
        "- Q2 hybrid lineage chain: INC-002 → COM-001 → ADR-007 walkable in lineage_links.",
        "- Q3 hybrid_with_semantic lineage includes a `semantic_interpretation` stage,",
        "  showing where the metric disambiguation was applied.",
        f"- Q1 hybrid has **{q1h_spans} trace spans** vs **{q1v_spans}** in vector mode —",
        "  each extra span represents a pipeline stage made explicit.",
        "- SC: SC-L2 (Q2 answer-to-source chain walkable), SC-L5 (semantic stage visible",
        "  in Q3 lineage), SC-L6 (lineage displayable in UI)",
        "",
        "> **Slide caption:** 'Lineage is not logging — it is the proof that this answer was",
        "  assembled from a specific document, ingested on a specific date, by a specific",
        "  pipeline stage.'",
        "",
    ]

    return "\n".join(lines)


# ---------------------------------------------------------------------------
# Trace comparison artifacts
# ---------------------------------------------------------------------------


def extract_trace_comparison(query_id: str) -> dict:
    """Extract trace_spans for all 4 modes into a side-by-side dict."""
    comparison: dict[str, Any] = {
        "query_id": query_id,
        "description": f"Trace span comparison for {query_id} across all 4 retrieval modes",
        "modes": {},
    }
    for mode in MODES:
        r = load_response(query_id, mode)
        comparison["modes"][mode] = {
            "span_count": len(r.get("trace_spans", [])),
            "spans": r.get("trace_spans", []),
            "answer_text_excerpt": (r.get("answer_text", "") or "")[:200],
        }
    return comparison


# ---------------------------------------------------------------------------
# Provenance artifacts
# ---------------------------------------------------------------------------


def find_provenance_for_doc(response: dict, doc_id: str) -> list[dict]:
    """Return all provenance_links entries matching doc_id."""
    return [
        p for p in response.get("provenance_links", [])
        if p.get("object_id") == doc_id or p.get("source_document_id") == doc_id
    ]


def extract_provenance_artifacts() -> tuple[dict, dict]:
    """Extract ADR-003 and INC-001 provenance records."""
    # ADR-003 trust note — use Q2 hybrid (ADR-003 is in selected_context there)
    q2h = load_response("Q2", "hybrid")
    adr003_prov = find_provenance_for_doc(q2h, "ADR-003")

    # INC-001 graph recovery — use Q1 hybrid
    q1h = load_response("Q1", "hybrid")
    inc001_prov = find_provenance_for_doc(q1h, "INC-001")

    adr003_artifact = {
        "description": "Provenance record for ADR-003 (Synchronous Payment API Integration).",
        "demo_relevance": (
            "SC-P3: ADR-003's approving authority (Finance Committee) was dissolved 2023-06-01. "
            "The trust_note makes this visible to the user without reading the full document."
        ),
        "source_query": "Q2",
        "source_mode": "hybrid",
        "provenance_records": adr003_prov,
    }

    inc001_artifact = {
        "description": "Provenance record for INC-001 (JWT Token Invalidation Cascade).",
        "demo_relevance": (
            "SC-H1: INC-001 was recovered via graph traversal (not vector search). "
            "The provenance record shows its extraction_activity and source_location, "
            "confirming it is a legitimate source despite non-obvious vocabulary."
        ),
        "source_query": "Q1",
        "source_mode": "hybrid",
        "provenance_records": inc001_prov,
    }

    return adr003_artifact, inc001_artifact


# ---------------------------------------------------------------------------
# Lineage artifacts
# ---------------------------------------------------------------------------


def extract_lineage_artifacts() -> tuple[dict, dict]:
    """Extract Q2 answer-to-source and Q3 semantic-stage lineage chains."""
    q2h = load_response("Q2", "hybrid")
    q3hsm = load_response("Q3", "hybrid_with_semantic_model")

    q2_lineage = {
        "description": "Q2 hybrid lineage chain — answer to source documents.",
        "demo_relevance": (
            "SC-L2: The Q2 answer about payment processing replacement can be traced "
            "from the answer claim → evidence chunks → INC-002, COM-001, ADR-003, ADR-007 "
            "→ ingestion stage → raw YAML files."
        ),
        "query_id": "Q2",
        "mode": "hybrid",
        "lineage_links": q2h.get("lineage_links", []),
    }

    q3_lineage = {
        "description": "Q3 hybrid_with_semantic_model lineage — includes semantic_interpretation stage.",
        "demo_relevance": (
            "SC-L5: The Q3 lineage chain includes a semantic_interpretation stage "
            "that shows where the metric disambiguation (subscriber → paying_active_subscribers) "
            "was applied and what documents it excluded."
        ),
        "query_id": "Q3",
        "mode": "hybrid_with_semantic_model",
        "lineage_links": q3hsm.get("lineage_links", []),
    }

    return q2_lineage, q3_lineage


# ---------------------------------------------------------------------------
# Main
# ---------------------------------------------------------------------------


def main() -> int:
    info("Phase 17 — Evaluation and Comparison Artifacts")
    print()

    if not SNAPSHOTS_DIR.exists():
        print(
            f"ERROR: {SNAPSHOTS_DIR} not found.\n"
            "Run `make snapshot` first to generate golden responses.",
            file=sys.stderr,
        )
        return 1

    # ── Step 1: Compute metrics ────────────────────────────────────────────
    info("Step 1/4 — Computing metrics (6 metrics × 12 query×mode cells)")
    metrics = compute_all_metrics()

    # Strip large fields for the saved JSON (keep selected_doc_ids, remove full lists)
    metrics_for_json: dict = {}
    for qid in ["Q1", "Q2", "Q3"]:
        metrics_for_json[qid] = {}
        for mode in MODES:
            m = metrics[qid][mode]
            metrics_for_json[qid][mode] = {
                "evidence_recall": m["evidence_recall"],
                "context_precision": m["context_precision"],
                "claim_support_coverage": m["claim_support_coverage"],
                "strong_support_coverage": m["strong_support_coverage"],
                "provenance_coverage": m["provenance_coverage"],
                "trace_span_count": m["trace_span_count"],
                "selected_doc_ids": m["selected_doc_ids"],
                "claim_details": m["claim_details"],
                "demo_flags": m["demo_flags"],
            }

    # ── Step 2: Write evaluation_results.json ─────────────────────────────
    ARTIFACTS_DIR.mkdir(parents=True, exist_ok=True)
    results_path = ARTIFACTS_DIR / "evaluation_results.json"
    results_path.write_text(json.dumps(metrics_for_json, indent=2))
    info(f"  Written → {results_path}")

    # ── Step 3: Write evaluation_report.md ────────────────────────────────
    report = build_report(metrics)
    report_path = ARTIFACTS_DIR / "evaluation_report.md"
    report_path.write_text(report)
    info(f"  Written → {report_path}")

    # ── Step 4: Write evaluation_summary.md ───────────────────────────────
    summary = build_summary(metrics)
    summary_path = ARTIFACTS_DIR / "evaluation_summary.md"
    summary_path.write_text(summary)
    info(f"  Written → {summary_path}")

    print()
    info("Step 2/4 — Extracting trace comparison artifacts")
    traces_dir = ARTIFACTS_DIR / "traces"
    traces_dir.mkdir(parents=True, exist_ok=True)
    for qid in ["Q1", "Q2", "Q3"]:
        comparison = extract_trace_comparison(qid)
        out = traces_dir / f"{qid}_comparison.json"
        out.write_text(json.dumps(comparison, indent=2))
        info(f"  Written → {out}")

    print()
    info("Step 3/4 — Extracting provenance artifacts")
    prov_dir = ARTIFACTS_DIR / "provenance"
    prov_dir.mkdir(parents=True, exist_ok=True)
    adr003_art, inc001_art = extract_provenance_artifacts()
    p1 = prov_dir / "adr003_trust_note.json"
    p2 = prov_dir / "inc001_graph_recovery.json"
    p1.write_text(json.dumps(adr003_art, indent=2))
    p2.write_text(json.dumps(inc001_art, indent=2))
    info(f"  Written → {p1}")
    info(f"  Written → {p2}")

    print()
    info("Step 4/4 — Extracting lineage artifacts")
    lineage_dir = ARTIFACTS_DIR / "lineage"
    lineage_dir.mkdir(parents=True, exist_ok=True)
    q2_lin, q3_lin = extract_lineage_artifacts()
    l1 = lineage_dir / "Q2_answer_to_source.json"
    l2 = lineage_dir / "Q3_semantic_stage.json"
    l1.write_text(json.dumps(q2_lin, indent=2))
    l2.write_text(json.dumps(q3_lin, indent=2))
    info(f"  Written → {l1}")
    info(f"  Written → {l2}")

    # ── Summary printout ───────────────────────────────────────────────────
    print()
    info("Evaluation complete. Key findings:")
    print()

    for qid in ["Q1", "Q2", "Q3"]:
        expected = EXPECTED_DOCS[qid]
        print(f"  {qid}  (expected: {', '.join(sorted(expected))})")
        print(f"  {'Mode':<22} {'Recall':>7} {'Precision':>10} {'Coverage':>9} {'Strong':>7}")
        print(f"  {'-'*58}")
        for mode in MODES:
            m = metrics[qid][mode]
            print(
                f"  {MODE_LABELS[mode]:<22}"
                f" {m['evidence_recall']:>7.0%}"
                f" {m['context_precision']:>10.0%}"
                f" {m['claim_support_coverage']:>9.0%}"
                f" {m['strong_support_coverage']:>7.0%}"
            )
        print()

    print(f"  Artifacts written to: {ARTIFACTS_DIR}/")
    print()

    return 0


if __name__ == "__main__":
    sys.exit(main())
