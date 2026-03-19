"""Frozen demo-stability configuration.

All constants that must not drift between demo runs live here.
Every other module that needs a demo constant should import from this file —
never redefine the same value elsewhere.

Frozen values:
  DEMO_QUERIES          — canonical Q1/Q2/Q3 query texts (used for UMAP
                          projection, golden snapshot generation, and
                          fallback mode lookup)
  EMBEDDING_MODEL       — sentence-transformers model name; must match the
                          model used when vector_index.npz was built
  UMAP_RANDOM_SEED      — controls UMAP layout reproducibility
  GRAPH_LAYOUT_SEED     — controls networkx spring_layout reproducibility
  LLM_TEMPERATURE       — temperature for open-query LLM calls; 0.0 for
                          maximum output determinism
  LLM_SEED              — passed as "seed" to OpenAI-compatible servers that
                          support it (LM Studio ≥ 0.3.x, ollama ≥ 0.1.34)
  DEMO_RUN_ID           — stable run identifier stamped into provenance and
                          lineage records; change only when the dataset or
                          pipeline changes in a meaningful way
"""

from __future__ import annotations

# ---------------------------------------------------------------------------
# Canonical demo queries
# ---------------------------------------------------------------------------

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

# ---------------------------------------------------------------------------
# Embedding model — frozen; must match vector_index.npz at all times
# ---------------------------------------------------------------------------

EMBEDDING_MODEL: str = "all-MiniLM-L6-v2"

# ---------------------------------------------------------------------------
# Reproducibility seeds
# ---------------------------------------------------------------------------

UMAP_RANDOM_SEED: int = 42
GRAPH_LAYOUT_SEED: int = 42

# ---------------------------------------------------------------------------
# LLM settings for open (non-canonical) queries
# ---------------------------------------------------------------------------

LLM_TEMPERATURE: float = 0.0
LLM_SEED: int = 42

# ---------------------------------------------------------------------------
# Demo run identifier
# ---------------------------------------------------------------------------

DEMO_RUN_ID: str = "demo-phase-16"
