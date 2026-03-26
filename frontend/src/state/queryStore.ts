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
export interface CanonicalConcept {
  concept_id: string;
  concept_type: string;
  description: string;
  aliases: string[];
  excludes: string[];
  excluded_doc_ids: string[];
}

export interface SemanticInterpretation {
  raw_query: string;
  canonical_concepts: CanonicalConcept[];
  resolved_aliases: Record<string, string>;
  semantic_warnings: string[];
  interpretation_notes?: string;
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

// ── Context item — flexible union covers both vector (chunk-level) and
// hybrid/graph (doc-level) response shapes ───────────────────────────────────
export interface ChunkRef {
  text: string;
  field_name: string;
  chunk_id?: string;
}

export interface RelationRef {
  source_id: string;
  target_id: string;
  relation_type: string;
  demo_role?: string;
}

export interface ContextItem {
  doc_id?: string;
  chunk_id?: string;
  doc_type?: string;
  score?: number;
  final_score?: number;
  rank?: number;
  text?: string;
  hop_distance?: number;
  source?: string;
  chunks?: ChunkRef[];
  relations?: RelationRef[];
}

export interface ExcludedItem {
  doc_id: string;
  reason: string;
  doc_type?: string;
}

// ── Evidence link ─────────────────────────────────────────────────────────────
export type EvidenceType = "chunk" | "relation" | "missing";

export interface EvidenceLink {
  evidence_id: string;
  claim_id: string;
  evidence_type: EvidenceType;
  doc_id?: string;
  doc_type?: string;
  chunk_id?: string;
  text_excerpt?: string;
  quote?: string;
  source?: string;
  final_score?: number;
  relation_type?: string;
  source_id?: string;
  target_id?: string;
  reason?: string;
}

// ── Provenance record ─────────────────────────────────────────────────────────
export interface AgentRef {
  agent_id?: string;
  name?: string;
  role?: string;
}

export interface ProvenanceRecord {
  record_id: string;
  object_id: string;
  object_type: string;
  source_document_id?: string;
  producing_agent: AgentRef;
  approving_agent?: AgentRef | null;
  created_at?: string;
  trust_note?: string | null;
}

// ── Lineage event ─────────────────────────────────────────────────────────────
export interface LineageEvent {
  event_id: string;
  stage_name: string;
  input_object_ids: string[];
  output_object_ids: string[];
  job_id?: string | null;
  created_at?: string;
  notes?: string | null;
}

// ── Trace span (Phase 12) ─────────────────────────────────────────────────────
export interface TraceSpan {
  span_id: string;
  span_name: string;
  duration_ms: number;
  inputs: Record<string, unknown>;
  outputs: Record<string, unknown>;
  notes?: string | null;
}

export interface QueryResult {
  query: string;
  mode: RetrievalMode;
  trace_id: string;
  semantic_interpretation: SemanticInterpretation | null;
  retrieved_candidates: ContextItem[];
  selected_context: ContextItem[];
  answer_text: string;
  claims: Claim[];
  evidence_links: EvidenceLink[];
  provenance_links: ProvenanceRecord[];
  lineage_links: LineageEvent[];
  excluded_relevant_items: ExcludedItem[];
  trace_spans: TraceSpan[];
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
