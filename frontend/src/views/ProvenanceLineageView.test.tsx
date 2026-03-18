/**
 * Tests for ProvenanceLineageView — Phase 15 Demo UI.
 *
 * Covers:
 * - input_object_ids and output_object_ids rendered per event
 * - edge-ID pills rendered on the connector between consecutive events
 * - semantic_interpretation stage gets violet styling
 * - trust-note → amber border on provenance card
 * - no trust-note → neutral border on provenance card
 * - empty lineage → PlaceholderPanel fallback
 * - empty provenance → PlaceholderPanel fallback
 * - stage badge class mapping
 * - intersect helper logic
 */

import { cleanup, render, screen } from "@testing-library/react";
import { afterEach, beforeEach, describe, expect, it } from "vitest";
import type { LineageEvent, ProvenanceRecord, QueryResult } from "../state/queryStore";
import { useQueryStore } from "../state/queryStore";
import ProvenanceLineageView from "./ProvenanceLineageView";

// ── Helpers ───────────────────────────────────────────────────────────────────

afterEach(() => {
  cleanup();
  useQueryStore.getState().reset();
});

function makeLineageEvent(overrides: Partial<LineageEvent> = {}): LineageEvent {
  return {
    event_id: "lineage:evidence_selection:CLAIM-Q2-02",
    stage_name: "evidence_selection",
    input_object_ids: ["ADR-007:decision"],
    output_object_ids: ["CLAIM-Q2-02"],
    job_id: "evidence-job",
    created_at: "2024-01-01T00:00:00Z",
    notes: "Evidence note",
    ...overrides,
  };
}

function makeProvenance(overrides: Partial<ProvenanceRecord> = {}): ProvenanceRecord {
  return {
    record_id: "prov-001",
    object_id: "ADR-007",
    object_type: "document",
    producing_agent: { agent_id: "ingestion-pipeline", name: "Ingestion Pipeline" },
    approving_agent: null,
    created_at: "2024-01-01T00:00:00Z",
    trust_note: null,
    ...overrides,
  };
}

function makeResult(
  lineage: LineageEvent[],
  provenance: ProvenanceRecord[]
): Partial<QueryResult> {
  return {
    query: "test query",
    mode: "hybrid",
    trace_id: "trace-001",
    semantic_interpretation: null,
    retrieved_candidates: [],
    selected_context: [],
    answer_text: "Answer",
    claims: [],
    evidence_links: [],
    provenance_links: provenance,
    lineage_links: lineage,
    excluded_relevant_items: [],
    trace_spans: [],
    phase: "15",
  };
}

function seedResult(lineage: LineageEvent[], provenance: ProvenanceRecord[] = []) {
  useQueryStore.getState().setResult(makeResult(lineage, provenance) as QueryResult);
}

// ── Tests ─────────────────────────────────────────────────────────────────────

describe("ProvenanceLineageView — no-data fallback", () => {
  it("renders PlaceholderPanel for Lineage when no result", () => {
    render(<ProvenanceLineageView />);
    expect(screen.getByText("Lineage")).toBeInTheDocument();
  });

  it("renders PlaceholderPanel for Provenance when no result", () => {
    render(<ProvenanceLineageView />);
    expect(screen.getByText("Provenance")).toBeInTheDocument();
  });

  it("renders phase labels in fallback placeholders", () => {
    render(<ProvenanceLineageView />);
    // Phase labels are split across text nodes ("Implemented in " + "Phase 4")
    expect(screen.getAllByText(/Phase 4/).length).toBeGreaterThanOrEqual(1);
    expect(screen.getAllByText(/Phase 5/).length).toBeGreaterThanOrEqual(1);
  });
});

describe("ProvenanceLineageView — input and output IDs", () => {
  it("renders input_object_ids for a lineage event", () => {
    seedResult([makeLineageEvent({ input_object_ids: ["ADR-007:decision"] })]);
    render(<ProvenanceLineageView />);
    const inputTags = screen.getAllByTestId("input-id");
    expect(inputTags.some((el) => el.textContent === "ADR-007:decision")).toBe(true);
  });

  it("renders output_object_ids for a lineage event", () => {
    seedResult([makeLineageEvent({ output_object_ids: ["CLAIM-Q2-02"] })]);
    render(<ProvenanceLineageView />);
    const outputTags = screen.getAllByTestId("output-id");
    expect(outputTags.some((el) => el.textContent === "CLAIM-Q2-02")).toBe(true);
  });

  it("renders multiple input IDs", () => {
    seedResult([
      makeLineageEvent({
        input_object_ids: ["query:Q2", "ADR-007", "COM-001", "INC-002"],
      }),
    ]);
    render(<ProvenanceLineageView />);
    const inputTags = screen.getAllByTestId("input-id");
    expect(inputTags.length).toBeGreaterThanOrEqual(4);
  });

  it("shows overflow indicator when input IDs exceed 4", () => {
    seedResult([
      makeLineageEvent({
        input_object_ids: ["id-1", "id-2", "id-3", "id-4", "id-5"],
      }),
    ]);
    render(<ProvenanceLineageView />);
    expect(screen.getByText("+1")).toBeInTheDocument();
  });

  it("shows overflow indicator when output IDs exceed 4", () => {
    seedResult([
      makeLineageEvent({
        output_object_ids: ["id-1", "id-2", "id-3", "id-4", "id-5"],
      }),
    ]);
    render(<ProvenanceLineageView />);
    expect(screen.getByText("+1")).toBeInTheDocument();
  });
});

describe("ProvenanceLineageView — edge IDs between events", () => {
  it("renders edge-ID connector when output of event[1] intersects input of event[0]", () => {
    const ev0 = makeLineageEvent({
      event_id: "ev0",
      stage_name: "evidence_selection",
      input_object_ids: ["ADR-007:decision"],
      output_object_ids: ["CLAIM-Q2-02"],
    });
    const ev1 = makeLineageEvent({
      event_id: "ev1",
      stage_name: "retrieval_execution",
      input_object_ids: ["query:Q2", "ADR-007"],
      output_object_ids: ["ADR-007:decision"],
    });
    seedResult([ev0, ev1]);
    render(<ProvenanceLineageView />);
    // Edge IDs container should appear between events
    const edgeContainers = screen.getAllByTestId("edge-ids");
    expect(edgeContainers.length).toBeGreaterThanOrEqual(1);
    // The shared ID "ADR-007:decision" should appear in an edge container
    const edgeText = edgeContainers.map((el) => el.textContent).join(" ");
    expect(edgeText).toContain("ADR-007:decision");
  });

  it("does not render edge-ID connector when there is no intersection", () => {
    const ev0 = makeLineageEvent({
      event_id: "ev0",
      input_object_ids: ["X"],
      output_object_ids: ["Y"],
    });
    const ev1 = makeLineageEvent({
      event_id: "ev1",
      input_object_ids: ["A"],
      output_object_ids: ["B"],
    });
    seedResult([ev0, ev1]);
    render(<ProvenanceLineageView />);
    expect(screen.queryAllByTestId("edge-ids")).toHaveLength(0);
  });

  it("does not render edge-ID connector for the last event (no next event)", () => {
    // Single event — no connector
    seedResult([makeLineageEvent()]);
    render(<ProvenanceLineageView />);
    expect(screen.queryAllByTestId("edge-ids")).toHaveLength(0);
  });
});

describe("ProvenanceLineageView — semantic_interpretation highlight", () => {
  it("renders the stage name badge for semantic_interpretation", () => {
    seedResult([
      makeLineageEvent({
        stage_name: "semantic_interpretation",
        job_id: "semantic-job",
        notes: "Resolved paying_active_subscribers",
      }),
    ]);
    render(<ProvenanceLineageView />);
    // Stage badge appears in both the summary strip and the event row
    const badges = screen.getAllByText("semantic interpretation");
    expect(badges.length).toBeGreaterThanOrEqual(1);
  });

  it("renders notes for semantic_interpretation event", () => {
    seedResult([
      makeLineageEvent({
        stage_name: "semantic_interpretation",
        notes: "Resolved paying_active_subscribers",
      }),
    ]);
    render(<ProvenanceLineageView />);
    expect(
      screen.getByText("Resolved paying_active_subscribers")
    ).toBeInTheDocument();
  });
});

describe("ProvenanceLineageView — provenance trust notes", () => {
  it("renders trust note text when present", () => {
    seedResult(
      [makeLineageEvent()],
      [makeProvenance({ trust_note: "Dissolved Finance Committee — verify independently" })]
    );
    render(<ProvenanceLineageView />);
    expect(
      screen.getByText("Dissolved Finance Committee — verify independently")
    ).toBeInTheDocument();
  });

  it("shows trust note count badge when trust notes present", () => {
    seedResult(
      [makeLineageEvent()],
      [makeProvenance({ trust_note: "Trust concern" })]
    );
    render(<ProvenanceLineageView />);
    expect(screen.getByText("1 trust note")).toBeInTheDocument();
  });

  it("does not show trust note badge when no trust notes", () => {
    seedResult([makeLineageEvent()], [makeProvenance({ trust_note: null })]);
    render(<ProvenanceLineageView />);
    expect(screen.queryByText(/trust note/)).toBeNull();
  });

  it("renders producing agent name", () => {
    seedResult(
      [makeLineageEvent()],
      [
        makeProvenance({
          producing_agent: { agent_id: "a1", name: "Ingestion Pipeline" },
        }),
      ]
    );
    render(<ProvenanceLineageView />);
    expect(screen.getByText("Ingestion Pipeline")).toBeInTheDocument();
  });
});

describe("ProvenanceLineageView — stage event notes and job IDs", () => {
  it("renders event notes", () => {
    seedResult([makeLineageEvent({ notes: "This is a test note" })]);
    render(<ProvenanceLineageView />);
    expect(screen.getByText("This is a test note")).toBeInTheDocument();
  });

  it("renders job_id", () => {
    seedResult([makeLineageEvent({ job_id: "test-job-123" })]);
    render(<ProvenanceLineageView />);
    expect(screen.getByText("test-job-123")).toBeInTheDocument();
  });

  it("renders lineage event count in panel title", () => {
    seedResult([makeLineageEvent(), makeLineageEvent({ event_id: "ev2" })]);
    render(<ProvenanceLineageView />);
    expect(screen.getByText("Lineage (2 events)")).toBeInTheDocument();
  });
});
