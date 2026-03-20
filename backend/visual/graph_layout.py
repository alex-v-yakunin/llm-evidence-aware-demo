"""Precompute stable graph layout positions for the Cytoscape.js frontend.

Produces ``data/visual/graph_layout.json`` containing fixed (x, y) pixel
positions for every graph node, derived from a seeded networkx spring layout.

The frontend ``GraphView`` component reads this file via
``GET /api/corpus/graph-layout`` and initialises Cytoscape with
``layout: { name: 'preset' }`` so the graph does not re-layout on every
render or browser reload.

Run via::

    make run-graph-layout
    # or directly:
    cd backend && uv run python -m visual.graph_layout
"""

from __future__ import annotations

import json
import math
import sys
from typing import Any

import networkx as nx

from config.demo_config import GRAPH_LAYOUT_SEED
from storage.paths import DATA_VISUAL_DIR, GRAPH_LAYOUT_PATH

# Pixel scale — Cytoscape canvas is typically 800–1200 px wide; positions in
# this range give comfortable spacing without manual zoom required.
_LAYOUT_SCALE: int = 500

# Spring-layout repulsion factor — higher → nodes spread further apart.
_SPRING_K: float = 2.0

_DOC_TYPE_MAP: dict[str, str] = {
    "ADR": "adr",
    "SYS": "system",
    "INC": "incident",
    "POL": "policy",
    "COM": "committee",
}


def _derive_doc_type(node_id: str) -> str:
    prefix = node_id.split("-")[0].upper()
    return _DOC_TYPE_MAP.get(prefix, "unknown")


def build_graph_layout(seed: int = GRAPH_LAYOUT_SEED) -> dict[str, Any]:
    """Compute and persist graph layout positions.

    Args:
        seed: Random seed for ``nx.spring_layout``. Default is the frozen
              demo seed from ``config.demo_config``.

    Returns:
        Dict with a ``nodes`` list; each entry has ``node_id``, ``x``, ``y``,
        and ``doc_type`` fields suitable for Cytoscape ``preset`` layout.
    """
    from db.connection import get_conn

    with get_conn() as conn:
        rows = conn.execute(
            "SELECT source_id, target_id FROM relations"
        ).fetchall()

    g = nx.DiGraph()
    for src, tgt in rows:
        g.add_edge(src, tgt)

    # Use an undirected view so spring layout treats edges symmetrically
    ug = g.to_undirected()

    # spring_layout returns {node: array([x, y])} with values in [-1, 1]
    # scale= maps that to [-scale, +scale] pixels
    pos: dict[str, Any] = nx.spring_layout(
        ug,
        k=_SPRING_K,
        seed=seed,
        scale=_LAYOUT_SCALE,
    )

    nodes: list[dict] = []
    for node_id, coords in sorted(pos.items()):
        x_val = float(coords[0])
        y_val = float(coords[1])
        nodes.append(
            {
                "node_id": node_id,
                "x": x_val if math.isfinite(x_val) else 0.0,
                "y": y_val if math.isfinite(y_val) else 0.0,
                "doc_type": _derive_doc_type(node_id),
            }
        )

    result: dict[str, Any] = {
        "seed": seed,
        "scale": _LAYOUT_SCALE,
        "node_count": len(nodes),
        "nodes": nodes,
    }

    DATA_VISUAL_DIR.mkdir(parents=True, exist_ok=True)
    GRAPH_LAYOUT_PATH.write_text(json.dumps(result, indent=2))

    return result


def main() -> None:
    print("==> Building graph layout …")
    result = build_graph_layout()
    print(f"    {result['node_count']} nodes  (seed={result['seed']}, scale={result['scale']})")
    print(f"    Saved → {GRAPH_LAYOUT_PATH}")


if __name__ == "__main__":
    sys.exit(main())
