"""Graph traverser — BFS over the knowledge graph from one or more anchor documents.

The traverser operates on the **undirected view** of the DiGraph so that edges are
traversable regardless of their stored direction. For example, if the graph has:

    INC-001 → related_to → ADR-001

then starting from ADR-001 with max_hops=1 will still reach INC-001. This matches
the demo design: ADR-001 is the Q1 vector anchor but INC-001 points back at it.

Result design (demo Point 2 — graph noise):
  - All traversal-reached documents are returned with NO relevance score.
  - hop_distance is included for UI display (hop badge) but NOT used for ranking.
  - The flatness / lack of scoring is the intentional demo failure mode that
    hybrid reranking (Phase 9) corrects.
"""

from __future__ import annotations

from collections import deque

import networkx as nx

from graph.store import get_doc_type, load_graph


def graph_search(
    anchor_doc_ids: list[str],
    max_hops: int = 2,
) -> list[dict]:
    """BFS over the undirected graph view starting from ``anchor_doc_ids``.

    Args:
        anchor_doc_ids: Starting node IDs for the traversal. All must be doc_id
            strings (e.g. ["ADR-001"]). Unknown IDs are silently skipped.
        max_hops: Maximum number of edge hops to traverse from any anchor.
            Default 2 satisfies all SC-G criteria (see phase plan).

    Returns:
        List of result dicts, one per reached DOCUMENT (not per chunk), in BFS order:
          - ``doc_id``:      document identifier
          - ``doc_type``:    "adr" | "system" | "incident" | "policy" | "committee"
          - ``hop_distance``: int — 0 for anchors, 1 for direct neighbours, etc.
          - ``chunks``:      list[dict] — each chunk serialised as
                             {"chunk_id", "field_name", "text", "metadata"}
          - ``relations``:   list[dict] — all edges incident to this node in the
                             DiGraph (both in- and out-edges), serialised as
                             {"source_id", "relation_type", "target_id", "demo_role"}

        There is no ``score`` field — graph results are deliberately unranked.

    Notes:
        - Nodes that do not appear in the corpus chunk map are still included (they
          are referenced by relations but have no text). ``chunks`` will be empty.
        - Results are de-duplicated: each doc_id appears at most once, at the
          shortest hop distance from any anchor.
    """
    store = load_graph()
    digraph: nx.DiGraph = store["graph"]
    chunk_map: dict = store["chunk_map"]

    # Work on the undirected view for BFS so edge direction doesn't matter
    undirected: nx.Graph = digraph.to_undirected(as_view=True)

    # BFS state
    visited: dict[str, int] = {}  # doc_id → hop_distance
    queue: deque[tuple[str, int]] = deque()

    for anchor in anchor_doc_ids:
        if anchor in undirected and anchor not in visited:
            visited[anchor] = 0
            queue.append((anchor, 0))

    while queue:
        node, hop = queue.popleft()
        if hop >= max_hops:
            continue
        for neighbour in undirected.neighbors(node):
            if neighbour not in visited:
                visited[neighbour] = hop + 1
                queue.append((neighbour, hop + 1))

    # Build result dicts in BFS discovery order
    results: list[dict] = []
    for doc_id, hop_distance in visited.items():
        raw_chunks = chunk_map.get(doc_id, [])
        serialised_chunks = [
            {
                "chunk_id": c.chunk_id,
                "field_name": c.field_name,
                "text": c.text,
                "metadata": c.metadata,
            }
            for c in raw_chunks
        ]

        # Collect all edges incident to this node (both directions in the DiGraph)
        incident_relations: list[dict] = []
        for src, tgt, data in digraph.out_edges(doc_id, data=True):
            incident_relations.append(
                {
                    "source_id": src,
                    "relation_type": data.get("relation_type", ""),
                    "target_id": tgt,
                    "demo_role": data.get("demo_role"),
                }
            )
        for src, tgt, data in digraph.in_edges(doc_id, data=True):
            incident_relations.append(
                {
                    "source_id": src,
                    "relation_type": data.get("relation_type", ""),
                    "target_id": tgt,
                    "demo_role": data.get("demo_role"),
                }
            )

        # De-duplicate relations (a bidirectional edge may appear twice)
        seen_rels: set[tuple] = set()
        deduped_relations: list[dict] = []
        for rel in incident_relations:
            key = (rel["source_id"], rel["relation_type"], rel["target_id"])
            if key not in seen_rels:
                seen_rels.add(key)
                deduped_relations.append(rel)

        results.append(
            {
                "doc_id": doc_id,
                "doc_type": get_doc_type(doc_id, chunk_map),
                "hop_distance": hop_distance,
                "chunks": serialised_chunks,
                "relations": deduped_relations,
            }
        )

    return results
