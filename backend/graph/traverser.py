"""Graph traverser — BFS over the AGE knowledge graph from anchor documents.

The traversal is implemented as a variable-length Cypher path query through
Apache AGE's ``ag_catalog.cypher()`` function, replacing the former
NetworkX in-process BFS.

The result format is identical to the previous implementation so all
callers (api/query.py, hybrid/orchestrator.py) are unaffected.

Notes on AGE Cypher parameter injection
----------------------------------------
AGE does not support ``$param`` placeholders inside the Cypher string passed
to ``cypher()``.  Values must be interpolated into the SQL/Cypher text.
The ``doc_id`` values used here come from the ingestion pipeline (e.g.
``"ADR-001"``), which follows a strict ``PREFIX-NNN`` format enforced by
the YAML schema — they are safe to interpolate directly.
"""

from __future__ import annotations

import json
import logging

logger = logging.getLogger(__name__)


def graph_search(
    anchor_doc_ids: list[str],
    max_hops: int = 2,
) -> list[dict]:
    """BFS from ``anchor_doc_ids`` up to ``max_hops`` hops in the AGE graph.

    Args:
        anchor_doc_ids: Starting document IDs (e.g. ["ADR-001"]).
        max_hops:       Maximum edge hops from any anchor.  Default 2.

    Returns:
        List of result dicts, one per reached document:
          - ``doc_id``:       document identifier
          - ``doc_type``:     "adr" | "system" | "incident" | "policy" | "committee"
          - ``hop_distance``: int — 0 for anchors, 1 for direct neighbours, …
          - ``chunks``:       list[dict] — serialised chunk fields
          - ``relations``:    list[dict] — all edges incident to this node
    """
    if not anchor_doc_ids:
        return []

    from db.connection import get_conn

    # ── Step 1: variable-length path query in AGE ──────────────────────────
    # MATCH undirected paths of length 0..max_hops from any anchor.
    # We get (reached_doc_id, shortest_path_length) pairs.
    anchor_list = ", ".join(f"'{a}'" for a in anchor_doc_ids)

    cypher = f"""
        MATCH p = (a:Document)-[*0..{max_hops}]-(b:Document)
        WHERE a.doc_id IN [{anchor_list}]
        WITH b.doc_id AS doc_id, min(length(p)) AS hops
        RETURN doc_id, hops
    """

    with get_conn() as conn:
        try:
            raw_rows = conn.execute(
                f"""
                SELECT * FROM cypher('knowledge_graph', $${cypher}$$)
                AS (doc_id agtype, hops agtype)
                """
            ).fetchall()
        except Exception as exc:
            logger.warning("AGE graph query failed, returning empty results: %s", exc)
            return []

        # AGE returns agtype values as quoted JSON strings; unwrap them.
        visited: dict[str, int] = {}
        for doc_id_raw, hops_raw in raw_rows:
            doc_id = str(doc_id_raw).strip('"')
            try:
                hop = int(str(hops_raw))
            except (ValueError, TypeError):
                hop = 0
            if doc_id not in visited or hop < visited[doc_id]:
                visited[doc_id] = hop

        if not visited:
            return []

        # ── Step 2: bulk fetch chunks for all reached documents ────────────
        doc_id_list = list(visited.keys())
        placeholders = ", ".join(["%s"] * len(doc_id_list))
        chunk_rows = conn.execute(
            f"SELECT chunk_id, doc_id, doc_type, field_name, text, metadata "
            f"FROM chunks WHERE doc_id IN ({placeholders})",
            doc_id_list,
        ).fetchall()

        chunk_map: dict[str, list[dict]] = {}
        doc_type_map: dict[str, str] = {}
        for r in chunk_rows:
            cid, did, dtype, fname, text, meta = r
            doc_type_map[did] = dtype
            chunk_map.setdefault(did, []).append(
                {
                    "chunk_id": cid,
                    "field_name": fname,
                    "text": text,
                    "metadata": meta if isinstance(meta, dict) else json.loads(meta),
                }
            )

        # ── Step 3: bulk fetch all incident relations ──────────────────────
        rel_rows = conn.execute(
            f"SELECT source_id, relation_type, target_id, demo_role "
            f"FROM relations "
            f"WHERE source_id IN ({placeholders}) OR target_id IN ({placeholders})",
            doc_id_list + doc_id_list,
        ).fetchall()

    # Build per-document relation lists (de-duplicated).
    rel_map: dict[str, list[dict]] = {}
    seen_rels: set[tuple] = set()
    for src, rtype, tgt, drole in rel_rows:
        key = (src, rtype, tgt)
        if key in seen_rels:
            continue
        seen_rels.add(key)
        entry = {"source_id": src, "relation_type": rtype, "target_id": tgt, "demo_role": drole}
        rel_map.setdefault(src, []).append(entry)
        if tgt != src:
            rel_map.setdefault(tgt, []).append(entry)

    # ── Step 4: assemble result dicts in BFS discovery order ──────────────
    from graph.store import get_doc_type

    results: list[dict] = []
    for doc_id, hop_distance in visited.items():
        dtype = doc_type_map.get(doc_id) or get_doc_type(doc_id)
        results.append(
            {
                "doc_id": doc_id,
                "doc_type": dtype,
                "hop_distance": hop_distance,
                "chunks": chunk_map.get(doc_id, []),
                "relations": rel_map.get(doc_id, []),
            }
        )

    return results
