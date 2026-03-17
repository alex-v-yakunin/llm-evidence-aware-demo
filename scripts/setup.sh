#!/usr/bin/env bash
# ============================================================
# setup.sh — Install all project dependencies
# Usage: bash scripts/setup.sh
# ============================================================
set -euo pipefail

ROOT="$(cd "$(dirname "$0")/.." && pwd)"
cd "$ROOT"

# ── Colors ───────────────────────────────────────────────────
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
RED='\033[0;31m'
NC='\033[0m'

info()  { echo -e "${GREEN}==>${NC} $1"; }
warn()  { echo -e "${YELLOW}[warn]${NC} $1"; }
error() { echo -e "${RED}[error]${NC} $1"; exit 1; }

# ── Check prerequisites ───────────────────────────────────────
info "Checking prerequisites..."

command -v uv >/dev/null 2>&1 || \
  error "uv not found. Install with: curl -LsSf https://astral.sh/uv/install.sh | sh"

command -v node >/dev/null 2>&1 || \
  error "node not found. Install with: brew install node@20 (or nvm use 20)"

NODE_VERSION=$(node --version | cut -d. -f1 | tr -d 'v')
if [ "$NODE_VERSION" -lt 18 ]; then
  error "Node.js >= 18 required. Found: $(node --version)"
fi

info "Prerequisites OK (uv: $(uv --version), node: $(node --version))"

# ── Environment file ─────────────────────────────────────────
if [ ! -f "$ROOT/.env" ]; then
  info "Creating .env from .env.example..."
  cp "$ROOT/.env.example" "$ROOT/.env"
  warn ".env created. Edit it if your LM Studio port or model name differ from defaults."
else
  info ".env already exists — skipping."
fi

# ── Backend ──────────────────────────────────────────────────
info "Installing backend dependencies..."
cd "$ROOT/backend"
uv sync
info "Backend dependencies installed."

# ── Frontend ─────────────────────────────────────────────────
info "Installing frontend dependencies..."
cd "$ROOT/frontend"
npm install
info "Frontend dependencies installed."

# ── Done ─────────────────────────────────────────────────────
echo ""
info "Setup complete."
echo ""
echo "  Start backend:   make run-backend   (http://localhost:8000)"
echo "  Start frontend:  make run-frontend  (http://localhost:5173)"
echo "  Run both:        make run-demo"
echo "  Run tests:       make test"
echo "  See all targets: make help"
echo ""
