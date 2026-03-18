# ============================================================
# LLM Evidence-Aware Demo — Task Runner
# ============================================================
# Requirements:
#   - uv  (https://astral.sh/uv)
#   - Node >= 18  (https://nodejs.org)
#   - GNU Make (macOS default is BSD make; install gmake if needed)
#
# Usage:
#   make setup            — install all dependencies
#   make run-backend      — start FastAPI on :8000
#   make run-frontend     — start Vite dev server on :5173
#   make run-demo         — run backend + frontend concurrently
#   make run-ingestion    — run ingestion pipeline
#   make run-observability — start Phoenix on :6006
#   make test             — run all tests
#   make lint             — lint backend and frontend
#   make format           — auto-format backend and frontend
#   make reset            — reset demo state to known-good baseline
# ============================================================

.PHONY: setup run-backend run-frontend run-demo run-ingestion run-vector-index \
        run-visualization run-observability test lint format reset help

# ── Setup ───────────────────────────────────────────────────
setup:
	@echo "==> Installing backend dependencies..."
	cd backend && uv sync
	@echo "==> Installing frontend dependencies..."
	cd frontend && npm install
	@echo "==> Copying .env.example -> .env (if not present)..."
	@test -f .env || cp .env.example .env
	@echo "==> Setup complete."

# ── Run ─────────────────────────────────────────────────────
run-backend:
	@echo "==> Starting backend on http://localhost:8000 ..."
	cd backend && uv run uvicorn main:app --reload --host 0.0.0.0 --port 8000

run-frontend:
	@echo "==> Starting frontend on http://localhost:5173 ..."
	cd frontend && npm run dev

run-demo:
	@echo "==> Starting backend and frontend concurrently..."
	@echo "==> Backend: http://localhost:8000   Frontend: http://localhost:5173"
	$(MAKE) -j2 run-backend run-frontend

run-ingestion:
	@echo "==> Running ingestion pipeline..."
	cd backend && uv run python -m ingestion.run

run-vector-index:
	@echo "==> Building vector index..."
	cd backend && uv run python -m vector.run

run-visualization:
	@echo "==> Building UMAP corpus visualization..."
	cd backend && uv run python -m visual.run

run-observability:
	@echo "==> Starting Phoenix observability on http://localhost:6006 ..."
	cd backend && uv run python -m phoenix.server.main --port 6006

# ── Test ────────────────────────────────────────────────────
test: test-backend test-frontend

test-backend:
	@echo "==> Running backend tests..."
	cd backend && uv run pytest ../tests/backend -v

test-frontend:
	@echo "==> Running frontend tests..."
	cd frontend && npm test -- --run

# ── Lint / Format ────────────────────────────────────────────
lint: lint-backend lint-frontend

lint-backend:
	@echo "==> Linting backend..."
	cd backend && uv run ruff check .

lint-frontend:
	@echo "==> Linting frontend..."
	cd frontend && npm run lint

format: format-backend format-frontend

format-backend:
	@echo "==> Formatting backend..."
	cd backend && uv run ruff format .

format-frontend:
	@echo "==> Formatting frontend..."
	cd frontend && npm run format

# ── Reset ────────────────────────────────────────────────────
reset:
	@echo "==> Resetting demo state..."
	bash scripts/reset_demo.sh
	@echo "==> Demo state reset complete."

# ── Help ─────────────────────────────────────────────────────
help:
	@echo ""
	@echo "LLM Evidence-Aware Demo — available targets:"
	@echo ""
	@echo "  setup              Install all backend and frontend dependencies"
	@echo "  run-backend        Start FastAPI backend on :8000"
	@echo "  run-frontend       Start Vite frontend on :5173"
	@echo "  run-demo           Run backend + frontend concurrently"
	@echo "  run-ingestion      Run ingestion pipeline"
	@echo "  run-vector-index   Build vector index from chunks"
	@echo "  run-visualization  Build UMAP corpus visualization"
	@echo "  run-observability  Start Phoenix tracing UI on :6006"
	@echo "  test               Run all tests"
	@echo "  test-backend       Run backend tests only"
	@echo "  test-frontend      Run frontend tests only"
	@echo "  lint               Lint backend and frontend"
	@echo "  format             Auto-format backend and frontend"
	@echo "  reset              Reset demo to known-good state"
	@echo ""
