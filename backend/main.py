"""
FastAPI application entry point.

Start with:
    uv run uvicorn main:app --reload --host 0.0.0.0 --port 8000
"""

import os

# Phase 16 — prevent HuggingFace Hub from attempting network calls during
# demo runs. The embedding model is pre-cached; this avoids a failed DNS
# lookup causing a slow timeout at presentation time.
os.environ.setdefault("HF_HUB_OFFLINE", "1")

from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from api.corpus import router as corpus_router
from api.health import router as health_router
from api.query import router as query_router


@asynccontextmanager
async def lifespan(app: FastAPI):  # noqa: ARG001
    """Initialise connection pool and Phoenix tracing at startup; close pool at shutdown."""
    from db.connection import close_pool, init_pool
    from observability.setup import setup_phoenix_tracing

    init_pool()
    setup_phoenix_tracing()
    yield
    close_pool()


app = FastAPI(
    lifespan=lifespan,
    title="LLM Evidence-Aware Demo API",
    description=(
        "Backend for the evidence-aware hybrid retrieval demo. "
        "Supports vector, graph, hybrid, and semantic-model-augmented retrieval modes."
    ),
    version="0.1.0",
)

# Allow the Vite dev server and any localhost origin during development.
app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "http://localhost:5173",
        "http://127.0.0.1:5173",
        "http://localhost:3000",
    ],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(health_router)
app.include_router(query_router)
app.include_router(corpus_router)
