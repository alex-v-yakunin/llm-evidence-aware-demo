"""Hybrid retrieval package.

Provides:
  run_hybrid      — full orchestration pipeline (vector + graph + rerank)
  hybrid_rerank   — doc-type-weighted reranking function
  DOC_TYPE_WEIGHTS — weight mapping exported for tests and documentation
"""

from hybrid.orchestrator import run_hybrid
from hybrid.reranker import DOC_TYPE_WEIGHTS, hybrid_rerank

__all__ = ["run_hybrid", "hybrid_rerank", "DOC_TYPE_WEIGHTS"]
