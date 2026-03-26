/**
 * Typed API client for the FastAPI backend.
 *
 * Uses /api prefix which is proxied to http://localhost:8000 by Vite during dev.
 * In production builds, VITE_BACKEND_URL must be set.
 */

import type { QueryResult, RetrievalMode } from "../state/queryStore";

const BASE_URL = import.meta.env.VITE_BACKEND_URL ?? "";

async function request<T>(path: string, options?: RequestInit): Promise<T> {
  const url = `${BASE_URL}${path}`;
  const response = await fetch(url, {
    headers: { "Content-Type": "application/json" },
    ...options,
  });

  if (!response.ok) {
    const text = await response.text();
    throw new Error(`API error ${response.status}: ${text}`);
  }

  return response.json() as Promise<T>;
}

// ── Endpoints ────────────────────────────────────────────────────────────────

export interface HealthResponse {
  status: string;
  phase: string;
  service: string;
}

export function checkHealth(): Promise<HealthResponse> {
  return request<HealthResponse>("/api/health");
}

export interface QueryRequest {
  query: string;
  mode: RetrievalMode;
  fallback?: boolean;
}

export function runQuery(req: QueryRequest): Promise<QueryResult> {
  return request<QueryResult>("/api/query", {
    method: "POST",
    body: JSON.stringify(req),
  });
}

export interface CorpusDocument {
  doc_id: string;
  doc_type: "adr" | "system" | "incident" | "policy" | "committee";
  title: string;
  summary: string;
  date?: string;
  status?: string;
  domain?: string;
  owner?: string;
  affected_systems?: string[];
  related?: string[];
}

export function getCorpusDocuments(): Promise<CorpusDocument[]> {
  return request<CorpusDocument[]>("/api/corpus/documents");
}
