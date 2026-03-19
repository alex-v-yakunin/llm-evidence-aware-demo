#!/usr/bin/env bash
# ============================================================
# restore_demo.sh — Restore demo state from golden snapshots
#
# This script copies pre-recorded golden artifacts from
# data/snapshots/golden/ back into data/processed/ and
# data/visual/ so the demo can run without re-running the
# full ingestion + vector + visualization pipeline.
#
# Prerequisite: run `make snapshot` at least once to create
#               the golden artifacts.
#
# Usage:
#   bash scripts/restore_demo.sh
#   make restore
# ============================================================
set -euo pipefail

ROOT="$(cd "$(dirname "$0")/.." && pwd)"
cd "$ROOT"

GREEN='\033[0;32m'
YELLOW='\033[1;33m'
RED='\033[0;31m'
NC='\033[0m'

info() { echo -e "${GREEN}==>${NC} $1"; }
warn() { echo -e "${YELLOW}[warn]${NC} $1"; }
err()  { echo -e "${RED}[error]${NC} $1" >&2; }

GOLDEN_DIR="$ROOT/data/snapshots/golden"
PROCESSED_DIR="$ROOT/data/processed"
VISUAL_DIR="$ROOT/data/visual"
MANIFEST="$ROOT/data/snapshots/snapshot_manifest.json"

# ── Preflight checks ──────────────────────────────────────────
if [ ! -d "$GOLDEN_DIR" ]; then
  err "Golden snapshot directory not found: $GOLDEN_DIR"
  err "Run \`make snapshot\` first to generate golden artifacts."
  exit 1
fi

GOLDEN_COUNT=$(find "$GOLDEN_DIR" -maxdepth 1 -type f | wc -l | tr -d ' ')
if [ "$GOLDEN_COUNT" -eq 0 ]; then
  err "Golden directory exists but is empty: $GOLDEN_DIR"
  err "Run \`make snapshot\` first to generate golden artifacts."
  exit 1
fi

info "Restoring demo state from golden snapshots…"

if [ -f "$MANIFEST" ]; then
  TIMESTAMP=$(python3 -c "import json,sys; d=json.load(open('$MANIFEST')); print(d.get('snapshot_timestamp','unknown'))" 2>/dev/null || echo "unknown")
  RUN_ID=$(python3 -c "import json,sys; d=json.load(open('$MANIFEST')); print(d.get('demo_run_id','unknown'))" 2>/dev/null || echo "unknown")
  info "  Snapshot: $RUN_ID  ($TIMESTAMP)"
fi

# ── Restore processed artifacts ───────────────────────────────
mkdir -p "$PROCESSED_DIR"

for f in chunks.json entities.json relations.json provenance.json lineage.json semantic_model.json vector_index.npz; do
  src="$GOLDEN_DIR/$f"
  dst="$PROCESSED_DIR/$f"
  if [ -f "$src" ]; then
    cp -f "$src" "$dst"
    info "  Restored: data/processed/$f"
  else
    warn "  Skipping $f (not in golden/)"
  fi
done

# ── Restore visual artifacts ──────────────────────────────────
mkdir -p "$VISUAL_DIR"

for f in umap_coords.json graph_layout.json; do
  src="$GOLDEN_DIR/$f"
  dst="$VISUAL_DIR/$f"
  if [ -f "$src" ]; then
    cp -f "$src" "$dst"
    info "  Restored: data/visual/$f"
  else
    warn "  Skipping $f (not in golden/ — run make run-visualization / make run-graph-layout first)"
  fi
done

# ── Done ─────────────────────────────────────────────────────
echo ""
info "Demo state restored successfully."
echo ""
echo "  To start the demo: make run-demo"
echo "  For live pipeline: DEMO_FALLBACK_MODE=false in .env"
echo "  For fallback mode: DEMO_FALLBACK_MODE=true  in .env"
echo ""
