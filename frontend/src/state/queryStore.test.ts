import { describe, it, expect, beforeEach } from "vitest";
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
});
