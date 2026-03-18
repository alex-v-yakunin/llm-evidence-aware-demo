"""CLI entry point — build the UMAP corpus projection.

Run via::

    make run-visualization
    # or directly:
    cd backend && uv run python -m visual.run
"""

from __future__ import annotations

import sys

from storage.paths import UMAP_COORDS_PATH


def main() -> None:
    from visual.builder import build_umap_projection

    print("==> Building UMAP corpus projection …")
    result = build_umap_projection()
    n_points = len(result["points"])
    n_queries = len(result["query_projections"])
    print(f"    {n_points} document points + {n_queries} query projections")
    print(f"    Saved → {UMAP_COORDS_PATH}")


if __name__ == "__main__":
    sys.exit(main())
