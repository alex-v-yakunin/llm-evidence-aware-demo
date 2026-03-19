#!/usr/bin/env python3
"""Generate and store golden demo artifacts.

Run via::

    make snapshot
    # or directly (from the repo root):
    cd backend && uv run python ../scripts/snapshot_golden.py

What this script does:
  1. Runs all 3 canonical demo queries in all 4 retrieval modes (12 total).
  2. Saves each response as JSON in ``data/snapshots/query_responses/``.
  3. Copies the current ``data/processed/`` and ``data/visual/`` artifacts
     into ``data/snapshots/golden/`` so they can be restored by
     ``make restore`` without re-running the full pipeline.
  4. Writes a ``snapshot_manifest.json`` with timestamp, model tags,
     run_id, and file checksums.

The script must be run from within the ``backend/`` directory (or with the
backend on sys.path) because it imports backend Python modules directly.

Usage notes:
  - Run ``make run-ingestion``, ``make run-vector-index``,
    ``make run-visualization``, and ``make run-graph-layout`` first.
  - Each query takes a few milliseconds (canonical queries are deterministic
    and do not call the LLM).
  - Re-running the script overwrites previous golden artifacts.
"""

from __future__ import annotations

import hashlib
import json
import os
import shutil
import sys
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

# ---------------------------------------------------------------------------
# Path resolution — the script is in /scripts/, backend is in /backend/
# ---------------------------------------------------------------------------
_REPO_ROOT = Path(__file__).resolve().parent.parent
_BACKEND_DIR = _REPO_ROOT / "backend"

# Change working directory to backend/ so that the backend's `trace/` package
# takes precedence over Python's stdlib `trace` module (both share the name).
# `PYTHONPATH=.` in the Makefile achieves the same effect; this covers the
# case where the script is invoked directly without that variable.
os.chdir(_BACKEND_DIR)

if str(_BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(_BACKEND_DIR))

# ---------------------------------------------------------------------------
# Storage paths — imported after sys.path is set
# ---------------------------------------------------------------------------
from storage.paths import (  # noqa: E402
    DATA_PROCESSED_DIR,
    DATA_VISUAL_DIR,
    GOLDEN_DIR,
    GRAPH_LAYOUT_PATH,
    QUERY_RESPONSES_DIR,
    SNAPSHOT_MANIFEST_PATH,
    UMAP_COORDS_PATH,
    VECTOR_INDEX_PATH,
)
from config.demo_config import DEMO_QUERIES, EMBEDDING_MODEL, DEMO_RUN_ID  # noqa: E402

# ---------------------------------------------------------------------------
# Retrieval modes
# ---------------------------------------------------------------------------
MODES = ["vector", "graph", "hybrid", "hybrid_with_semantic_model"]

GREEN = "\033[0;32m"
YELLOW = "\033[1;33m"
RED = "\033[0;31m"
NC = "\033[0m"


def info(msg: str) -> None:
    print(f"{GREEN}==>{NC} {msg}")


def warn(msg: str) -> None:
    print(f"{YELLOW}[warn]{NC} {msg}")


def err(msg: str) -> None:
    print(f"{RED}[error]{NC} {msg}", file=sys.stderr)


# ---------------------------------------------------------------------------
# Checksum helper
# ---------------------------------------------------------------------------


def _sha256(path: Path) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(65536), b""):
            h.update(chunk)
    return h.hexdigest()


# ---------------------------------------------------------------------------
# Query runner
# ---------------------------------------------------------------------------


def _run_query(query: str, mode: str) -> dict[str, Any]:
    """Call ``orchestration.runner.run_query`` and return the response dict."""
    from orchestration.runner import run_query  # noqa: PLC0415

    return run_query(query, mode)  # type: ignore[arg-type]


def _make_serializable(obj: Any) -> Any:
    """Recursively convert non-JSON-serializable objects to serializable form."""
    if isinstance(obj, dict):
        return {k: _make_serializable(v) for k, v in obj.items()}
    if isinstance(obj, list):
        return [_make_serializable(v) for v in obj]
    # Pydantic models
    if hasattr(obj, "model_dump"):
        return _make_serializable(obj.model_dump())
    # Fallback for other non-serializable types
    try:
        json.dumps(obj)
        return obj
    except (TypeError, ValueError):
        return str(obj)


# ---------------------------------------------------------------------------
# Golden artifact copy
# ---------------------------------------------------------------------------

# Files to copy from data/processed/ to golden/
_PROCESSED_FILES = [
    "chunks.json",
    "entities.json",
    "relations.json",
    "provenance.json",
    "lineage.json",
    "semantic_model.json",
    "vector_index.npz",
]

# Files to copy from data/visual/ to golden/
_VISUAL_FILES = [
    "umap_coords.json",
    "graph_layout.json",
]


def _copy_golden_artifacts() -> dict[str, str]:
    """Copy processed + visual files into golden/. Returns checksum map."""
    GOLDEN_DIR.mkdir(parents=True, exist_ok=True)
    checksums: dict[str, str] = {}

    for fname in _PROCESSED_FILES:
        src = DATA_PROCESSED_DIR / fname
        if not src.exists():
            warn(f"  Skipping {fname} (not found — run make run-ingestion first)")
            continue
        dst = GOLDEN_DIR / fname
        shutil.copy2(src, dst)
        checksums[fname] = _sha256(src)
        info(f"  golden/{fname}")

    for fname in _VISUAL_FILES:
        src = DATA_VISUAL_DIR / fname
        if not src.exists():
            warn(f"  Skipping {fname} (not found — run make run-visualization / make run-graph-layout first)")
            continue
        dst = GOLDEN_DIR / fname
        shutil.copy2(src, dst)
        checksums[fname] = _sha256(src)
        info(f"  golden/{fname}")

    return checksums


# ---------------------------------------------------------------------------
# Main
# ---------------------------------------------------------------------------


def main() -> int:
    info("Starting golden snapshot generation…")
    print()

    # Ensure output dirs exist
    QUERY_RESPONSES_DIR.mkdir(parents=True, exist_ok=True)
    GOLDEN_DIR.mkdir(parents=True, exist_ok=True)

    # 1. Run all query × mode combinations
    info("Step 1/3 — Running canonical queries (3 queries × 4 modes = 12 payloads)")
    response_files: list[str] = []

    for query_id, query_text in DEMO_QUERIES.items():
        for mode in MODES:
            label = f"{query_id}_{mode}"
            print(f"    {label} … ", end="", flush=True)
            try:
                response = _run_query(query_text, mode)
                serializable = _make_serializable(response)
                out_path = QUERY_RESPONSES_DIR / f"{label}.json"
                out_path.write_text(json.dumps(serializable, indent=2))
                response_files.append(f"{label}.json")
                print("ok")
            except Exception as exc:  # noqa: BLE001
                print(f"FAILED: {exc}")
                err(f"    Query {label} failed: {exc}")
                # Continue generating remaining snapshots even if one fails

    print()

    # 2. Copy golden artifacts
    info("Step 2/3 — Copying processed and visual artifacts to golden/")
    checksums = _copy_golden_artifacts()
    print()

    # 3. Write manifest
    info("Step 3/3 — Writing snapshot_manifest.json")
    manifest: dict[str, Any] = {
        "snapshot_timestamp": datetime.now(timezone.utc).isoformat(),
        "demo_run_id": DEMO_RUN_ID,
        "embedding_model": EMBEDDING_MODEL,
        "queries": list(DEMO_QUERIES.keys()),
        "modes": MODES,
        "response_files": response_files,
        "golden_checksums": checksums,
        "note": (
            "Generated by scripts/snapshot_golden.py. "
            "Use `make restore` to copy golden/ back to data/processed/ and data/visual/."
        ),
    }
    SNAPSHOT_MANIFEST_PATH.write_text(json.dumps(manifest, indent=2))
    info(f"  Manifest → {SNAPSHOT_MANIFEST_PATH}")

    print()
    info("Golden snapshot complete.")
    print()
    print(f"  Response files : {QUERY_RESPONSES_DIR}")
    print(f"  Golden artifacts: {GOLDEN_DIR}")
    print(f"  Manifest       : {SNAPSHOT_MANIFEST_PATH}")
    print()
    print("  To restore golden state before a demo: make restore")
    print()

    return 0


if __name__ == "__main__":
    sys.exit(main())
