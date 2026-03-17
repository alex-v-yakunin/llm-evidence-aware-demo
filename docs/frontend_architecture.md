# Frontend Architecture

## Stack

- **Framework:** React 18 with TypeScript (strict mode)
- **Build tool:** Vite 5
- **Routing:** React Router v6
- **State management:** Zustand
- **Styling:** Tailwind CSS v3 with custom demo color palette
- **Graph visualization:** Cytoscape.js (Phase 14)
- **Embedding visualization:** Plotly.js (Phase 14)
- **Testing:** Vitest + jsdom

---

## Design Principles

The frontend is a **presentation-grade explainer interface**, not a generic chat client.

Every design decision must favor:
1. **Explanation clarity** — the audience must understand what is happening
2. **Panel independence** — each panel tells a distinct part of the story
3. **Demo stability** — state must be predictable during a live talk
4. **Projected readability** — larger fonts, high contrast, dark background

---

## Route Structure

```
/                    → redirect to /semantic
/semantic            → SemanticInterpretationView
/retrieval           → RetrievalView
/corpus              → CorpusView (UMAP ↔ Graph toggle)
/evidence            → EvidenceView
/provenance          → ProvenanceLineageView
/answer              → AnswerTraceView
```

---

## Component Hierarchy

```
App
└── BrowserRouter
    └── Layout
        ├── Header
        │   ├── Title + status badges
        │   └── QueryBar
        │       ├── ModeSelector (vector / graph / hybrid / hybrid+semantic)
        │       ├── Query input
        │       └── Preset query picker
        ├── Navigation tabs (6 tabs)
        └── Outlet (active view)
            ├── SemanticInterpretationView
            ├── RetrievalView
            ├── CorpusView
            │   ├── EmbeddingMapPanel (Phase 14)
            │   └── GraphMapPanel (Phase 14)
            ├── EvidenceView
            ├── ProvenanceLineageView
            └── AnswerTraceView
```

---

## State

All query state lives in a single Zustand store (`queryStore.ts`):

| Field | Type | Description |
|-------|------|-------------|
| `query` | `string` | Current query text |
| `mode` | `RetrievalMode` | Selected retrieval mode |
| `isLoading` | `boolean` | Request in-flight |
| `result` | `QueryResult \| null` | Last successful response |
| `error` | `string \| null` | Last error message |

The store is read by all views. Views do not have local query state.

---

## API Client

`src/lib/api.ts` provides typed wrappers:
- `checkHealth()` → `HealthResponse`
- `runQuery(req)` → `QueryResult`

During development, Vite proxies `/health` and `/query` to `http://localhost:8000`.

---

## Color Palette (Demo-Optimized)

| Name | Hex | Used for |
|------|-----|----------|
| `demo-bg` | `#0f1117` | Page background |
| `demo-surface` | `#1a1d27` | Cards, header, nav |
| `demo-border` | `#2a2d3a` | Panel borders |
| `demo-accent` | `#6366f1` | Semantic / query |
| `demo-accent-green` | `#22c55e` | Evidence / success |
| `demo-accent-amber` | `#f59e0b` | Warnings / retrieval |
| `demo-accent-red` | `#ef4444` | Gaps / failures |
| `demo-accent-cyan` | `#06b6d4` | Graph / structural |
| `demo-accent-violet` | `#a855f7` | Provenance / lineage |

---

## Panel Conventions

Each view follows this pattern:

1. **Header row** — view title (colored by domain), phase badge if stub
2. **Content area** — primary information for the narrative step
3. **Metadata strip** — IDs, trace references, phase notes

Views render a `PlaceholderPanel` until their phase is implemented.
Once result data is available, views render real content from the Zustand store.

---

## Future Panels (Phase 14+)

- **EmbeddingMapPanel** — Plotly scatter using UMAP coordinates from `data/visual/`
- **GraphMapPanel** — Cytoscape.js initialized from graph JSON in `data/processed/`
- Both panels share the same item IDs and selection state via the Zustand store
