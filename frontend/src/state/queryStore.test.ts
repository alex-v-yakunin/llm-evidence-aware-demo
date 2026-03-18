import { describe, it, expect, beforeEach } from "vitest";
import type {
  ContextItem,
  EvidenceLink,
  ExcludedItem,
  LineageEvent,
  ProvenanceRecord,
  QueryResult,
} from "./queryStore";
import { useQueryStore } from "./queryStore";

// Reset Zustand store state between tests.
beforeEach(() => {
  useQueryStore.getState().reset();
});

describe("queryStore", () => {
  it("has correct initial state", () => {
    const state = useQueryStore.getState();
    expect(state.query).toBe("");
    expect(state.mode).toBe("hybrid_with_semantic_model");
    expect(state.isLoading).toBe(false);
    expect(state.result).toBeNull();
    expect(state.error).toBeNull();
  });

  it("setQuery updates the query field", () => {
    useQueryStore.getState().setQuery("What decisions affect the payment service?");
    expect(useQueryStore.getState().query).toBe(
      "What decisions affect the payment service?"
    );
  });

  it("setMode updates the retrieval mode", () => {
    useQueryStore.getState().setMode("vector");
    expect(useQueryStore.getState().mode).toBe("vector");
  });

  it("setLoading updates isLoading", () => {
    useQueryStore.getState().setLoading(true);
    expect(useQueryStore.getState().isLoading).toBe(true);
  });

  it("setError updates error and sets isLoading to false", () => {
    useQueryStore.getState().setLoading(true);
    useQueryStore.getState().setError("Something went wrong");
    const state = useQueryStore.getState();
    expect(state.error).toBe("Something went wrong");
    expect(state.isLoading).toBe(false);
  });

  it("reset clears query, result, and error", () => {
    useQueryStore.getState().setQuery("some query");
    useQueryStore.getState().setError("some error");
    useQueryStore.getState().reset();
    const state = useQueryStore.getState();
    expect(state.query).toBe("");
    expect(state.result).toBeNull();
    expect(state.error).toBeNull();
    expect(state.isLoading).toBe(false);
  });

  it("setResult stores a QueryResult with ContextItem arrays", () => {
    const item: ContextItem = {
      doc_id: "ADR-001",
      doc_type: "adr",
      final_score: 0.52,
      source: "vector",
      chunks: [{ text: "JWT decision text", field_name: "context" }],
      relations: [],
    };
    const result: QueryResult = {
      query: "jwt risks",
      mode: "hybrid",
      trace_id: "test-trace",
      semantic_interpretation: null,
      retrieved_candidates: [item],
      selected_context: [item],
      answer_text: "Answer text",
      claims: [],
      evidence_links: [],
      provenance_links: [],
      lineage_links: [],
      excluded_relevant_items: [],
      phase: "11",
    };
    useQueryStore.getState().setResult(result);
    const stored = useQueryStore.getState().result;
    expect(stored?.selected_context[0].doc_id).toBe("ADR-001");
    expect(stored?.selected_context[0].doc_type).toBe("adr");
    expect(stored?.phase).toBe("11");
  });

  it("ExcludedItem uses doc_id not id", () => {
    const item: ExcludedItem = { doc_id: "ADR-005", reason: "semantic_exclusion" };
    expect(item.doc_id).toBe("ADR-005");
  });

  it("EvidenceLink has correct shape for chunk evidence", () => {
    const link: EvidenceLink = {
      evidence_id: "ev:CLAIM-Q1-02:INC-001",
      claim_id: "CLAIM-Q1-02",
      evidence_type: "chunk",
      doc_id: "INC-001",
      text_excerpt: "Invalidation cascade…",
    };
    expect(link.evidence_type).toBe("chunk");
    expect(link.doc_id).toBe("INC-001");
  });

  it("EvidenceLink has correct shape for missing evidence", () => {
    const link: EvidenceLink = {
      evidence_id: "ev:CLAIM-Q1-02:missing",
      claim_id: "CLAIM-Q1-02",
      evidence_type: "missing",
      reason: "INC-001 was not retrieved",
    };
    expect(link.evidence_type).toBe("missing");
    expect(link.reason).toBeDefined();
  });

  it("ProvenanceRecord has trust_note field", () => {
    const rec: ProvenanceRecord = {
      record_id: "prov-001",
      object_id: "ADR-003",
      object_type: "document",
      producing_agent: { name: "Finance Committee" },
      trust_note: "Approving authority no longer active",
    };
    expect(rec.trust_note).not.toBeNull();
  });

  it("LineageEvent has stage_name and object arrays", () => {
    const ev: LineageEvent = {
      event_id: "lineage:raw_ingestion:ADR-001",
      stage_name: "raw_ingestion",
      input_object_ids: [],
      output_object_ids: ["ADR-001"],
    };
    expect(ev.stage_name).toBe("raw_ingestion");
    expect(ev.output_object_ids).toContain("ADR-001");
  });
});
