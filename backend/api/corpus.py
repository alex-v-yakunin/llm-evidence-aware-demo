"""Corpus visualization API endpoints.

GET /corpus/umap
    Returns pre-computed UMAP 2D coordinates for all corpus documents plus
    the three demo query projections.  Responds 503 if the file has not been
    built yet (run ``make run-visualization`` first).

GET /corpus/graph
    Constructs and returns Cytoscape.js-compatible ``nodes`` and ``edges``
    from the ``relations`` PostgreSQL table + ``visualization_labels.json``.

GET /corpus/graph-layout
    Returns pre-computed stable node positions for Cytoscape ``preset`` layout.
    Responds 503 if the file has not been built yet
    (run ``make run-graph-layout`` first).  The frontend falls back to a live
    ``cose`` layout when this endpoint returns 503.

GET /corpus/documents
    Returns normalized metadata for all 33 YAML source documents across all
    five document types (adr, system, incident, policy, committee).
"""

from __future__ import annotations

import json
from typing import Any

import yaml
from fastapi import APIRouter
from fastapi.responses import JSONResponse

from storage.paths import (
    DATASET_RAW_DIR,
    GRAPH_LAYOUT_PATH,
    UMAP_COORDS_PATH,
    VISUALIZATION_LABELS_PATH,
)

router = APIRouter(prefix="/corpus", tags=["corpus"])


@router.get("/umap")
def get_umap() -> JSONResponse:
    """Return UMAP projection data.

    Returns:
        200 with ``{points: [...], query_projections: [...]}``
        503 with ``{"status": "not_built"}`` if ``umap_coords.json`` is missing.
    """
    if not UMAP_COORDS_PATH.exists():
        return JSONResponse(
            status_code=503,
            content={"status": "not_built", "detail": "Run `make run-visualization` first."},
        )
    data = json.loads(UMAP_COORDS_PATH.read_text())
    return JSONResponse(content=data)


@router.get("/graph")
def get_graph() -> JSONResponse:
    """Return Cytoscape.js-compatible node/edge lists from PostgreSQL.

    Nodes are derived from the union of all source_id and target_id values in
    the ``relations`` table, enriched with ``visualization_labels.json`` metadata.

    Returns:
        200 with ``{"nodes": [...], "edges": [...]}``
    """
    from db.connection import get_conn

    with get_conn() as conn:
        rows = conn.execute(
            "SELECT relation_id, source_id, relation_type, target_id FROM relations"
        ).fetchall()

    viz_labels: dict[str, dict] = {}
    if VISUALIZATION_LABELS_PATH.exists():
        viz_labels = json.loads(VISUALIZATION_LABELS_PATH.read_text())

    doc_id_set: set[str] = set()
    for _, src, _, tgt in rows:
        doc_id_set.add(src)
        doc_id_set.add(tgt)

    nodes: list[dict] = []
    for did in sorted(doc_id_set):
        meta = viz_labels.get(did, {})
        nodes.append(
            {
                "id": did,
                "label": meta.get("visual_label", did),
                "source_color_group": meta.get("source_color_group", "unknown"),
                "demo_role": meta.get("demo_role", "neutral"),
            }
        )

    edges: list[dict] = []
    for i, (rid, src, rtype, tgt) in enumerate(rows):
        edges.append(
            {
                "id": f"e{i}",
                "source": src,
                "target": tgt,
                "relation_type": rtype,
            }
        )

    return JSONResponse(content={"nodes": nodes, "edges": edges})


@router.get("/graph-layout")
def get_graph_layout() -> JSONResponse:
    """Return pre-computed graph node positions for Cytoscape preset layout.

    Returns:
        200 with ``{"seed": int, "scale": int, "node_count": int, "nodes": [...]}``
        503 with ``{"status": "not_built"}`` if ``graph_layout.json`` is missing.
    """
    if not GRAPH_LAYOUT_PATH.exists():
        return JSONResponse(
            status_code=503,
            content={
                "status": "not_built",
                "detail": "Run `make run-graph-layout` first.",
            },
        )
    data = json.loads(GRAPH_LAYOUT_PATH.read_text())
    return JSONResponse(content=data)


# ── Document catalog ──────────────────────────────────────────────────────────

_SUBDIR_TO_TYPE: dict[str, str] = {
    "adrs": "adr",
    "systems": "system",
    "incidents": "incident",
    "policies": "policy",
    "committee": "committee",
}


def _truncate(text: str, max_chars: int = 220) -> str:
    text = text.strip()
    if len(text) <= max_chars:
        return text
    return text[:max_chars].rsplit(" ", 1)[0] + "…"


def _normalize_doc(raw: dict[str, Any], subdir: str) -> dict[str, Any]:
    doc_type = _SUBDIR_TO_TYPE.get(subdir, subdir)

    if doc_type == "adr":
        doc_id = raw.get("adr_id", "")
        title = raw.get("title", doc_id)
        summary = _truncate(raw.get("context", raw.get("decision", "")))
        related: list[str] = list(raw.get("related_risks") or []) + list(
            raw.get("supersedes") and [raw["supersedes"]] or []
        )
        return {
            "doc_id": doc_id,
            "doc_type": doc_type,
            "title": title,
            "summary": summary,
            "date": str(raw.get("date", "")),
            "status": raw.get("status", ""),
            "affected_systems": list(raw.get("affected_systems") or []),
            "related": related,
        }

    if doc_type == "system":
        doc_id = raw.get("system_id", "")
        name = raw.get("name", doc_id)
        summary = _truncate(raw.get("role", raw.get("sla_or_operational_note", "")))
        return {
            "doc_id": doc_id,
            "doc_type": doc_type,
            "title": name,
            "summary": summary,
            "domain": raw.get("domain", ""),
            "owner": raw.get("owner", ""),
            "affected_systems": list(raw.get("dependencies") or []),
            "related": [],
        }

    if doc_type == "incident":
        doc_id = raw.get("incident_id", "")
        summary_text = raw.get("summary", "")
        title = _truncate(summary_text, 80)
        return {
            "doc_id": doc_id,
            "doc_type": doc_type,
            "title": title,
            "summary": _truncate(summary_text),
            "affected_systems": list(raw.get("impacted_systems") or []),
            "related": list(raw.get("related_decisions") or []),
        }

    if doc_type == "policy":
        doc_id = raw.get("policy_id", "")
        title = raw.get("title", doc_id)
        summary = _truncate(raw.get("rule", raw.get("scope", "")))
        return {
            "doc_id": doc_id,
            "doc_type": doc_type,
            "title": title,
            "summary": summary,
            "affected_systems": list(raw.get("affected_systems") or []),
            "related": list(raw.get("related_decisions") or []),
        }

    # committee
    doc_id = raw.get("event_id", "")
    title = raw.get("meeting_or_change_title", doc_id)
    summary = _truncate(raw.get("decision_summary", ""))
    related_com: list[str] = list(raw.get("impacted_objects") or [])
    return {
        "doc_id": doc_id,
        "doc_type": doc_type,
        "title": title,
        "summary": summary,
        "affected_systems": [],
        "related": related_com,
    }


@router.get("/documents")
def get_documents() -> JSONResponse:
    """Return normalized metadata for all corpus source documents.

    Reads YAML files from ``dataset/raw/`` and normalises each type to a
    common shape: ``doc_id``, ``doc_type``, ``title``, ``summary``, and
    optional fields (``date``, ``status``, ``domain``, ``owner``,
    ``affected_systems``, ``related``).

    Returns:
        200 with a JSON array of document objects sorted by doc_id.
    """
    docs: list[dict[str, Any]] = []

    for subdir_name in ("adrs", "systems", "incidents", "policies", "committee"):
        subdir = DATASET_RAW_DIR / subdir_name
        if not subdir.exists():
            continue
        for yaml_file in sorted(subdir.glob("*.yaml")):
            raw = yaml.safe_load(yaml_file.read_text())
            docs.append(_normalize_doc(raw, subdir_name))

    docs.sort(key=lambda d: d["doc_id"])
    return JSONResponse(content=docs)
