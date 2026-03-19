# ============================================================
# Backend image — LLM Evidence-Aware Demo
# Build context: repository root (.)
# ============================================================

# --- Stage 1: dependency resolver ---
# Copy only the lock files first so this heavy layer is cached as long
# as pyproject.toml / uv.lock haven't changed.
FROM python:3.11-slim-bookworm AS deps

WORKDIR /app/backend

# Install uv from the official distroless image
COPY --from=ghcr.io/astral-sh/uv:latest /uv /usr/local/bin/uv

COPY backend/pyproject.toml backend/uv.lock ./

# Sync runtime deps only (no dev extras).  --frozen ensures the lock file
# is never implicitly re-solved at build time.
RUN uv sync --frozen --no-dev --no-install-project

# --- Stage 2: runtime ---
FROM python:3.11-slim-bookworm

WORKDIR /app/backend

# Re-import uv (needed to run `uv run` in CMD)
COPY --from=ghcr.io/astral-sh/uv:latest /uv /usr/local/bin/uv

# Copy the resolved virtual environment from the deps stage
COPY --from=deps /app/backend/.venv /app/backend/.venv

# Copy dependency manifests (uv needs them to locate the venv)
COPY backend/pyproject.toml backend/uv.lock ./

# Copy the backend source code
COPY backend/ .

# Copy data and dataset directories that the backend reads at runtime.
# backend/storage/paths.py resolves _REPO_ROOT as two levels above itself
# (/app/backend/storage/paths.py → /app), so data/ and dataset/ must live
# at /app/data/ and /app/dataset/.
COPY data/ /app/data/
COPY dataset/ /app/dataset/

# Pre-cache the sentence-transformers embedding model so the backend can
# start with HF_HUB_OFFLINE=1 (set in main.py) without a network call.
# The model is baked into this layer; rebuilding is only needed if
# EMBEDDING_MODEL changes.
ENV HF_HOME=/app/.cache/huggingface
ARG EMBEDDING_MODEL=all-MiniLM-L6-v2
RUN uv run python -c \
    "from sentence_transformers import SentenceTransformer; SentenceTransformer('${EMBEDDING_MODEL}')"

EXPOSE 8000

CMD ["uv", "run", "uvicorn", "main:app", "--host", "0.0.0.0", "--port", "8000"]
