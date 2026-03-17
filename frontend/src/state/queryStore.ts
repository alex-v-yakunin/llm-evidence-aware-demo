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
    label: "Q1 — JWT Auth Risk",
    query:
      "Which services are affected by the decision to use JWT-based authentication, and are there any known risks?",
    description:
      "Shows vector-only failure (INC-001 missed) and hybrid recovery via graph expansion. " +
      "Key missed item: JWT token invalidation incident uses 'revocation'/'stateless token' language.",
  },
  {
    id: "q2",
    label: "Q2 — Payment Superseded",
    query:
      "Why was the original approach to payment processing replaced, and what justified the newer design?",
    description:
      "Shows 'deprecated vs superseded' alias resolution, provenance trust note (dissolved committee), " +
      "and lineage chain: INC-002 → COM-001 → ADR-007.",
  },
  {
    id: "q3",
    label: "Q3 — CDN Subscriber Load",
    query:
      "How does the platform's content delivery infrastructure scale to handle peak subscriber load?",
    description:
      "Shows metric ambiguity: 'active subscribers' vs 'paying active subscribers'. " +
      "Vector returns ADR-005 (wrong metric). Semantic model promotes ADR-011 and excludes ADR-005.",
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
