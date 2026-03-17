import { create } from "zustand";

// ── Retrieval mode ───────────────────────────────────────────────────────────
export type RetrievalMode =
  | "vector"
  | "graph"
  | "hybrid"
  | "hybrid_with_semantic_model";

export const RETRIEVAL_MODES: { value: RetrievalMode; label: string }[] = [
  { value: "vector", label: "Vector Only" },
  { value: "graph", label: "Graph Only" },
  { value: "hybrid", label: "Hybrid" },
  { value: "hybrid_with_semantic_model", label: "Hybrid + Semantic Model" },
];

// ── Response schema — mirrors backend QueryResponse ──────────────────────────
export interface SemanticInterpretation {
  raw_query: string;
  canonical_concepts: string[];
  resolved_aliases: Record<string, string>;
  semantic_warnings: string[];
  interpretation_notes: string;
}

export type SupportStrength =
  | "strong_support"
  | "partial_support"
  | "weak_support"
  | "unsupported";

export interface Claim {
  claim_id: string;
  claim_text: string;
  support_strength: SupportStrength;
  evidence_ids: string[];
}

export interface Candidate {
  id: string;
  text: string;
  score?: number;
}

export interface ExcludedItem {
  id: string;
  reason: string;
}

export interface QueryResult {
  query: string;
  mode: RetrievalMode;
  trace_id: string;
  semantic_interpretation: SemanticInterpretation | null;
  retrieved_candidates: Candidate[];
  selected_context: Candidate[];
  answer_text: string;
  claims: Claim[];
  evidence_links: Record<string, unknown>[];
  provenance_links: Record<string, unknown>[];
  lineage_links: Record<string, unknown>[];
  excluded_relevant_items: ExcludedItem[];
  phase: string;
  note?: string;
}

// ── Preset demo queries ──────────────────────────────────────────────────────
export interface DemoQuery {
  id: string;
  label: string;
  query: string;
  description: string;
}

export const DEMO_QUERIES: DemoQuery[] = [
  {
    id: "q1",
    label: "Query 1",
    query: "[Phase 1] Canonical demo query 1 — to be defined",
    description: "Defined in Phase 1. Will exercise semantic interpretation and hybrid retrieval.",
  },
  {
    id: "q2",
    label: "Query 2",
    query: "[Phase 1] Canonical demo query 2 — to be defined",
    description: "Defined in Phase 1. Will demonstrate provenance and lineage visibility.",
  },
  {
    id: "q3",
    label: "Query 3",
    query: "[Phase 1] Canonical demo query 3 — to be defined",
    description: "Defined in Phase 1. Will show vector-only failure and hybrid recovery.",
  },
];

// ── Store ────────────────────────────────────────────────────────────────────
interface QueryState {
  query: string;
  mode: RetrievalMode;
  isLoading: boolean;
  result: QueryResult | null;
  error: string | null;

  setQuery: (query: string) => void;
  setMode: (mode: RetrievalMode) => void;
  setLoading: (loading: boolean) => void;
  setResult: (result: QueryResult) => void;
  setError: (error: string | null) => void;
  reset: () => void;
}

export const useQueryStore = create<QueryState>((set) => ({
  query: "",
  mode: "hybrid_with_semantic_model",
  isLoading: false,
  result: null,
  error: null,

  setQuery: (query) => set({ query }),
  setMode: (mode) => set({ mode }),
  setLoading: (isLoading) => set({ isLoading }),
  setResult: (result) => set({ result, error: null, isLoading: false }),
  setError: (error) => set({ error, isLoading: false }),
  reset: () => set({ query: "", result: null, error: null, isLoading: false }),
}));
