/**
 * EmbeddingMapPanel — UMAP scatter plot of corpus documents + demo queries.
 *
 * Fetches GET /corpus/umap on mount. Renders one Plotly scatter trace per
 * source_color_group (color-coded), plus query-projection markers, plus an
 * overlay trace highlighting the selected_context doc_ids from the current
 * query result.
 */

import { useEffect, useState } from "react";
import Plot from "react-plotly.js";
import type { QueryResult } from "../state/queryStore";

// ── Data model from GET /corpus/umap ─────────────────────────────────────────
interface UmapPoint {
  doc_id: string;
  x: number;
  y: number;
  label: string;
  source_color_group: string;
  demo_role: string;
  doc_type: string;
}

interface QueryProjection {
  query_id: string;
  label: string;
  x: number;
  y: number;
}

interface UmapData {
  points: UmapPoint[];
  query_projections: QueryProjection[];
}

// ── Palette & symbol maps ─────────────────────────────────────────────────────
const COLOR_MAP: Record<string, string> = {
  adr: "#6366f1",        // indigo
  incident: "#ef4444",   // red
  system: "#06b6d4",     // cyan
  policy: "#a855f7",     // violet
  committee: "#f59e0b",  // amber
  unknown: "#6b7280",    // gray
};

const DEMO_ROLE_SYMBOL: Record<string, string> = {
  missed_relevant: "diamond",
  vector_hit: "circle",
  graph_recovered: "triangle-up",
  false_positive: "x-thin",
  neutral: "circle-open",
  semantic_resolved: "star",
  hybrid_evidence: "triangle-up",
  graph_noise: "circle-open",
  lineage_focus: "circle",
  provenance_focus: "circle",
};

function symbolFor(role: string): string {
  return DEMO_ROLE_SYMBOL[role] ?? "circle-open";
}

function colorFor(group: string): string {
  return COLOR_MAP[group] ?? COLOR_MAP.unknown;
}

// ── Component ─────────────────────────────────────────────────────────────────
interface Props {
  result?: QueryResult | null;
}

const GROUPS = ["adr", "incident", "system", "policy", "committee"] as const;

export default function EmbeddingMapPanel({ result }: Props) {
  const [data, setData] = useState<UmapData | null>(null);
  const [status, setStatus] = useState<"loading" | "not_built" | "error" | "ok">(
    "loading"
  );

  useEffect(() => {
    fetch("/api/corpus/umap")
      .then((r) => {
        if (r.status === 503) {
          setStatus("not_built");
          return null;
        }
        if (!r.ok) throw new Error(`HTTP ${r.status}`);
        return r.json() as Promise<UmapData>;
      })
      .then((d) => {
        if (d) {
          setData(d);
          setStatus("ok");
        }
      })
      .catch(() => setStatus("error"));
  }, []);

  if (status === "loading") {
    return (
      <div className="flex items-center justify-center h-96 text-demo-text-muted text-demo-sm">
        Loading embedding map…
      </div>
    );
  }

  if (status === "not_built") {
    return (
      <div className="flex flex-col items-center justify-center h-96 gap-2 text-amber-400">
        <span className="text-demo-lg font-semibold">Visualization not built yet</span>
        <span className="text-demo-sm text-demo-text-muted">
          Run{" "}
          <code className="bg-demo-surface px-1 rounded text-amber-300">
            make run-visualization
          </code>{" "}
          to generate UMAP coordinates.
        </span>
      </div>
    );
  }

  if (status === "error" || !data) {
    return (
      <div className="flex items-center justify-center h-96 text-red-400 text-demo-sm">
        Failed to load embedding map.
      </div>
    );
  }

  // ── Build traces ────────────────────────────────────────────────────────────
  const highlightedDocIds = new Set<string>(
    result?.selected_context
      .map((c) => c.doc_id)
      .filter((d): d is string => Boolean(d)) ?? []
  );

  const traces: Plotly.Data[] = [];

  // One trace per color group (regular docs)
  for (const group of GROUPS) {
    const pts = data.points.filter(
      (p) => p.source_color_group === group && !highlightedDocIds.has(p.doc_id)
    );
    if (pts.length === 0) continue;
    traces.push({
      type: "scatter",
      mode: "markers",
      name: group.charAt(0).toUpperCase() + group.slice(1),
      x: pts.map((p) => p.x),
      y: pts.map((p) => p.y),
      text: pts.map(
        (p) => `${p.label}<br><span style='color:#9ca3af'>${p.demo_role}</span>`
      ),
      hovertemplate: "%{text}<extra></extra>",
      marker: {
        color: colorFor(group),
        symbol: pts.map((p) => symbolFor(p.demo_role)) as unknown as string,
        size: 10,
        opacity: 0.85,
        line: { color: "#1e293b", width: 0.5 },
      },
    });
  }

  // Highlight overlay for selected_context
  const hlPts = data.points.filter((p) => highlightedDocIds.has(p.doc_id));
  if (hlPts.length > 0) {
    traces.push({
      type: "scatter",
      mode: "markers",
      name: "Selected context",
      x: hlPts.map((p) => p.x),
      y: hlPts.map((p) => p.y),
      text: hlPts.map((p) => `${p.label}<br>✓ selected context`),
      hovertemplate: "%{text}<extra></extra>",
      marker: {
        color: "rgba(0,0,0,0)",
        symbol: "circle",
        size: 18,
        line: { color: "#fbbf24", width: 2.5 },
      },
    });
  }

  // Query projections
  if (data.query_projections.length > 0) {
    traces.push({
      type: "scatter",
      mode: "markers+text",
      name: "Demo queries",
      x: data.query_projections.map((q) => q.x),
      y: data.query_projections.map((q) => q.y),
      text: data.query_projections.map((q) => q.query_id),
      textposition: "top center",
      hovertext: data.query_projections.map((q) => q.label),
      hovertemplate: "%{hovertext}<extra></extra>",
      marker: {
        symbol: "star",
        size: 16,
        color: "#34d399",
        line: { color: "#065f46", width: 1 },
      },
      textfont: { color: "#34d399", size: 11 },
    });
  }

  const layout: Partial<Plotly.Layout> = {
    paper_bgcolor: "#0f172a",
    plot_bgcolor: "#0f172a",
    margin: { t: 24, b: 40, l: 40, r: 16 },
    xaxis: {
      color: "#475569",
      gridcolor: "#1e293b",
      zeroline: false,
      showticklabels: false,
    },
    yaxis: {
      color: "#475569",
      gridcolor: "#1e293b",
      zeroline: false,
      showticklabels: false,
    },
    legend: {
      font: { color: "#94a3b8", size: 11 },
      bgcolor: "rgba(15,23,42,0.7)",
      bordercolor: "#1e293b",
      borderwidth: 1,
    },
    hoverlabel: {
      bgcolor: "#1e293b",
      bordercolor: "#334155",
      font: { color: "#e2e8f0", size: 12 },
    },
  };

  return (
    <div className="w-full rounded-lg overflow-hidden border border-demo-border bg-demo-surface">
      <Plot
        data={traces}
        layout={layout}
        config={{ responsive: true, displayModeBar: false }}
        style={{ width: "100%", height: "480px" }}
        useResizeHandler
      />
    </div>
  );
}
