# Decision Log

This file records key implementation decisions made during the project, with rationale.
New decisions should be appended in reverse chronological order (newest first).

---

## Phase 0 Decisions

### 2026-03-17 — Use `uv` as Python package manager (not poetry or pip)

**Decision:** Use `uv` for Python dependency management and virtual environments.

**Rationale:**
- Dramatically faster than pip and poetry for installs
- Single binary with no system Python dependency issues
- `uv sync` and `uv run` provide deterministic, reproducible environments
- Handles both development and production dependency sets cleanly
- No lockfile conflicts common with poetry on macOS ARM

**Alternatives considered:** poetry (slower, more complex), pip + venv (no lockfile guarantees)

---

### 2026-03-17 — Use Vite + React 18 + TypeScript (not Create React App, Next.js)

**Decision:** Frontend uses Vite 5 as the build tool with React 18 and TypeScript strict mode.

**Rationale:**
- Vite is significantly faster than CRA for development iteration
- No SSR/server-side complexity from Next.js — this is a local demo, not a web app
- React 18 provides concurrent features we may use for async trace rendering
- TypeScript strict mode catches type errors early — important for a demo where type
  mismatches between backend and frontend would be embarrassing live

**Alternatives considered:** Next.js (SSR overhead unnecessary), CRA (deprecated, slow)

---

### 2026-03-17 — Use Zustand for state management (not Redux, not Context API)

**Decision:** Global state managed with Zustand.

**Rationale:**
- Minimal boilerplate — the entire query/result state fits in ~60 lines
- No Redux ceremony (actions, reducers, selectors) for a single-user demo
- All six views read from the same store without prop drilling
- State resets cleanly with a single `reset()` call (needed for demo resets)
- TypeScript inference works without extra configuration

**Alternatives considered:** Redux Toolkit (too much overhead), Context + useReducer (verbose)

---

### 2026-03-17 — Use FastAPI (not Flask, not Django)

**Decision:** Backend uses FastAPI with Pydantic v2 models.

**Rationale:**
- Auto-generated OpenAPI docs at `/docs` — useful for debugging during demo development
- Pydantic v2 models define the full response schema shared between backend and frontend
- Async support built-in for future LLM call integration
- CORS middleware is trivial to add
- FastAPI's validation errors are clear and developer-friendly

**Alternatives considered:** Flask (no validation, no auto-docs), Django (too heavy)

---

### 2026-03-17 — Use local networkx graph (not Neo4j, not RDF triple store)

**Decision:** Graph stored as JSON, loaded into networkx in-memory for traversal.

**Rationale:**
- Zero external service dependency — critical for demo stability
- networkx provides all traversal primitives needed (BFS, DFS, shortest path, subgraph)
- JSON files are inspectable and version-controllable
- Graph is small enough (100–200 nodes) to load entirely into memory
- Neo4j would require a running Docker container and adds failure surface during the talk

**Alternatives considered:** Neo4j (external service, Docker dependency), RDF/SPARQL (heavy)

---

### 2026-03-17 — Use Tailwind CSS v3 with custom demo color palette (not CSS modules, not styled-components)

**Decision:** Tailwind CSS with a custom `demo-*` color palette defined in `tailwind.config.ts`.

**Rationale:**
- Utility-first approach matches the component structure
- Custom color palette enforces consistent color semantics across all panels:
  - indigo = semantic / query
  - green = evidence / success
  - amber = warnings / retrieval
  - red = failures / gaps
  - cyan = graph / structural
  - violet = provenance / lineage
- Dark mode is the default (no toggle needed — demo always runs in dark mode)
- No CSS class naming decisions slow down development

**Alternatives considered:** CSS modules (verbose), styled-components (runtime overhead)

---

### 2026-03-17 — Use sentence-transformers for local embeddings (not OpenAI embeddings API)

**Decision:** Use `sentence-transformers` with `all-MiniLM-L6-v2` as the default embedding model.

**Rationale:**
- Fully local — no API key, no network dependency during the demo
- `all-MiniLM-L6-v2` is fast (CPU-viable) and produces good semantic similarity
- Model can be swapped via `EMBEDDING_MODEL` in `.env` without code changes
- Reproducible embeddings — same input always produces same vector

**Alternatives considered:** OpenAI embeddings (network dependency, cost), Cohere (network)

---

### 2026-03-17 — Use UMAP for embedding projection (not t-SNE, not PCA)

**Decision:** Use `umap-learn` for 2D projection of corpus embeddings.

**Rationale:**
- UMAP preserves both local and global structure better than t-SNE
- Faster than t-SNE for repeated projection runs
- Random seed is configurable for reproducibility
- Query projection into an existing UMAP space is supported
- Results are more stable across runs than t-SNE

**Alternatives considered:** t-SNE (slower, less stable), PCA (loses local structure)

---

### 2026-03-17 — Use arize-phoenix for local observability (not Langfuse, not custom logging)

**Decision:** Use Phoenix (arize-phoenix) for trace observability.

**Rationale:**
- Runs entirely locally — no account, no API key
- Native OpenTelemetry support with OTLP export
- Built specifically for LLM pipeline observability (spans, token counts, latency)
- Phoenix UI at `localhost:6006` provides useful screenshots for the talk
- Widely used in the LLM observability space — demo-relevant audience familiarity

**Alternatives considered:** Langfuse (requires cloud or Docker), custom logging (no UI)
