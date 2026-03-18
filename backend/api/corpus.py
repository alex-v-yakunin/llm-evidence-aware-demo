"""Corpus visualization API endpoints.

GET /corpus/umap
    Returns pre-computed UMAP 2D coordinates for all corpus documents plus
    the three demo query projections.  Responds 503 if the file has not been
    built yet (run ``make run-visualization`` first).

GET /corpus/graph
    Constructs and returns Cytoscape.js-compatible ``nodes`` and ``edges``
    from ``relations.json`` + ``visualization_labels.json``.
"""

from __future__ import annotations

import json

from fastapi import APIRouter
from fastapi.responses import JSONResponse

from storage.paths import RELATIONS_PATH, UMAP_COORDS_PATH, VISUALIZATION_LABELS_PATH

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
    """Return Cytoscape.js-compatible node/edge lists.

    Nodes are derived from the union of all source and target IDs in
    ``relations.json``, enriched with ``visualization_labels.json`` metadata.
    Edges carry ``relation_type`` for label display.

    Returns:
        200 with ``{"nodes": [...], "edges": [...]}``
    """
    relations: list[dict] = json.loads(RELATIONS_PATH.read_text())
    viz_labels: dict[str, dict] = json.loads(VISUALIZATION_LABELS_PATH.read_text())

    # Collect unique doc_ids from edges
    doc_id_set: set[str] = set()
    for rel in relations:
        src = rel.get("source_id") or rel.get("source", "")
        tgt = rel.get("target_id") or rel.get("target", "")
        if src:
            doc_id_set.add(src)
        if tgt:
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
    for i, rel in enumerate(relations):
        src = rel.get("source_id") or rel.get("source", "")
        tgt = rel.get("target_id") or rel.get("target", "")
        rtype = rel.get("relation_type", "")
        if src and tgt:
            edges.append(
                {
                    "id": f"e{i}",
                    "source": src,
                    "target": tgt,
                    "relation_type": rtype,
                }
            )

    return JSONResponse(content={"nodes": nodes, "edges": edges})
