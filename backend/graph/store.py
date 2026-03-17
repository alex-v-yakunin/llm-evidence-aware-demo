"""Graph store — loads the knowledge graph from relations.json into a cached networkx DiGraph.

The graph is a directed multigraph (networkx DiGraph) where:
  - Nodes are document ID strings (e.g. "ADR-001", "INC-001", "SYS-007")
  - Edges carry ``relation_type`` and ``demo_role`` attributes

The store is a module-level singleton: the first call to ``load_graph()`` reads
``relations.json`` and ``chunks.json`` from disk, builds the graph, and caches
everything in ``_GRAPH``. Subsequent calls return the cached value without I/O.

Traversal in ``traverser.py`` uses the **undirected view** of the DiGraph so that
an edge like ``INC-001 → related_to → ADR-001`` is traversable when starting from
``ADR-001``, even though the stored direction points the other way.
"""

from __future__ import annotations

import networkx as nx

from models.chunk import Chunk
from storage.reader import read_chunks, read_relations

# Module-level cache — populated on first call to load_graph()
_GRAPH: dict | None = None


def load_graph() -> dict:
    """Load and cache the knowledge graph and chunk lookup table.

    Returns a dict with:
      - ``graph``:      networkx DiGraph — nodes are doc_id strings
      - ``chunk_map``:  dict[doc_id → list[Chunk]] for result construction

    Raises FileNotFoundError if ``relations.json`` or ``chunks.json`` are missing.
    Run ``make run-ingestion`` to produce them.
    """
    global _GRAPH
    if _GRAPH is not None:
        return _GRAPH

    relations = read_relations()
    chunks = read_chunks()

    g = nx.DiGraph()

    # Add all relation edges; nodes are created implicitly
    for rel in relations:
        g.add_edge(
            rel.source_id,
            rel.target_id,
            relation_type=rel.relation_type,
            relation_id=rel.relation_id,
            demo_role=rel.demo_role,
        )

    # Build doc_id → list[Chunk] lookup (one doc may have several field chunks)
    chunk_map: dict[str, list[Chunk]] = {}
    for chunk in chunks:
        chunk_map.setdefault(chunk.doc_id, []).append(chunk)

    _GRAPH = {
        "graph": g,
        "chunk_map": chunk_map,
    }
    return _GRAPH


def get_doc_type(doc_id: str, chunk_map: dict[str, list[Chunk]]) -> str:
    """Return the doc_type for a document, or 'unknown' if not in the chunk map."""
    chunks = chunk_map.get(doc_id)
    if chunks:
        return chunks[0].doc_type
    # Fall back to prefix inference for nodes without chunks (e.g. relation targets
    # that aren't in the corpus — should not happen in practice)
    prefix = doc_id.split("-")[0].upper()
    return {
        "ADR": "adr",
        "SYS": "system",
        "INC": "incident",
        "POL": "policy",
        "COM": "committee",
    }.get(prefix, "unknown")


def get_chunks_for_doc(doc_id: str) -> list[Chunk]:
    """Return all chunks for a given doc_id, or an empty list if not found."""
    store = load_graph()
    return store["chunk_map"].get(doc_id, [])


def reset_graph_cache() -> None:
    """Clear the in-memory graph cache.

    Used in tests to force a fresh load after mocking relations/chunks.
    """
    global _GRAPH
    _GRAPH = None
