# Architecture

## Overview

This system is a local demo prototype that makes visible the difference between vector-only,
graph-only, and hybrid retrieval, augmented with a semantic model, explicit evidence selection,
provenance, and lineage.

It is optimized for demo clarity and local stability on a MacBook — not for production scale.

---

## High-Level Component Diagram

```mermaid
flowchart TD
    User["User / Presenter"]
    UI["Demo Frontend\nVite + React + TypeScript"]
    Backend["FastAPI Backend\nPython 3.11"]
    LMStudio["LM Studio\nLocal Model Server"]
    Phoenix["Phoenix\nObservability"]

    subgraph storage ["Local Storage"]
        VectorIdx["Vector Index\n(sentence-transformers)"]
        GraphStore["Graph Store\n(networkx JSON)"]
        SemanticModel["Semantic Model\n(JSON files)"]
        DataFiles["Processed Data\n(chunks, entities, relations)"]
        ProvenanceStore["Provenance Records\n(JSON)"]
        LineageStore["Lineage Events\n(JSON)"]
        TraceStore["Trace Artifacts\n(JSON)"]
    end

    User -->|"query + mode"| UI
    UI -->|"POST /query"| Backend
    Backend --> SemanticModel
    Backend --> VectorIdx
    Backend --> GraphStore
    Backend --> ProvenanceStore
    Backend --> LineageStore
    Backend --> TraceStore
    Backend -->|"prompt"| LMStudio
    Backend -->|"spans"| Phoenix
    Backend -->|"structured response"| UI
```

---

## Data Flow: Query to Answer

```mermaid
sequenceDiagram
    participant UI as Demo UI
    participant Orch as Orchestration
    participant Sem as Semantic Model
    participant Vec as Vector Retrieval
    participant Graph as Graph Retrieval
    participant Rerank as Reranker
    participant Evid as Evidence Model
    participant LLM as LM Studio
    participant Prov as Provenance
    participant Lin as Lineage
    participant Trace as Trace

    UI->>Orch: POST /query {query, mode}
    Orch->>Sem: interpret(query)
    Sem-->>Orch: canonical_concepts, resolved_aliases, warnings
    Orch->>Vec: vector_search(canonical_query, top_k)
    Vec-->>Orch: scored_chunks
    Orch->>Graph: graph_expand(seed_chunks, hops)
    Graph-->>Orch: expanded_nodes, paths
    Orch->>Rerank: rerank(union_candidates, budget)
    Rerank-->>Orch: final_context
    Orch->>Evid: build_evidence_bundle(context, claims)
    Evid-->>Orch: evidence_bundle
    Orch->>Prov: attach_provenance(evidence_bundle)
    Orch->>Lin: attach_lineage(evidence_bundle)
    Orch->>LLM: generate(prompt_with_context)
    LLM-->>Orch: answer_text
    Orch->>Trace: record_trace(all_above)
    Orch-->>UI: QueryResponse
```

---

## Retrieval Modes

| Mode | Description |
|------|-------------|
| `vector` | Embedding similarity only — no graph traversal, no semantic interpretation |
| `graph` | Graph traversal from anchor nodes only — no embedding similarity |
| `hybrid` | Vector seeds + graph expansion + reranking — no semantic interpretation |
| `hybrid_with_semantic_model` | Semantic interpretation first, then hybrid retrieval |

---

## Key Subsystems

### Semantic Model (Phase 6)
- Canonical entities, concepts, metrics, dimensions
- Alias/synonym mappings
- Ambiguity rules
- Query interpretation module

### Vector Index (Phase 7)
- sentence-transformers embeddings for all chunks
- Cosine similarity search
- UMAP projection for visualization

### Graph Store (Phase 8)
- networkx graph loaded from JSON edge list
- Relation types: supersedes, depends_on, owned_by, affects, mitigates, approved_by, etc.
- BFS/DFS traversal with hop limit

### Hybrid Retrieval (Phase 9)
- Vector top-k seeds → graph expansion → reranking → context budget packing
- Tunable: top_k, hop_count, rerank_size, context_budget

### Evidence Model (Phase 10)
- Claim decomposition
- Evidence items: chunk, relation, provenance, lineage
- Support strength: strong / partial / weak / unsupported

### Provenance Model (Phase 4)
- Every chunk, entity, relation, evidence item has provenance
- Fields: source_document, extraction_activity, producing_agent, run_id, timestamp

### Lineage Model (Phase 5)
- Lineage events for every pipeline stage
- Upstream and downstream lineage query utilities
- Answer-to-source lineage path reconstruction

### Trace Model (Phase 12)
- Execution trace: step-by-step pipeline events
- Evidentiary trace: claim → evidence → provenance → lineage

---

## Phase Map

| Phase | Title | Status |
|-------|-------|--------|
| 0 | Project Bootstrap | **Complete** |
| 1 | Demo Narrative and Success Criteria | Pending |
| 2 | Synthetic Demo Dataset | Pending |
| 3 | Chunking, Entities, Relations | Pending |
| 4 | Provenance Model | Pending |
| 5 | Lineage Model | Pending |
| 6 | Semantic Model | Pending |
| 7 | Vector Index and Retrieval | Pending |
| 8 | Graph Store and Retrieval | Pending |
| 9 | Hybrid Retrieval | Pending |
| 10 | Evidence Model | Pending |
| 11 | Query-to-Answer Orchestration | Pending |
| 12 | Trace Model | Pending |
| 13 | Phoenix / Observability | Pending |
| 14 | Corpus Visualization | Pending |
| 15 | Demo UI | Pending |
| 16 | Demo Stability Hardening | Pending |
| 17 | Evaluation and Comparison Artifacts | Pending |
| 18 | Talk Assets | Pending |
