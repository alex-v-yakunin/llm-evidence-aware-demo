"""Visual package — UMAP corpus projection builder."""

from __future__ import annotations


def build_umap_projection(random_seed: int = 42) -> dict:
    """Build and save the UMAP projection.  Lazy import to avoid loading heavy
    dependencies (umap-learn, sentence-transformers) at import time."""
    from visual.builder import build_umap_projection as _build

    return _build(random_seed=random_seed)


__all__ = ["build_umap_projection"]
