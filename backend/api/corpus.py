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
"""

from __future__ import annotations

import json

from fastapi import APIRouter
from fastapi.responses import JSONResponse

from storage.paths import (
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
