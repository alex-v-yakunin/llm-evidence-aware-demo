"""UMAP corpus projection builder.

Produces ``data/visual/umap_coords.json`` with 33 document-level 2D points
and 3 demo-query projections suitable for a Plotly.js scatter plot.

Pipeline:
  1. Load ``vector_index.npz`` (75 x 384 float32 chunk embeddings).
  2. Load ``chunks.json`` → chunk_id → doc_id map.
  3. Average per-doc chunk embeddings → 33 x 384 document vectors.
  4. Fit ``umap.UMAP(n_components=2)`` on the 33 document vectors.
  5. Encode the 3 demo queries with ``all-MiniLM-L6-v2`` and project them
     through the fitted UMAP model.
  6. Join with ``visualization_labels.json`` for display metadata.
  7. Derive ``doc_type`` from doc_id prefix.
  8. Write the result to ``UMAP_COORDS_PATH`` and return the dict.
"""

from __future__ import annotations

import json
import math
import os
from collections import defaultdict
from typing import Any

import numpy as np

from storage.paths import (
    CHUNKS_PATH,
    DATA_VISUAL_DIR,
    UMAP_COORDS_PATH,
    VECTOR_INDEX_PATH,
    VISUALIZATION_LABELS_PATH,
)

# Canonical demo queries (must match demo_queries.md)
DEMO_QUERIES: dict[str, str] = {
    "Q1": (
        "Which services are affected by the decision to use JWT-based"
        " authentication and what are the operational risks?"
    ),
    "Q2": (
        "Why was the original approach to payment processing replaced and"
        " what was the impact on downstream services?"
    ),
    "Q3": (
        "How does the platform's content delivery infrastructure scale to"
        " handle peak subscriber load?"
    ),
}

_DOC_TYPE_MAP: dict[str, str] = {
    "ADR": "adr",
    "SYS": "system",
    "INC": "incident",
    "POL": "policy",
    "COM": "committee",
}


def _derive_doc_type(doc_id: str) -> str:
    prefix = doc_id.split("-")[0].upper()
    return _DOC_TYPE_MAP.get(prefix, "unknown")


def build_umap_projection(random_seed: int = 42) -> dict[str, Any]:
    """Build the UMAP projection and persist it.

    Args:
        random_seed: UMAP random state for reproducibility.

    Returns:
        Dict with ``points`` (list of doc-level dicts) and
        ``query_projections`` (list of query dicts).
    """
    os.environ.setdefault("HF_HUB_OFFLINE", "1")

    import umap  # type: ignore[import-untyped]
    from sentence_transformers import SentenceTransformer

    # ------------------------------------------------------------------
    # 1. Load chunk embeddings
    # ------------------------------------------------------------------
    archive = np.load(str(VECTOR_INDEX_PATH), allow_pickle=True)
    embeddings: np.ndarray = archive["embeddings"].astype(np.float32)  # (75, 384)
    chunk_ids: list[str] = list(archive["chunk_ids"])

    # ------------------------------------------------------------------
    # 2. Load chunks.json → chunk_id → doc_id mapping
    # ------------------------------------------------------------------
    chunks_raw: list[dict] = json.loads(CHUNKS_PATH.read_text())
    chunk_to_doc: dict[str, str] = {c["chunk_id"]: c["doc_id"] for c in chunks_raw}

    # ------------------------------------------------------------------
    # 3. Average embeddings per doc_id (L2-renormalise)
    # ------------------------------------------------------------------
    doc_vecs: dict[str, list[np.ndarray]] = defaultdict(list)
    for cid, vec in zip(chunk_ids, embeddings, strict=False):
        doc_id = chunk_to_doc.get(cid)
        if doc_id:
            doc_vecs[doc_id].append(vec)

    doc_ids_ordered: list[str] = sorted(doc_vecs)
    doc_matrix = np.array(
        [
            np.mean(doc_vecs[did], axis=0)
            for did in doc_ids_ordered
        ],
        dtype=np.float32,
    )
    # L2-normalise
    norms = np.linalg.norm(doc_matrix, axis=1, keepdims=True)
    norms = np.where(norms == 0, 1.0, norms)
    doc_matrix = doc_matrix / norms  # (33, 384)

    # ------------------------------------------------------------------
    # 4. Fit UMAP on document vectors
    # ------------------------------------------------------------------
    n_neighbors = min(10, len(doc_ids_ordered) - 1)
    reducer = umap.UMAP(
        n_components=2,
        n_neighbors=n_neighbors,
        min_dist=0.1,
        random_state=random_seed,
        metric="cosine",
    )
    doc_coords: np.ndarray = reducer.fit_transform(doc_matrix)  # (33, 2)

    # ------------------------------------------------------------------
    # 5. Encode and project demo queries
    # ------------------------------------------------------------------
    model = SentenceTransformer(
        os.environ.get("EMBEDDING_MODEL", "all-MiniLM-L6-v2")
    )
    query_texts = [DEMO_QUERIES[k] for k in ("Q1", "Q2", "Q3")]
    query_vecs: np.ndarray = model.encode(
        query_texts,
        normalize_embeddings=True,
        show_progress_bar=False,
    ).astype(np.float32)
    query_coords: np.ndarray = reducer.transform(query_vecs)  # (3, 2)

    # ------------------------------------------------------------------
    # 6. Load visualization labels
    # ------------------------------------------------------------------
    viz_labels: dict[str, dict] = json.loads(VISUALIZATION_LABELS_PATH.read_text())

    # ------------------------------------------------------------------
    # 7. Build output payload
    # ------------------------------------------------------------------
    points: list[dict] = []
    for i, did in enumerate(doc_ids_ordered):
        meta = viz_labels.get(did, {})
        x_val = float(doc_coords[i, 0])
        y_val = float(doc_coords[i, 1])
        points.append(
            {
                "doc_id": did,
                "x": x_val if math.isfinite(x_val) else 0.0,
                "y": y_val if math.isfinite(y_val) else 0.0,
                "label": meta.get("visual_label", did),
                "source_color_group": meta.get("source_color_group", "unknown"),
                "demo_role": meta.get("demo_role", "neutral"),
                "doc_type": _derive_doc_type(did),
            }
        )

    query_names = list(DEMO_QUERIES.keys())
    query_projections: list[dict] = []
    for j, qid in enumerate(query_names):
        qx = float(query_coords[j, 0])
        qy = float(query_coords[j, 1])
        query_projections.append(
            {
                "query_id": qid,
                "label": f"{qid}: {list(DEMO_QUERIES.values())[j][:40]}…",
                "x": qx if math.isfinite(qx) else 0.0,
                "y": qy if math.isfinite(qy) else 0.0,
            }
        )

    result: dict[str, Any] = {
        "points": points,
        "query_projections": query_projections,
    }

    # ------------------------------------------------------------------
    # 8. Persist
    # ------------------------------------------------------------------
    DATA_VISUAL_DIR.mkdir(parents=True, exist_ok=True)
    UMAP_COORDS_PATH.write_text(json.dumps(result, indent=2))

    return result
