# LLM Evidence-Aware Demo

A local demo-first prototype for a conference talk that makes visible the difference between
vector-only retrieval, graph-only retrieval, hybrid retrieval, and hybrid retrieval with a
semantic model — with explicit evidence, provenance, lineage, and query-to-answer trace.

---

## What This Demo Proves

1. **Vector-only retrieval is not sufficient** — semantically distant but relevant items are missed.
2. **Graph-only retrieval is not sufficient** — structural neighbors are returned without answer relevance ranking.
3. **Hybrid retrieval provides better candidate knowledge** — combining vector seeds with graph expansion recovers more evidence.
4. **Semantic modeling reduces meaning-level errors** — canonical concept interpretation prevents alias confusion.
5. **Evidence selection is required** — not every retrieved chunk supports a specific answer claim.
6. **Provenance must show where evidence came from** — source, extraction activity, and producing agent.
7. **Lineage must show how source data became answerable evidence** — ingestion → chunking → indexing → retrieval → evidence → answer.

---

## Prerequisites

| Tool | Version | Install |
|------|---------|---------|
| Python | ≥ 3.11 | [python.org](https://python.org) or `brew install python@3.11` |
| uv | latest | `curl -LsSf https://astral.sh/uv/install.sh \| sh` |
| Node.js | ≥ 20 | [nodejs.org](https://nodejs.org) or `brew install node@20` |
| LM Studio | latest | [lmstudio.ai](https://lmstudio.ai) — load a model and enable local server |
| GNU Make | ≥ 4 | `brew install make` (macOS ships BSD make; use `gmake` if needed) |

---

## Quick Start

```bash
# 1. Clone the repository
git clone <repo-url> llm-evidence-aware-demo
cd llm-evidence-aware-demo

# 2. Copy environment config
cp .env.example .env
# Edit .env if your LM Studio port or model name differ from defaults.

# 3. Install all dependencies
make setup

# 4a. Run backend and frontend in two separate terminals:
make run-backend     # terminal 1 → http://localhost:8000
make run-frontend    # terminal 2 → http://localhost:5173

# 4b. Or run both concurrently (requires GNU Make with -j support):
make run-demo

# 5. Open the demo UI
open http://localhost:5173

# 6. (Optional) Start Phoenix observability
make run-observability   # → http://localhost:6006
```

---

## Run with Docker Compose

Docker Compose runs **PostgreSQL** (with pgvector + Apache AGE), the **backend**, and the **frontend** as containers on your Mac. **LM Studio is not containerized** — start it natively on the MacBook with a model loaded and the local server enabled (default port 1234).

### Prerequisites

| Tool | Version | Install |
|------|---------|---------|
| Docker Desktop | latest | [docker.com/products/docker-desktop](https://www.docker.com/products/docker-desktop/) |
| LM Studio | latest | [lmstudio.ai](https://lmstudio.ai) — load a model, enable local server |

### Steps

```bash
# 1. Start LM Studio on the Mac, load a model, enable the local server (port 1234)

# 2. Copy environment config
cp .env.example .env
# Edit .env only if your LM Studio port or model name differ from defaults.
# docker-compose.yml overrides DATABASE_URL and LM_STUDIO_BASE_URL automatically.

# 3. Build images (first build is slow — PostgreSQL extensions compiled from source,
#    sentence-transformers model baked into backend image)
docker compose build

# 4. Start all services (postgres → backend → frontend)
docker compose up

# 5. Populate the database (first run only)
docker compose run --rm backend uv run python -m ingestion.run
docker compose run --rm backend uv run python -m vector.run

# 6. Open the demo UI
open http://localhost:5173

# 7. (Optional) Start Phoenix observability
docker compose --profile observability up
# → http://localhost:6006
```

### One-off pipeline commands

```bash
# Re-run ingestion (re-populates all PostgreSQL tables + rebuilds AGE graph)
docker compose run --rm backend uv run python -m ingestion.run

# Re-build vector embeddings (populates chunks.embedding column)
docker compose run --rm backend uv run python -m vector.run

# UMAP corpus visualization (writes data/visual/umap_coords.json)
docker compose run --rm backend uv run python -m visual.run

# Precomputed graph layout (writes data/visual/graph_layout.json)
docker compose run --rm backend uv run python -m visual.graph_layout
```

### Database

PostgreSQL is exposed on the host at `localhost:5432` with:
- User: `demo`, Password: `demo`, Database: `evidence_demo`
- Data is persisted in a named Docker volume (`postgres_data`)
- Extensions: `pgvector` (vector similarity) + `Apache AGE` (Cypher graph queries)

To reset the database: `docker compose down -v && docker compose up`

### LM Studio networking

The backend container talks to LM Studio via `host.docker.internal:1234`.
On **Docker Desktop for Mac** this resolves automatically.
On **Linux** the `extra_hosts: host.docker.internal:host-gateway` entry in
`docker-compose.yml` provides the same mapping.
If LM Studio listens on a different port, set `LM_STUDIO_BASE_URL` in `.env`
using `http://host.docker.internal:<port>/v1`.

---

## Project Structure

```
/
  README.md               This file
  .env.example            Environment variable template
  Makefile                Task runner
  pyproject.toml          Root ruff / pytest config
  /docs                   Architecture, decision log, demo narrative, model docs
  /data                   Raw, processed, and visual data artifacts
  /dataset                Synthetic demo dataset (templates, generated, labels)
  /backend                Python FastAPI backend
    /api                  HTTP endpoint handlers
    /ingestion            Document ingestion pipeline
    /retrieval            Vector, graph, and hybrid retrieval
    /semantic             Semantic model and query interpretation
    /evidence             Evidence model and claim support
    /provenance           Provenance records and lookup
    /lineage              Lineage events and tracing
    /trace                Query-to-answer trace model
    /orchestration        End-to-end query orchestration
    /models               Shared Pydantic data models
    /storage              Local persistence utilities
  /frontend               TypeScript/React demo UI
    /src/views            Six main demo panels
    /src/components       Shared UI components
    /src/state            Zustand query/result store
    /src/lib              API client and utilities
  /scripts                Setup and reset scripts
  /tests                  Backend and frontend tests
  /observability          Phoenix tracing configuration
  /artifacts              Saved demo artifacts, screenshots, traces
```

---

## Demo UI Panels

The frontend is a presentation-grade explainer interface — not a generic chat client.

| Panel | Purpose |
|-------|---------|
| **Semantic Interpretation** | Raw query → canonical concepts, resolved ambiguities, semantic warnings |
| **Retrieval** | Vector hits, graph hits, final packed context, excluded relevant items |
| **Corpus** | UMAP embedding map + Cytoscape.js graph map (toggle) |
| **Evidence** | Claim-by-claim support, support strength, source chunks, supporting relations |
| **Provenance / Lineage** | Source document, extraction activity, run ID, lineage path |
| **Answer / Trace** | Final answer, claims, execution steps, excluded/missed evidence |

---

## Retrieval Modes

Select from the query bar in the UI, or pass `mode` in API requests:

| Mode | Description |
|------|-------------|
| `vector` | Embedding similarity only |
| `graph` | Graph traversal from anchor nodes only |
| `hybrid` | Vector seeds + graph expansion + rerank |
| `hybrid_with_semantic_model` | Semantic interpretation first, then hybrid |

---

## Key Commands

```bash
make setup               # Install all dependencies
make run-backend         # FastAPI on :8000
make run-frontend        # Vite on :5173
make run-demo            # Both concurrently
make run-ingestion       # Run ingestion pipeline
make run-observability   # Phoenix on :6006
make test                # All tests
make lint                # Lint backend + frontend
make format              # Format backend + frontend
make reset               # Reset demo to known-good state
```

---

## API Endpoints (Phase 0 stubs)

| Method | Path | Description |
|--------|------|-------------|
| `GET` | `/health` | Health check |
| `POST` | `/query` | Run a query (stub in Phase 0) |

Full API documentation will be available at `http://localhost:8000/docs` once the backend is running.

---

## Development Phases

| Phase | Description |
|-------|-------------|
| 0 | **Project Bootstrap** ← current |
| 1 | Demo Narrative and Success Criteria |
| 2 | Synthetic Demo Dataset |
| 3 | Chunking, Entities, Relations |
| 4 | Provenance Model |
| 5 | Lineage Model |
| 6 | Semantic Model |
| 7 | Vector Index and Retrieval |
| 8 | Graph Store and Retrieval |
| 9 | Hybrid Retrieval |
| 10 | Evidence Model |
| 11 | Query-to-Answer Orchestration |
| 12 | Trace Model |
| 13 | Phoenix / Observability |
| 14 | Corpus Visualization |
| 15 | Demo UI |
| 16 | Demo Stability Hardening |
| 17 | Evaluation and Comparison Artifacts |
| 18 | Talk Assets |

---

## Documentation

| Doc | Description |
|-----|-------------|
| [docs/demo_guide.md](docs/demo_guide.md) | **Step-by-step UI walkthrough** with examples and screenshot embeds ([PDF](docs/demo_guide.pdf)) |
| [docs/demo_script.md](docs/demo_script.md) | Presenter script for the talk |
| [docs/demo_queries.md](docs/demo_queries.md) | Canonical queries and expected behavior |
| [docs/demo_screenshots/README.md](docs/demo_screenshots/README.md) | Screenshot checklist |

---

## Troubleshooting

**`make run-demo` hangs or fails:**
`make -j2` requires GNU Make. On macOS, install it with `brew install make` and use `gmake run-demo`.
Alternatively, open two terminal windows and run `make run-backend` and `make run-frontend` separately.

**Port already in use:**
Change `BACKEND_PORT` or `VITE_PORT` in `.env`.

**LM Studio not responding:**
Open LM Studio, load a model, go to Local Server, and click Start Server.
Verify `LM_STUDIO_BASE_URL` in `.env` matches the displayed port.

**Arbitrary questions (not the three demo presets):**
After retrieval returns context, the backend can call LM Studio (`/v1/chat/completions`) to synthesize a short grounded answer. Set `OPEN_QUERY_LLM_ENABLED=false` in `.env` to use excerpt-only answers without calling the LLM. Graph mode also picks up explicit ids in the question (e.g. `ADR-001`).

**uv not found:**
Run `curl -LsSf https://astral.sh/uv/install.sh | sh` and restart your shell.
